variable "aws_region" {
  description = "AWS region for the production foundation. Defaults to the selected production home region."
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Deployment environment used in names and tags."
  type        = string
  default     = "production"

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,15}$", var.environment))
    error_message = "environment must be 2-16 lowercase letters, digits, or hyphens."
  }
}

variable "hosted_zone_id" {
  description = "ID of the existing shared Route 53 public zone for application records."
  type        = string
  default     = "Z04852851BZAUX5QYP8JA"

  validation {
    condition     = can(regex("^Z[A-Z0-9]+$", var.hosted_zone_id))
    error_message = "hosted_zone_id must be a Route 53 hosted zone ID beginning with Z."
  }
}

variable "hosted_zone_name" {
  description = "Registered DNS domain for the existing shared public Route 53 zone, without a trailing dot."
  type        = string
  default     = "babaksoft.dev"

  validation {
    condition     = can(regex("^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$", var.hosted_zone_name))
    error_message = "hosted_zone_name must be a valid lower-case DNS domain without a trailing dot."
  }
}

variable "application_hostname" {
  description = "Public application hostname covered by ACM and contained by hosted_zone_name."
  type        = string
  default     = "portfolio-rag.babaksoft.dev"

  validation {
    condition     = can(regex("^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$", var.application_hostname))
    error_message = "application_hostname must be a valid lower-case DNS hostname."
  }
}

variable "vpc_cidr" {
  description = "Private IPv4 CIDR for the production VPC."
  type        = string
  default     = "10.20.0.0/16"

  validation {
    condition     = can(cidrnetmask(var.vpc_cidr))
    error_message = "vpc_cidr must be a valid IPv4 CIDR."
  }
}

variable "database_instance_class" {
  description = "Cost-controlled RDS instance class; change only after reviewing the saved plan."
  type        = string
  default     = "db.t4g.micro"
}

variable "ecs_task_permissions_boundary_arn" {
  description = "Bootstrap-managed boundary that every ECS execution or application task role must retain."
  type        = string
  default     = "arn:aws:iam::509399640122:policy/portfolio-rag/PortfolioRagEcsTaskBoundary"

  validation {
    condition     = can(regex("^arn:aws:iam::[0-9]{12}:policy/portfolio-rag/PortfolioRagEcsTaskBoundary$", var.ecs_task_permissions_boundary_arn))
    error_message = "ecs_task_permissions_boundary_arn must name the bootstrap-managed Portfolio RAG task boundary."
  }
}

variable "api_image_tag" {
  description = "Immutable API image tag already published to the managed ECR repository."
  type        = string

  validation {
    condition     = var.api_image_tag != "latest" && can(regex("^[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}$", var.api_image_tag))
    error_message = "api_image_tag must be a valid immutable Docker tag other than latest."
  }
}

variable "ui_image_tag" {
  description = "Immutable UI image tag already published to the managed ECR repository."
  type        = string

  validation {
    condition     = var.ui_image_tag != "latest" && can(regex("^[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}$", var.ui_image_tag))
    error_message = "ui_image_tag must be a valid immutable Docker tag other than latest."
  }
}

variable "service_desired_count" {
  description = "Desired ECS task count; use zero only for the documented first-deployment migration stage."
  type        = number
  default     = 1

  validation {
    condition     = contains([0, 1], var.service_desired_count)
    error_message = "service_desired_count must be zero or one during Phase 0."
  }
}

variable "log_retention_days" {
  description = "CloudWatch application-log retention in days. Keep bounded to control cost and data lifetime."
  type        = number
  default     = 30

  validation {
    condition     = contains([14, 30, 60, 90], var.log_retention_days)
    error_message = "log_retention_days must be one of 14, 30, 60, or 90."
  }
}

variable "observability_enabled" {
  description = "Deploy the private Compose observability host and enable ECS telemetry wiring."
  type        = bool
  default     = false
}

variable "observability_snapshot_id" {
  description = "Optional EBS snapshot used when creating the 20 GiB observability data volume."
  type        = string
  default     = null

  validation {
    condition     = var.observability_snapshot_id == null || can(regex("^snap-[0-9a-f]+$", var.observability_snapshot_id))
    error_message = "observability_snapshot_id must be null or an EBS snapshot ID."
  }
}

variable "operations_alarm_email" {
  description = "Optional operator email subscribed to production alarms; confirmation is required before delivery starts."
  type        = string
  default     = null
  nullable    = true

  validation {
    condition     = var.operations_alarm_email == null || can(regex("^[^@[:space:]]+@[^@[:space:]]+\\.[^@[:space:]]+$", var.operations_alarm_email))
    error_message = "operations_alarm_email must be null or a plausible email address."
  }
}

variable "google_oauth_client_id" {
  description = "Public Google OAuth client ID federated through Cognito; its secret is read directly from Secrets Manager during apply."
  type        = string

  validation {
    condition     = can(regex("^[A-Za-z0-9._-]+\\.apps\\.googleusercontent\\.com$", var.google_oauth_client_id))
    error_message = "google_oauth_client_id must be a Google OAuth web-client identifier."
  }
}
