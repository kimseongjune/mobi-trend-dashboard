"""
RSS 기반 뉴스/미디어 크롤러
3단계: state_manager 연결 - 최초 30일 백필 / 이후 증분 수집
"""

import time
import random
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import feedparser
from bs4 import BeautifulSoup
import requests

from state.state_manager import get_cutoff, update_last_collected

SOURCES = [
    {"name": "AdExchanger", "rss_url": "https://www.adexchanger.com/feed"},
    {"name": "Digiday", "rss_url": "https://digiday.com/feed"},
    {"name": "Search Engine Land", "rss_url": "https://searchengineland.com/feed"},
    {"name": "MarTech.org", "rss_url": "https://martech.org/feed"},
    {"name": "Marketing Dive", "rss_url": "https://www.marketingdive.com/feeds/news"},
    {"name": "AdWeek", "rss_url": "https://www.adweek.com/feed"},
    {"name": "바이라인네트워크(AI)", "rss_url": "https://byline.network/category/article/ai/feed/"},
]

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0 Safari/537.36 Edg/119.0",
]


def get_headers() -> dict:
    return {"User-Agent": random.choice(USER_AGENTS)}


def fetch_feed(rss_url: str, max_retries: int = 2):
    last_error = None
    for attempt in range(max_retries + 1):
        try:
            response = requests.get(rss_url, headers=get_headers(), timeout=10)
            response.raise_for_status()
            return feedparser.parse(response.content)
        except Exception as e:
            last_error = e
            if attempt < max_retries:
                wait = 2 + attempt * 2
                print(f"  ↳ 재시도 대기 {wait}초... (에러: {e})")
                time.sleep(wait)
    raise last_error


def clean_html(raw_html: str) -> str:
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    return soup.get_text(separator=" ", strip=True)


def parse_published_at(entry) -> datetime | None:
    """RSS entry의 발행일을 datetime(UTC)으로 변환한다. 파싱 실패 시 None."""
    raw = entry.get("published") or entry.get("updated")
    if not raw:
        return None
    try:
        dt = parsedate_to_datetime(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def crawl_source(source: dict) -> list[dict]:
    """소스 1개를 크롤링하고, 컷오프 이후 항목만 남겨서 반환한다."""
    print(f"[크롤링 시작] {source['name']}")

    cutoff = get_cutoff(source["name"])
    feed = fetch_feed(source["rss_url"])

    items = []
    skipped_old = 0
    skipped_no_date = 0

    for entry in feed.entries:
        published_at = parse_published_at(entry)

        if published_at is None:
            # 발행일 파싱 실패 -> PRD 4.4절: 수집 시점 기준으로 보정, 일단 포함
            skipped_no_date += 1
            published_at_str = ""
        else:
            if published_at <= cutoff:
                skipped_old += 1
                continue
            published_at_str = published_at.isoformat()

        item = {
            "source": source["name"],
            "title": entry.get("title", ""),
            "url": entry.get("link", ""),
            "published_at": published_at_str,
            "content": clean_html(entry.get("summary", "")),
        }
        items.append(item)

    print(f"[크롤링 완료] {source['name']} - 신규 {len(items)}건 "
          f"(컷오프 이전 제외 {skipped_old}건, 날짜 파싱 실패 {skipped_no_date}건)")

    # 수집 완료 -> 상태 갱신 (다음 실행부터는 이번 수집 시각 이후만 가져옴)
    update_last_collected(source["name"])

    return items


def main():
    all_items = []
    for source in SOURCES:
        try:
            items = crawl_source(source)
            all_items.extend(items)
        except Exception as e:
            print(f"[에러] {source['name']} 수집 실패: {e}")

        time.sleep(random.uniform(1, 3))

    print(f"\n총 {len(all_items)}건 수집 완료\n")

    from collections import Counter
    counts = Counter(item["source"] for item in all_items)
    for source_name, count in counts.items():
        print(f"  - {source_name}: {count}건")

    return all_items


if __name__ == "__main__":
    main()