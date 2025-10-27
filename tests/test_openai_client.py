"""OpenAIクライアントのテスト"""
import unittest
from unittest.mock import patch, MagicMock
from src.openai_client import OpenAIClient


class TestOpenAIClient(unittest.TestCase):
    """OpenAIClientのテストケース"""
    
    def setUp(self):
        """テストの初期設定"""
        self.admin_key = "test-admin-key"
        self.org_id = "test-org-id"
    
    @patch.dict("os.environ", {"OPENAI_ADMIN_KEY": "test-admin-key", "OPENAI_ORG_ID": "test-org-id"})
    def test_init_with_env_vars(self):
        """環境変数からの初期化テスト"""
        client = OpenAIClient()
        self.assertEqual(client.admin_key, "test-admin-key")
        self.assertEqual(client.org_id, "test-org-id")
    
    def test_init_with_params(self):
        """パラメータからの初期化テスト"""
        client = OpenAIClient(admin_key=self.admin_key, org_id=self.org_id)
        self.assertEqual(client.admin_key, self.admin_key)
        self.assertEqual(client.org_id, self.org_id)
    
    def test_init_without_admin_key(self):
        """Adminキーなしでの初期化エラーテスト"""
        with self.assertRaises(ValueError) as context:
            OpenAIClient(org_id=self.org_id)
        self.assertEqual(str(context.exception), "OPENAI_ADMIN_KEY is required")
    
    @patch("requests.get")
    def test_get_credit_info_success(self, mock_get):
        """クレジット情報取得の成功テスト"""
        # モックレスポンスを設定
        mock_cost_response = MagicMock()
        mock_cost_response.status_code = 200
        mock_cost_response.json.return_value = {
            "data": [
                {
                    "results": [
                        {"amount": {"value": 10.5, "currency": "usd"}}
                    ]
                },
                {
                    "results": [
                        {"amount": {"value": 15.0, "currency": "usd"}}
                    ]
                }
            ]
        }
        
        mock_usage_response = MagicMock()
        mock_usage_response.status_code = 200
        mock_usage_response.json.return_value = {
            "data": [
                {
                    "results": [
                        {"input_tokens": 1000, "output_tokens": 500, "num_model_requests": 10}
                    ]
                },
                {
                    "results": [
                        {"input_tokens": 2000, "output_tokens": 1000, "num_model_requests": 20}
                    ]
                }
            ]
        }
        
        # Cost API、Usage APIの順に呼ばれる
        mock_get.side_effect = [mock_cost_response, mock_usage_response, mock_cost_response]
        
        client = OpenAIClient(admin_key=self.admin_key, org_id=self.org_id)
        result = client.get_credit_info()
        
        # 新しいAPIの値を確認
        self.assertEqual(result["balance"], 0.0)  # 残高APIは未公開
        self.assertEqual(result["monthly_usage"], 25.5)  # 10.5 + 15.0
        self.assertEqual(result["monthly_charges"], 0.0)  # チャージAPIは未公開
        self.assertEqual(result["remaining_credits"], 0.0)
        self.assertIn("timestamp", result)
        self.assertIn("usage_summary", result)
        self.assertEqual(result["usage_summary"]["total_input_tokens"], 3000)
        self.assertEqual(result["usage_summary"]["total_output_tokens"], 1500)
        self.assertEqual(result["usage_summary"]["total_requests"], 30)


if __name__ == "__main__":
    unittest.main()