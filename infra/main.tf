provider "aws" {
  region = "us-east-2"
}

data "aws_caller_identity" "current" {}

resource "aws_ecr_repository" "blender" {
  name = "blender"
}

resource "aws_iam_role" "task_execution" {
  name = "ecsTaskExecutionRole"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "ecs-tasks.amazonaws.com"
        }
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "task_execution_policy" {
  role = aws_iam_role.task_execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_iam_role" "farm_batch_job" {
  name = "farm-batch-job"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "ecs-tasks.amazonaws.com"
        }
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "batch_job_s3_access" {
  role = aws_iam_role.farm_batch_job.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonS3FullAccess"
}

resource "aws_iam_role_policy_attachment" "batch_job_efs_access" {
  role = aws_iam_role.farm_batch_job.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonElasticFileSystemClientFullAccess"
}

resource "aws_efs_file_system" "shared_storage" {
  lifecycle_policy {
    transition_to_ia = "AFTER_30_DAYS"
  }

  tags = {
    Name = "FarmSharedStorage"
  }
}

resource "aws_s3_bucket" "storage" {
  bucket = "render-farm-${data.aws_caller_identity.current.account_id}"
}

output "ecr_repository_url" {
  value = aws_ecr_repository.blender.repository_url
}

output "efs_id" {
  value = aws_efs_file_system.shared_storage.id
}

output "s3_bucket_name" {
  value = aws_s3_bucket.storage.bucket
}
