#!/bin/bash
# 投資スキャナー自動実行のアンインストール

echo "=================================================="
echo "投資スキャナー自動実行 アンインストール"
echo "=================================================="
echo ""

LAUNCH_AGENTS_DIR="$HOME/Library/LaunchAgents"

# 前場レポート
echo "1️⃣  前場終了後レポートを停止中..."
launchctl unload "$LAUNCH_AGENTS_DIR/com.investment.scanner.morning.plist" 2>/dev/null
rm -f "$LAUNCH_AGENTS_DIR/com.investment.scanner.morning.plist"

if [ $? -eq 0 ]; then
    echo "   ✅ 前場レポート: 停止・削除完了"
else
    echo "   ⚠️  前場レポート: すでに停止済み"
fi

echo ""

# 後場レポート
echo "2️⃣  後場終了後レポートを停止中..."
launchctl unload "$LAUNCH_AGENTS_DIR/com.investment.scanner.afternoon.plist" 2>/dev/null
rm -f "$LAUNCH_AGENTS_DIR/com.investment.scanner.afternoon.plist"

if [ $? -eq 0 ]; then
    echo "   ✅ 後場レポート: 停止・削除完了"
else
    echo "   ⚠️  後場レポート: すでに停止済み"
fi

echo ""
echo "=================================================="
echo "✅ アンインストール完了"
echo "=================================================="
echo ""
echo "📋 自動実行が完全に停止されました"
echo ""
echo "♻️  再インストール:"
echo "   ./install_automation.sh"
echo ""
