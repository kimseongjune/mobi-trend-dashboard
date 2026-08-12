"""
MOBI AI Trend Radar - 로컬 대시보드 (Streamlit)
실행: streamlit run dashboard/app.py
"""

import os
import sys
from datetime import timedelta

import pandas as pd
import streamlit as st

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Streamlit Community Cloud에 배포할 때는 .env 대신 앱 설정의 Secrets를 사용한다.
# Secrets에 ANTHROPIC_API_KEY를 등록해두면 아래에서 os.environ으로 옮겨서
# summarizer.py(os.getenv 사용)가 그대로 동작하도록 해준다.
try:
    for _key in ("ANTHROPIC_API_KEY", "GOOGLE_DRIVE_FOLDER_ID", "GOOGLE_SERVICE_ACCOUNT_FILE"):
        if _key in st.secrets and _key not in os.environ:
            os.environ[_key] = st.secrets[_key]
except FileNotFoundError:
    pass  # secrets.toml이 없는 로컬 실행(.env 사용) 환경에서는 그냥 넘어간다

from storage.db import get_all_items
from processing.summarizer import generate_weekly_summary

st.set_page_config(page_title="Mobidays AI/Adtech Trend Report", layout="wide")

CATEGORY_TABS = ["전체", "광고운영 자동화", "인플루언서 플랫폼", "AEO/GEO", "DSP/SSP", "AI/AX", "미분류"]


@st.cache_data(ttl=60)
def load_data():
    items = get_all_items()
    df = pd.DataFrame(items)
    if df.empty:
        return df
    df["published_at_dt"] = pd.to_datetime(df["published_at"], errors="coerce", utc=True)
    df["collected_at_dt"] = pd.to_datetime(df["collected_at"], errors="coerce", utc=True)
    return df


def get_week_range(offset: int, latest_date):
    latest_monday = latest_date - timedelta(days=latest_date.weekday())
    week_start = (latest_monday - timedelta(weeks=offset)).date()
    week_end = week_start + timedelta(days=6)
    return week_start, week_end


@st.dialog("상세 정보")
def show_detail(row):
    if row.get("image_url"):
        st.image(row["image_url"])
    st.markdown(f"**{row['title']}**")
    st.caption(f"{row['source']} · {row['category']} / {row['subcategory']}")
    st.write(row["content"] if row["content"] else "_본문 없음_")
    st.link_button("원문 바로가기", row["url"])


def render_cards(items_df, tab_key: str):
    """tab_key: 탭마다 다른 문자열을 넣어서 버튼 key 충돌을 방지한다."""
    if items_df.empty:
        st.info("해당 조건에 맞는 항목이 없습니다.")
        return

    cols_per_row = 4
    rows = [items_df.iloc[i:i + cols_per_row] for i in range(0, len(items_df), cols_per_row)]

    for row_idx, row_items in enumerate(rows):
        cols = st.columns(cols_per_row)
        for col_idx, (col, (_, item)) in enumerate(zip(cols, row_items.iterrows())):
            with col:
                with st.container(border=True):
                    if item.get("image_url"):
                        st.image(item["image_url"], use_container_width=True)
                    else:
                        st.markdown(
                            "<div style='height:110px; background:#f0f0f0; border-radius:8px; "
                            "display:flex; align-items:center; justify-content:center; color:#999;'>썸네일 없음</div>",
                            unsafe_allow_html=True,
                        )
                    st.caption(item["category"])
                    st.markdown(f"**{item['title'][:40]}**")
                    # tab_key + item id로 유일한 key 생성 (탭 간 충돌 방지)
                    button_key = f"detail_{tab_key}_{item['id']}"
                    if st.button("자세히 보기", key=button_key):
                        show_detail(item)


df = load_data()

st.markdown("## Mobidays  \n### AI/Adtech Trend Report")

if df.empty:
    st.warning("아직 수집된 데이터가 없습니다. `python main.py`를 먼저 실행해주세요.")
    st.stop()

# ---------- AI 주간 요약 ----------
if "week_offset" not in st.session_state:
    st.session_state.week_offset = 0

latest_date = df["published_at_dt"].max()
week_start, week_end = get_week_range(st.session_state.week_offset, latest_date)

week_df = df[
    (df["published_at_dt"].dt.date >= week_start) & (df["published_at_dt"].dt.date <= week_end)
]

with st.container(border=True):
    st.markdown(f"✨ **이번 주 AI 요약**  ·  {len(week_df)}건 수집")

    summary_result = generate_weekly_summary(week_start.isoformat(), week_end.isoformat())
    if summary_result["summary"]:
        st.write(summary_result["summary"])
    else:
        st.caption("해당 주간에 분류된 수집 항목이 없어 요약을 생성하지 않았습니다.")

    spacer, nav = st.columns([3, 1])
    with nav:
        n1, n2, n3 = st.columns([1, 2, 1])
        with n1:
            if st.button("◀", key="prev_week"):
                st.session_state.week_offset += 1
                st.rerun()
        with n2:
            st.markdown(
                f"<div style='text-align:center; font-size:13px; font-weight:500; padding-top:6px;'>"
                f"{week_start.strftime('%m월 %d일')} ~ {week_end.strftime('%m월 %d일')}</div>",
                unsafe_allow_html=True,
            )
        with n3:
            if st.button("▶", key="next_week", disabled=(st.session_state.week_offset == 0)):
                st.session_state.week_offset -= 1
                st.rerun()

st.divider()

# ---------- 검색 ----------
keyword = st.text_input("", placeholder="제목, 본문 내용으로 검색", label_visibility="collapsed")

search_df = df.copy()
if keyword:
    mask = (
        search_df["title"].str.contains(keyword, case=False, na=False)
        | search_df["content"].str.contains(keyword, case=False, na=False)
    )
    search_df = search_df[mask]

search_df = search_df.sort_values("collected_at_dt", ascending=False, na_position="last")

# ---------- 카테고리 탭 ----------
tabs = st.tabs(CATEGORY_TABS)

for tab, category in zip(tabs, CATEGORY_TABS):
    with tab:
        if category == "전체":
            tab_df = search_df
        else:
            tab_df = search_df[search_df["category"] == category]

        render_cards(tab_df, tab_key=category)