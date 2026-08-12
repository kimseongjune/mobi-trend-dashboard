"""
SQLite -> JSON/CSV 백업 파일 생성 모듈
"""

import csv
import json
import os
from datetime import datetime, timezone

from storage.db import get_all_items

BACKUP_DIR = "data"


def export_to_json(filename: str = "trend_data.json") -> str:
    """전체 DB 데이터를 JSON 파일로 백업한다."""
    items = get_all_items()
    path = os.path.join(BACKUP_DIR, filename)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

    print(f"[백업] JSON 생성 완료 -> {path} ({len(items)}건)")
    return path


def export_to_csv(filename: str = "trend_data.csv") -> str:
    """전체 DB 데이터를 CSV 파일로 백업한다."""
    items = get_all_items()
    path = os.path.join(BACKUP_DIR, filename)

    if not items:
        print("[백업] 데이터가 없어 CSV 생성을 건너뜁니다.")
        return path

    fieldnames = list(items[0].keys())
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(items)

    print(f"[백업] CSV 생성 완료 -> {path} ({len(items)}건)")
    return path


if __name__ == "__main__":
    json_path = export_to_json()
    csv_path = export_to_csv()