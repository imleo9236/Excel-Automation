#!/usr/bin/env python3
"""한국시간 매일 오전 08:00 기준 미국 증시 리포트를 생성하는 스크립트."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import pytz
import requests
import schedule
import yfinance as yf
from dotenv import load_dotenv

KST = pytz.timezone("Asia/Seoul")
US_EASTERN = pytz.timezone("America/New_York")

MAIN_INDEXES = {
    "S&P 500": "^GSPC",
    "NASDAQ": "^IXIC",
    "DOW": "^DJI",
    "VIX": "^VIX",
}

SECTOR_ETFS = {
    "기술(XLK)": "XLK",
    "금융(XLF)": "XLF",
    "에너지(XLE)": "XLE",
    "헬스케어(XLV)": "XLV",
    "산업재(XLI)": "XLI",
    "소비재(XLY)": "XLY",
    "필수소비재(XLP)": "XLP",
    "커뮤니케이션(XLC)": "XLC",
    "유틸리티(XLU)": "XLU",
}

MACRO_ASSETS = {
    "미국 10년물 금리": "^TNX",
    "WTI 유가": "CL=F",
    "금": "GC=F",
    "달러인덱스": "DX-Y.NYB",
}

# 대형주 중심 감시 리스트(필요시 자유롭게 추가)
ANALYST_WATCHLIST = [
    "AAPL",
    "MSFT",
    "NVDA",
    "AMZN",
    "GOOGL",
    "META",
    "TSLA",
    "JPM",
    "BAC",
    "XOM",
    "UNH",
    "AVGO",
]

TOP_ANALYST_FIRMS = {
    "Goldman Sachs",
    "Morgan Stanley",
    "JPMorgan",
    "BofA",
    "Bank of America",
    "UBS",
    "Barclays",
    "Citi",
    "Citigroup",
    "Deutsche Bank",
    "Wells Fargo",
    "Jefferies",
    "RBC",
    "Evercore ISI",
    "Bernstein",
}


@dataclass
class MarketPoint:
    name: str
    symbol: str
    close: float
    change_pct: float


@dataclass
class AnalystChange:
    symbol: str
    date: str
    firm: str
    action: str
    from_grade: str
    to_grade: str


def fetch_change(symbol: str, lookback_days: int = 10) -> tuple[float, float]:
    ticker = yf.Ticker(symbol)
    hist = ticker.history(period=f"{lookback_days}d")
    if len(hist) < 2:
        raise ValueError(f"{symbol} 데이터가 충분하지 않습니다.")
    latest = float(hist["Close"].iloc[-1])
    prev = float(hist["Close"].iloc[-2])
    change_pct = ((latest - prev) / prev) * 100
    return latest, change_pct


def collect_points(mapping: dict[str, str]) -> list[MarketPoint]:
    points: list[MarketPoint] = []
    for name, symbol in mapping.items():
        close, change = fetch_change(symbol)
        points.append(MarketPoint(name=name, symbol=symbol, close=close, change_pct=change))
    return points


def us_market_date() -> str:
    now_us = dt.datetime.now(US_EASTERN)
    return now_us.strftime("%Y-%m-%d")


def direction_emoji(change_pct: float) -> str:
    if change_pct > 0.5:
        return "📈"
    if change_pct < -0.5:
        return "📉"
    return "➖"


def format_section(title: str, points: Iterable[MarketPoint]) -> str:
    lines = [f"## {title}"]
    for p in points:
        lines.append(
            f"- {direction_emoji(p.change_pct)} **{p.name}** ({p.symbol}): "
            f"{p.close:,.2f} ({p.change_pct:+.2f}%)"
        )
    return "\n".join(lines)


def build_commentary(index_points: list[MarketPoint], sector_points: list[MarketPoint]) -> str:
    leaders = sorted(sector_points, key=lambda x: x.change_pct, reverse=True)
    strongest = leaders[0]
    weakest = leaders[-1]

    sp500 = next((x for x in index_points if x.name == "S&P 500"), None)
    nasdaq = next((x for x in index_points if x.name == "NASDAQ"), None)

    mood = "혼조세"
    if sp500 and nasdaq:
        if sp500.change_pct > 0 and nasdaq.change_pct > 0:
            mood = "전반적 상승"
        elif sp500.change_pct < 0 and nasdaq.change_pct < 0:
            mood = "전반적 하락"

    return (
        "## 한 줄 요약\n"
        f"- 전일 미국 증시는 **{mood}**를 보였고, "
        f"가장 강했던 섹터는 **{strongest.name} ({strongest.change_pct:+.2f}%)**, "
        f"가장 약했던 섹터는 **{weakest.name} ({weakest.change_pct:+.2f}%)**였습니다."
    )


def collect_analyst_changes(days: int = 1) -> list[AnalystChange]:
    since = dt.datetime.now(US_EASTERN) - dt.timedelta(days=days)
    found: list[AnalystChange] = []

    for symbol in ANALYST_WATCHLIST:
        try:
            df = yf.Ticker(symbol).upgrades_downgrades
            if df is None or df.empty:
                continue

            for idx, row in df.tail(30).iterrows():
                try:
                    row_dt = idx.to_pydatetime() if hasattr(idx, "to_pydatetime") else idx
                    if row_dt.tzinfo is None:
                        row_dt = US_EASTERN.localize(row_dt)
                    else:
                        row_dt = row_dt.astimezone(US_EASTERN)
                except Exception:
                    continue

                if row_dt < since:
                    continue

                firm = str(row.get("Firm", "")).strip()
                if not any(key.lower() in firm.lower() for key in TOP_ANALYST_FIRMS):
                    continue

                found.append(
                    AnalystChange(
                        symbol=symbol,
                        date=row_dt.strftime("%Y-%m-%d"),
                        firm=firm,
                        action=str(row.get("Action", "")),
                        from_grade=str(row.get("FromGrade", "")),
                        to_grade=str(row.get("ToGrade", "")),
                    )
                )
        except Exception:
            continue

    return sorted(found, key=lambda x: (x.date, x.symbol, x.firm), reverse=True)


def format_analyst_section(changes: list[AnalystChange]) -> str:
    lines = ["## 월가 주요 애널리스트 투자의견 변동"]
    if not changes:
        lines.append("- 최근 1일 내 감시 리스트에서 확인된 주요 투자의견 변동이 없습니다.")
        lines.append("- (데이터 소스 특성상 일부 커버리지/지연이 있을 수 있습니다.)")
        return "\n".join(lines)

    for c in changes[:15]:
        lines.append(
            f"- **{c.symbol}** | {c.date} | {c.firm} | {c.action} | {c.from_grade} → {c.to_grade}"
        )

    if len(changes) > 15:
        lines.append(f"- 외 {len(changes) - 15}건")

    return "\n".join(lines)


def generate_report() -> str:
    created_at_kst = dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S %Z")
    market_date = us_market_date()

    idx = collect_points(MAIN_INDEXES)
    sectors = collect_points(SECTOR_ETFS)
    macros = collect_points(MACRO_ASSETS)
    analyst_changes = collect_analyst_changes(days=1)

    report = "\n\n".join(
        [
            f"# 🇺🇸 미국 증시 데일리 리포트 ({market_date} 마감 기준)",
            f"- 생성 시각(한국): {created_at_kst}",
            build_commentary(idx, sectors),
            format_section("주요 지수", idx),
            format_section("섹터 ETF", sectors),
            format_section("거시 지표", macros),
            format_analyst_section(analyst_changes),
            "## 참고\n- 본 리포트는 Yahoo Finance 데이터를 기반으로 자동 생성됩니다.",
        ]
    )
    return report


def save_report(report: str, output_dir: str = "reports") -> Path:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    date_str = dt.datetime.now(KST).strftime("%Y-%m-%d")
    file_path = out / f"{date_str}.md"
    file_path.write_text(report, encoding="utf-8")
    return file_path


def send_discord(report: str, webhook_url: str) -> None:
    content = report[:1800]
    resp = requests.post(webhook_url, json={"content": content}, timeout=15)
    resp.raise_for_status()


def get_kakao_access_token(rest_api_key: str, refresh_token: str) -> str:
    resp = requests.post(
        "https://kauth.kakao.com/oauth/token",
        data={
            "grant_type": "refresh_token",
            "client_id": rest_api_key,
            "refresh_token": refresh_token,
        },
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    token = data.get("access_token")
    if not token:
        raise ValueError("카카오 access_token 발급에 실패했습니다.")
    return token


def send_kakao_memo(report: str, access_token: str) -> None:
    # 카카오톡 나에게 보내기 기본 템플릿 (텍스트)
    preview = report[:900]
    template_object = {
        "object_type": "text",
        "text": f"[미국 증시 데일리]\n{preview}",
        "link": {
            "web_url": "https://finance.yahoo.com",
            "mobile_web_url": "https://finance.yahoo.com",
        },
        "button_title": "상세 보기",
    }
    resp = requests.post(
        "https://kapi.kakao.com/v2/api/talk/memo/default/send",
        headers={"Authorization": f"Bearer {access_token}"},
        data={"template_object": json.dumps(template_object, ensure_ascii=False)},
        timeout=15,
    )
    resp.raise_for_status()
    payload = resp.json()
    if payload.get("result_code") != 0:
        raise RuntimeError(f"카카오 전송 실패: {payload}")


def run_once() -> None:
    report = generate_report()
    path = save_report(report)
    print(f"리포트 저장 완료: {path}")

    webhook = os.getenv("DISCORD_WEBHOOK_URL")
    if webhook:
        send_discord(report, webhook)
        print("Discord 전송 완료")

    kakao_rest_api_key = os.getenv("KAKAO_REST_API_KEY")
    kakao_refresh_token = os.getenv("KAKAO_REFRESH_TOKEN")
    kakao_access_token = os.getenv("KAKAO_ACCESS_TOKEN")

    if kakao_access_token:
        send_kakao_memo(report, kakao_access_token)
        print("KakaoTalk 전송 완료(access token)")
    elif kakao_rest_api_key and kakao_refresh_token:
        token = get_kakao_access_token(kakao_rest_api_key, kakao_refresh_token)
        send_kakao_memo(report, token)
        print("KakaoTalk 전송 완료(refresh token)")


def run_scheduler() -> None:
    schedule.every().day.at("08:00").do(run_once)
    print("스케줄러 시작: 매일 08:00 (Asia/Seoul) 실행")

    while True:
        schedule.run_pending()
        time.sleep(30)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="미국 증시 데일리 리포트 자동 생성")
    parser.add_argument("--run-now", action="store_true", help="즉시 1회 실행")
    parser.add_argument("--schedule", action="store_true", help="매일 08:00 스케줄 실행")
    return parser.parse_args()


def main() -> None:
    load_dotenv()
    args = parse_args()

    if args.run_now:
        run_once()
        return

    if args.schedule:
        run_scheduler()
        return

    print("옵션이 없습니다. --run-now 또는 --schedule 중 하나를 사용하세요.")


if __name__ == "__main__":
    main()
