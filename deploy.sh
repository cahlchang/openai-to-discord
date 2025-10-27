#!/bin/bash
set -euo pipefail

echo "🚀 Deploying OpenAI Credit Monitor to AWS..."

# 環境変数チェック
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found"
    exit 1
fi

# 環境変数を読み込み
set -a
# shellcheck disable=SC1091
source .env
set +a

# 必須環境変数のチェック
required_vars=(OPENAI_ADMIN_KEY OPENAI_ORG_ID DISCORD_WEBHOOK_URL)
for var_name in "${required_vars[@]}"; do
    if [ -z "${!var_name:-}" ]; then
        echo "❌ Error: Required environment variable $var_name is not set"
        echo "Please check your .env file"
        exit 1
    fi
done

# Lambda関数をビルド
echo "📦 Building Lambda function..."
./build.sh

# Terraform初期化（初回のみ）
if [ ! -d ".terraform" ]; then
    echo "🔧 Initializing Terraform..."
    terraform init
fi

# Terraformプラン
echo "📋 Planning deployment..."
terraform plan

# デプロイ確認
read -r -p "Do you want to apply these changes? (yes/no): " confirm
if [ "$confirm" != "yes" ]; then
    echo "❌ Deployment cancelled"
    exit 0
fi

# Terraformデプロイ
echo "🚢 Applying Terraform configuration..."
terraform apply -auto-approve

echo "✅ Deployment complete!"
echo ""
echo "Lambda function has been deployed and will run daily at JST 10:20"
