# 대시보드 배포 가이드 (Streamlit Community Cloud)

## 먼저 확인할 점: 왜 Vercel이 아닌가

`dashboard/app.py`는 **Streamlit** 앱입니다. Streamlit은 서버가 계속 켜져서
웹소켓으로 화면을 갱신하는 방식이라, Vercel처럼 요청이 올 때만 잠깐
실행되는 서버리스 구조에서는 정상 동작하지 않습니다. 그래서 이번 배포는
Streamlit 앱을 만든 팀이 직접 운영하는 **Streamlit Community Cloud**
(share.streamlit.io)로 진행하는 게 가장 빠르고 확실합니다. 무료이고,
GitHub 저장소만 있으면 몇 분 안에 배포됩니다. (내부 확인용 도구라면
이 방법이 Vercel보다 오히려 더 간단합니다.)

## 이 폴더에서 무엇이 빠졌는지

원본 zip(141MB)이 컸던 이유는 `venv`(파이썬 가상환경) 폴더가 통째로
들어있었기 때문입니다(약 522MB, 압축해서 141MB). 이 폴더는 배포에도,
공유에도 전혀 필요 없어서 제외했습니다. 그 외에 아래도 제외했습니다.

- `.env`, `credentials/` → API 키·서비스 계정 키 등 민감 정보. GitHub에 올리면 안 됩니다.
- `logs/`, `__pycache__/` → 실행 중 생기는 캐시/로그

기존에 크롤링해둔 데이터(`data/mobi_trend.db`, `trend_data.json`,
`trend_data.csv`)는 그대로 포함했습니다. 그래야 배포하자마자 빈 화면이
아니라 실제 수집된 트렌드 카드가 바로 보입니다.

`dashboard/app.py`에는 한 가지 코드를 추가했습니다: 로컬에서는 `.env`
파일의 `ANTHROPIC_API_KEY`를 쓰지만, 클라우드에는 `.env`를 올리지 않으므로
Streamlit Cloud의 "Secrets" 값을 대신 읽어오도록 몇 줄을 넣었습니다.
(주간 AI 요약 기능에 필요합니다. 없어도 대시보드 카드 목록/검색은 정상 동작합니다.)

## 배포 순서

### 1. GitHub 저장소 만들기
1. github.com에서 새 저장소 생성 (예: `mobi-trend-dashboard`). **Private** 추천.
2. 이 폴더를 그대로 저장소에 push 합니다.

```bash
cd mobi-trend-crawler
git init
git add .
git commit -m "Add trend dashboard"
git branch -M main
git remote add origin https://github.com/<내계정>/mobi-trend-dashboard.git
git push -u origin main
```

### 2. Streamlit Community Cloud에서 배포
1. https://share.streamlit.io 접속 → GitHub 계정으로 로그인
2. "New app" 클릭
3. 방금 만든 저장소 / 브랜치(main) 선택
4. Main file path에 `dashboard/app.py` 입력
5. "Advanced settings" → Python version은 3.11 선택 (로컬 환경과 동일)
6. Deploy 클릭 → 1~3분 정도 빌드 후 `https://xxxx.streamlit.app` 형태의 URL 발급

### 3. Secrets(API 키) 등록
배포된 앱 화면에서 우측 하단 "Manage app" → **Settings → Secrets**로 들어가서
아래처럼 입력 후 저장 (저장하면 앱이 자동 재시작됩니다):

```toml
ANTHROPIC_API_KEY = "sk-ant-...여기에 실제 키..."
```

키 값은 원본 프로젝트의 `.env` 파일에 있던 값을 그대로 옮기면 됩니다
(이 zip에는 보안상 포함하지 않았습니다).

### 4. 확인
발급된 URL로 접속해서 카드 목록, 검색, 카테고리 탭, 주간 AI 요약이
잘 뜨는지 확인합니다. 이 상태는 로컬에서 `streamlit run dashboard/app.py`로
직접 켜서 정상 동작(HTTP 200)까지 이미 확인한 버전입니다.

## 참고: 데이터가 오래됐다면
이 대시보드는 크롤러(`main.py`)가 갱신해준 DB를 보여주기만 합니다.
Streamlit Cloud에는 크롤러 자체를 올린 게 아니므로, 새 데이터를 반영하려면
로컬(또는 서버)에서 `python main.py`를 실행해 `data/mobi_trend.db`를
갱신한 뒤 그 파일만 다시 커밋/push 하면 됩니다. 주기적으로 자동 갱신하고
싶다면 크롤러를 별도로 (예: GitHub Actions 스케줄 + 서버, 또는 원래
쓰시던 서버) 돌리는 방식이 필요합니다 — 원하시면 이 부분도 도와드릴게요.
