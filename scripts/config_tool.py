#!/usr/bin/env python3
"""設定檔工具。設定存在使用者家目錄 ~/.einvoice-issue-helper/config.json，不放在技能包資料夾裡。

用法：
  python3 config_tool.py show
  python3 config_tool.py init --seller-name "某某有限公司" --seller-ban 12345678 \
      [--account 12345678] [--password-hint "密碼管理員裡的「電子發票平台」"] \
      [--archive-dir "~/Documents/發票"] [--items "顧問服務費,講座服務費"] \
      [--record-note "開完在某某試算表加一列"] [--accountant-note "事務所自己上平台下載，不必另外寄"]

設定檔只記「密碼放在哪裡」的提示文字，不記密碼本身。
"""
import argparse, json, os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_invoice import ban_ok  # noqa: E402

DIR = Path.home() / ".einvoice-issue-helper"
CONFIG = DIR / "config.json"
SUSPECT = ("密碼是", "密碼為", "密碼：", "密碼:", "password=", "PIN：", "PIN:", "PIN 是", "PIN是")


def show():
    if not CONFIG.exists():
        print("NO_CONFIG：還沒有設定檔，請走第一次設定")
        return 1
    print(CONFIG.read_text("utf-8"))
    return 0


def init(a):
    if not ban_ok(a.seller_ban):
        print("賣方統編檢查碼不通過，請重新核對，沒有寫入")
        return 2
    hint = a.password_hint or ""
    if any(s in hint for s in SUSPECT):
        print("password-hint 看起來寫了密碼本身。這一欄只寫「密碼放在哪裡」，沒有寫入")
        return 2
    cfg = {
        "version": 1,
        "seller_name": a.seller_name,
        "seller_ban": a.seller_ban,
        "login_account": a.account or a.seller_ban,
        "password_hint": hint,
        "archive_dir": a.archive_dir or "",
        "common_items": [s.strip() for s in (a.items or "").split(",") if s.strip()],
        "record_note": a.record_note or "",
        "accountant_note": a.accountant_note or "",
    }
    DIR.mkdir(mode=0o700, exist_ok=True)
    os.chmod(DIR, 0o700)
    CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", "utf-8")
    os.chmod(CONFIG, 0o600)
    print(f"已寫入 {CONFIG}")
    print(CONFIG.read_text("utf-8"))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("show")
    p = sub.add_parser("init")
    p.add_argument("--seller-name", required=True)
    p.add_argument("--seller-ban", required=True)
    p.add_argument("--account")
    p.add_argument("--password-hint")
    p.add_argument("--archive-dir")
    p.add_argument("--items")
    p.add_argument("--record-note")
    p.add_argument("--accountant-note")
    a = ap.parse_args()
    return show() if a.cmd == "show" else init(a)


if __name__ == "__main__":
    sys.exit(main())
