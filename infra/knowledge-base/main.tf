locals {
  source_bucket_arn  = "arn:${data.aws_partition.current.partition}:s3:::${var.source_bucket_name}"
  source_object_arn  = "${local.source_bucket_arn}/documents/*"
  vector_index_arn   = "arn:${data.aws_partition.current.partition}:s3vectors:${var.aws_region}:${var.aws_account_id}:bucket/${var.vector_bucket_name}/index/${var.vector_index_name}"
  knowledge_base_arn = "arn:${data.aws_partition.current.partition}:bedrock:${var.aws_region}:${var.aws_account_id}:knowledge-base/${aws_bedrockagent_knowledge_base.this.id}"
}

resource "aws_s3_bucket" "source" {
  bucket        = var.source_bucket_name
  force_destroy = false
  tags          = var.tags
}

resource "aws_s3_bucket_ownership_controls" "source" {
  bucket = aws_s3_bucket.source.id

  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_public_access_block" "source" {
  bucket = aws_s3_bucket.source.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "source" {
  bucket = aws_s3_bucket.source.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_policy" "source_tls_only" {
  bucket = aws_s3_bucket.source.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Deny"
      Principal = "*"
      Action    = "s3:*"
      Resource  = [local.source_bucket_arn, "${local.source_bucket_arn}/*"]
      Condition = {
        Bool = {
          "aws:SecureTransport" = "false"
        }
      }
    }]
  })
}

resource "aws_s3vectors_vector_bucket" "this" {
  vector_bucket_name = var.vector_bucket_name
  tags               = var.tags
}

resource "aws_s3vectors_index" "this" {
  index_name         = var.vector_index_name
  vector_bucket_name = aws_s3vectors_vector_bucket.this.vector_bucket_name

  data_type       = "float32"
  dimension       = var.embedding_dimension
  distance_metric = "cosine"

  encryption_configuration {
    sse_type = "AES256"
  }
  tags = var.tags
}

resource "aws_iam_role" "bedrock" {
  name = var.bedrock_service_role_name
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Service = "bedrock.amazonaws.com"
      }
      Action = "sts:AssumeRole"
      Condition = {
        StringEquals = {
          "aws:SourceAccount" = var.aws_account_id
        }
        ArnLike = {
          "aws:SourceArn" = "arn:${data.aws_partition.current.partition}:bedrock:${var.aws_region}:${var.aws_account_id}:knowledge-base/*"
        }
      }
    }]
  })
  tags = var.tags
}

resource "aws_iam_role_policy" "bedrock" {
  name = "${var.bedrock_service_role_name}-access"
  role = aws_iam_role.bedrock.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid      = "ReadSourceDocuments"
        Effect   = "Allow"
        Action   = ["s3:GetObject"]
        Resource = local.source_object_arn
      },
      {
        Sid      = "ListSourceDocuments"
        Effect   = "Allow"
        Action   = ["s3:ListBucket"]
        Resource = local.source_bucket_arn
        Condition = {
          StringLike = {
            "s3:prefix" = ["documents/", "documents/*"]
          }
        }
      },
      {
        Sid    = "UseEmbeddingModel"
        Effect = "Allow"
        Action = ["bedrock:InvokeModel"]
        Resource = [
          var.embedding_model_arn
        ]
      },
      {
        Sid    = "UseVectorIndex"
        Effect = "Allow"
        Action = [
          "s3vectors:DeleteVectors",
          "s3vectors:GetIndex",
          "s3vectors:GetVectors",
          "s3vectors:PutVectors",
          "s3vectors:QueryVectors"
        ]
        Resource = local.vector_index_arn
      }
    ]
  })
}

resource "aws_bedrockagent_knowledge_base" "this" {
  name        = var.knowledge_base_name
  description = "Public cybersecurity guidance curated by ICT301 administrators."
  role_arn    = aws_iam_role.bedrock.arn

  knowledge_base_configuration {
    type = "VECTOR"

    vector_knowledge_base_configuration {
      embedding_model_arn = var.embedding_model_arn

      embedding_model_configuration {
        bedrock_embedding_model_configuration {
          dimensions          = var.embedding_dimension
          embedding_data_type = "FLOAT32"
        }
      }
    }
  }

  storage_configuration {
    type = "S3_VECTORS"

    s3_vectors_configuration {
      index_arn = aws_s3vectors_index.this.index_arn
    }
  }

  depends_on = [aws_iam_role_policy.bedrock]
  tags       = var.tags
}

resource "aws_bedrockagent_data_source" "this" {
  name                 = var.data_source_name
  knowledge_base_id    = aws_bedrockagent_knowledge_base.this.id
  data_deletion_policy = "DELETE"

  data_source_configuration {
    type = "S3"

    s3_configuration {
      bucket_arn         = aws_s3_bucket.source.arn
      inclusion_prefixes = ["documents/"]
    }
  }
}

resource "aws_iam_role" "application" {
  name = var.application_role_name
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        AWS = var.application_role_principal_arn
      }
      Action = "sts:AssumeRole"
    }]
  })
  tags = var.tags
}

resource "aws_iam_role_policy" "application" {
  name = "${var.application_role_name}-knowledge-base"
  role = aws_iam_role.application.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "ManageSourceDocuments"
        Effect = "Allow"
        Action = [
          "s3:DeleteObject",
          "s3:PutObject"
        ]
        Resource = local.source_object_arn
      },
      {
        Sid    = "ManageKnowledgeBaseDocuments"
        Effect = "Allow"
        Action = [
          "bedrock:DeleteKnowledgeBaseDocuments",
          "bedrock:GetIngestionJob",
          "bedrock:GetKnowledgeBaseDocuments",
          "bedrock:Retrieve",
          "bedrock:StartIngestionJob"
        ]
        Resource = local.knowledge_base_arn
      }
    ]
  })
}
