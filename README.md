# OpenAI Credit Monitor for Discord

OpenAIのクレジット残量と使用状況を監視し、毎日定時にDiscordへ通知するAWS Lambda関数です。

## 概要

このプロジェクトは以下の機能を提供します：
- OpenAI APIを使用してクレジット残量を取得
- 今月のチャージ額を確認
- 今月の使用料を計算
- 残りのクレジット額を算出
- Discord Webhookを通じて情報を通知

毎日JST 10:20に自動実行され、OpenAIの利用状況を把握できます。

## 機能

- **クレジット情報取得**: OpenAI APIから現在のクレジット残高を取得
- **使用料計算**: 今月の使用料を自動計算
- **Discord通知**: わかりやすい形式でDiscordチャンネルに投稿
- **自動実行**: AWS CloudWatch Eventsにより毎日定時実行

## アーキテクチャ

- **実行環境**: AWS Lambda (Python 3.11)
- **トリガー**: CloudWatch Events (毎日 JST 10:20)
- **通知先**: Discord Webhook

## セットアップ

### 1. 必要な環境変数

`.env`ファイルを作成し、以下の環境変数を設定してください：

```bash
OPENAI_ADMIN_KEY="your-openai-admin-key"
OPENAI_ORG_ID="your-openai-organization-id"
DISCORD_WEBHOOK_URL="your-discord-webhook-url"
# 任意: デフォルト以外のリージョンを使用する場合に設定
# AWS_REGION="ap-northeast-1"
```

### 2. 依存関係のインストール

```bash
pip install -r requirements.txt
```

### 3. デプロイ

Terraformを使用してデプロイします：

```bash
# デプロイスクリプトを実行
./deploy.sh
```

または手動でデプロイ：

```bash
# Lambda関数をビルド
./build.sh

# Terraformでデプロイ
terraform init
terraform plan
terraform apply
```

## ローカル開発

### テスト実行

```bash
python -m pytest tests/
```

### ローカル実行

```bash
python src/main.py
```

## ディレクトリ構成

```
.
├── src/
│   ├── __init__.py
│   ├── main.py              # Lambda関数のエントリーポイント
│   ├── openai_client.py     # OpenAI API クライアント
│   ├── discord_notifier.py  # Discord通知機能
│   └── utils.py            # ユーティリティ関数
├── tests/                   # テストコード
├── main.tf                 # Terraform設定
├── build.sh                # Lambdaビルドスクリプト
├── deploy.sh               # デプロイスクリプト
├── requirements.txt        # Python依存関係
├── .env.example           # 環境変数の例
└── README.md
```

## 通知フォーマット

Discordに以下の形式で通知されます：

```
📊 OpenAI クレジット情報 (YYYY-MM-DD)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💰 残高: $XXX.XX
📈 今月のチャージ: $XXX.XX
📉 今月の使用料: $XXX.XX
💳 残クレジット: $XXX.XX
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

## 注意事項

- OpenAI Admin APIキーは組織の管理者権限が必要です
- Discord Webhook URLは事前に作成しておく必要があります
- タイムゾーンはJST（日本標準時）で設定されています
