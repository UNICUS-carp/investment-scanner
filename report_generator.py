#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A/B比較レポート生成
- 戦略A vs 戦略Bの推奨銘柄を比較
- 分かりやすいレポート形式で出力
- 買いタイミング情報を含む
"""

from datetime import datetime
import logging
from buy_timing_manager import BuyTimingManager

logger = logging.getLogger(__name__)


class ReportGenerator:
    """レポート生成"""

    def __init__(self):
        self.buy_timing_manager = BuyTimingManager()

    def generate_comparison_report(self, session_type: str,
                                   recommendations_a: list,
                                   recommendations_b: list) -> str:
        """A/B比較レポート生成"""

        session_names = {
            'morning_close': '前場終了後',
            'afternoon_close': '後場終了後'
        }
        session_name = session_names.get(session_type, session_type)

        now = datetime.now()
        date_str = now.strftime('%Y年%m月%d日 %H:%M')

        # レポートヘッダー
        report = f"""
{'='*60}
📊 投資銘柄スキャン - {session_name}レポート
{'='*60}
作成日時: {date_str}

"""

        # 戦略Aのレポート
        report += self._generate_strategy_section(
            "戦略A: 52週高値ブレイクアウト",
            recommendations_a,
            "52週新高値を更新した銘柄から、PER 10-40倍、成長業界に該当するものを推奨"
        )

        report += "\n"

        # 戦略Bのレポート
        report += self._generate_strategy_section(
            "戦略B: モメンタム加速サイン",
            recommendations_b,
            "18ヶ月高値 + 上昇ローソク足 + 出来高増加の3条件を満たす銘柄を推奨"
        )

        # 比較サマリー
        report += "\n" + self._generate_comparison_summary(
            recommendations_a,
            recommendations_b
        )

        # 買いタイミング情報
        report += "\n" + self._generate_buy_timing_section()

        # フッター
        report += f"""
{'='*60}
このレポートは自動生成されました
推奨銘柄は参考情報であり、投資判断は自己責任でお願いします
{'='*60}
"""

        return report

    def _generate_strategy_section(self, title: str, recommendations: list, description: str) -> str:
        """戦略セクション生成"""
        section = f"""
{'─'*60}
🔍 {title}
{'─'*60}
{description}

"""

        if not recommendations:
            section += "  ✗ 本日の推奨銘柄: なし\n"
            return section

        section += f"  ✓ 推奨銘柄: {len(recommendations)}件\n\n"

        for i, rec in enumerate(recommendations, 1):
            section += f"  【{i}】 {rec['name']} ({rec['code']})\n"
            section += f"      株価: {rec['price']:.0f}円\n"

            if 'per' in rec:
                per_text = f"{rec['per']:.1f}倍" if rec['per'] > 0 else "データなし"
                section += f"      PER: {per_text}\n"

            if 'catalyst_score' in rec:
                section += f"      スコア: {rec['catalyst_score']}/100\n"
            elif 'total_score' in rec:
                section += f"      スコア: {rec['total_score']}/120\n"

            section += f"      理由: {rec['recommendation_reason']}\n"

            if rec.get('special_note'):
                section += f"      注記: {rec['special_note']}\n"

            section += "\n"

        return section

    def _generate_comparison_summary(self, recommendations_a: list, recommendations_b: list) -> str:
        """比較サマリー生成"""
        summary = f"""
{'─'*60}
📈 A/B比較サマリー
{'─'*60}
"""

        total_a = len(recommendations_a)
        total_b = len(recommendations_b)
        total = total_a + total_b

        summary += f"  戦略A推奨数: {total_a}件\n"
        summary += f"  戦略B推奨数: {total_b}件\n"
        summary += f"  合計推奨数: {total}件\n\n"

        # 重複チェック
        codes_a = set(rec['code'] for rec in recommendations_a)
        codes_b = set(rec['code'] for rec in recommendations_b)
        overlap = codes_a & codes_b

        if overlap:
            summary += f"  🎯 両戦略で推奨: {len(overlap)}件\n"
            for code in overlap:
                name_a = next(r['name'] for r in recommendations_a if r['code'] == code)
                summary += f"     - {name_a} ({code})\n"
            summary += "\n"

        # 戦略別の特徴
        if total_a > 0 or total_b > 0:
            summary += "  💡 本日の特徴:\n"
            if total_a > total_b:
                summary += "     - 戦略Aが優勢（新高値ブレイクアウト銘柄が多い）\n"
            elif total_b > total_a:
                summary += "     - 戦略Bが優勢（モメンタム加速銘柄が多い）\n"
            else:
                summary += "     - 両戦略が同数（バランスの取れた相場）\n"

            if overlap:
                summary += "     - 両戦略で一致する銘柄あり（強い推奨シグナル）\n"

        return summary

    def _generate_buy_timing_section(self) -> str:
        """買いタイミング情報セクション生成"""
        section = f"""
{'─'*60}
💰 買いタイミング情報（ルールB）
{'─'*60}
"""

        # 現在の買いタイミング機会を取得
        opportunities = self.buy_timing_manager.get_current_buy_opportunities()

        if not opportunities:
            section += "  ✗ 本日の買いタイミング: なし\n"
            return section

        # タイミングタイプ別にグループ化
        week1_opps = [o for o in opportunities if o['timing_type'] == 'week1']
        week2_opps = [o for o in opportunities if o['timing_type'] == 'week2']
        limit_opps = [o for o in opportunities if o['timing_type'] == 'limit']

        # 翌週成行買い
        if week1_opps:
            section += "\n  📅 翌週成行買いタイミング:\n"
            for opp in week1_opps:
                section += f"    - {opp['name']} ({opp['code']})\n"
                section += f"      サイン価格: {opp['signal_price']:.0f}円\n"
                section += f"      期間: {opp['period']}\n"
                section += f"      アクション: {opp['action']}\n\n"

        # 翌々週成行買い
        if week2_opps:
            section += "  📅 翌々週成行買いタイミング:\n"
            for opp in week2_opps:
                section += f"    - {opp['name']} ({opp['code']})\n"
                section += f"      サイン価格: {opp['signal_price']:.0f}円\n"
                section += f"      期間: {opp['period']}\n"
                section += f"      アクション: {opp['action']}\n\n"

        # 25%下落指値買い
        if limit_opps:
            section += "  📉 25%下落指値買い設定:\n"
            for opp in limit_opps:
                section += f"    - {opp['name']} ({opp['code']})\n"
                section += f"      サイン価格: {opp['signal_price']:.0f}円\n"
                section += f"      指値価格: {opp['limit_price']:.0f}円\n"
                section += f"      アクション: {opp['action']}\n\n"

        return section

    def save_report(self, report: str, filename: str = None):
        """レポートをファイルに保存"""
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'results/report_{timestamp}.txt'

        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(report)
            logger.info(f"レポート保存: {filename}")
        except Exception as e:
            logger.error(f"レポート保存エラー: {e}")
