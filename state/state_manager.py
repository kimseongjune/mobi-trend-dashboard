"""
소스별 수집 상태 관리 모듈 (PRD 4.4절)
- 최초 실행: last_collected_at 없음 -> 최근 30일 컷오프
- 이후 실행: last_collected_at 이후만 -> 증분 수집
"""

import json
import os
from datetime import datetime, timedelta, timezone

STATE_FILE = os.path.join("state", "state.json")
BACKFILL_DAYS = 120


def _ensure_state_file():
    """state.json이 없으면 빈 상태로 새로 만든다."""
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    if not os.path.exists(STATE_FILE):
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump({}, f)


def load_state() -> dict:
    """전체 상태(모든 소스의 last_collected_at)를 불러온다."""
    _ensure_state_file()
    with open(STATE_FILE, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def save_state(state: dict):
    """전체 상태를 파일에 저장한다."""
    _ensure_state_file()
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def get_cutoff(source_name: str) -> datetime:
    """
    해당 소스의 컷오프 시각을 반환한다.
    - 이전 수집 기록이 없으면: 지금으로부터 30일 전 (초기 백필)
    - 있으면: 마지막 수집 시각 (증분 수집)
    반환값은 UTC 기준 datetime.
    """
    state = load_state()
    last_collected_str = state.get(source_name)

    if last_collected_str is None:
        cutoff = datetime.now(timezone.utc) - timedelta(days=BACKFILL_DAYS)
        print(f"  [상태] '{source_name}' 최초 수집 -> 최근 {BACKFILL_DAYS}일 백필")
        return cutoff

    cutoff = datetime.fromisoformat(last_collected_str)
    print(f"  [상태] '{source_name}' 증분 수집 -> {cutoff.isoformat()} 이후")
    return cutoff


def update_last_collected(source_name: str, when: datetime = None):
    """해당 소스의 마지막 수집 시각을 현재 시각(또는 지정 시각)으로 갱신한다."""
    state = load_state()
    when = when or datetime.now(timezone.utc)
    state[source_name] = when.isoformat()
    save_state(state)


def reset_source(source_name: str):
    """특정 소스의 상태를 삭제한다 (다음 실행 시 다시 30일 백필하도록 초기화)."""
    state = load_state()
    if source_name in state:
        del state[source_name]
        save_state(state)
        print(f"  [상태] '{source_name}' 상태 초기화 완료 (다음 실행 시 재백필)")


if __name__ == "__main__":
    # 단독 테스트
    print("=== 최초 조회 (기록 없음) ===")
    cutoff1 = get_cutoff("TestSource")
    print(f"컷오프: {cutoff1}")

    print("\n=== 수집 완료 기록 ===")
    update_last_collected("TestSource")

    print("\n=== 재조회 (증분) ===")
    cutoff2 = get_cutoff("TestSource")
    print(f"컷오프: {cutoff2}")

    print("\n=== 초기화 후 재조회 ===")
    reset_source("TestSource")
    cutoff3 = get_cutoff("TestSource")
    print(f"컷오프: {cutoff3}")