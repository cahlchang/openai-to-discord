"""Lambda関数のメインハンドラー

OpenAIクレジット情報を取得してDiscordに通知するLambda関数
"""
import json
import logging
from typing import Dict, Any
import sys
import os

# srcディレクトリをPythonパスに追加（ローカル実行用）
if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from openai_client import OpenAIClient
    from discord_notifier import DiscordNotifier
except ImportError:
    # Lambda環境では相対インポート
    from .openai_client import OpenAIClient
    from .discord_notifier import DiscordNotifier


# ロギング設定
logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Lambda関数のエントリーポイント
    
    Args:
        event: Lambda イベント
        context: Lambda コンテキスト
        
    Returns:
        実行結果
    """
    try:
        logger.info("Starting OpenAI credit check")
        
        # OpenAIクライアントを初期化
        openai_client = OpenAIClient()
        
        # クレジット情報を取得
        credit_info = openai_client.get_credit_info()
        logger.info(f"Credit info retrieved: {json.dumps(credit_info)}")
        
        # Discord通知を送信
        discord_notifier = DiscordNotifier()
        discord_notifier.send_credit_info(credit_info)
        logger.info("Discord notification sent successfully")
        
        return {
            "statusCode": 200,
            "body": json.dumps({
                "message": "Credit info sent to Discord successfully",
                "credit_info": credit_info
            })
        }
        
    except Exception as e:
        logger.error(f"Error occurred: {str(e)}", exc_info=True)
        
        return {
            "statusCode": 500,
            "body": json.dumps({
                "error": str(e)
            })
        }


def main():
    """ローカル実行用のメイン関数"""
    
    # 環境変数の読み込み（開発用）
    def load_env_file(path: str) -> None:
        with open(path, encoding="utf-8") as file:
            for raw_line in file:
                line = raw_line.strip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith("export "):
                    line = line.replace("export ", "", 1)
                if "=" not in line:
                    continue
                key, value = line.split("=", 1)
                cleaned = value.strip().strip('"').strip("'")
                os.environ[key.strip()] = cleaned

    for candidate in (".env", ".envrc"):
        if os.path.exists(candidate):
            load_env_file(candidate)
    
    # Lambda関数を実行
    result = lambda_handler({}, None)
    print(json.dumps(result, indent=2))
    
    # エラーがあれば終了コード1で終了
    if result["statusCode"] != 200:
        sys.exit(1)


if __name__ == "__main__":
    main()
