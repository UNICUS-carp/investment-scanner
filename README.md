# シンプル投資銘柄スキャナー

新規推奨銘柄選定に特化したシンプルなスキャナーです。

## 機能

### 戦略A: 52週高値ブレイクアウト
- 52週新高値を更新した銘柄を検出
- PER 10-40倍でフィルタリング
- 成長業界チェック
- 中国リスク除外

### 戦略B: モメンタム加速サイン
- 18ヶ月高値銘柄を検出
- 上昇ローソク足パターン確認
- 出来高増加確認

### A/B比較レポート
- 両戦略の推奨銘柄を比較
- 重複銘柄の検出
- 相場の特徴を分析

### 自動レポート配信
- 前場終了後（12:35）に自動実行
- 後場終了後（15:35）に自動実行
- Mac Notesに送信（iCloud経由でiPhoneにも通知）
- 取引日のみ実行（土日祝日は自動スキップ）

## 使い方

### 🤖 自動実行（推奨）- macOS launchd

**一度設定すれば、PC起動中は自動で毎日実行されます。**

```bash
# インストール（初回のみ）
./install_automation.sh

# アンインストール（停止したい場合）
./uninstall_automation.sh
```

**設定内容:**
- 前場終了後: 毎日 12:35 に自動実行
- 後場終了後: 毎日 15:35 に自動実行
- PC再起動後も自動で有効
- ログは `logs/` ディレクトリに保存

**動作確認:**
```bash
# サービスが起動しているか確認
launchctl list | grep investment

# ログを確認
tail -f logs/afternoon.log
```

### 📱 手動スキャン（即座に実行）
```bash
python3 main.py
```
結果をコンソールに表示し、Mac Notesにも送信します。

### ⏰ スケジューラーモード（常駐して自動実行）※旧方式
```bash
python3 main.py schedule
```
前場後（12:35）と後場後（15:35）に自動でレポートを生成してNotesに送信します。
Ctrl+Cで停止するまで常駐します。

**注意:** launchdによる自動実行を設定済みの場合、このモードは不要です。

### 📊 レポート生成（今すぐレポート作成）
```bash
# 前場終了後レポート
python3 main.py report morning

# 後場終了後レポート
python3 main.py report afternoon
```

## 設定

`config.json`で以下を調整可能：
- `per_min`: 最小PER（デフォルト: 10）
- `per_max`: 最大PER（デフォルト: 40）
- `max_recommendations`: 各戦略の最大推奨数（デフォルト: 3）

## 結果

### コンソール
- 推奨銘柄を整形して表示
- A/B比較サマリーを表示

### ファイル
- `results/recommendations_*.json` - JSON形式の詳細データ
- `results/report_*.txt` - テキスト形式のレポート

### Mac Notes
- フォルダ「投資レポート」に自動保存
- iCloud同期でiPhoneにも即座に通知

## 必要なライブラリ

```bash
pip3 install requests beautifulsoup4 numpy schedule
```

## ファイル構成

```
investment_scanner/
├── main.py                   # エントリーポイント
├── config.json               # 設定ファイル
├── strategy_a.py             # 戦略A: 52週高値ブレイクアウト
├── strategy_b.py             # 戦略B: モメンタム加速
├── utils.py                  # 共通ユーティリティ（価格取得・ニュース分析）
├── market_calendar.py        # 市場カレンダー（取引日判定）
├── report_generator.py       # A/B比較レポート生成
├── notes_sender.py           # Mac Notesへの送信
├── scheduler.py              # 定時実行スケジューラー
├── README.md                 # このファイル
└── results/                  # 結果保存ディレクトリ
    ├── recommendations_*.json    # スキャン結果
    └── report_*.txt              # レポート
```

## 運用例

### 🎯 推奨運用方法（完全自動）

1. **初回セットアップ**
   ```bash
   cd /Users/macmini-carp/Desktop/investment_scanner
   ./install_automation.sh
   ```

2. **あとは自動で動きます**
   - PCを起動しておくだけ
   - 12:35と15:35に自動実行
   - Mac Notesに自動送信
   - iPhoneで確認

3. **ログ確認（必要に応じて）**
   ```bash
   # 最新のログを確認
   tail -f logs/afternoon.log

   # エラーログを確認
   tail -f logs/afternoon_error.log
   ```

### 📝 手動確認（任意のタイミング）
```bash
# 今すぐスキャン実行
python3 main.py

# 今すぐ後場レポート生成
python3 main.py report afternoon
```

## 注意事項

- 株探（kabutan.jp）からデータを取得します
- 取得できる銘柄数は限られています
- 推奨銘柄は参考情報であり、投資判断は自己責任でお願いします
- Mac Notesへの送信にはmacOSが必要です
- **自動実行にはPCが起動している必要があります**（スリープ状態では実行されません）

## トラブルシューティング

### 自動実行が動かない
```bash
# サービスの状態を確認
launchctl list | grep investment

# 手動でテスト実行
python3 main.py report afternoon

# ログを確認
tail logs/afternoon_error.log
```

### Notes送信が失敗する
1. Notesアプリが起動しているか確認
2. iCloudアカウントにログインしているか確認
3. 手動で「投資レポート」フォルダを作成してみる

### 自動実行を停止したい
```bash
./uninstall_automation.sh
```

### 自動実行を再インストール
```bash
./uninstall_automation.sh
./install_automation.sh
```
