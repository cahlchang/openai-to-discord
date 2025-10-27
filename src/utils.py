"""ユーティリティ関数

共通で使用するユーティリティ関数
"""
from datetime import datetime, timezone, timedelta
from typing import Optional


def get_jst_datetime(dt: Optional[datetime] = None) -> datetime:
    """日本時間のdatetimeを取得
    
    Args:
        dt: 変換元のdatetime（Noneの場合は現在時刻）
        
    Returns:
        日本時間のdatetime
    """
    if dt is None:
        dt = datetime.now(timezone.utc)
    
    # JSTは UTC+9
    jst = timezone(timedelta(hours=9))
    return dt.astimezone(jst)


def format_currency(amount: float) -> str:
    """通貨をフォーマット
    
    Args:
        amount: 金額
        
    Returns:
        フォーマットされた金額文字列
    """
    return f"${amount:,.2f}"