#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
共通ユーティリティ
- 価格取得
- ニュース分析
- 基本情報取得
"""

import requests
from bs4 import BeautifulSoup
import re
import logging
from datetime import datetime
from typing import Dict, List, Optional

# ロガー設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class PriceCollector:
    """価格データ収集"""

    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

    def get_stock_price(self, code: str) -> Optional[float]:
        """株価取得"""
        try:
            url = f'https://kabutan.jp/stock/?code={code}'
            response = requests.get(url, headers=self.headers, timeout=10)

            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                price_elem = soup.find('span', {'class': 'kabuka'})

                if price_elem:
                    price_text = price_elem.get_text(strip=True)
                    price_match = re.search(r'([\d,]+)', price_text.replace(',', ''))
                    if price_match:
                        return float(price_match.group().replace(',', ''))

            return None

        except Exception as e:
            logger.error(f"株価取得エラー {code}: {e}")
            return None

    def get_stock_fundamentals(self, code: str) -> Dict:
        """基本情報取得"""
        fundamentals = {
            'name': None,
            'per': None,
            'volume': None,
            'per_unavailable_reason': None,
            'market_cap': None,  # 時価総額（億円）
            'equity_ratio': None  # 自己資本比率（%）
        }

        try:
            url = f'https://kabutan.jp/stock/?code={code}'
            response = requests.get(url, headers=self.headers, timeout=10)

            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')

                # 銘柄名取得
                title_elem = soup.find('title')
                if title_elem:
                    title_text = title_elem.get_text()
                    name_match = re.search(r'^([^（【]+)', title_text)
                    if name_match:
                        fundamentals['name'] = name_match.group(1).strip()

                # PER取得
                stockinfo_table = soup.find('div', {'id': 'stockinfo_i3'})
                if stockinfo_table:
                    headers = stockinfo_table.find_all('th')
                    data = stockinfo_table.find_all('td')

                    for i, header in enumerate(headers):
                        header_text = header.get_text(strip=True)

                        if 'PER' in header_text and i < len(data):
                            per_text = data[i].get_text(strip=True)
                            if per_text == '－' or per_text == '-':
                                fundamentals['per'] = 0
                                fundamentals['per_unavailable_reason'] = "PERデータなし"
                            else:
                                per_match = re.search(r'(\d+\.?\d*)', per_text)
                                if per_match:
                                    fundamentals['per'] = float(per_match.group())

                # 出来高取得
                all_tables = soup.find_all('table')
                for table in all_tables:
                    rows = table.find_all('tr')
                    for row in rows:
                        th = row.find('th')
                        if th and '出来高' in th.get_text():
                            td = row.find('td')
                            if td:
                                volume_text = td.get_text(strip=True)
                                volume_match = re.search(r'([\d,]+)', volume_text)
                                if volume_match:
                                    volume_str = volume_match.group().replace(',', '')
                                    fundamentals['volume'] = int(volume_str)
                                    break

                # 時価総額取得（億円単位）
                for table in all_tables:
                    rows = table.find_all('tr')
                    for row in rows:
                        th = row.find('th')
                        if th and '時価総額' in th.get_text():
                            td = row.find('td')
                            if td:
                                market_cap_text = td.get_text(strip=True)
                                # 「1,234百万円」や「123億円」などの形式に対応
                                if '億円' in market_cap_text:
                                    cap_match = re.search(r'([\d,\.]+)億円', market_cap_text)
                                    if cap_match:
                                        fundamentals['market_cap'] = float(cap_match.group(1).replace(',', ''))
                                elif '百万円' in market_cap_text or '万円' in market_cap_text:
                                    cap_match = re.search(r'([\d,\.]+)', market_cap_text)
                                    if cap_match:
                                        value = float(cap_match.group(1).replace(',', ''))
                                        # 百万円を億円に変換
                                        if '百万円' in market_cap_text:
                                            fundamentals['market_cap'] = value / 100
                                        elif '万円' in market_cap_text:
                                            fundamentals['market_cap'] = value / 10000
                                break

                # 自己資本比率取得（%）
                for table in all_tables:
                    rows = table.find_all('tr')
                    for row in rows:
                        th = row.find('th')
                        if th and '自己資本比率' in th.get_text():
                            td = row.find('td')
                            if td:
                                equity_text = td.get_text(strip=True)
                                equity_match = re.search(r'([\d,\.]+)', equity_text)
                                if equity_match:
                                    fundamentals['equity_ratio'] = float(equity_match.group(1).replace(',', ''))
                                break

        except Exception as e:
            logger.error(f"基本情報取得エラー {code}: {e}")

        return fundamentals


class NewsAnalyzer:
    """ニュース分析"""

    def __init__(self):
        self.positive_keywords = [
            '増益', '最高益', '上方修正', '業績好調', '新商品', '新サービス',
            '経営刷新', '買収', 'M&A', '提携', '特許', '承認', '増配',
            'AI', 'DX', '革新', 'ヒット', '話題', '人気'
        ]

        self.negative_keywords = [
            '減益', '赤字', '下方修正', '不正', '問題', '訴訟',
            '事故', 'リコール', '中国'
        ]

    def analyze_company(self, code: str, name: str) -> Dict:
        """企業分析"""
        catalyst_score = 0
        positive_factors = []

        # 成長業界チェック
        growth_industries = ['AI', 'DX', 'システム', 'IT', 'デジタル', 'ソフト']
        name_lower = name.lower()

        for keyword in growth_industries:
            if keyword.lower() in name_lower:
                positive_factors.append({
                    'type': '成長業界',
                    'detail': f'{keyword}関連事業',
                    'score': 25
                })
                catalyst_score += 25
                break

        # 中国リスクチェック
        china_keywords = ['中国', '上海', '北京', '深圳', '香港']
        has_china_risk = any(keyword in name for keyword in china_keywords)

        if has_china_risk:
            catalyst_score = max(0, catalyst_score - 20)
            positive_factors.append({
                'type': '中国リスク',
                'detail': '中国関連事業のリスク',
                'score': -20
            })

        return {
            'has_catalyst': len(positive_factors) > 0,
            'catalyst_score': min(100, catalyst_score),
            'positive_factors': positive_factors,
            'primary_catalysts': positive_factors[:3],
            'negative_factors': [],
            'news_summary': [],
            'catalyst_confidence': 'medium' if catalyst_score >= 20 else 'low',
            'analysis_summary': '52週新高値更新',
            'has_clear_catalyst': catalyst_score >= 30,
            'recommendation': catalyst_score >= 20 and not has_china_risk,
            'china_risk': has_china_risk
        }
