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
            'equity_ratio': None,  # 自己資本比率（%）
            # Phase 2: 追加フィールド
            'forecast_sales_億円': None,  # 予想売上高（億円）
            'equity': None,  # 自己資本（百万円）
            'debt_ratio': None,  # 有利子負債倍率
            'debt': None,  # 有利子負債（億円）- 計算値
            'cash': None,  # 現金等残高（億円）
            'debt_cash_ratio': None,  # 有利子負債対現金比率
            'psr': None,  # 予想PSR
            # Phase 3: 追加フィールド
            'is_profit_increasing': None,  # 予想営業利益が増益か
            'is_sales_increasing_5years': None,  # 売上5期前から増収か
            'profit_growth_rate': None,  # 営業利益成長率（%）
            'sales_history': None,  # 売上履歴（リスト）
            'sales_data_periods': 0,  # 取得できた売上データの期数
            'sales_data_insufficient': False  # 売上データ不足フラグ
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

            # Phase 2: financeページからデータ取得
            try:
                finance_url = f'https://kabutan.jp/stock/finance?code={code}'
                finance_response = requests.get(finance_url, headers=self.headers, timeout=10)

                if finance_response.status_code == 200:
                    finance_soup = BeautifulSoup(finance_response.content, 'html.parser')
                    finance_tables = finance_soup.find_all('table')

                    # 予想売上高取得
                    for table in finance_tables:
                        rows = table.find_all('tr')
                        if not rows:
                            continue

                        header_row = rows[0]
                        headers = [cell.get_text(strip=True) for cell in header_row.find_all(['th', 'td'])]

                        if '売上高' in headers:
                            sales_col_idx = headers.index('売上高')

                            for row in rows[1:]:
                                all_cells = row.find_all(['th', 'td'])
                                if not all_cells or len(all_cells) <= sales_col_idx:
                                    continue

                                period_text = all_cells[0].get_text(strip=True)

                                if '予' in period_text:
                                    sales_text = all_cells[sales_col_idx].get_text(strip=True)
                                    if sales_text and sales_text != '－':
                                        try:
                                            sales_百万円 = float(sales_text.replace(',', ''))
                                            fundamentals['forecast_sales_億円'] = sales_百万円 / 100
                                            break
                                        except ValueError:
                                            continue

                            if fundamentals['forecast_sales_億円']:
                                break

                    # 自己資本比率取得（財務ページから）
                    for table in finance_tables:
                        rows = table.find_all('tr')
                        if not rows:
                            continue

                        # ヘッダー行を確認
                        header_cells = rows[0].find_all(['th', 'td'])
                        headers = [cell.get_text(strip=True) for cell in header_cells]

                        if '自己資本比率' in headers:
                            try:
                                equity_ratio_col_idx = headers.index('自己資本比率')

                                # すべての実績データを収集
                                actual_data = []

                                for row in rows[1:]:
                                    cells = row.find_all(['th', 'td'])
                                    if len(cells) <= equity_ratio_col_idx:
                                        continue

                                    # 決算期セルを確認
                                    period_text = cells[0].get_text(strip=True) if cells else ''

                                    # 空行をスキップ
                                    if not period_text:
                                        continue

                                    # 予想データ（「I」マーク付き）をスキップ
                                    if 'I' in period_text:
                                        continue

                                    # 自己資本比率を抽出
                                    equity_ratio_text = cells[equity_ratio_col_idx].get_text(strip=True)
                                    equity_ratio_match = re.search(r'([\d,\.]+)', equity_ratio_text)

                                    if equity_ratio_match:
                                        equity_ratio_value = float(equity_ratio_match.group(1).replace(',', ''))
                                        actual_data.append(equity_ratio_value)

                                # 最新の実績データを採用（テーブルは古い順なので最後）
                                if actual_data:
                                    fundamentals['equity_ratio'] = actual_data[-1]
                                    logger.info(f"自己資本比率取得: {code} = {actual_data[-1]}%")

                            except (ValueError, IndexError) as e:
                                logger.debug(f"自己資本比率取得エラー {code}: {e}")

                            break

                    # 有利子負債倍率と自己資本取得
                    for table in finance_tables:
                        table_text = table.get_text()
                        if '有利子負債倍率' not in table_text:
                            continue

                        rows = table.find_all('tr')
                        if not rows:
                            continue

                        header_row = rows[0]
                        headers = [cell.get_text(strip=True) for cell in header_row.find_all(['th', 'td'])]

                        try:
                            equity_col = headers.index('自己資本')
                            debt_ratio_col = headers.index('有利子負債倍率')
                        except ValueError:
                            continue

                        for row in rows[2:]:
                            all_cells = row.find_all(['th', 'td'])
                            if len(all_cells) <= max(equity_col, debt_ratio_col):
                                continue

                            equity_text = all_cells[equity_col].get_text(strip=True)
                            debt_ratio_text = all_cells[debt_ratio_col].get_text(strip=True)

                            if equity_text and debt_ratio_text and equity_text != '－' and debt_ratio_text != '－':
                                try:
                                    equity_value = float(equity_text.replace(',', ''))
                                    debt_ratio_value = float(debt_ratio_text)

                                    fundamentals['equity'] = equity_value
                                    fundamentals['debt_ratio'] = debt_ratio_value

                                    # 有利子負債を逆算
                                    debt_百万円 = abs(equity_value) * debt_ratio_value
                                    fundamentals['debt'] = debt_百万円 / 100
                                    break
                                except ValueError:
                                    continue

                        if fundamentals['debt']:
                            break

                    # 現金等残高取得
                    for table in finance_tables:
                        rows = table.find_all('tr')
                        if not rows:
                            continue

                        header_row = rows[0]
                        headers = [th.get_text(strip=True) for th in header_row.find_all(['th', 'td'])]

                        if '現金等残高' not in headers:
                            continue

                        try:
                            cash_col_idx = headers.index('現金等残高')
                        except ValueError:
                            continue

                        for row in rows[1:4]:
                            all_cells = row.find_all(['th', 'td'])
                            if len(all_cells) <= cash_col_idx:
                                continue

                            cash_text = all_cells[cash_col_idx].get_text(strip=True)
                            if cash_text and cash_text != '-':
                                try:
                                    cash_百万円 = float(cash_text.replace(',', ''))
                                    fundamentals['cash'] = cash_百万円 / 100
                                    break
                                except ValueError:
                                    continue

                        if fundamentals['cash']:
                            break

                    # PSR計算
                    if fundamentals['market_cap'] and fundamentals['forecast_sales_億円']:
                        if fundamentals['forecast_sales_億円'] > 0:
                            fundamentals['psr'] = fundamentals['market_cap'] / fundamentals['forecast_sales_億円']

                    # 有利子負債対現金比率計算
                    if fundamentals['debt'] is not None and fundamentals['cash']:
                        if fundamentals['cash'] > 0:
                            fundamentals['debt_cash_ratio'] = fundamentals['debt'] / fundamentals['cash']

                    # Phase 3: 営業利益・売上高の時系列分析
                    for table in finance_tables:
                        rows = table.find_all('tr')
                        if not rows:
                            continue

                        header_row = rows[0]
                        headers = [cell.get_text(strip=True) for cell in header_row.find_all(['th', 'td'])]

                        if '売上高' not in headers or '営業益' not in headers:
                            continue

                        sales_col = headers.index('売上高')
                        profit_col = headers.index('営業益')

                        sales_data = []
                        profit_data = []
                        forecast_profit = None
                        last_actual_profit = None

                        for row in rows[1:]:
                            all_cells = row.find_all(['th', 'td'])
                            if not all_cells or len(all_cells) <= max(sales_col, profit_col):
                                continue

                            period_text = all_cells[0].get_text(strip=True)

                            # 「前期比」などのサマリー行をスキップ
                            if '前期比' in period_text or '比' in period_text:
                                continue

                            sales_text = all_cells[sales_col].get_text(strip=True)
                            profit_text = all_cells[profit_col].get_text(strip=True)

                            # 予想データ
                            if '予' in period_text:
                                if profit_text and profit_text != '－':
                                    try:
                                        forecast_profit = float(profit_text.replace(',', ''))
                                    except ValueError:
                                        pass
                            # 実績データ
                            else:
                                if sales_text and sales_text != '－':
                                    try:
                                        sales_value = float(sales_text.replace(',', ''))
                                        sales_data.append({'period': period_text, 'value': sales_value})
                                    except ValueError:
                                        pass

                                if profit_text and profit_text != '－':
                                    try:
                                        profit_value = float(profit_text.replace(',', ''))
                                        profit_data.append({'period': period_text, 'value': profit_value})
                                        if last_actual_profit is None:
                                            last_actual_profit = profit_value
                                    except ValueError:
                                        pass

                        # ⑤予想営業利益が増益かチェック
                        if forecast_profit is not None and last_actual_profit is not None:
                            fundamentals['is_profit_increasing'] = forecast_profit > last_actual_profit
                            if last_actual_profit != 0:
                                fundamentals['profit_growth_rate'] = ((forecast_profit - last_actual_profit) / abs(last_actual_profit)) * 100

                        # ④売上5期前から増収かチェック
                        fundamentals['sales_data_periods'] = len(sales_data)

                        if len(sales_data) >= 4:
                            # 4期以上のデータがある場合にチェック
                            # 5期あれば5期、4期なら4期でチェック
                            check_periods = min(len(sales_data), 5)

                            # データは既に古い順（昇順）なのでそのまま使用
                            sales_data_sorted = sales_data[:check_periods]

                            fundamentals['sales_history'] = sales_data_sorted

                            is_all_increasing = True
                            for i in range(1, len(sales_data_sorted)):
                                if sales_data_sorted[i]['value'] <= sales_data_sorted[i-1]['value']:
                                    is_all_increasing = False
                                    break

                            fundamentals['is_sales_increasing_5years'] = is_all_increasing
                            fundamentals['sales_data_insufficient'] = False
                        elif len(sales_data) > 0:
                            # 3期以下の場合は条件をスキップ（上場後4年未満）
                            fundamentals['is_sales_increasing_5years'] = True  # スキップ扱い
                            fundamentals['sales_history'] = sales_data
                            fundamentals['sales_data_insufficient'] = True
                            logger.info(f"売上データ不足: {code} - {len(sales_data)}期分のみ取得（4期未満のためスキップ）")
                        else:
                            # データが全く取得できない場合
                            fundamentals['sales_data_insufficient'] = True
                            logger.warning(f"売上データ取得不可: {code} - データが見つかりませんでした")

                        break

            except Exception as e:
                logger.info(f"Phase 2データ取得エラー {code}: {e}")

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
