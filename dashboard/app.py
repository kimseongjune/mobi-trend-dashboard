"""
MOBI AI Trend Radar - 대시보드 (Streamlit)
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

st.set_page_config(page_title="Mobidays AI/Adtech Trend Report", page_icon="📡", layout="wide")

CATEGORIES = ["광고운영 자동화", "인플루언서 플랫폼", "AEO/GEO", "DSP/SSP", "AI/AX", "미분류"]

# 카테고리별 색상은 매번 다르게 배정되지 않도록 고정 순서로 지정한다 (st.badge 지원 색상 중에서 선택).
CATEGORY_COLORS = {
    "광고운영 자동화": "blue",
    "인플루언서 플랫폼": "orange",
    "AEO/GEO": "green",
    "DSP/SSP": "violet",
    "AI/AX": "red",
    "미분류": "gray",
}

CUSTOM_CSS = """
<style>
/* 카드 hover 시 살짝 떠오르는 느낌 (Streamlit의 container(key=...) 훅을 이용) */
div[class*="st-key-card-"] {
    transition: transform .15s ease, box-shadow .15s ease, border-color .15s ease;
    border-radius: 12px;
}
div[class*="st-key-card-"]:hover {
    transform: translateY(-3px);
    box-shadow: 0 10px 24px rgba(0,0,0,0.12);
    border-color: #2a78d6;
}
/* 썸네일 라운딩 */
div[class*="st-key-card-"] [data-testid="stImage"] img {
    border-radius: 10px;
}
.thumb-placeholder {
    height: 130px;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 13px;
}
@media (prefers-color-scheme: light) {
    .thumb-placeholder { background: #f0efec; color: #898781; }
}
@media (prefers-color-scheme: dark) {
    .thumb-placeholder { background: #2c2c2a; color: #898781; }
}
.trend-header-caption { color: #898781; font-size: 13px; text-align: right; padding-top: 18px; }
</style>
"""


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


def format_relative_time(dt) -> str:
    """절대 시각 대신 '3시간 전' 같은 상대 시간으로 보여준다."""
    if dt is None or pd.isna(dt):
        return ""
    now = pd.Timestamp.now(tz="UTC")
    seconds = (now - dt).total_seconds()
    if seconds < 0:
        seconds = 0
    if seconds < 3600:
        return f"{max(int(seconds // 60), 1)}분 전"
    if seconds < 86400:
        return f"{int(seconds // 3600)}시간 전"
    if seconds < 86400 * 7:
        return f"{int(seconds // 86400)}일 전"
    return dt.strftime("%Y.%m.%d")


@st.dialog("상세 정보")
def show_detail(row):
    if row.get("image_url"):
        st.image(row["image_url"])
    st.markdown(f"**{row['title']}**")
    st.caption(f"{row['source']} · {row['category']} / {row['subcategory']}")
    st.write(row["content"] if row["content"] else "_본문 없음_")
    st.link_button("원문 바로가기", row["url"])


def render_cards(items_df, tab_key: str):
    """tab_key: 렌더링 컨텍스트별로 다른 문자열을 넣어서 위젯 key 충돌을 방지한다."""
    if items_df.empty:
        st.info("해당 조건에 맞는 항목이 없습니다.")
        return

    cols_per_row = 4
    rows = [items_df.iloc[i:i + cols_per_row] for i in range(0, len(items_df), cols_per_row)]

    for row_items in rows:
        cols = st.columns(cols_per_row)
        for col, (_, item) in zip(cols, row_items.iterrows()):
            with col:
                with st.container(border=True, key=f"card-{tab_key}-{item['id']}"):
                    if item.get("image_url"):
                        st.image(item["image_url"], use_container_width=True)
                    else:
                        st.markdown(
                            "<div class='thumb-placeholder'>썸네일 없음</div>",
                            unsafe_allow_html=True,
                        )

                    badge_col, time_col = st.columns([2, 1])
                    with badge_col:
                        st.badge(item["category"], color=CATEGORY_COLORS.get(item["category"], "gray"))
                    with time_col:
                        st.caption(format_relative_time(item.get("collected_at_dt")))

                    st.markdown(f"**{item['title'][:40]}**")
                    st.caption(item.get("source", "") or "")

                    button_key = f"detail_{tab_key}_{item['id']}"
                    if st.button("자세히 보기", key=button_key, use_container_width=True):
                        show_detail(item)


st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

df = load_data()

header_l, header_r = st.columns([3, 1])
with header_l:
    st.markdown("## 📡 Mobidays  \n### AI/Adtech Trend Report")
with header_r:
    if not df.empty and df["collected_at_dt"].notna().any():
        st.markdown(
            f"<div class='trend-header-caption'>마지막 수집 · {format_relative_time(df['collected_at_dt'].max())}</div>",
            unsafe_allow_html=True,
        )

if df.empty:
    st.warning("아직 수집된 데이터가 없습니다. `python main.py`를 먼저 실행해주세요.")
    st.stop()

latest_date = df["published_at_dt"].max()

# ---------- 요약 지표 (KPI) ----------
this_week_start, this_week_end = get_week_range(0, latest_date)
prev_week_start, prev_week_end = get_week_range(1, latest_date)

this_week_df = df[
    (df["published_at_dt"].dt.date >= this_week_start) & (df["published_at_dt"].dt.date <= this_week_end)
]
prev_week_df = df[
    (df["published_at_dt"].dt.date >= prev_week_start) & (df["published_at_dt"].dt.date <= prev_week_end)
]

today_ref = df["collected_at_dt"].max().date() if df["collected_at_dt"].notna().any() else None
today_count = int((df["collected_at_dt"].dt.date == today_ref).sum()) if today_ref else 0

cat_counts_this_week = this_week_df[this_week_df["category"] != "미분류"]["category"].value_counts()
top_category = cat_counts_this_week.index[0] if len(cat_counts_this_week) else "-"
top_category_count = int(cat_counts_this_week.iloc[0]) if len(cat_counts_this_week) else 0

sparkline_values = []
if today_ref:
    window_start = today_ref - timedelta(days=13)
    daily = df[df["collected_at_dt"].dt.date >= window_start].groupby(df["collected_at_dt"].dt.date).size()
    idx = pd.date_range(window_start, today_ref, freq="D").date
    sparkline_values = daily.reindex(idx, fill_value=0).tolist()

k1, k2, k3, k4 = st.columns(4)
with k1:
    st.metric(
        "총 수집",
        f"{len(df):,}건",
        chart_data=sparkline_values if sparkline_values else None,
        chart_type="area",
        help="최근 14일 수집 추이",
    )
with k2:
    week_delta = len(this_week_df) - len(prev_week_df)
    st.metric("이번 주 신규", f"{len(this_week_df):,}건", delta=f"{week_delta:+d}건 (전주 대비)")
with k3:
    st.metric("오늘 신규", f"{today_count:,}건")
with k4:
    st.metric(
        "이번 주 최다 카테고리",
        top_category,
        delta=f"{top_category_count}건" if top_category != "-" else None,
        delta_color="off",
        help="미분류 제외",
    )

st.write("")

# ---------- AI 주간 요약 ----------
if "week_offset" not in st.session_state:
    st.session_state.week_offset = 0

week_start, week_end = get_week_range(st.session_state.week_offset, latest_date)

week_df = df[
    (df["published_at_dt"].dt.date >= week_start) & (df["published_at_dt"].dt.date <= week_end)
]

with st.container(border=True):
    top_l, top_r = st.columns([4, 1])
    with top_l:
        st.markdown("#### ✨ 이번 주 AI 요약")
        st.caption(f"{week_start.strftime('%Y.%m.%d')} ~ {week_end.strftime('%Y.%m.%d')} · {len(week_df)}건 수집")
    with top_r:
        n1, n2 = st.columns(2)
        with n1:
            if st.button("◀", key="prev_week", type="tertiary", use_container_width=True):
                st.session_state.week_offset += 1
                st.rerun()
        with n2:
            if st.button("▶", key="next_week", type="tertiary", use_container_width=True,
                         disabled=(st.session_state.week_offset == 0)):
                st.session_state.week_offset -= 1
                st.rerun()

    summary_result = generate_weekly_summary(week_start.isoformat(), week_end.isoformat())
    if summary_result["summary"]:
        st.write(summary_result["summary"])
    else:
        st.caption("해당 주간에 분류된 수집 항목이 없어 요약을 생성하지 않았습니다.")

st.divider()

# ---------- 검색 + 카테고리 필터 ----------
filter_l, filter_r = st.columns([1, 2])
with filter_l:
    keyword = st.text_input(
        "검색", placeholder="🔍 제목, 본문 내용으로 검색", label_visibility="collapsed"
    )
with filter_r:
    selected_categories = st.pills(
        "카테고리",
        options=CATEGORIES,
        selection_mode="multi",
        label_visibility="collapsed",
    )

filtered_df = df.copy()
if keyword:
    mask = (
        filtered_df["title"].str.contains(keyword, case=False, na=False)
        | filtered_df["content"].str.contains(keyword, case=False, na=False)
    )
    filtered_df = filtered_df[mask]
if selected_categories:
    filtered_df = filtered_df[filtered_df["category"].isin(selected_categories)]

filtered_df = filtered_df.sort_values("collected_at_dt", ascending=False, na_position="last")

st.caption(f"{len(filtered_df):,}건 표시 중 (전체 {len(df):,}건)")

render_cards(filtered_df, tab_key="all")
