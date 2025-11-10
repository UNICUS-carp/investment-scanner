#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
シンプル投資銘柄スキャナー
- 戦略A: 52週高値ブレイクアウト
- 戦略B: モメンタム加速サイン
- スケジュールモード: 前場後・後場後に自動レポート
"""

import sys
import json
import logging
from datetime import datetime
from strategy_a import StrategyA
from strategy_b import StrategyB
from report_generator import ReportGenerator
from notes_sender import NotesSender
from market_calendar import MarketCalendar

# ロガー設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_config() -> dict:
    """設定ファイル読み込み"""
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        logger.warning("config.jsonが見つかりません。デフォルト設定を使用します")
        return {
            'per_min': 10,
            'per_max': 40,
            'max_recommendations': 3
        }


def save_results(results: dict, session_type: str = None):
    """結果を保存"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    if session_type:
        filename = f'results/recommendations_{session_type}_{timestamp}.json'
    else:
        filename = f'results/recommendations_{timestamp}.json'

    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        logger.info(f"結果を保存しました: {filename}")
    except Exception as e:
        logger.error(f"結果保存エラー: {e}")


def display_recommendations(recommendations: list, strategy_name: str):
    """推奨銘柄を表示"""
    if not recommendations:
        print(f"  推奨銘柄なし")
        return

    print(f"  推奨銘柄 {len(recommendations)}件:")
    for i, rec in enumerate(recommendations, 1):
        print(f"\n  {i}. {rec['name']} ({rec['code']})")
        print(f"     価格: {rec['price']:.0f}円")
        if 'per' in rec:
            per_text = f"{rec['per']:.1f}倍" if rec['per'] > 0 else "データなし"
            print(f"     PER: {per_text}")
        if 'catalyst_score' in rec:
            print(f"     スコア: {rec['catalyst_score']}/100")
        if 'total_score' in rec:
            print(f"     スコア: {rec['total_score']}/120")
        print(f"     理由: {rec['recommendation_reason']}")


def run_scan(config: dict, send_to_notes: bool = True):
    """手動スキャン実行"""
    print("=" * 70)
    print("📊 シンプル投資銘柄スキャナー")
    print("=" * 70)
    print()

    # 戦略A実行
    print("🔍 戦略A: 52週高値ブレイクアウトスキャン")
    print("-" * 70)
    strategy_a = StrategyA(config)
    recommendations_a = strategy_a.scan()
    display_recommendations(recommendations_a, "A")
    print()

    # 戦略B実行
    print("🚀 戦略B: モメンタム加速サインスキャン")
    print("-" * 70)
    strategy_b = StrategyB(config)
    recommendations_b = strategy_b.scan()
    display_recommendations(recommendations_b, "B")
    print()

    # 結果まとめ
    results = {
        'timestamp': datetime.now().isoformat(),
        'strategy_a': recommendations_a,
        'strategy_b': recommendations_b,
        'total_recommendations': len(recommendations_a) + len(recommendations_b)
    }

    # 結果保存
    save_results(results)

    print("=" * 70)
    print(f"✅ スキャン完了")
    print(f"   戦略A: {len(recommendations_a)}件")
    print(f"   戦略B: {len(recommendations_b)}件")
    print(f"   合計: {results['total_recommendations']}件")
    print("=" * 70)

    # Mac Notesに送信
    if send_to_notes:
        print()
        logger.info("📤 Mac Notesに送信中...")

        # レポート生成
        report_generator = ReportGenerator()
        report = report_generator.generate_comparison_report(
            'afternoon_close',  # デフォルトは後場終了後として扱う
            recommendations_a,
            recommendations_b
        )

        # レポート保存
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = f'results/report_manual_{timestamp}.txt'
        report_generator.save_report(report, report_file)

        # Notes送信
        notes_sender = NotesSender()
        success = notes_sender.send_report(report, 'afternoon_close')

        if success:
            logger.info("✅ レポート送信成功 - Notesアプリの「投資レポート」フォルダを確認してください")
            print("✅ Mac Notesに送信しました")
        else:
            logger.warning("⚠️ レポート送信失敗（ファイルには保存済み）")
            print("⚠️ Notes送信に失敗しました（結果はファイルに保存済み）")


def run_report(config: dict, session_type: str):
    """レポート生成・送信"""
    market_calendar = MarketCalendar()

    # 取引日チェック
    if not market_calendar.is_trading_day():
        logger.info("本日は休場日です")
        return

    session_names = {
        'morning': '前場終了後',
        'afternoon': '後場終了後'
    }
    session_name = session_names.get(session_type, session_type)

    print("=" * 70)
    print(f"📊 {session_name}レポート生成")
    print("=" * 70)

    # 戦略A実行
    logger.info("🔍 戦略A実行中...")
    strategy_a = StrategyA(config)
    recommendations_a = strategy_a.scan()

    # 戦略B実行
    logger.info("🚀 戦略B実行中...")
    strategy_b = StrategyB(config)
    recommendations_b = strategy_b.scan()

    # レポート生成
    logger.info("📝 レポート生成中...")
    report_generator = ReportGenerator()
    session_type_key = 'morning_close' if session_type == 'morning' else 'afternoon_close'
    report = report_generator.generate_comparison_report(
        session_type_key,
        recommendations_a,
        recommendations_b
    )

    # コンソールに表示
    print("\n" + report)

    # レポート保存
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_file = f'results/report_{session_type}_{timestamp}.txt'
    report_generator.save_report(report, report_file)

    # JSON保存
    results = {
        'timestamp': datetime.now().isoformat(),
        'session_type': session_type,
        'strategy_a': recommendations_a,
        'strategy_b': recommendations_b,
        'total_recommendations': len(recommendations_a) + len(recommendations_b)
    }
    save_results(results, session_type)

    # Mac Notesに送信
    logger.info("📤 Mac Notesに送信中...")
    notes_sender = NotesSender()
    success = notes_sender.send_report(report, session_type_key)

    if success:
        logger.info("✅ レポート送信成功")
    else:
        logger.warning("⚠️ レポート送信失敗（ファイルには保存済み）")

    print("\n" + "=" * 70)
    print(f"✅ {session_name}レポート完了")
    print(f"   戦略A: {len(recommendations_a)}件")
    print(f"   戦略B: {len(recommendations_b)}件")
    print(f"   合計: {results['total_recommendations']}件")
    print("=" * 70)


def run_scheduler(config: dict):
    """スケジューラー起動"""
    from scheduler import ReportScheduler

    scheduler = ReportScheduler(config)
    scheduler.run()


def print_usage():
    """使い方を表示"""
    print("""
使い方:
  python3 main.py                    # 手動スキャン実行
  python3 main.py schedule           # スケジューラー起動（12:35, 15:35に自動実行）
  python3 main.py report morning     # 前場終了後レポート生成
  python3 main.py report afternoon   # 後場終了後レポート生成

モード:
  手動スキャン    - 即座にスキャンを実行して結果を表示
  スケジューラー  - 前場後・後場後に自動でレポート生成・送信（常駐）
  レポート生成    - 指定セッションのレポートを即座に生成・送信
""")


def main():
    """メイン処理"""
    config = load_config()

    # コマンドライン引数チェック
    if len(sys.argv) == 1:
        # 引数なし: 手動スキャン
        run_scan(config)

    elif sys.argv[1] == 'schedule':
        # スケジューラーモード
        run_scheduler(config)

    elif sys.argv[1] == 'report' and len(sys.argv) >= 3:
        # レポート生成モード
        session_type = sys.argv[2]
        if session_type in ['morning', 'afternoon']:
            run_report(config, session_type)
        else:
            print(f"❌ 無効なセッション: {session_type}")
            print_usage()

    elif sys.argv[1] in ['help', '-h', '--help']:
        # ヘルプ
        print_usage()

    else:
        print(f"❌ 不明なコマンド: {sys.argv[1]}")
        print_usage()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n中断されました")
    except Exception as e:
        logger.error(f"エラー: {e}", exc_info=True)
        print(f"\n❌ エラーが発生しました: {e}")
