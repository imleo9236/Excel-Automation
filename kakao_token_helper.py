#!/usr/bin/env python3
"""카카오 OAuth 토큰(최초 1회) 발급/갱신 보조 스크립트.

사용 예시:
1) 인가 URL 생성
   python kakao_token_helper.py auth-url --rest-api-key <KEY> --redirect-uri <URI>

2) 인가코드로 토큰 발급
   python kakao_token_helper.py issue-token --rest-api-key <KEY> --redirect-uri <URI> --code <AUTH_CODE>

3) refresh token으로 access token 갱신
   python kakao_token_helper.py refresh-token --rest-api-key <KEY> --refresh-token <REFRESH_TOKEN>
"""

from __future__ import annotations

import argparse
import json
from urllib.parse import urlencode

import requests

AUTH_BASE_URL = "https://kauth.kakao.com/oauth/authorize"
TOKEN_URL = "https://kauth.kakao.com/oauth/token"


def build_auth_url(rest_api_key: str, redirect_uri: str) -> str:
    query = urlencode(
        {
            "client_id": rest_api_key,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "talk_message",
        }
    )
    return f"{AUTH_BASE_URL}?{query}"


def issue_token(rest_api_key: str, redirect_uri: str, code: str) -> dict:
    resp = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "authorization_code",
            "client_id": rest_api_key,
            "redirect_uri": redirect_uri,
            "code": code,
        },
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()


def refresh_token(rest_api_key: str, refresh_token_value: str) -> dict:
    resp = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "refresh_token",
            "client_id": rest_api_key,
            "refresh_token": refresh_token_value,
        },
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()


def print_env_hint(payload: dict) -> None:
    print("\n[.env에 넣을 값 예시]")
    if payload.get("access_token"):
        print(f"KAKAO_ACCESS_TOKEN={payload['access_token']}")
    if payload.get("refresh_token"):
        print(f"KAKAO_REFRESH_TOKEN={payload['refresh_token']}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="카카오 OAuth 토큰 발급/갱신 보조 도구")
    sub = parser.add_subparsers(dest="command", required=True)

    auth = sub.add_parser("auth-url", help="사용자 동의용 인가 URL 생성")
    auth.add_argument("--rest-api-key", required=True)
    auth.add_argument("--redirect-uri", required=True)

    issue = sub.add_parser("issue-token", help="인가코드로 access/refresh token 발급")
    issue.add_argument("--rest-api-key", required=True)
    issue.add_argument("--redirect-uri", required=True)
    issue.add_argument("--code", required=True)

    refresh = sub.add_parser("refresh-token", help="refresh token으로 access token 갱신")
    refresh.add_argument("--rest-api-key", required=True)
    refresh.add_argument("--refresh-token", required=True)

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.command == "auth-url":
        print("아래 URL로 접속해 동의 후, redirect_uri에 붙는 code 값을 확인하세요.\n")
        print(build_auth_url(args.rest_api_key, args.redirect_uri))
        return

    if args.command == "issue-token":
        payload = issue_token(args.rest_api_key, args.redirect_uri, args.code)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        print_env_hint(payload)
        return

    if args.command == "refresh-token":
        payload = refresh_token(args.rest_api_key, args.refresh_token)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        print_env_hint(payload)
        return


if __name__ == "__main__":
    main()
