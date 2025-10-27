#!/bin/bash
set -e

echo "🔨 Building Lambda function..."

# クリーンアップ
rm -rf dist lambda_function.zip

# ディストリビューションディレクトリを作成
mkdir -p dist

# ソースコードをコピー
cp -r src/* dist/

# 依存関係をインストール
pip install -r requirements.txt -t dist/ --upgrade

# 不要なファイルを削除
find dist -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find dist -type f -name "*.pyc" -delete 2>/dev/null || true
find dist -type f -name "*.pyo" -delete 2>/dev/null || true
find dist -name "*.dist-info" -type d -exec rm -rf {} + 2>/dev/null || true
find dist -name "*.egg-info" -type d -exec rm -rf {} + 2>/dev/null || true

# ZIPファイルを作成
cd dist
zip -r ../lambda_function.zip . -x "*.pyc" -x "__pycache__/*"
cd ..

# クリーンアップ
rm -rf dist

echo "✅ Build complete! lambda_function.zip created."