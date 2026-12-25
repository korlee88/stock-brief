# stock-brief — 온디맨드 종목 영상 생성기

> **이 파일은 매 턴 주입된다 — 항상 간결하게 유지할 것 (상세 이력은 git log·PR 참고).**

## 작업 원칙
- Claude가 할 수 있는 작업은 자율 진행: **PR 생성 → 머지까지 직접** (squash). 수동 개입 필요할 때만 사용자에게 알림.
- 요청이 기존 구조와 충돌하면 조용히 구현하지 말고 먼저 피드백.
- 코드 상수·동작 변경 시 이 파일의 관련 줄도 같은 커밋에서 갱신.

## 토큰 절감 수칙
- 큰 파일 전체 Read 금지 — `weekly_video_prep.py`(2,700줄+)·`on-demand.html`(800줄+)은 Grep으로 위치 찾아 부분만.
- 씬 프리뷰는 절반 해상도로 확인, 변경된 씬만 렌더. 문구 검증은 이미지 대신 TTS 덤프·대본 텍스트 우선.
- **새 작업은 stock-brief만 연결한 새 세션에서** — 다른 저장소를 붙이면 그쪽 CLAUDE.md도 매 턴 주입된다.

## 프로젝트 개요
아무 티커나 입력하면 뉴스 분석 → 대본 → 씬 이미지 → 영상 → 메일. 정기 크론 없음(요청 시만).
- **실행**: GitHub Pages 리모컨 `on-demand.html` (또는 Actions → on-demand-video.yml). PAT는 localStorage.
- **기본 브랜치**: `main`. 작업 브랜치: `claude/stock-brief-video-error-7dlxzp` (머지 후엔 main에서 재시작).

## 파이프라인 (scripts/)
`resolve-ticker.js`(티커→회사 메타, configs/<T>/ 캐시) → `on-demand-collect.js`(뉴스 3→7→14일→무기한 확대 수집) → `weekly_video_prep.py`(대본+씬 PNG) → `weekly_video_make.py`(TTS+영상) → `gws_publish.py`(메일·YouTube 카피)

## 핵심 규칙 (사용자 확정 사항 — 회귀 금지)
- **통화**: `.KS/.KQ` 종목 = 원화 정수(`318,000원`), 그 외 = `$` 2소수점. 판정 규칙은 동일하나
  `fmt_price()`는 prep.py(소수 자릿수 지정 가능)와 gws_publish.py(빈 값 폴백 지정 가능)에 각각
  있다 — 시그니처가 달라 서로 대체 불가, 한쪽만 고치지 말 것.
- **한국 티커 오인 방지**: resolve-ticker가 `data/kr-stocks.json`(KRX 전 종목)에서 회사명 선조회 → 프롬프트 명시, 한국 거래소 아니면 캐시 안 함 (케냐항공 "KQ" 오인 사건).
- **파일명**: 영상 `{회사명}_YYYYMMDD.mp4`, 씬 `{YYMMDD}_{회사명}_씬N.png` (읽는 쪽은 구명 폴백 유지).
- **씬0** = "어떤 회사인가요?" 소개 씬 (6줄: 간략 주가 1줄 + 주력사업·방향·투자·제품·시장지위). 주가 분석 금지, 헤더에 현재가·한달 최저 대비 %만(전일 대비는 하루짜리라 변동폭이 작아 안 보임 — Yahoo 월간 최저가 조회 실패 시에만 전일 대비로 폴백).
- **씬1** = 핵심 뉴스 3선. 출처 신뢰도 "신뢰도 높음/중간/낮음" 3단, 3일 초과 기사엔 "M/D 기사" 배지, 뉴스 슬롯 비면 대본 줄로 카드 채움(placeholder 문장 제외).
- **씬2** = 정량 지표(2분 분량 확장용 신설, 사용자 요청). "추세:/밸류:/수급:/재무:/총평:" 접두어 3~5줄 —
  추세·밸류·총평은 항상 포함, 수급·재무는 한국 종목이고 실제 데이터가 있을 때만(없으면 줄 자체를 뺀다,
  "데이터 없음" 언급 금지). enrich_signals.py 정량 신호를 그대로 인용, 지어낸 숫자 금지.
- **씬3** = 다음주 전망(클로징). 서브에 "다음주 관전 포인트" 금지(중복), "이벤트 부재" 같은 결핍 고백 문구 금지.
- **문체**: 초보 기준 쉬운 말 — 전문용어·약어는 풀어 쓰고, 맥락 없는 결과 수치 나열 금지 (재검토 2회가 검증).
- **429(이미지 쿼터)**: 65초 대기 1회 재시도 → 계속 429면 남은 씬 스킵, 그라데이션 폴백 배경.
- **이미지 생성 우선순위**(사용자 요청 — Nano Banana 화질 아쉬움): Imagen(사진 같은 고화질,
  유료·무료 티어 없음 — 결제 미설정이면 자동으로 Nano Banana 폴백) → Nano Banana(무료) →
  정적 배경/그라데이션. 둘 다 같은 GEMINI_API_KEY 사용, 별도 키 불필요.
- **배경 이미지 주 피사체**: 회사가 추구하는 브랜드 이미지·업종 정체성이 주 피사체, 핵심 매출
  제품은 화면 한쪽의 보조 오브젝트로만(사용자 요청 — 범용 미래도시·로켓 발사 같은 상투적 SF
  배경 남용 금지, 실제 항공우주 기업 등 업종에 맞을 때만 사용).
- **DART 재무제표**(한국만, 사용자 요청): `DART_API_KEY`(무료 발급, GitHub Secrets에 등록—
  채팅에 붙여넣지 말 것) 필요. `data/dart-corp-codes.json`(종목코드→고유번호, `update-kr-stocks.yml`이
  갱신)로 조회 → 매출액·영업이익·당기순이익 등 주요계정, 지어낸 숫자 금지. 키 없으면 조용히 생략.
- **카카오 발송**(weekly_calendar.py·gws_publish.py): 카카오 앱에 클라이언트 시크릿이 켜져 있어
  토큰 갱신 시 `KAKAO_CLIENT_SECRET` 필수 — 빠지면 `KOE010`(invalid_client)로 5주간 전부 실패했다.
  kakao-stock-briefing과 같은 앱이라 시크릿 값도 같다. 실패 시 응답 본문(KOE 코드)을 반드시
  에러에 남긴다 — 본문 없는 `HTTP Error 401`만으로는 원인을 못 짚는다.
- **관심 주식 순위**(build_stock_trends.js, 사용자 요청): 미국·한국·일본·대만 4개 시장을
  독립 검색 후 미국→한국→일본→대만 순으로 교차 배치. 일본·대만은 "그 나라 투자자가
  검색하는 미국 상장 종목"을 보는 보조 시장이라 실패해도 조용히 건너뜀(미국·한국은 필수).
- **BGM**(사용자 요청 — 매번 같은 곡이라 단조로움): `data/bgm/*.mp3`(scripts/make_bgm.py로
  합성, 원본·로열티프리) 여러 트랙 중 (티커+날짜) 시드로 결정적 선택 — 재실행 시 동일,
  다른 종목/날짜는 자동으로 달라짐. 트랙 추가·교체는 파일만 넣으면 자동 반영. `waltz`는
  하울의 움직이는 성 OST 분위기 참고(사용자 요청) — 실제 멜로디 아닌 오리지널 작곡,
  저작권 곡 재현 금지.
- **롱폼 "기업소개" 모드**(사용자 요청 — 쇼츠는 주가분석 중심이라 조회수 저조): `MODE=short`(기본)
  /`long` env로 분기. long은 가로 16:9, 씬0=주력 사업모델/씬1=현재 상황/씬2=주변 상황
  (업계·경쟁구도)/씬3=메이저 투자사 전망(목표주가) — 당일 주가 등락·기술적 분석은 다루지 않는다.
  각 씬 5~6줄·핵심만(분량보다 밀도 우선 — 사용자 피드백: 화면 잘 안 보이고 대본 과다).
  씬 배경은 풀블리드 사진(`draw_scene_landscape`, 정적 텍스트 없음)에 Ken Burns 팬/줌 —
  나레이션은 PNG에 굽지 않고 `weekly_video_make.py`가 TTS 세그먼트 타이밍에 맞춰 한 줄씩
  실제 자막처럼 하단에 동적으로 그린다(`draw_dynamic_caption`, 배경 최대한 노출). 대상
  종목은 사용자가 인기순위에서 직접 "처음 보는 회사"를 골라 지정(자동 판별 없음). 출력은
  `REPORT_BASE=data/on-demand-long/<T>`로 쇼츠 트리와 완전 분리 — `on-demand.html`에 포맷
  토글(쇼츠/기업소개) 추가, `data/on-demand-long/latest.json`도 별도.

- **주간 주요 일정**(weekly_calendar.py, 사용자 요청 — 카톡으로 받고 싶음): 일요일 22시 KST
  크론으로 다음 주 경제지표·통화정책·실적·컨퍼런스·크립토 일정을 Gemini 검색 그라운딩으로
  수집 → `data/calendar/latest.json` → 카카오톡 '나에게 보내기'. **카카오 text 템플릿은
  200자 제한**이라 전문을 못 보내므로 영향도 높은 순 요약 + `calendar.html` 링크로 보낸다.
  각 항목은 **S&P500·나스닥 지수 기준 영향도(high/medium/low)**를 매겨 색으로 구분(사용자
  요청). 출처(source)가 없는 항목은 지어냈을 가능성이 커 파서가 버린다(지어낸 정보 금지).
  **2차 검증**(`OPENAI_API_KEY`, 선택·사용자 요청): impact="high" 항목만 OpenAI(web_search
  그라운딩, Structured Outputs)로 독립 재조사해 같은 날짜에 겹치는 일정을 못 찾으면
  medium으로 하향(`reconcile_high_impact`) — 서로 다른 두 검색 소스가 못 찾으면 근거
  불충분으로 본다. 키 없거나 실패해도 Gemini 결과만으로 정상 진행(필수 아님).
  **수집 실패 폴백**(사용자 확정 — 2026-09-21 주에 Gemini 1건/OpenAI 11건이 나와
  40자 메시지가 발송된 사건): Gemini 수집이 OpenAI의 절반 미만이면
  (`gemini_collection_broken`, OpenAI가 3건 이상일 때만) 수집 실패로 보고 OpenAI
  결과로 **대체**한다. 이때 교차 검증은 건너뛴다 — 깨진 목록과 대조하면 멀쩡한
  high가 전부 medium으로 깎인다. 대체 사실은 ops-log에 기록.
  **운영 로그**(사용자 요청 — "언제부터 이랬는지" 기억에 의존하지 않으려고): 일정 수집
  실패·OpenAI 2차 검증 실패·카카오 발송 실패 등 실제 이상 상황만 `log_incident()`가
  `data/ops-log.md`에 한 줄씩 누적(커밋됨). 키 미설정 같은 정상 스킵은 기록 안 함(노이즈 방지).

- **렌더 성능**(프레임당 비용 — 되돌리지 말 것): `make_anime_frame`이 영상 1초당 24번 도는
  최내부 루프라, 이펙트마다 프레임 크기 RGBA 오버레이를 만들면 렌더가 수 배로 늘어난다.
  ① 스캔라인·글로우는 `fx_pixel_effects`에서 numpy 한 패스로 처리 ② 마스코트는 RGB에 직접
  paste(전체 RGBA 변환 금지) ③ 자막은 줄 단위 스프라이트 캐시(`_caption_sprite_cache`)
  ④ Ken Burns 확대본은 ~0.8초 단위로만 갱신해 재사용(`KB_ZOOM_RATE`).
  이 4개로 롱폼 프레임 154ms→31ms(3분30초 영상 렌더 12.9분→2.5분), 쇼츠도 88ms로 개선.

## 웹 (on-demand.html — GitHub Pages)
3열: 리모컨(한국·미국 종목 검색 `data/kr-stocks.json`·`us-stocks.json`, 쇼츠/기업소개 포맷 토글) | 구글 관심 TOP30(`data/stock-trends.json`, 관리자 리셋 시만 갱신) | 최근 생성 영상(쇼츠 `data/on-demand/latest.json` + 기업소개 `data/on-demand-long/latest.json`, 씬 미리보기+YouTube 카피).
`data/on-demand/index.json` — 종목·모드별 최신 브리핑 목록(`build_briefing_index.py`가 폴더를 훑어 생성, on-demand-video.yml이 커밋 때 갱신). 외부 앱이 읽으므로 필드명을 바꾸지 말 것.
**관리자 탭**: 구글 로그인(허용 계정 sinlee01@gmail.com)으로만 열림 — GitHub 토큰 설정·순위 리셋. 실행 권한의 실질 경계는 PAT(localStorage, 미커밋).
`calendar.html` — 주간 주요 일정 페이지(`data/calendar/latest.json`을 상대경로로 fetch, 토큰 불필요). 카카오 메시지 버튼과 on-demand.html 푸터에서 연결.

## 워크플로 (.github/workflows/)
- `on-demand-video.yml` — 영상 생성 (workflow_dispatch, 티커 입력)
- `update-kr-stocks.yml` — 한국·미국 종목 목록 갱신 (수동)
- `update-stock-trends.yml` — 관심 주식 순위 (웹 리셋 버튼이 호출)
- `weekly-calendar.yml` — 주간 주요 일정 수집·카카오 발송 (일요일 22시 KST 크론)

## 환경 제약 (로컬 검증 시)
- Gemini·Yahoo·KRX·edge-tts는 샌드박스 프록시가 차단 — 실호출 검증은 CI에서. 렌더는 `fonts-nanum` 설치 후 로컬 가능.
- Playwright: `pip install playwright` + `executable_path=/opt/pw-browsers/chromium-1194/chrome-linux/chrome`.
