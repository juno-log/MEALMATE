"""Supabase access under the signed-in user's RLS token."""

from fastapi import HTTPException
from . import sessions as s

REST = "/rest/v1/"


def rpc(name, args, token=None):
    return s.upstream("POST", REST + "rpc/meal_" + name, args, token)


def write(method, table, data, body=None, filters=None):
    rows = s.upstream(
        method,
        REST + table,
        body,
        data["access"],
        params={"select": "id", **(filters or {})},
        prefer="return=representation",
    )
    if not rows:
        raise HTTPException(404, "대상을 찾을 수 없습니다.")
    return {"ok": True}
