variable "column_sensitivity" {
  description = "Map 'domain.column' => sensitivity (pii|health|credit|financial), from scripts/gen-data --emit-tag-map."
  type        = map(string)
  default     = {}
}

variable "tag_layers" {
  description = "Layers whose tables receive column tags. Tables must exist (scripts/load-batch, then scripts/apply-curated)."
  type        = list(string)
  default     = ["HANBIT_RAW", "HANBIT_CURATED"] # safe for RAW because the masking policies exempt TF_ADMIN
}

variable "apply_column_tags" {
  description = "Second-stage switch: set true once the CURATED tables exist (guide 05 section 1). Keep it in terraform.tfvars, not a one-off -var."
  type        = bool
  default     = false
}

variable "allowed_ips" {
  description = "CIDR list for the account network policy (your public IP/32). Empty = policy not created."
  type        = list(string)
  default     = []
}

variable "enforce_account_policies" {
  description = "Attach network + human authentication/session policies to the ACCOUNT. Keep false until you verified your IP and MFA enrolment, or you can lock yourself out."
  type        = bool
  default     = false
}
