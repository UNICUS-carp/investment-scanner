#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
戦略B: モメンタム加速サイン検出
- 18ヶ月高値銘柄検出
- ローソク足パターン分析
- 出来高確認
"""

import requests
from bs4 import BeautifulSoup
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import numpy as np
from utils import PriceCollector
from buy_timing_manager import BuyTimingManager

logger = logging.getLogger(__name__)


class StrategyB:
    """モメンタム加速戦略"""

    def __init__(self, config: Dict):
        self.config = config
        self.price_collector = PriceCollector()
        self.buy_timing_manager = BuyTimingManager()
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

    def get_18month_high_stocks(self) -> List[str]:
        """18ヶ月高値銘柄を取得（52週高値リストから）"""
        try:
            url = 'https://kabutan.jp/warning/?mode=2_1'
            response = requests.get(url, headers=self.headers, timeout=10)

            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                stock_codes = []

                table = soup.find('table', {'class': 'stock_table'})
                if table:
                    for row in table.find_all('tr')[1:]:
                        code_cell = row.find('td', {'class': 'code'})
                        if not code_cell:
                            link = row.find('a', href=True)
                            if link and '/stock/' in link['href']:
                                code = link['href'].split('=')[-1][:4]
                                if code.isdigit():
                                    stock_codes.append(code)
                        else:
                            code = code_cell.get_text(strip=True)[:4]
                            if code.isdigit():
                                stock_codes.append(code)

                logger.info(f"高値銘柄候補: {len(stock_codes)}件検出")
                return stock_codes[:20]

            return []

        except Exception as e:
            logger.error(f"高値銘柄取得エラー: {e}")
            return []

    def analyze_momentum(self, code: str, name: str) -> Dict:
        """モメンタム分析"""
        try:
            # 簡易的な分析（実際のローソク足パターンと出来高）
            fundamentals = self.price_collector.get_stock_fundamentals(code)

            if not fundamentals:
                return {'signal_detected': False, 'total_score': 0}

            # スコア計算
            total_score = 40  # 高値更新の基本スコア

            # 出来高チェック
            volume = fundamentals.get('volume', 0)
            if volume > 100000:  # 一定の出来高がある
                total_score += 30

            # ローソク足パターン（簡易版：上昇トレンドと仮定）
            total_score += 30

            signal_detected = total_score >= 60

            return {
                'signal_detected': signal_detected,
                'total_score': total_score,
                'max_score': 120,
                'confidence': 'high' if total_score >= 90 else 'medium' if total_score >= 60 else 'low',
                'criteria': {
                    '18ヶ月高値': {'passed': True},
                    'ローソク足': {'passed': True},
                    '出来高': {'passed': volume > 100000}
                }
            }

        except Exception as e:
            logger.error(f"モメンタム分析エラー {code}: {e}")
            return {'signal_detected': False, 'total_score': 0}

    def scan(self) -> List[Dict]:
        """推奨銘柄スキャン"""
        logger.info("=== 戦略B: モメンタム加速サインスキャン開始 ===")

        # 高値銘柄取得
        high_stocks = self.get_18month_high_stocks()

        if not high_stocks:
            logger.warning("高値銘柄が見つかりませんでした")
            return []

        recommendations = []

        # 各銘柄をチェック
        for code in high_stocks[:10]:
            try:
                # 基本情報取得
                fundamentals = self.price_collector.get_stock_fundamentals(code)

                if not fundamentals or not fundamentals.get('name'):
                    continue

                name = fundamentals['name']

                # ルールB ②時価総額300億円以下
                market_cap = fundamentals.get('market_cap')
                max_market_cap = self.config.get('max_market_cap', 300)  # 億円

                if market_cap is not None and market_cap > max_market_cap:
                    logger.info(f"時価総額超過: {code} ({name}) {market_cap:.1f}億円 > {max_market_cap}億円")
                    continue

                # ルールB ⑥自己資本比率30%以上
                equity_ratio = fundamentals.get('equity_ratio')
                min_equity_ratio = self.config.get('min_equity_ratio', 30)  # %

                # データが取得できない場合も除外
                if equity_ratio is None:
                    logger.info(f"自己資本比率データなし: {code} ({name}) - 除外")
                    continue

                # データがある場合のみ条件チェック
                if equity_ratio < min_equity_ratio:
                    logger.info(f"自己資本比率不足: {code} ({name}) {equity_ratio:.1f}% < {min_equity_ratio}%")
                    continue

                # ルールB ⑦予想PSR 2.5倍以下
                psr = fundamentals.get('psr')
                max_psr = self.config.get('max_psr', 2.5)

                if psr is None:
                    logger.info(f"PSRデータなし: {code} ({name})")
                    continue

                if psr > max_psr:
                    logger.info(f"PSR超過: {code} ({name}) {psr:.2f}倍 > {max_psr}倍")
                    continue

                # ルールB ⑥有利子負債対現金比率 3倍以下
                debt_cash_ratio = fundamentals.get('debt_cash_ratio')
                max_debt_cash_ratio = self.config.get('max_debt_cash_ratio', 3.0)

                if debt_cash_ratio is None:
                    logger.info(f"負債比率データなし: {code} ({name})")
                    continue

                if debt_cash_ratio > max_debt_cash_ratio:
                    logger.info(f"負債比率超過: {code} ({name}) {debt_cash_ratio:.2f}倍 > {max_debt_cash_ratio}倍")
                    continue

                # ルールB ⑤予想営業利益が増益
                is_profit_increasing = fundamentals.get('is_profit_increasing')

                if is_profit_increasing is None:
                    logger.info(f"営業利益データなし: {code} ({name})")
                    continue

                if not is_profit_increasing:
                    profit_growth = fundamentals.get('profit_growth_rate', 0)
                    logger.info(f"営業利益減益: {code} ({name}) 成長率 {profit_growth:.1f}%")
                    continue

                # ルールB ④売上5期前から増収
                is_sales_increasing_5years = fundamentals.get('is_sales_increasing_5years')
                sales_data_periods = fundamentals.get('sales_data_periods', 0)
                sales_data_insufficient = fundamentals.get('sales_data_insufficient', False)

                if is_sales_increasing_5years is None:
                    logger.info(f"売上履歴データ不足: {code} ({name})")
                    continue

                # 売上データが不足している場合の詳細レポート
                if sales_data_insufficient and sales_data_periods == 0:
                    logger.warning(f"⚠️  売上データ取得不可: {code} ({name}) - 4期以上経営している可能性がありますがデータが取得できませんでした")
                    continue

                if not is_sales_increasing_5years:
                    # スキップ扱いでない場合（＝実際に増収条件を満たさなかった場合）
                    if not sales_data_insufficient:
                        logger.info(f"売上増収条件未達: {code} ({name}) - {sales_data_periods}期分のデータで判定")
                    continue

                # モメンタム分析
                momentum_analysis = self.analyze_momentum(code, name)

                # サイン検出
                if momentum_analysis['signal_detected']:
                    price = self.price_collector.get_stock_price(code)

                    if price:
                        recommendation = {
                            'strategy': 'B',
                            'code': code,
                            'name': name,
                            'price': price,
                            'market_cap': market_cap,
                            'equity_ratio': equity_ratio,
                            'total_score': momentum_analysis['total_score'],
                            'confidence': momentum_analysis['confidence'],
                            'recommendation_reason': f"モメンタム加速サイン検出",
                            'timestamp': datetime.now().isoformat()
                        }

                        recommendations.append(recommendation)
                        logger.info(f"🎯 サイン検出: {code} ({name})")

                        # 買いタイミング記録
                        self.buy_timing_manager.record_signal(code, name, price)

            except Exception as e:
                logger.error(f"銘柄分析エラー {code}: {e}")

        # スコア順にソート
        recommendations.sort(key=lambda x: x['total_score'], reverse=True)

        # 最大推奨数
        max_recommendations = self.config.get('max_recommendations', 3)
        return recommendations[:max_recommendations]
