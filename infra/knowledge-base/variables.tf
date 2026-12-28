variable "aws_region" {
  description = "AWS region for the source bucket, vector store, and Bedrock resources."
  type        = string
  default     = "us-east-1"
}

variable "aws_account_id" {
  description = "AWS account ID used to constrain the Bedrock service-role trust."
  type        = string

  validation {
    condition     = can(regex("^[0-9]{12}$", var.aws_account_id))
    error_message = "aws_account_id must be a 12-digit AWS account ID."
  }
}

variable "source_bucket_name" {
  description = "Globally unique name for the private public-guidance source bucket."
  type        = string
}

variable "vector_bucket_name" {
  description = "Name for the S3 Vectors bucket dedicated to this knowledge base."
  type        = string
}

variable "vector_index_name" {
  description = "Name for the S3 Vectors index."
  type        = string
}

variable "embedding_model_arn" {
  description = "Bedrock embedding foundation-model ARN supported by S3 Vectors."
  type        = string
}

variable "embedding_dimension" {
  description = "Embedding vector dimension; must match the selected model."
  type        = number
  default     = 256
}

variable "knowledge_base_name" {
  description = "Name for the Bedrock knowledge base."
  type        = string
}

variable "data_source_name" {
  description = "Name for the Bedrock S3 data source."
  type        = string
}

variable "bedrock_service_role_name" {
  description = "Name for the IAM role assumed by Amazon Bedrock."
  type        = string
}

variable "application_role_name" {
  description = "Name for the IAM role used by the ICT301 application."
  type        = string
}

variable "application_role_principal_arn" {
  description = "ARN of the existing application execution role allowed to assume the application role."
  type        = string
}

variable "tags" {
  description = "Tags applied to supported resources."
  type        = map(string)
  default = {
    Project   = "ICT301"
    Feature   = "knowledge-base"
    ManagedBy = "Terraform"
  }
}
