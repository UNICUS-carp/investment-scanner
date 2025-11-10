#!/bin/bash
# 投資スキャナー自動実行のインストール

echo "=================================================="
echo "投資スキャナー自動実行 インストール"
echo "=================================================="
echo ""

# 作業ディレクトリ
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
LAUNCH_AGENTS_DIR="$HOME/Library/LaunchAgents"

# Python3のパスを検出
PYTHON3_PATH=$(which python3)
if [ -z "$PYTHON3_PATH" ]; then
    echo "❌ エラー: python3が見つかりません"
    exit 1
fi

echo "🐍 Python3パス: $PYTHON3_PATH"
echo ""

# plistファイルのPython3パスを更新
sed -i '' "s|<string>/usr/local/bin/python3</string>|<string>$PYTHON3_PATH</string>|g" "$SCRIPT_DIR/com.investment.scanner.morning.plist"
sed -i '' "s|<string>/opt/anaconda3/bin/python3</string>|<string>$PYTHON3_PATH</string>|g" "$SCRIPT_DIR/com.investment.scanner.morning.plist"

sed -i '' "s|<string>/usr/local/bin/python3</string>|<string>$PYTHON3_PATH</string>|g" "$SCRIPT_DIR/com.investment.scanner.afternoon.plist"
sed -i '' "s|<string>/opt/anaconda3/bin/python3</string>|<string>$PYTHON3_PATH</string>|g" "$SCRIPT_DIR/com.investment.scanner.afternoon.plist"

# LaunchAgentsディレクトリが存在しない場合は作成
mkdir -p "$LAUNCH_AGENTS_DIR"

# logsディレクトリを作成
mkdir -p "$SCRIPT_DIR/logs"

echo "📁 インストール場所: $LAUNCH_AGENTS_DIR"
echo ""

# 前場レポート
echo "1️⃣  前場終了後レポート（毎日12:35）をインストール中..."
cp "$SCRIPT_DIR/com.investment.scanner.morning.plist" "$LAUNCH_AGENTS_DIR/"
launchctl unload "$LAUNCH_AGENTS_DIR/com.investment.scanner.morning.plist" 2>/dev/null
launchctl load "$LAUNCH_AGENTS_DIR/com.investment.scanner.morning.plist"

if [ $? -eq 0 ]; then
    echo "   ✅ 前場レポート: インストール成功"
else
    echo "   ❌ 前場レポート: インストール失敗"
fi

echo ""

# 後場レポート
echo "2️⃣  後場終了後レポート（毎日15:35）をインストール中..."
cp "$SCRIPT_DIR/com.investment.scanner.afternoon.plist" "$LAUNCH_AGENTS_DIR/"
launchctl unload "$LAUNCH_AGENTS_DIR/com.investment.scanner.afternoon.plist" 2>/dev/null
launchctl load "$LAUNCH_AGENTS_DIR/com.investment.scanner.afternoon.plist"

if [ $? -eq 0 ]; then
    echo "   ✅ 後場レポート: インストール成功"
else
    echo "   ❌ 後場レポート: インストール失敗"
fi

echo ""
echo "=================================================="
echo "✅ インストール完了"
echo "=================================================="
echo ""
echo "📋 設定内容:"
echo "   - 前場終了後: 毎日 12:35 に自動実行"
echo "   - 後場終了後: 毎日 15:35 に自動実行"
echo "   - PC起動中のみ実行されます"
echo "   - Mac再起動後も自動で有効になります"
echo ""
echo "📂 ログ保存先:"
echo "   $SCRIPT_DIR/logs/"
echo ""
echo "📱 レポート配信先:"
echo "   Mac Notes アプリ →「投資レポート」フォルダ"
echo ""
echo "🔍 動作確認:"
echo "   launchctl list | grep investment"
echo ""
echo "🗑️  アンインストール:"
echo "   ./uninstall_automation.sh"
echo ""
