"""Run with python -m app.check_redis. Do not print secrets or existing keys."""
import secrets
import sys
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
from .sessions import store, PREFIX


def check():
    if store is None:
        print("REDIS_URL 미설정 또는 형식 오류. 외부 서버는 rediss:// 주소를 확인하세요.")
        return 1
    key = PREFIX + "check:" + secrets.token_hex(16)
    try:
        if not store.ping() or not store.set(key, "test", nx=True, ex=30):
            raise RuntimeError()
        try:
            if store.get(key) != "test" or store.ttl(key) <= 0 or store.getdel(key) != "test":
                raise RuntimeError()
            if store.incr(key) != 1 or not store.expire(key, 30):
                raise RuntimeError()
        finally:
            store.delete(key)
    except Exception as exc:
        print("Redis 연결/명령 실패",type(exc).__name__)
        return 2
    print("Redis 연결, 임시 키 저장/조회, TTL, GETDEL, INCR 및 삭제 정상")
    return 0


if __name__ == "__main__":
    sys.exit(check())
