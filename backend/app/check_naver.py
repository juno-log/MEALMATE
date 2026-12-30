"""Run with python -m app.check_naver. No client secrets, codes or state printed."""
from urllib.parse import parse_qs, urlsplit

import httpx

from .main import sessions
from . import naver


def valid_redirect(url):
    target = urlsplit(url)
    query = parse_qs(target.query)
    return (target.scheme == "https" and target.netloc == "nid.naver.com"
            and target.path == "/oauth2/authorize"
            and query.get("redirect_uri") == [sessions.BASE + "/auth/v1/callback"]
            and query.get("response_type") == ["code"]
            and "openid" in query.get("scope", [""])[0].split()
            and bool(query.get("client_id")) and bool(query.get("state")))


def main():
    error = naver.check()
    if error:
        print(error)
        return 1
    try:
        response = sessions.client.get(
            sessions.BASE + "/auth/v1/authorize",
            params={"provider": naver.PROVIDER, "redirect_to": sessions.ORIGIN+"/"},
            follow_redirects=False)
        if response.is_redirect and valid_redirect(response.headers.get("location","")):
            print("네이버 인증 요청 주소 확인 완료. 실제 로그인 및 재로그인을 확인하세요.")
            return 0
    except (httpx.HTTPError, ValueError):
        pass
    print("네이버 인증 요청 주소를 확인하지 못했습니다. NAVER_SETUP.md를 참고하세요.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
