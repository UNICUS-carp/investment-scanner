#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
戦略A: 52週高値ブレイクアウト銘柄スキャン
- 新高値更新銘柄を検出
- PERフィルタリング
- 成長業界チェック
"""

import requests
from bs4 import BeautifulSoup
import logging
from datetime import datetime
from typing import List, Dict, Optional
from utils import PriceCollector, NewsAnalyzer

logger = logging.getLogger(__name__)


class StrategyA:
    """52週高値ブレイクアウト戦略"""

    def __init__(self, config: Dict):
        self.config = config
        self.price_collector = PriceCollector()
        self.news_analyzer = NewsAnalyzer()
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

    def get_new_high_stocks(self) -> List[str]:
        """52週新高値銘柄取得"""
        try:
            url = 'https://kabutan.jp/warning/?mode=2_1'
            response = requests.get(url, headers=self.headers, timeout=10)

            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                stock_codes = []

                table = soup.find('table', {'class': 'stock_table'})
                if table:
                    for row in table.find_all('tr')[1:]:  # ヘッダー除外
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

                logger.info(f"52週新高値銘柄: {len(stock_codes)}件検出")
                return stock_codes[:20]  # 上位20銘柄

            return []

        except Exception as e:
            logger.error(f"新高値銘柄取得エラー: {e}")
            return []

    def scan(self) -> List[Dict]:
        """推奨銘柄スキャン"""
        logger.info("=== 戦略A: 52週高値ブレイクアウトスキャン開始 ===")

        # 新高値銘柄取得
        new_high_stocks = self.get_new_high_stocks()

        if not new_high_stocks:
            logger.warning("新高値銘柄が見つかりませんでした")
            return []

        recommendations = []

        # 各銘柄をチェック
        for code in new_high_stocks[:10]:  # 上位10銘柄
            try:
                # 基本情報取得
                fundamentals = self.price_collector.get_stock_fundamentals(code)

                if not fundamentals or not fundamentals.get('name'):
                    continue

                name = fundamentals['name']
                per = fundamentals.get('per', 0)

                # 価格取得（PERチェックより先に実行）
                price = self.price_collector.get_stock_price(code)
                if not price or price <= 0:
                    logger.info(f"価格取得失敗: {code} ({name})")
                    continue

                # PERフィルタリング
                per_min = self.config.get('per_min', 10)
                per_max = self.config.get('per_max', 40)

                if per and per > 0 and (per < per_min or per > per_max):
                    logger.info(f"PER条件外: {code} ({name}) PER={per:.1f}倍")
                    continue

                # ニュース分析
                catalyst_analysis = self.news_analyzer.analyze_company(code, name)

                # 推奨基準チェック
                if catalyst_analysis['recommendation']:
                    recommendation = {
                        'strategy': 'A',
                        'code': code,
                        'name': name,
                        'price': price,
                        'per': per,
                        'catalyst_score': catalyst_analysis['catalyst_score'],
                        'recommendation_reason': f"52週新高値更新",
                        'special_note': fundamentals.get('per_unavailable_reason'),
                        'timestamp': datetime.now().isoformat()
                    }

                    recommendations.append(recommendation)
                    logger.info(f"✅ 推奨銘柄発見: {code} ({name})")

            except Exception as e:
                logger.error(f"銘柄分析エラー {code}: {e}")

        # スコア順にソート
        recommendations.sort(key=lambda x: x['catalyst_score'], reverse=True)

        # 最大推奨数
        max_recommendations = self.config.get('max_recommendations', 3)
        return recommendations[:max_recommendations]
