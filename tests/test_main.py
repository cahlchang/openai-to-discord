"""メインハンドラーのテスト"""
import unittest
from unittest.mock import patch, MagicMock
import json
from src.main import lambda_handler


class TestLambdaHandler(unittest.TestCase):
    """Lambda関数のテストケース"""
    
    @patch("src.main.OpenAIClient")
    @patch("src.main.DiscordNotifier")
    def test_lambda_handler_success(self, mock_discord_class, mock_openai_class):
        """正常実行時のテスト"""
        # モックの設定
        mock_credit_info = {
            "balance": 80.0,
            "monthly_charges": 50.0,
            "monthly_usage": 15.0,
            "remaining_credits": 65.0,
            "timestamp": "2024-01-01T10:00:00Z"
        }
        
        mock_openai_instance = MagicMock()
        mock_openai_instance.get_credit_info.return_value = mock_credit_info
        mock_openai_class.return_value = mock_openai_instance
        
        mock_discord_instance = MagicMock()
        mock_discord_class.return_value = mock_discord_instance
        
        # Lambda関数の実行
        result = lambda_handler({}, None)
        
        # 検証
        self.assertEqual(result["statusCode"], 200)
        body = json.loads(result["body"])
        self.assertEqual(body["message"], "Credit info sent to Discord successfully")
        self.assertEqual(body["credit_info"], mock_credit_info)
        
        mock_openai_instance.get_credit_info.assert_called_once()
        mock_discord_instance.send_credit_info.assert_called_once_with(mock_credit_info)
    
    @patch("src.main.OpenAIClient")
    def test_lambda_handler_openai_error(self, mock_openai_class):
        """OpenAIエラー時のテスト"""
        # エラーを発生させる
        mock_openai_instance = MagicMock()
        mock_openai_instance.get_credit_info.side_effect = Exception("OpenAI API error")
        mock_openai_class.return_value = mock_openai_instance
        
        # Lambda関数の実行
        result = lambda_handler({}, None)
        
        # 検証
        self.assertEqual(result["statusCode"], 500)
        body = json.loads(result["body"])
        self.assertEqual(body["error"], "OpenAI API error")
    
    @patch("src.main.OpenAIClient")
    @patch("src.main.DiscordNotifier")
    def test_lambda_handler_discord_error(self, mock_discord_class, mock_openai_class):
        """Discordエラー時のテスト"""
        # OpenAIは成功
        mock_openai_instance = MagicMock()
        mock_openai_instance.get_credit_info.return_value = {"balance": 80.0}
        mock_openai_class.return_value = mock_openai_instance
        
        # Discordでエラー
        mock_discord_instance = MagicMock()
        mock_discord_instance.send_credit_info.side_effect = Exception("Discord API error")
        mock_discord_class.return_value = mock_discord_instance
        
        # Lambda関数の実行
        result = lambda_handler({}, None)
        
        # 検証
        self.assertEqual(result["statusCode"], 500)
        body = json.loads(result["body"])
        self.assertEqual(body["error"], "Discord API error")


if __name__ == "__main__":
    unittest.main()