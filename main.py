"""
MOBI AI Trend Radar - 메인 파이프라인
크롤링 -> 분류 -> DB 저장 -> JSON/CSV 백업 -> Google Drive 업로드
"""

from collections import Counter

from crawlers.rss_crawler import main as crawl_all
from processing.classifier import classify
from storage.db import init_db, insert_items, get_category_counts
from storage.exporter import export_to_json, export_to_csv
from storage.gdrive_uploader import upload_file


def run_pipeline():
    print("=" * 60)
    print("1단계: RSS 크롤링")
    print("=" * 60)
    raw_items = crawl_all()

    if not raw_items:
        print("\n신규 수집 항목이 없습니다. (증분 수집 - 새 기사 없음)")
    else:
        print("\n" + "=" * 60)
        print("2단계: 카테고리 분류")
        print("=" * 60)
        classified_items = [classify(item) for item in raw_items]

        category_counts = Counter(item["category"] for item in classified_items)
        print("\n[이번 수집 분류 결과]")
        for category, count in category_counts.most_common():
            print(f"  - {category}: {count}건")

        print("\n" + "=" * 60)
        print("3단계: DB 저장")
        print("=" * 60)
        init_db()
        insert_items(classified_items)

    print("\n" + "=" * 60)
    print("4단계: JSON/CSV 백업")
    print("=" * 60)
    json_path = export_to_json()
    csv_path = export_to_csv()

    print("\n" + "=" * 60)
    print("5단계: Google Drive 업로드")
    print("=" * 60)
    try:
        upload_file(json_path)
        upload_file(csv_path)
    except Exception as e:
        print(f"[에러] Drive 업로드 실패: {e}")

    print("\n" + "=" * 60)
    print("전체 파이프라인 완료")
    print("=" * 60)
    print("\n[DB 전체 카테고리별 누적 건수]")
    for category, count in get_category_counts().items():
        print(f"  - {category}: {count}건")


if __name__ == "__main__":
    run_pipeline()