"""
CSV → data.json 轉換腳本
用法：將 data.csv 放在同一個資料夾，執行 python csv_to_json.py

支援的日期格式：
  - 西元：2024/01/02 或 2024-01-02
  - 民國：113/01/02（自動 +1911）

CSV 欄位順序不限，腳本會自動比對以下中英文欄位名稱：
  日期/date、開盤/open、最高/high、最低/low、收盤/close、成交量/volume、法人買賣超/inst
"""

import csv
import json
import re
import sys
from pathlib import Path

INPUT  = Path("data.csv")
OUTPUT = Path("data.json")


def parse_date(s: str) -> str:
    s = s.strip()
    parts = re.split(r"[/\-年月]", s.rstrip("日"))
    if len(parts) != 3:
        raise ValueError(f"無法解析日期：{s!r}")
    y, m, d = (int(p) for p in parts)
    if y < 1000:        # 民國年
        y += 1911
    return f"{y:04d}-{m:02d}-{d:02d}"


def parse_num(s: str) -> float:
    return float(s.replace(",", "").replace(" ", "").strip())


FIELD_MAP = {
    "date":   ["日期", "date"],
    "open":   ["開盤", "開盤價", "open"],
    "high":   ["最高", "最高價", "high"],
    "low":    ["最低", "最低價", "low"],
    "close":  ["收盤", "收盤價", "close"],
    "volume": ["成交量", "成交股數", "volume", "vol"],
    "inst":   ["法人買賣超", "外資買賣超", "三大法人", "inst"],
}


def find_col(headers: list[str], candidates: list[str]) -> str | None:
    for c in candidates:
        for h in headers:
            if c in h or h in c:
                return h
    return None


def main():
    if not INPUT.exists():
        print(f"找不到 {INPUT}，請將 CSV 檔命名為 data.csv 並放在同一資料夾")
        sys.exit(1)

    # 偵測編碼（台灣軟體常用 Big5）
    for enc in ("utf-8-sig", "big5", "cp950", "utf-8"):
        try:
            raw = INPUT.read_text(encoding=enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        print("無法偵測 CSV 編碼，請另存為 UTF-8")
        sys.exit(1)

    reader = csv.DictReader(raw.splitlines())
    headers = reader.fieldnames or []

    col = {k: find_col(headers, v) for k, v in FIELD_MAP.items()}

    missing = [k for k, v in col.items() if v is None and k != "inst"]
    if missing:
        print(f"找不到對應欄位：{missing}")
        print(f"CSV 實際欄位：{headers}")
        sys.exit(1)

    result = []
    for i, row in enumerate(reader, 1):
        try:
            record = {
                "date":   parse_date(row[col["date"]]),
                "open":   parse_num(row[col["open"]]),
                "high":   parse_num(row[col["high"]]),
                "low":    parse_num(row[col["low"]]),
                "close":  parse_num(row[col["close"]]),
                "volume": int(parse_num(row[col["volume"]])),
                "inst":   int(parse_num(row[col["inst"]])) if col["inst"] else 0,
            }
            result.append(record)
        except Exception as e:
            print(f"第 {i} 列跳過（{e}）：{dict(row)}")

    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"完成！共轉換 {len(result)} 筆 → {OUTPUT}")


if __name__ == "__main__":
    main()
