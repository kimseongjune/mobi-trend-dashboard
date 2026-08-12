"""
SQLite 저장 모듈 (PRD 5절 데이터 스키마 기준)
"""

import hashlib
import os
import sqlite3
from datetime import datetime, timezone

DB_PATH = os.path.join("data", "mobi_trend.db")


def generate_id(url: str) -> str:
    """URL 기반으로 고유 해시 ID를 생성한다. 같은 URL은 항상 같은 ID가 나온다."""
    return hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]


def get_connection() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """테이블이 없으면 생성한다. (PRD 5절 스키마 반영)"""
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS trend_items (
            id TEXT PRIMARY KEY,
            category TEXT,
            subcategory TEXT,
            source TEXT,
            title TEXT,
            content TEXT,
            url TEXT UNIQUE,
            published_at TEXT,
            collected_at TEXT,
            features_summary TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS daily_summaries (
            summary_date TEXT PRIMARY KEY,
            summary_text TEXT,
            item_count INTEGER,
            generated_at TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS weekly_summaries (
            week_start TEXT PRIMARY KEY,
            summary_text TEXT,
            item_count INTEGER,
            generated_at TEXT
        )
    """)
    conn.commit()
    conn.close()
    print(f"[DB] 초기화 완료 -> {DB_PATH}")


def insert_items(items: list[dict]) -> dict:
    """
    분류된 item 리스트를 DB에 저장한다.
    같은 URL(같은 id)이 이미 있으면 건너뛴다 (중복 방지).
    반환값: {"inserted": N, "skipped": N}
    """
    conn = get_connection()
    inserted = 0
    skipped = 0

    for item in items:
        item_id = generate_id(item["url"])
        collected_at = datetime.now(timezone.utc).isoformat()

        try:
            conn.execute("""
                INSERT INTO trend_items
                (id, category, subcategory, source, title, content, url,
                 published_at, collected_at, features_summary)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                item_id,
                item.get("category", "미분류"),
                item.get("subcategory", "-"),
                item.get("source", ""),
                item.get("title", ""),
                item.get("content", ""),
                item.get("url", ""),
                item.get("published_at", ""),
                collected_at,
                item.get("features_summary", ""),
            ))
            inserted += 1
        except sqlite3.IntegrityError:
            skipped += 1

    conn.commit()
    conn.close()

    print(f"[DB] 저장 완료 - 신규 {inserted}건, 중복 스킵 {skipped}건")
    return {"inserted": inserted, "skipped": skipped}


def get_all_items(category: str = None) -> list[dict]:
    """저장된 전체 항목을 조회한다. category를 지정하면 해당 카테고리만 필터링."""
    conn = get_connection()
    if category:
        rows = conn.execute(
            "SELECT * FROM trend_items WHERE category = ? ORDER BY published_at DESC",
            (category,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM trend_items ORDER BY published_at DESC"
        ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_category_counts() -> dict:
    """카테고리별 건수를 반환한다."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT category, COUNT(*) as cnt FROM trend_items GROUP BY category ORDER BY cnt DESC"
    ).fetchall()
    conn.close()
    return {row["category"]: row["cnt"] for row in rows}


def get_items_by_collected_date(target_date: str) -> list[dict]:
    """collected_at의 날짜 부분이 target_date(YYYY-MM-DD)와 일치하는 항목을 조회한다."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT * FROM trend_items
        WHERE substr(collected_at, 1, 10) = ?
        ORDER BY category
    """, (target_date,)).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def save_daily_summary(target_date: str, summary_text: str, item_count: int):
    """일별 요약을 저장한다 (이미 있으면 덮어쓴다)."""
    conn = get_connection()
    conn.execute("""
        INSERT INTO daily_summaries (summary_date, summary_text, item_count, generated_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(summary_date) DO UPDATE SET
            summary_text = excluded.summary_text,
            item_count = excluded.item_count,
            generated_at = excluded.generated_at
    """, (target_date, summary_text, item_count, datetime.now(timezone.utc).isoformat()))
    conn.commit()
    conn.close()
    print(f"[DB] {target_date} 일별 요약 저장 완료")


def get_latest_summary() -> dict | None:
    """가장 최근 날짜의 일별 요약을 조회한다."""
    conn = get_connection()
    row = conn.execute("""
        SELECT * FROM daily_summaries ORDER BY summary_date DESC LIMIT 1
    """).fetchone()
    conn.close()
    return dict(row) if row else None


def get_items_by_published_range(start_date: str, end_date: str) -> list[dict]:
    """published_at이 start_date~end_date(YYYY-MM-DD, 포함) 범위인 항목을 조회한다."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT * FROM trend_items
        WHERE substr(published_at, 1, 10) BETWEEN ? AND ?
        ORDER BY published_at DESC
    """, (start_date, end_date)).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def save_weekly_summary(week_start: str, summary_text: str, item_count: int):
    """주간 요약을 저장한다 (week_start=해당 주 월요일 날짜, 이미 있으면 덮어쓴다)."""
    conn = get_connection()
    conn.execute("""
        INSERT INTO weekly_summaries (week_start, summary_text, item_count, generated_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(week_start) DO UPDATE SET
            summary_text = excluded.summary_text,
            item_count = excluded.item_count,
            generated_at = excluded.generated_at
    """, (week_start, summary_text, item_count, datetime.now(timezone.utc).isoformat()))
    conn.commit()
    conn.close()


def get_weekly_summary(week_start: str) -> dict | None:
    """저장된 주간 요약을 조회한다. 없으면 None."""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM weekly_summaries WHERE week_start = ?", (week_start,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


if __name__ == "__main__":
    init_db()

    test_items = [
        {
            "category": "DSP",
            "subcategory": "-",
            "source": "TestSource",
            "title": "테스트 기사 1",
            "content": "테스트 본문입니다.",
            "url": "https://example.com/test-1",
            "published_at": "2026-07-31T00:00:00+00:00",
            "features_summary": "",
        },
    ]
    result = insert_items(test_items)
    print(f"결과: {result}")