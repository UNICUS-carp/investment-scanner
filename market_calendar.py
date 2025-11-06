#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
市場カレンダー
- 取引日判定
- 日本の祝日チェック
- 市場営業時間判定
"""

from datetime import datetime, time
import logging

logger = logging.getLogger(__name__)


class MarketCalendar:
    """市場カレンダー"""

    def __init__(self):
        # 2025年の祝日（固定）
        self.holidays_2025 = [
            '2025-01-01', '2025-01-13', '2025-02-11', '2025-02-23', '2025-02-24',
            '2025-03-20', '2025-04-29', '2025-05-03', '2025-05-04', '2025-05-05',
            '2025-05-06', '2025-07-21', '2025-08-11', '2025-09-15', '2025-09-23',
            '2025-10-13', '2025-11-03', '2025-11-23', '2025-11-24'
        ]

        # 年末年始休場
        self.year_end_holidays = ['12-31', '01-01', '01-02', '01-03']

    def is_trading_day(self, date: datetime = None) -> bool:
        """取引日かどうか判定"""
        if date is None:
            date = datetime.now()

        # 土日チェック
        if date.weekday() >= 5:  # 5=土曜, 6=日曜
            return False

        # 祝日チェック
        date_str = date.strftime('%Y-%m-%d')
        if date_str in self.holidays_2025:
            return False

        # 年末年始チェック
        month_day = date.strftime('%m-%d')
        if month_day in self.year_end_holidays:
            return False

        return True

    def is_market_hours(self, now: datetime = None) -> bool:
        """市場営業時間かどうか"""
        if now is None:
            now = datetime.now()

        if not self.is_trading_day(now):
            return False

        current_time = now.time()

        # 前場: 9:00-11:30
        morning_start = time(9, 0)
        morning_end = time(11, 30)

        # 後場: 12:30-15:00
        afternoon_start = time(12, 30)
        afternoon_end = time(15, 0)

        is_morning = morning_start <= current_time <= morning_end
        is_afternoon = afternoon_start <= current_time <= afternoon_end

        return is_morning or is_afternoon

    def get_session_type(self, now: datetime = None) -> str:
        """現在のセッション種別を返す"""
        if now is None:
            now = datetime.now()

        if not self.is_trading_day(now):
            return 'closed'

        current_time = now.time()

        # 前場後: 11:30-12:30
        if time(11, 30) <= current_time < time(12, 30):
            return 'morning_close'

        # 後場後: 15:00-23:59
        if time(15, 0) <= current_time <= time(23, 59):
            return 'afternoon_close'

        # 前場中: 9:00-11:30
        if time(9, 0) <= current_time <= time(11, 30):
            return 'morning_open'

        # 後場中: 12:30-15:00
        if time(12, 30) <= current_time <= time(15, 0):
            return 'afternoon_open'

        return 'pre_market'

    def get_today_info(self) -> dict:
        """今日の市場情報"""
        now = datetime.now()
        is_trading = self.is_trading_day(now)
        session = self.get_session_type(now)

        weekdays = ['月曜日', '火曜日', '水曜日', '木曜日', '金曜日', '土曜日', '日曜日']

        return {
            'date': now.strftime('%Y-%m-%d'),
            'weekday': weekdays[now.weekday()],
            'is_trading_day': is_trading,
            'session_type': session,
            'market_status': '取引日' if is_trading else '休場日'
        }
