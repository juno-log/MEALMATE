from fastapi import APIRouter
from .. import sessions as s
from ..deps import Session
from ..schemas import Profile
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
    return write("POST", "meal_profiles", data, payload.model_dump())


@router.patch("/profile")
def update_profile(payload: Profile, data: Session):
    return write(
        "PATCH",
        "meal_profiles",
        data,
        payload.model_dump(),
        {"id": "eq." + data["user"]["id"]},
    )


@router.get("/profile/admin")
def admin(data: Session):
    from .admin import role

    return role(data, distinguish_owner=False) != "USER"
