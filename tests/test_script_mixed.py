"""teardown, preflight and verify-step: scripts that both check and change (runs in a sandbox)."""
import pytest


@pytest.mark.parametrize("args", [(), ("--yes",), ("--dry-run",)])
def test_teardown_previews_without_execute(sandbox, args):
    r = sandbox.run("teardown", *args)
    assert r.returncode == 0 and sandbox.calls() == []
    assert "Re-run with --execute --yes to apply." in r.stdout and "done." not in r.stdout
    assert "cost-guard --execute --suspend-all" in r.stdout


def test_teardown_execute_needs_yes(sandbox):
    assert sandbox.run("teardown", "--execute").returncode == 1 and sandbox.calls() == []


def test_teardown_execute_suspends_then_destroys(sandbox):
    r = sandbox.run("teardown", "--execute", "--yes")
    calls = sandbox.calls()
    assert r.returncode == 0, r.stderr
    suspend = next(i for i, c in enumerate(calls) if "ALTER WAREHOUSE" in c and "SUSPEND" in c)
    destroy = next(i for i, c in enumerate(calls) if c.startswith("terraform") and "destroy" in c)
    assert suspend < destroy and any("DROP ROLE IF EXISTS TF_ADMIN" in c for c in calls)
    lab = next(i for i, c in enumerate(calls) if "-c handson_tf" in c and "DROP DATABASE IF EXISTS HANBIT_LAB" in c)
    assert lab < destroy  # dropped by its owner, while that role still exists


def test_preflight_default_reads_but_does_not_probe(sandbox):
    r = sandbox.run("preflight", stdin="\n")
    calls = "\n".join(sandbox.calls())
    assert "SELECT CURRENT_REGION()" in calls and "CREATE" not in calls and "DROP" not in calls
    assert "would run: CREATE DATABASE IF NOT EXISTS PREFLIGHT_SCRATCH" in r.stdout


def test_preflight_execute_probes(sandbox):
    sandbox.run("preflight", "--execute", stdin="\n")
    assert any("PREFLIGHT_SCRATCH" in c for c in sandbox.calls())


def test_preflight_dry_run_and_typo_touch_nothing(sandbox):
    assert sandbox.run("preflight", "--dry-run").returncode == 0
    assert sandbox.run("preflight", "--exceute").returncode == 64
    assert sandbox.calls() == []


def test_verify_step_checks_without_recording(sandbox):
    r = sandbox.run("verify-step", "03")
    assert r.returncode == 0 and any("HANBIT_RAW.CLAIMS.CLAIMS" in c for c in sandbox.calls())
    assert not (sandbox.repo / ".progress").exists() and "not recorded" in r.stdout


def test_verify_step_00_runs_the_secret_scan(sandbox):
    r = sandbox.run("verify-step", "00")
    assert r.returncode == 0, r.stderr
    assert "[check-secrets] clean" in r.stdout


def test_verify_step_execute_records(sandbox):
    sandbox.run("verify-step", "03", "--execute")
    assert '"03"' in (sandbox.repo / ".progress/state.json").read_text()


def test_failed_check_is_not_recorded(sandbox):
    sandbox.fake("snow", "exit 1")
    r = sandbox.run("verify-step", "03", "--execute")
    assert r.returncode != 0 and not (sandbox.repo / ".progress").exists()


def test_verify_step_dry_run_runs_nothing(sandbox):
    r = sandbox.run("verify-step", "03", "--dry-run")
    assert r.returncode == 0 and sandbox.calls() == []
    assert "HANBIT_RAW.CLAIMS.CLAIMS" in r.stdout


DOMAINS = ("UNDERWRITING", "CLAIMS", "LENDING", "FINANCE", "MARKETING")
MARKETING = "ALTER DYNAMIC TABLE HANBIT_CURATED.MARKETING.MARKETING"
DETACH = [f"ALTER DYNAMIC TABLE HANBIT_CURATED.{d}.{d} DROP ALL ROW ACCESS POLICIES" for d in DOMAINS] + [
    f"{MARKETING} UNSET AGGREGATION POLICY",
    f"{MARKETING} MODIFY COLUMN CUSTOMER_ID UNSET PROJECTION POLICY",
]


def test_detach_removes_every_table_policy_and_attaches_nothing(sandbox):
    r = sandbox.run("apply-policies", "--execute", "--detach")
    calls = sandbox.calls()
    assert r.returncode == 0, r.stderr
    assert [c.split(" -q ", 1)[1] for c in calls] == DETACH


def test_detach_continues_when_there_is_nothing_to_detach(sandbox):
    # A learner who stopped early has no CURATED tables: teardown must still get to the destroy step.
    sandbox.fake("snow", "exit 1")
    r = sandbox.run("apply-policies", "--execute", "--detach")
    assert r.returncode == 0 and len(sandbox.calls()) == len(DETACH)
    assert "continuing" in r.stdout


def test_detach_previews_without_execute(sandbox):
    r = sandbox.run("apply-policies", "--detach")
    assert r.returncode == 0 and sandbox.calls() == [] and DETACH[0] in r.stdout


def test_teardown_detaches_policies_before_destroy(sandbox):
    r = sandbox.run("teardown", "--execute", "--yes")
    calls = sandbox.calls()
    assert r.returncode == 0, r.stderr
    destroy = next(i for i, c in enumerate(calls) if c.startswith("terraform") and "destroy" in c)
    before = "\n".join(calls[:destroy])
    assert all(statement in before for statement in DETACH)
    assert "-c handson_admin -q ALTER USER IF EXISTS TERRAFORM UNSET AUTHENTICATION POLICY" in before


def test_teardown_reaches_destroy_when_detaching_the_user_policy_fails(sandbox):
    sandbox.fake("snow", 'case "$*" in *"UNSET"*|*"DROP ALL ROW"*) exit 1 ;; *"SHOW"*) echo "[]" ;; esac')
    r = sandbox.run("teardown", "--execute", "--yes")
    assert r.returncode == 0, r.stderr
    assert any(c.startswith("terraform") and "destroy" in c for c in sandbox.calls())


@pytest.mark.parametrize("action", ["setup", "cleanup"])
def test_sharing_lab_previews_without_execute(sandbox, action):
    r = sandbox.run("sharing-lab", action)
    assert r.returncode == 0 and sandbox.calls() == []
    assert "HANBIT_READER" in r.stdout and "Re-run with --execute to apply." in r.stdout


@pytest.mark.parametrize("action", ["setup", "cleanup"])
def test_sharing_lab_execute_runs_the_module(sandbox, action):
    r = sandbox.run("sharing-lab", action, "--execute")
    assert r.returncode == 0, r.stderr
    assert sandbox.calls() == [f"uv run python -m sfops.sharing {action}"]


@pytest.mark.parametrize("args", [(), ("destroy",), ("setup", "extra")])
def test_sharing_lab_rejects_bad_arguments(sandbox, args):
    assert sandbox.run("sharing-lab", *args, "--execute").returncode == 64 and sandbox.calls() == []


def test_teardown_removes_the_sharing_lab_before_destroy(sandbox):
    r = sandbox.run("teardown", "--execute", "--yes")
    calls = sandbox.calls()
    assert r.returncode == 0, r.stderr
    destroy = next(i for i, c in enumerate(calls) if c.startswith("terraform") and "destroy" in c)
    assert "uv run python -m sfops.sharing cleanup" in calls[:destroy]
