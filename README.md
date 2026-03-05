# Excel-Automation: 미국 주식 시황 자동 리포트

한국시간 매일 오전 **08:00**에, 전날 미국 증시 마감 데이터를 정리한 Markdown 리포트를 생성하는 Python 프로그램입니다.

## 기능
- 주요 지수(S&P500 / NASDAQ / DOW / VIX) 일간 변동률
- 섹터 ETF 변동률
- 거시 지표(미국 10년물, WTI, 금, 달러인덱스)
- 월가 주요 증권사 애널리스트 투자의견 변경(업/다운그레이드) 요약
- 자동 한 줄 요약
- `reports/YYYY-MM-DD.md` 파일 저장
- (선택) Discord webhook 전송
- (선택) 카카오톡 나에게 보내기 자동 전송

## 설치
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 사용법
### 1) 즉시 1회 실행
```bash
python daily_us_market_report.py --run-now
```

### 2) 로컬에서 스케줄러 실행(매일 08:00)
```bash
python daily_us_market_report.py --schedule
```

> 참고: 장시간 실행 프로세스이므로 서버(예: EC2, NAS)에서 백그라운드 실행 권장.

## Discord 전송(선택)
```bash
cp .env.example .env
# .env 파일에 DISCORD_WEBHOOK_URL 입력
```

## 카카오톡 자동 발송(선택)
카카오 개발자 콘솔에서 "카카오 로그인" + "메시지 API"를 활성화하고 토큰을 준비합니다.

### 가장 쉬운 세팅(최초 1회): 보조 스크립트 사용
`kakao_token_helper.py`로 URL 생성 → 인가코드 발급 → 토큰 발급까지 진행하세요.

```bash
# 1) 인가 URL 생성
python kakao_token_helper.py auth-url \
  --rest-api-key "$KAKAO_REST_API_KEY" \
  --redirect-uri "$KAKAO_REDIRECT_URI"

# 2) 브라우저 동의 후 redirect_uri에 붙은 code로 토큰 발급
python kakao_token_helper.py issue-token \
  --rest-api-key "$KAKAO_REST_API_KEY" \
  --redirect-uri "$KAKAO_REDIRECT_URI" \
  --code "인가코드"
```

발급 결과의 `refresh_token`을 `.env`에 넣으면, 메인 스크립트가 매일 실행 시 access token을 자동 재발급합니다.

```env
KAKAO_REST_API_KEY=...
KAKAO_REFRESH_TOKEN=...
# (선택) 최초 테스트용으로 access token 직접 지정 가능
KAKAO_ACCESS_TOKEN=...
```

### 수동 방식
- 방법 A: Access Token 직접 입력
- 방법 B: Refresh Token 자동 갱신(권장)

## 운영 추천: cron 사용
Python 프로세스를 계속 띄워두기보다 cron으로 08:00에 실행하는 방식이 더 안정적입니다.

```bash
crontab -e
```

```cron
0 8 * * * /usr/bin/bash -lc 'cd /workspace/Excel-Automation && /usr/bin/python3 daily_us_market_report.py --run-now >> cron.log 2>&1'
```

## 주의
- 데이터 소스는 Yahoo Finance이며, 데이터 지연 또는 결측이 있을 수 있습니다.
- 애널리스트 의견 변경은 데이터 공급 범위/지연에 따라 일부 누락될 수 있습니다.
- 투자 판단의 근거로 사용하기 전에 원문 데이터 확인이 필요합니다.
