#!/usr/bin/env python3
"""開立電子發票前的資料檢查：統編檢查碼、經濟部商工登記名稱比對、金額拆成銷售額與稅額、日期是不是今天。

用法：
  python3 check_invoice.py --ban 12345678 --name "某某股份有限公司" --total 8000 --rate 5 [--date 2027-01-15]
  python3 check_invoice.py --ban 12345678 --name "某某股份有限公司" --total 8000 --rate 5 --untaxed

--total 預設是含稅總金額；加 --untaxed 表示給的是未稅金額（稅外加）。
輸出一段 JSON，填表時拿來對平台算出的數字。只用 Python 標準函式庫。
統編檢查碼不通過時退出碼是 2。
"""
import argparse, datetime, json, sys, urllib.parse, urllib.request
from pathlib import Path

WEIGHTS = [1, 2, 1, 2, 1, 2, 4, 1]
CONFIG = Path.home() / ".einvoice-issue-helper" / "config.json"


def ban_ok(ban: str) -> bool:
    """財政部統編檢查碼規則（2023 年起改為可被 5 整除；第 7 碼為 7 時有兩種算法）。"""
    if len(ban) != 8 or not ban.isdigit():
        return False
    total = 0
    for d, w in zip(ban, WEIGHTS):
        p = int(d) * w
        total += p // 10 + p % 10
    if total % 5 == 0:
        return True
    return ban[6] == "7" and (total + 1) % 5 == 0


def gcis_lookup(ban: str):
    """經濟部商工登記公示資料（公司）。查不到再試商業登記。網路失敗回報錯誤，不擋流程。"""
    apis = [
        ("公司", "5F64D864-61CB-4D0D-8AD9-492047CC1EA6", "Company_Name", "Company_Status_Desc"),
        ("商業", "426D5542-5F05-43EB-83F9-F1300F14E1F1", "Business_Name", "Business_Current_Status_Desc"),
    ]
    for kind, api, name_key, status_key in apis:
        q = urllib.parse.quote(f"Business_Accounting_NO eq {ban}")
        url = f"https://data.gcis.nat.gov.tw/od/data/api/{api}?$format=json&$filter={q}&$skip=0&$top=1"
        try:
            with urllib.request.urlopen(url, timeout=15) as r:
                raw = r.read().decode("utf-8").strip()
            if not raw:
                continue
            data = json.loads(raw)
            if data:
                row = data[0]
                return {"類別": kind, "登記名稱": row.get(name_key), "狀態": row.get(status_key)}
        except Exception as e:
            return {"錯誤": f"{type(e).__name__}: {e}"}
    return {}


def split_tax(total: int, rate: float):
    """含稅總額 → 銷售額（未稅）＋營業稅額。銷售額四捨五入到元，稅額＝總額－銷售額，兩者相加一定等於總額。"""
    if rate == 0:
        return total, 0
    sales = int((total / (1 + rate / 100)) + 0.5)
    return sales, total - sales


def add_tax(sales: int, rate: float):
    """未稅金額 → 營業稅額（四捨五入到元）與含稅總額。"""
    tax = int(sales * rate / 100 + 0.5)
    return tax, sales + tax


def seller_ban():
    try:
        return json.loads(CONFIG.read_text("utf-8")).get("seller_ban")
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ban", required=True, help="買方統一編號")
    ap.add_argument("--name", required=True, help="買方抬頭")
    ap.add_argument("--total", required=True, type=int, help="金額（元）。預設視為含稅總額")
    ap.add_argument("--rate", required=True, type=float, help="營業稅率百分比，例如 5")
    ap.add_argument("--untaxed", action="store_true", help="--total 是未稅金額（稅外加）")
    ap.add_argument("--date", help="使用者指定的發票日期 YYYY-MM-DD")
    a = ap.parse_args()

    ok = ban_ok(a.ban)
    out = {"買方統編": a.ban, "統編檢查碼": "通過" if ok else "不通過，統編可能打錯一碼，請停下來重新核對"}
    if ok and a.ban == seller_ban():
        out["提醒"] = "買方統編和設定檔裡的賣方統編相同，請確認沒有填反"
    reg = gcis_lookup(a.ban)
    out["商工登記"] = reg or "查無資料（行號、機關、學校、協會常查不到，請使用者確認抬頭）"
    if isinstance(reg, dict) and reg.get("登記名稱"):
        same = reg["登記名稱"].replace(" ", "") == a.name.replace(" ", "")
        out["抬頭比對"] = "一致" if same else f"不一致：使用者給「{a.name}」，登記是「{reg['登記名稱']}」，請並列給使用者選"
    if a.untaxed:
        sales = a.total
        tax, gross = add_tax(sales, a.rate)
        out["金額類型"] = "未稅（稅外加）"
    else:
        gross = a.total
        sales, tax = split_tax(gross, a.rate)
        out["金額類型"] = "含稅"
    out["稅率"] = f"{a.rate:g}%"
    out["銷售額（未稅）"] = sales
    out["營業稅額"] = tax
    out["含稅總額"] = gross
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).date()
    out["今天（台北）"] = today.isoformat()
    if a.date:
        out["日期檢查"] = "是今天，可以開" if a.date == today.isoformat() else \
            f"使用者指定 {a.date}，但平台規定發票日期就是開立當日（今天 {today.isoformat()}），要先問使用者"
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
