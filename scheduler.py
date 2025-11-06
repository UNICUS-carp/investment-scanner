#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
レポートスケジューラー
- 前場終了後（12:35）にレポート生成・送信
- 後場終了後（15:35）にレポート生成・送信
- 取引日のみ実行
"""

import schedule
import time
import logging
from datetime import datetime
from market_calendar import MarketCalendar
from strategy_a import StrategyA
from strategy_b import StrategyB
from report_generator import ReportGenerator
from notes_sender import NotesSender
import json

logger = logging.getLogger(__name__)


class ReportScheduler:
    """レポートスケジューラー"""

    def __init__(self, config: dict):
        self.config = config
        self.market_calendar = MarketCalendar()
        self.report_generator = ReportGenerator()
        self.notes_sender = NotesSender()

    def generate_and_send_report(self, session_type: str):
        """レポート生成・送信"""
        try:
            # 取引日チェック
            if not self.market_calendar.is_trading_day():
                logger.info(f"本日は休場日のため、レポートをスキップします")
                return

            session_names = {
                'morning_close': '前場終了後',
                'afternoon_close': '後場終了後'
            }
            session_name = session_names.get(session_type, session_type)

            logger.info(f"{'='*60}")
            logger.info(f"📊 {session_name}レポート生成開始")
            logger.info(f"{'='*60}")

            # 戦略A実行
            logger.info("🔍 戦略A実行中...")
            strategy_a = StrategyA(self.config)
            recommendations_a = strategy_a.scan()

            # 戦略B実行
            logger.info("🚀 戦略B実行中...")
            strategy_b = StrategyB(self.config)
            recommendations_b = strategy_b.scan()

            # レポート生成
            logger.info("📝 レポート生成中...")
            report = self.report_generator.generate_comparison_report(
                session_type,
                recommendations_a,
                recommendations_b
            )

            # コンソールに表示
            print("\n" + report)

            # レポート保存
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            report_file = f'results/report_{session_type}_{timestamp}.txt'
            self.report_generator.save_report(report, report_file)

            # JSON保存
            results = {
                'timestamp': datetime.now().isoformat(),
                'session_type': session_type,
                'strategy_a': recommendations_a,
                'strategy_b': recommendations_b,
                'total_recommendations': len(recommendations_a) + len(recommendations_b)
            }
            json_file = f'results/recommendations_{session_type}_{timestamp}.json'
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)

            # Mac Notesに送信
            logger.info("📤 Mac Notesに送信中...")
            success = self.notes_sender.send_report(report, session_type)

            if success:
                logger.info("✅ レポート送信成功")
            else:
                logger.warning("⚠️ レポート送信失敗（ファイルには保存済み）")

            logger.info(f"{'='*60}")
            logger.info(f"✅ {session_name}レポート完了")
            logger.info(f"   戦略A: {len(recommendations_a)}件")
            logger.info(f"   戦略B: {len(recommendations_b)}件")
            logger.info(f"   合計: {results['total_recommendations']}件")
            logger.info(f"{'='*60}\n")

        except Exception as e:
            logger.error(f"レポート生成エラー: {e}", exc_info=True)

    def morning_report(self):
        """前場終了後レポート"""
        self.generate_and_send_report('morning_close')

    def afternoon_report(self):
        """後場終了後レポート"""
        self.generate_and_send_report('afternoon_close')

    def run(self):
        """スケジューラー実行"""
        logger.info("=" * 70)
        logger.info("📊 レポートスケジューラー起動")
        logger.info("=" * 70)
        logger.info("前場終了後レポート: 12:35")
        logger.info("後場終了後レポート: 15:35")
        logger.info("=" * 70)

        # Notes接続テスト
        logger.info("📝 Mac Notes接続テスト...")
        if self.notes_sender.test_connection():
            logger.info("✅ Notes接続OK")
        else:
            logger.warning("⚠️ Notes接続失敗（レポートはファイルに保存されます）")

        # スケジュール設定
        schedule.every().day.at("12:35").do(self.morning_report)
        schedule.every().day.at("15:35").do(self.afternoon_report)

        logger.info("✅ スケジューラー起動完了\n")

        # 市場情報表示
        market_info = self.market_calendar.get_today_info()
        logger.info(f"📅 {market_info['date']} {market_info['weekday']}")
        logger.info(f"📊 市場状況: {market_info['market_status']}\n")

        # メインループ
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # 1分ごとにチェック

        except KeyboardInterrupt:
            logger.info("\n📊 スケジューラー停止")
