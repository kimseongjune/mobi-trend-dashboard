"""
전일 수집 콘텐츠 종합 요약 모듈 (Anthropic API 사용)
"""

import os
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from anthropic import Anthropic

from storage.db import get_items_by_collected_date, save_daily_summary

load_dotenv()

client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
MODEL = "claude-sonnet-4-6"


def build_prompt(items: list[dict]) -> str:
    """카테고리별로 그룹핑해서 요약 요청 프롬프트를 만든다."""
    by_category = {}
    for item in items:
        by_category.setdefault(item["category"], []).append(item)

    lines = []
    for category, cat_items in by_category.items():
        lines.append(f"\n## {category} ({len(cat_items)}건)")
        for item in cat_items:
            lines.append(f"- [{item['source']}] {item['title']}: {item['content'][:200]}")

    articles_text = "\n".join(lines)

    prompt = f"""아래는 애드테크/마테크 업계에서 하루 동안 수집된 뉴스 기사 목록입니다.
모비데이즈 애드테크 기획자가 빠르게 읽고 트렌드를 파악할 수 있도록,
카테고리별로 핵심 내용을 3~5줄로 종합 요약해주세요.

- 개별 기사를 나열하지 말고, 카테고리 안에서 공통된 흐름이나 눈에 띄는 시사점을 종합해서 서술
- 사실 위주로, 과장 없이
- 마크다운 헤더(##)로 카테고리 구분
- 해당 카테고리에 뉴스가 없으면 언급하지 않음

{articles_text}
"""
    return prompt


def generate_daily_summary(target_date: str = None) -> dict:
    """
    target_date(YYYY-MM-DD)에 수집된 항목들을 종합 요약한다.
    target_date를 지정하지 않으면 '어제' 날짜를 기준으로 한다.
    """
    if target_date is None:
        target_date = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")

    items = get_items_by_collected_date(target_date)

    # 미분류는 요약 대상에서 제외 (PRD 목적상 솔루션/트렌드 기사만 의미 있음)
    items = [i for i in items if i["category"] != "미분류"]

    if not items:
        print(f"[요약] {target_date} 날짜에 분류된 수집 항목이 없어 요약을 생성하지 않습니다.")
        return {"date": target_date, "summary": None, "item_count": 0}

    print(f"[요약] {target_date} 수집 항목 {len(items)}건으로 요약 생성 중...")

    prompt = build_prompt(items)
    response = client.messages.create(
        model=MODEL,
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}],
    )
    summary_text = response.content[0].text

    save_daily_summary(target_date, summary_text, len(items))

    print(f"[요약] 생성 완료 ({len(items)}건 기반)")
    return {"date": target_date, "summary": summary_text, "item_count": len(items)}

from storage.db import (
    get_items_by_published_range,
    save_weekly_summary,
    get_weekly_summary,
)


def build_weekly_prompt(items: list[dict]) -> str:
    by_category = {}
    for item in items:
        by_category.setdefault(item["category"], []).append(item)

    lines = []
    for category, cat_items in by_category.items():
        if category == "미분류":
            continue
        lines.append(f"\n## {category} ({len(cat_items)}건)")
        for item in cat_items:
            lines.append(f"- [{item['source']}] {item['title']}: {item['content'][:200]}")

    articles_text = "\n".join(lines)

    return f"""아래는 애드테크/마테크 업계에서 한 주간 수집된 뉴스 기사 목록입니다.
모비데이즈 애드테크 기획자가 대시보드에서 빠르게 읽고 트렌드를 파악할 수 있도록,
전체를 3~5줄로 종합 요약해주세요 (카테고리 구분 없이 하나의 문단).

- 개별 기사를 나열하지 말고, 이번 주 전체에서 눈에 띄는 흐름과 시사점을 종합
- 사실 위주로, 과장 없이
- 헤더나 마크다운 서식 없이 순수 문단 형태로 작성

{articles_text}
"""


def generate_weekly_summary(week_start: str, week_end: str, force_regenerate: bool = False) -> dict:
    """
    week_start~week_end(YYYY-MM-DD) 기간의 항목을 종합 요약한다.
    이미 저장된 요약이 있으면 재생성하지 않고 그걸 반환한다 (force_regenerate=True면 재생성).
    """
    if not force_regenerate:
        cached = get_weekly_summary(week_start)
        if cached:
            return {
                "week_start": week_start,
                "summary": cached["summary_text"],
                "item_count": cached["item_count"],
                "cached": True,
            }

    items = get_items_by_published_range(week_start, week_end)
    items = [i for i in items if i["category"] != "미분류"]

    if not items:
        return {"week_start": week_start, "summary": None, "item_count": 0, "cached": False}

    prompt = build_weekly_prompt(items)
    response = client.messages.create(
        model=MODEL,
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}],
    )
    summary_text = response.content[0].text

    save_weekly_summary(week_start, summary_text, len(items))

    return {
        "week_start": week_start,
        "summary": summary_text,
        "item_count": len(items),
        "cached": False,
    }

if __name__ == "__main__":
    result = generate_daily_summary()
    if result["summary"]:
        print("\n" + "=" * 60)
        print(result["summary"])