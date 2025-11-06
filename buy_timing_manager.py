#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
買いタイミング管理
- 大化け加速サイン点灯の記録
- 翌週・翌々週の買いタイミング管理
- 25%下落地点の指値買い管理
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import os

logger = logging.getLogger(__name__)


class BuyTimingManager:
    """買いタイミング管理"""

    def __init__(self, data_file: str = 'results/buy_timing_signals.json'):
        self.data_file = data_file
        self.signals = self._load_signals()

    def _load_signals(self) -> Dict:
        """サイン記録を読み込み"""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"サイン記録読み込みエラー: {e}")
                return {}
        return {}

    def _save_signals(self):
        """サイン記録を保存"""
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(self.signals, f, ensure_ascii=False, indent=2)
            logger.info(f"サイン記録保存: {self.data_file}")
        except Exception as e:
            logger.error(f"サイン記録保存エラー: {e}")

    def record_signal(self, code: str, name: str, price: float, date: datetime = None):
        """大化け加速サイン点灯を記録"""
        if date is None:
            date = datetime.now()

        # 週の始まり（月曜日）を計算
        days_since_monday = date.weekday()
        week_start = date - timedelta(days=days_since_monday)

        signal_date = date.date().isoformat()
        week_start_date = week_start.date().isoformat()

        # 翌週と翌々週の買いタイミングを計算
        week1_start = (week_start + timedelta(days=7)).date()
        week1_end = (week_start + timedelta(days=13)).date()
        week2_start = (week_start + timedelta(days=14)).date()
        week2_end = (week_start + timedelta(days=20)).date()

        # 25%下落地点の指値価格
        limit_price = price * 0.75

        signal_info = {
            'name': name,
            'signal_date': signal_date,
            'signal_price': price,
            'week_start': week_start_date,
            'buy_timings': {
                'week1': {
                    'start': week1_start.isoformat(),
                    'end': week1_end.isoformat(),
                    'executed': False,
                    'execution_price': None,
                    'execution_date': None
                },
                'week2': {
                    'start': week2_start.isoformat(),
                    'end': week2_end.isoformat(),
                    'executed': False,
                    'execution_price': None,
                    'execution_date': None
                },
                'limit_order': {
                    'price': round(limit_price, 0),
                    'executed': False,
                    'execution_date': None
                }
            },
            'status': 'active'  # active, week1_executed, week2_executed, completed, expired
        }

        self.signals[code] = signal_info
        self._save_signals()

        logger.info(f"🎯 大化け加速サイン記録: {code} ({name}) @ {price}円")
        logger.info(f"   翌週買い: {week1_start} ~ {week1_end}")
        logger.info(f"   翌々週買い: {week2_start} ~ {week2_end}")
        logger.info(f"   25%下落指値: {limit_price:.0f}円")

        return signal_info

    def get_current_buy_opportunities(self, today: datetime = None) -> List[Dict]:
        """現在の買いタイミング機会を取得"""
        if today is None:
            today = datetime.now()

        today_date = today.date()
        opportunities = []

        for code, signal in self.signals.items():
            if signal['status'] == 'expired' or signal['status'] == 'completed':
                continue

            buy_timings = signal['buy_timings']

            # 翌週の買いタイミング
            week1 = buy_timings['week1']
            week1_start = datetime.fromisoformat(week1['start']).date()
            week1_end = datetime.fromisoformat(week1['end']).date()

            if not week1['executed'] and week1_start <= today_date <= week1_end:
                opportunities.append({
                    'code': code,
                    'name': signal['name'],
                    'signal_price': signal['signal_price'],
                    'timing_type': 'week1',
                    'timing_description': '翌週成行買い',
                    'period': f"{week1['start']} ~ {week1['end']}",
                    'action': '成行買い推奨'
                })

            # 翌々週の買いタイミング
            week2 = buy_timings['week2']
            week2_start = datetime.fromisoformat(week2['start']).date()
            week2_end = datetime.fromisoformat(week2['end']).date()

            if not week2['executed'] and week2_start <= today_date <= week2_end:
                opportunities.append({
                    'code': code,
                    'name': signal['name'],
                    'signal_price': signal['signal_price'],
                    'timing_type': 'week2',
                    'timing_description': '翌々週成行買い',
                    'period': f"{week2['start']} ~ {week2['end']}",
                    'action': '成行買い推奨'
                })

            # 25%下落指値注文（常時有効）
            limit_order = buy_timings['limit_order']
            if not limit_order['executed']:
                opportunities.append({
                    'code': code,
                    'name': signal['name'],
                    'signal_price': signal['signal_price'],
                    'timing_type': 'limit',
                    'timing_description': '25%下落指値',
                    'limit_price': limit_order['price'],
                    'action': f"{limit_order['price']:.0f}円で指値買い設定"
                })

        return opportunities

    def mark_executed(self, code: str, timing_type: str, price: float, date: datetime = None):
        """買い付け実行を記録"""
        if code not in self.signals:
            logger.warning(f"サイン記録なし: {code}")
            return False

        if date is None:
            date = datetime.now()

        signal = self.signals[code]
        buy_timings = signal['buy_timings']

        if timing_type == 'week1':
            buy_timings['week1']['executed'] = True
            buy_timings['week1']['execution_price'] = price
            buy_timings['week1']['execution_date'] = date.date().isoformat()
            signal['status'] = 'week1_executed'
            logger.info(f"✅ 翌週買い実行: {code} @ {price}円")

        elif timing_type == 'week2':
            buy_timings['week2']['executed'] = True
            buy_timings['week2']['execution_price'] = price
            buy_timings['week2']['execution_date'] = date.date().isoformat()
            signal['status'] = 'week2_executed'
            logger.info(f"✅ 翌々週買い実行: {code} @ {price}円")

        elif timing_type == 'limit':
            buy_timings['limit_order']['executed'] = True
            buy_timings['limit_order']['execution_date'] = date.date().isoformat()
            logger.info(f"✅ 指値買い実行: {code} @ {price}円")

        # 両方実行済みなら完了
        if buy_timings['week1']['executed'] and buy_timings['week2']['executed']:
            signal['status'] = 'completed'

        self._save_signals()
        return True

    def get_active_signals(self) -> Dict:
        """アクティブなサインを取得"""
        return {code: signal for code, signal in self.signals.items()
                if signal['status'] != 'expired' and signal['status'] != 'completed'}

    def cleanup_old_signals(self, days_old: int = 60):
        """古いサインをクリーンアップ"""
        today = datetime.now().date()
        expired_count = 0

        for code, signal in list(self.signals.items()):
            signal_date = datetime.fromisoformat(signal['signal_date']).date()
            days_diff = (today - signal_date).days

            if days_diff > days_old and signal['status'] != 'completed':
                signal['status'] = 'expired'
                expired_count += 1

        if expired_count > 0:
            self._save_signals()
            logger.info(f"古いサインを期限切れに設定: {expired_count}件")
