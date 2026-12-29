variable "subscription_id" {
  description = "Azure subscription to deploy into."
  type        = string
}

variable "location" {
  description = "Azure region."
  type        = string
  default     = "canadacentral"
}

variable "name" {
  description = "Short prefix used in resource names."
  type        = string
  default     = "taskflow"

  validation {
    condition     = can(regex("^[a-z][a-z0-9]{2,11}$", var.name))
    error_message = "Use 3 to 12 lowercase letters or numbers, starting with a letter."
  }
}

variable "github_repository" {
  description = "Repository allowed to sign in through OIDC, as owner/name."
  type        = string
}

variable "alert_email" {
  description = "Address that receives Azure Monitor alerts."
  type        = string
}

variable "tags" {
  type = map(string)
  default = {
    project    = "taskflow"
    managed_by = "terraform"
  }
}
