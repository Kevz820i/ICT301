output "source_bucket_name" {
  description = "Private S3 bucket used for accepted public guidance documents."
  value       = aws_s3_bucket.source.bucket
}

output "knowledge_base_id" {
  description = "Bedrock knowledge-base identifier for application configuration."
  value       = aws_bedrockagent_knowledge_base.this.id
}

output "data_source_id" {
  description = "Bedrock S3 data-source identifier for application configuration."
  value       = aws_bedrockagent_data_source.this.data_source_id
}

output "application_role_arn" {
  description = "IAM role ARN for the application knowledge-base provider."
  value       = aws_iam_role.application.arn
}

output "bedrock_service_role_arn" {
  description = "IAM service-role ARN assumed by Bedrock."
  value       = aws_iam_role.bedrock.arn
}
