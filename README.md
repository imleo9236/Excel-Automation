# 엑셀 작업 자동화

`openpyxl` 기반으로 반복적인 엑셀 전처리를 자동화하는 Python CLI입니다.

## 제공 기능
- 문자열 데이터 앞뒤 공백 제거
- 지정한 숫자 열 구간에 대해 `합계` 열 자동 생성
- 헤더 스타일(배경색/글자색/정렬) 적용
- 열 너비 자동 조절
- 첫 행 고정(`A2`)

## 설치
```bash
python -m pip install -r requirements.txt
```

## 사용 방법
```bash
python excel_automation.py \
  --input ./data/input.xlsx \
  --output ./data/output.xlsx \
  --sheet 매출데이터 \
  --sum-start-col 2 \
  --sum-end-col 4
```

### 옵션
- `--input`: 입력 파일 경로 (`.xlsx`)
- `--output`: 출력 파일 경로 (`.xlsx`)
- `--sheet`: 작업할 시트 이름 (생략 시 활성 시트)
- `--sum-start-col`: 합계 계산 시작 열 번호 (기본값 `2`, B열)
- `--sum-end-col`: 합계 계산 끝 열 번호 (기본값 `4`, D열)

## 예시 시나리오
원본 데이터가 아래처럼 있을 때:

| 품목 | 1월 | 2월 | 3월 |
|---|---:|---:|---:|
| A | 100 | 200 | 300 |
| B | 150 | 220 | 310 |

자동화 실행 후 `합계` 열이 추가되어 각 행의 합계를 계산합니다.
