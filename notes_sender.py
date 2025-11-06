#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mac Notesへのレポート送信
- AppleScriptを使用してNotesアプリに送信
- iCloud同期でiPhoneにも通知
"""

import subprocess
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class NotesSender:
    """Mac Notesへの送信"""

    def __init__(self, folder_name: str = "投資レポート"):
        self.folder_name = folder_name

    def send_to_notes(self, title: str, content: str) -> bool:
        """Notesにレポートを送信"""
        try:
            # AppleScriptで新規ノートを作成
            applescript = f'''
            tell application "Notes"
                tell account "iCloud"
                    -- フォルダがなければ作成
                    if not (exists folder "{self.folder_name}") then
                        make new folder with properties {{name:"{self.folder_name}"}}
                    end if

                    -- 新規ノート作成
                    tell folder "{self.folder_name}"
                        make new note with properties {{name:"{title}", body:"{content}"}}
                    end tell
                end tell
            end tell
            '''

            # AppleScript実行
            result = subprocess.run(
                ['osascript', '-e', applescript],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                logger.info(f"Notesに送信成功: {title}")
                return True
            else:
                logger.error(f"Notes送信エラー: {result.stderr}")
                return False

        except subprocess.TimeoutExpired:
            logger.error("Notes送信タイムアウト")
            return False
        except Exception as e:
            logger.error(f"Notes送信エラー: {e}")
            return False

    def send_report(self, report: str, session_type: str) -> bool:
        """レポートをNotesに送信"""
        now = datetime.now()

        session_names = {
            'morning_close': '前場終了後',
            'afternoon_close': '後場終了後'
        }
        session_name = session_names.get(session_type, session_type)

        title = f"投資スキャン {session_name} - {now.strftime('%Y/%m/%d')}"

        # 改行をHTMLの<br>に変換（Notesの本文用）
        content_html = report.replace('\n', '<br>')

        return self.send_to_notes(title, content_html)

    def test_connection(self) -> bool:
        """Notes接続テスト"""
        try:
            test_script = '''
            tell application "Notes"
                return name of account 1
            end tell
            '''

            result = subprocess.run(
                ['osascript', '-e', test_script],
                capture_output=True,
                text=True,
                timeout=5
            )

            if result.returncode == 0:
                logger.info(f"Notes接続OK: {result.stdout.strip()}")
                return True
            else:
                logger.error(f"Notes接続エラー: {result.stderr}")
                return False

        except Exception as e:
            logger.error(f"Notes接続テストエラー: {e}")
            return False
