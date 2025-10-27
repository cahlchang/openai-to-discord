"""Discord通知機能のテスト"""
import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime
from src.discord_notifier import DiscordNotifier


class TestDiscordNotifier(unittest.TestCase):
    """DiscordNotifierのテストケース"""
    
    def setUp(self):
        """テストの初期設定"""
        self.webhook_url = "https://discord.com/api/webhooks/test"
        self.credit_info = {
            "balance": 0.0,
            "monthly_charges": 0.0,
            "monthly_usage": 15.0,
            "remaining_credits": 0.0,
            "last_month_cost": 50.0,
            "usage_summary": {
                "total_input_tokens": 10000,
                "total_output_tokens": 5000,
                "total_tokens": 15000,
                "total_requests": 100
            },
            "timestamp": "2024-01-01T10:00:00Z"
        }
    
    @patch.dict("os.environ", {"DISCORD_WEBHOOK_URL": "https://discord.com/api/webhooks/test"})
    def test_init_with_env_var(self):
        """環境変数からの初期化テスト"""
        notifier = DiscordNotifier()
        self.assertEqual(notifier.webhook_url, "https://discord.com/api/webhooks/test")
    
    def test_init_with_param(self):
        """パラメータからの初期化テスト"""
        notifier = DiscordNotifier(webhook_url=self.webhook_url)
        self.assertEqual(notifier.webhook_url, self.webhook_url)
    
    def test_init_without_webhook_url(self):
        """Webhook URLなしでの初期化エラーテスト"""
        with self.assertRaises(ValueError) as context:
            DiscordNotifier()
        self.assertEqual(str(context.exception), "DISCORD_WEBHOOK_URL is required")
    
    def test_format_message_normal(self):
        """通常時のメッセージフォーマットテスト"""
        notifier = DiscordNotifier(webhook_url=self.webhook_url)
        message = notifier._format_message(self.credit_info)
        
        self.assertIn("embeds", message)
        embed = message["embeds"][0]
        self.assertIn("OpenAI 使用状況レポート", embed["title"])
        self.assertEqual(embed["color"], 0x1e90ff)  # ドジャーブルー
        self.assertTrue(len(embed["fields"]) >= 3)  # 最低3つのフィールド
        
        # 使用状況サマリーが含まれているか確認
        field_names = [f["name"] for f in embed["fields"]]
        self.assertIn("📉 今月の使用料", field_names)
        self.assertIn("📊 先月の使用料", field_names)
        self.assertIn("📈 前月比", field_names)
    
    def test_format_message_high_usage(self):
        """使用料急増時のメッセージフォーマットテスト"""
        notifier = DiscordNotifier(webhook_url=self.webhook_url)
        high_usage_info = self.credit_info.copy()
        high_usage_info["monthly_usage"] = 100.0  # 先月の2倍
        high_usage_info["last_month_cost"] = 50.0
        
        message = notifier._format_message(high_usage_info)
        embed = message["embeds"][0]
        
        # 警告フィールドが追加されているか確認
        warning_fields = [f for f in embed["fields"] if f["name"] == "⚠️ 注意"]
        self.assertEqual(len(warning_fields), 1)
        self.assertIn("50%以上増加", warning_fields[0]["value"])
    
    def test_format_message_with_usage_error(self):
        """使用状況エラー時のメッセージフォーマットテスト"""
        notifier = DiscordNotifier(webhook_url=self.webhook_url)
        error_info = self.credit_info.copy()
        error_info["usage_summary"] = {"error": "Failed to fetch usage data"}
        
        message = notifier._format_message(error_info)
        embed = message["embeds"][0]
        
        # トークン使用量フィールドが含まれていないことを確認
        field_names = [f["name"] for f in embed["fields"]]
        self.assertNotIn("🔤 過去30日のトークン使用量", field_names)
        self.assertNotIn("🔢 過去30日のリクエスト数", field_names)
    
    @patch("requests.post")
    def test_send_credit_info_success(self, mock_post):
        """Discord送信の成功テスト"""
        mock_post.return_value = MagicMock(status_code=200)
        
        notifier = DiscordNotifier(webhook_url=self.webhook_url)
        notifier.send_credit_info(self.credit_info)
        
        mock_post.assert_called_once()
        call_args = mock_post.call_args
        self.assertEqual(call_args[0][0], self.webhook_url)
        self.assertIn("json", call_args[1])
        self.assertIn("embeds", call_args[1]["json"])


if __name__ == "__main__":
    unittest.main()