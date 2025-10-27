"""Discord通知機能

Discord WebhookにOpenAI使用状況を送信する機能
"""
import os
from datetime import datetime
from typing import Dict, Any, Optional
import requests
from requests.exceptions import RequestException


class DiscordNotifier:
    """Discord Webhook通知クライアント"""
    
    def __init__(self, webhook_url: Optional[str] = None):
        """初期化
        
        Args:
            webhook_url: Discord Webhook URL
        """
        self.webhook_url = webhook_url or os.environ.get("DISCORD_WEBHOOK_URL")
        
        if not self.webhook_url:
            raise ValueError("DISCORD_WEBHOOK_URL is required")
    
    def send_credit_info(self, credit_info: Dict[str, Any]) -> None:
        """クレジット情報をDiscordに送信
        
        Args:
            credit_info: OpenAI使用状況情報
        """
        try:
            message = self._format_message(credit_info)
            self._send_webhook(message)
        except RequestException as e:
            raise Exception(f"Failed to send Discord notification: {str(e)}")
    
    def _format_message(self, credit_info: Dict[str, Any]) -> Dict[str, Any]:
        """メッセージをフォーマット
        
        Args:
            credit_info: クレジット情報
            
        Returns:
            Discord Webhook用のメッセージ
        """
        # 日本時間で日付を取得
        jst_date = datetime.now().strftime("%Y-%m-%d")
        
        # 各値をフォーマット
        monthly_usage = credit_info.get("monthly_usage", 0)
        last_month_cost = credit_info.get("last_month_cost", 0)
        usage_summary = credit_info.get("usage_summary", {})
        
        # Embed形式でリッチなメッセージを作成
        embed = {
            "title": f"📊 OpenAI 使用状況レポート ({jst_date})",
            "color": 0x1e90ff,  # ドジャーブルー
            "fields": [
                {
                    "name": "📉 今月の使用料",
                    "value": f"${monthly_usage:.2f}",
                    "inline": True
                },
                {
                    "name": "📊 先月の使用料",
                    "value": f"${last_month_cost:.2f}",
                    "inline": True
                },
                {
                    "name": "📈 前月比",
                    "value": f"{((monthly_usage / last_month_cost - 1) * 100 if last_month_cost > 0 else 0):.1f}%",
                    "inline": True
                }
            ],
            "footer": {
                "text": "OpenAI Usage Monitor (Using Official Cost API)"
            },
            "timestamp": credit_info.get("timestamp", datetime.now().isoformat())
        }
        
        # 使用状況サマリーを追加（エラーがない場合）
        if not usage_summary.get("error"):
            total_tokens = usage_summary.get("total_tokens", 0)
            total_requests = usage_summary.get("total_requests", 0)
            
            embed["fields"].extend([
                {
                    "name": "🔤 過去30日のトークン使用量",
                    "value": f"{total_tokens:,} tokens",
                    "inline": True
                },
                {
                    "name": "🔢 過去30日のリクエスト数",
                    "value": f"{total_requests:,} requests",
                    "inline": True
                }
            ])
        
        # 使用料が急増している場合は警告を追加
        if last_month_cost > 0 and monthly_usage > last_month_cost * 1.5:
            embed["fields"].append({
                "name": "⚠️ 注意",
                "value": "今月の使用料が先月より50%以上増加しています。",
                "inline": False
            })
        
        return {
            "embeds": [embed],
            "username": "OpenAI Usage Monitor"
        }
    
    def _send_webhook(self, message: Dict[str, Any]) -> None:
        """Webhookでメッセージを送信
        
        Args:
            message: 送信するメッセージ
        """
        response = requests.post(
            self.webhook_url,
            json=message,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        response.raise_for_status()