"""OpenAI APIクライアント

OpenAI APIを使用してクレジット情報を取得するクライアント実装
2024年12月リリースの公式Usage API/Cost APIを使用
"""
import os
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional, List
import requests
from requests.exceptions import RequestException


class OpenAIClient:
    """OpenAI APIクライアント"""
    
    def __init__(self, admin_key: Optional[str] = None, org_id: Optional[str] = None):
        """初期化
        
        Args:
            admin_key: OpenAI Admin API Key（組織管理画面で発行）
            org_id: OpenAI Organization ID
        """
        self.admin_key = admin_key or os.environ.get("OPENAI_ADMIN_KEY")
        self.org_id = org_id or os.environ.get("OPENAI_ORG_ID")
        
        if not self.admin_key:
            raise ValueError("OPENAI_ADMIN_KEY is required")
        if not self.org_id:
            raise ValueError("OPENAI_ORG_ID is required")
        
        self.base_url = "https://api.openai.com/v1"
        self.headers = {
            "Authorization": f"Bearer {self.admin_key}",
            "OpenAI-Organization": self.org_id,
            "Content-Type": "application/json"
        }
    
    def get_credit_info(self) -> Dict[str, Any]:
        """クレジット情報を取得
        
        Returns:
            クレジット情報を含む辞書
        """
        try:
            # 今月の開始日を計算
            now = datetime.now(timezone.utc)
            month_start = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
            
            # 今月のコストを取得
            monthly_cost = self._get_monthly_cost(month_start, now)
            
            # 過去30日の使用状況を取得（参考情報として）
            thirty_days_ago = now - timedelta(days=30)
            usage_data = self._get_usage_data(thirty_days_ago, now)
            
            # 前月のコストを取得（参考値として）
            prev_month_start = datetime(now.year, now.month - 1 if now.month > 1 else 12, 
                                      1, tzinfo=timezone.utc)
            prev_month_end = month_start - timedelta(seconds=1)
            last_month_cost = self._get_monthly_cost(prev_month_start, prev_month_end)
            
            return {
                "balance": 0.0,  # 残高APIは未公開のため0
                "monthly_charges": 0.0,  # チャージ情報も未公開のため0
                "monthly_usage": monthly_cost,
                "remaining_credits": 0.0,  # 計算不可のため0
                "last_month_cost": last_month_cost,
                "usage_summary": usage_data,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "note": "Using official Usage/Cost API (2024-12 release)"
            }
            
        except RequestException as e:
            raise Exception(f"Failed to fetch credit info: {str(e)}")
    
    def _get_monthly_cost(self, start_date: datetime, end_date: datetime) -> float:
        """指定期間のコストを取得
        
        Args:
            start_date: 開始日
            end_date: 終了日
            
        Returns:
            期間内の総コスト（ドル）
        """
        url = f"{self.base_url}/organization/costs"
        params = {
            "start_time": int(start_date.timestamp()),
            "end_time": int(end_date.timestamp()),
            "bucket_width": "1d",
            "limit": 100
        }
        
        response = requests.get(url, headers=self.headers, params=params, timeout=10)
        
        if response.status_code != 200:
            print(f"Cost API error: {response.status_code} - {response.text}")
            return 0.0
        
        data = response.json()
        buckets = data.get("data", [])
        
        # 各バケットのコストを合計
        total_cost = 0.0
        for bucket in buckets:
            results = bucket.get("results", [])
            for result in results:
                amount_obj = result.get("amount", {})
                if isinstance(amount_obj, dict):
                    total_cost += amount_obj.get("value", 0.0)
                else:
                    total_cost += amount_obj
        
        return total_cost
    
    def _get_usage_data(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """指定期間の使用状況を取得
        
        Args:
            start_date: 開始日
            end_date: 終了日
            
        Returns:
            使用状況サマリー
        """
        # Completions APIの使用状況を取得
        url = f"{self.base_url}/organization/usage/completions"
        params = {
            "start_time": int(start_date.timestamp()),
            "end_time": int(end_date.timestamp()),
            "bucket_width": "1d",
            "limit": 30
        }
        
        response = requests.get(url, headers=self.headers, params=params, timeout=10)
        
        if response.status_code != 200:
            print(f"Usage API error: {response.status_code} - {response.text}")
            return {"error": "Failed to fetch usage data"}
        
        data = response.json()
        buckets = data.get("data", [])
        
        # トークン使用量を集計
        total_input_tokens = 0
        total_output_tokens = 0
        total_requests = 0
        
        for bucket in buckets:
            results = bucket.get("results", [])
            for result in results:
                total_input_tokens += result.get("input_tokens", 0)
                total_output_tokens += result.get("output_tokens", 0)
                total_requests += result.get("num_model_requests", 0)
        
        return {
            "total_input_tokens": total_input_tokens,
            "total_output_tokens": total_output_tokens,
            "total_tokens": total_input_tokens + total_output_tokens,
            "total_requests": total_requests
        }