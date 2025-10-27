terraform {
  required_version = ">= 1.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

# 変数定義
variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = null
}

variable "openai_admin_key" {
  description = "OpenAI Admin API Key"
  type        = string
  sensitive   = true
  default     = null
}

variable "openai_org_id" {
  description = "OpenAI Organization ID"
  type        = string
  sensitive   = true
  default     = null
}

variable "discord_webhook_url" {
  description = "Discord Webhook URL"
  type        = string
  sensitive   = true
  default     = null
}

locals {
  env_file_path    = "${path.module}/.env"
  env_file_content = fileexists(local.env_file_path) ? file(local.env_file_path) : ""
  env_matches      = regexall("(?m)^([A-Za-z_][A-Za-z0-9_]*)\\s*=\\s*(.*)$", local.env_file_content)
  env_values = {
    for match in local.env_matches :
    match[0] => try(regexall("^['\"]?(.*?)['\"]?$", trimspace(match[1]))[0][0], "")
  }

  aws_region_candidates = compact([
    for value in [var.aws_region, lookup(local.env_values, "AWS_REGION", null)] :
    value == null ? "" : trimspace(value)
  ])
  aws_region = length(local.aws_region_candidates) > 0 ? local.aws_region_candidates[0] : "ap-northeast-1"

  openai_admin_key_candidates = compact([
    for value in [var.openai_admin_key, lookup(local.env_values, "OPENAI_ADMIN_KEY", null)] :
    value == null ? "" : trimspace(value)
  ])
  openai_admin_key = length(local.openai_admin_key_candidates) > 0 ? local.openai_admin_key_candidates[0] : null

  openai_org_id_candidates = compact([
    for value in [var.openai_org_id, lookup(local.env_values, "OPENAI_ORG_ID", null)] :
    value == null ? "" : trimspace(value)
  ])
  openai_org_id = length(local.openai_org_id_candidates) > 0 ? local.openai_org_id_candidates[0] : null

  discord_webhook_url_candidates = compact([
    for value in [var.discord_webhook_url, lookup(local.env_values, "DISCORD_WEBHOOK_URL", null)] :
    value == null ? "" : trimspace(value)
  ])
  discord_webhook_url = length(local.discord_webhook_url_candidates) > 0 ? local.discord_webhook_url_candidates[0] : null
}

provider "aws" {
  region = local.aws_region
}

data "aws_iam_account_alias" "current" {}

# Lambda実行用IAMロール
resource "aws_iam_role" "lambda_role" {
  name = "openai-credit-monitor-lambda-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })
}

# Lambda実行ポリシー
resource "aws_iam_role_policy_attachment" "lambda_logs" {
  role       = aws_iam_role.lambda_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# CloudWatchロググループ
resource "aws_cloudwatch_log_group" "lambda_log_group" {
  name              = "/aws/lambda/openai-credit-monitor"
  retention_in_days = 30
}

# Lambda関数
resource "aws_lambda_function" "openai_credit_monitor" {
  filename         = "lambda_function.zip"
  function_name    = "openai-credit-monitor"
  role             = aws_iam_role.lambda_role.arn
  handler          = "main.lambda_handler"
  source_code_hash = filebase64sha256("lambda_function.zip")
  runtime          = "python3.11"
  timeout          = 30
  memory_size      = 256

  lifecycle {
    precondition {
      condition     = local.openai_admin_key != null
      error_message = "OPENAI_ADMIN_KEY must be provided via Terraform variables or the .env file."
    }

    precondition {
      condition     = local.openai_org_id != null
      error_message = "OPENAI_ORG_ID must be provided via Terraform variables or the .env file."
    }

    precondition {
      condition     = local.discord_webhook_url != null
      error_message = "DISCORD_WEBHOOK_URL must be provided via Terraform variables or the .env file."
    }
  }

  environment {
    variables = {
      OPENAI_ADMIN_KEY    = local.openai_admin_key
      OPENAI_ORG_ID       = local.openai_org_id
      DISCORD_WEBHOOK_URL = local.discord_webhook_url
      TZ                  = "Asia/Tokyo"
    }
  }

  depends_on = [
    aws_iam_role_policy_attachment.lambda_logs,
    aws_cloudwatch_log_group.lambda_log_group,
  ]
}

# CloudWatch Events Rule (毎日JST 10:20)
resource "aws_cloudwatch_event_rule" "daily_schedule" {
  name                = "openai-credit-monitor-schedule"
  description         = "Trigger OpenAI credit monitor daily at JST 10:20"
  schedule_expression = "cron(20 1 * * ? *)" # UTC 01:20 = JST 10:20
}

# CloudWatch Events Target
resource "aws_cloudwatch_event_target" "lambda_target" {
  rule      = aws_cloudwatch_event_rule.daily_schedule.name
  target_id = "LambdaTarget"
  arn       = aws_lambda_function.openai_credit_monitor.arn
}

# Lambda実行権限
resource "aws_lambda_permission" "allow_cloudwatch" {
  statement_id  = "AllowExecutionFromCloudWatch"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.openai_credit_monitor.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.daily_schedule.arn
}

# 出力
output "lambda_function_arn" {
  description = "ARN of the Lambda function"
  value       = aws_lambda_function.openai_credit_monitor.arn
}

output "lambda_function_name" {
  description = "Name of the Lambda function"
  value       = aws_lambda_function.openai_credit_monitor.function_name
}

output "aws_account_alias" {
  description = "Alias of the AWS account"
  value       = data.aws_iam_account_alias.current.account_alias
}
