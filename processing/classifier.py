"""
카테고리/서브카테고리 자동 분류 모듈
5개 카테고리: 광고운영 자동화(소재수집 포함) / 인플루언서 플랫폼 / AEO/GEO / DSP/SSP / AI/AX
"""

import re

CATEGORY_KEYWORDS = {
    "광고운영 자동화": [
        "경쟁사 광고 수집","캠페인 소재 자동화","광고 소재 자동화","캠페인 소재 자동화","캠페인 소재 자동","캠페인 자동화","마케팅 자동화","입찰가 최적화", "예산 자동 분배", "rule-based bidding", "rule based bidding",
        "캠페인 자동 생성", "캠페인 관리 api", "oci", "bid optimization",
        "budget allocation", "campaign automation", "automated bidding",
        "bulk campaign", "campaign management api", "programmatic optimization",
        "smart bidding", "performance max", "automated rules",
        # 광고 소재 수집 솔루션 병합
        "소재 트렌드", "ad creative analytics", "meta ad library", "숏폼 광고 소재",
        "creative intelligence", "ad library", "creative analytics",
        "creative trend", "video ad creative", "ad creative tool",
        "creative testing", "dynamic creative", "ai creative", "creative trends",
        "ad creative",
  ],
    "인플루언서 플랫폼": [
        "라이브 커머스","인플루언서 솔루션","인플루언서 플랫폼","인플루언서 마케팅", "크리에이터 커머스", "ugc 광고", "공구 플랫폼",
        "creator economy", "influencer marketing", "creator commerce",
        "ugc ads", "influencer platform", "creator monetization",
        "brand ambassador", "affiliate creator", "content creator platform",
        "creator marketing",  # 추가
    ],
"AEO/GEO": [
        "aeo", "geo", "answer engine optimization", "generative engine optimization",
        "ai 검색 최적화", "perplexity seo", "llm search", "llm seo",
        "ai overview", "chatgpt search", "generative search",
        "ai search optimization", "search generative experience", "sge",
        "ai visibility", "ai overviews", "llm visibility",
        "chatgpt", "챗gpt",  # 한글 혼용 표기 추가
    ],
    "DSP/SSP": [
        "programmatic advertising", "rtb", "real-time bidding", "real time bidding",
        "first-party data", "first party data", "서드파티 쿠키", "third-party cookie",
        "ad exchange", "dsp", "dsps", "demand-side platform", "demand side platform",
        "header bidding", "supply path optimization", "cookieless",
        "ssp", "supply-side platform", "supply side platform", "ad inventory", "programmatic",
        "iab",  # 추가
    ],
    "AI/AX": [
        "ai agent", "agentic ai", "ai transformation", "ai adoption",
        "generative ai", "llm", "artificial intelligence transformation",
        "enterprise ai", "인공지능 전환", "ai 에이전트", "ai 전환", "ai 도입",
        "ai agents", "ai workflow", "ai 워크플로우",
        "openai", "ai shopping", "오픈ai", "챗gpt",  # 한글 혼용 표기 추가
    ],
}

SUBCATEGORY_KEYWORDS = {
    "캠페인 운영 자동화": [
        "rule-based bidding", "rule based bidding", "automated bidding",
        "smart bidding", "bid optimization", "automated rules", "자동 운영",
    ],
    "캠페인 셋팅": [
        "캠페인 자동 생성", "campaign automation", "bulk campaign",
        "campaign setup", "campaign creation", "캠페인 생성",
    ],
    "캠페인 관리": [
        "캠페인 관리 api", "campaign management api", "budget allocation",
        "예산 자동 분배", "performance max", "캠페인 관리",
    ],
}


def _count_matches(text: str, keywords: list[str]) -> tuple[int, list[str]]:
    text_lower = text.lower()
    matched = []
    count = 0
    for kw in keywords:
        kw_lower = kw.lower()
        is_ascii = kw_lower.isascii()
        pattern = r"\b" + re.escape(kw_lower) + r"\b" if is_ascii else re.escape(kw_lower)
        occurrences = len(re.findall(pattern, text_lower))
        if occurrences > 0:
            matched.append(kw)
            count += occurrences
    return count, matched


def classify_category(text: str) -> tuple[str, list[str]]:
    scores = {}
    matched_by_category = {}
    for category, keywords in CATEGORY_KEYWORDS.items():
        count, matched = _count_matches(text, keywords)
        scores[category] = count
        matched_by_category[category] = matched

    best_category = max(scores, key=scores.get)
    if scores[best_category] == 0:
        return "미분류", []
    return best_category, matched_by_category[best_category]


def classify_subcategory(text: str, category: str) -> str:
    if category != "광고운영 자동화":
        return "-"
    scores = {}
    for subcat, keywords in SUBCATEGORY_KEYWORDS.items():
        count, _ = _count_matches(text, keywords)
        scores[subcat] = count
    best_subcat = max(scores, key=scores.get)
    if scores[best_subcat] == 0:
        return "기타"
    return best_subcat


def classify(item: dict) -> dict:
    full_text = f"{item.get('title', '')} {item.get('content', '')}"
    category, matched_keywords = classify_category(full_text)
    subcategory = classify_subcategory(full_text, category)
    item["category"] = category
    item["subcategory"] = subcategory
    item["matched_keywords"] = matched_keywords
    return item