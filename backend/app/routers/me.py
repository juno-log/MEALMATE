from fastapi import APIRouter
from .. import sessions as s
from ..deps import Session
from ..schemas import Profile
from ..services import storage
from ..db import REST, write

router = APIRouter(prefix="/api", tags=["me"])


@router.get("/profile")
def profile(data: Session):
    rows = s.upstream(
        "GET",
        REST + "meal_profiles",
        token=data["access"],
        params={"id": "eq." + data["user"]["id"], "select": "*"},
    )
    return rows[0] if rows else None


@router.post("/profile")
def create_profile(payload: Profile, data: Session):
    return persist("POST", payload, data)


@router.patch("/profile")
def update_profile(payload: Profile, data: Session):
    return persist("PATCH", payload, data)


def persist(method, payload, data, raw=None):
    uid = data["user"]["id"]
    updating = method == "PATCH"
    old = (profile(data) or {}).get("avatar", "") if updating else ""
    filters = {"id": "eq." + uid} if updating else None
    body = payload.model_dump()

    def save(ref):
        return write(method, "meal_profiles", data, dict(body, avatar=ref), filters)

    return storage.replace(old, payload.avatar, raw, save, uid)


@router.get("/profile/admin")
def admin(data: Session):
    from .admin import role

    return role(data, distinguish_owner=False) != "USER"
