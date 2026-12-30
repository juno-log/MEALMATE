"""Multipart variants save the image and its parent in one application request."""
from fastapi import APIRouter, Form, HTTPException, Response, UploadFile
from pydantic import ValidationError

from ..deps import Session, Staff
from ..schemas import Dish, Profile
from ..services import storage
from . import admin, me

router = APIRouter(tags=["images"])


def parse(model, payload):
    try:
        return model.model_validate_json(payload)
    except ValidationError:
        raise HTTPException(422, "입력 형식과 길이를 확인하세요.") from None


@router.get("/api/profile/photo")
def avatar(data: Session):
    ref = (me.profile(data) or {}).get("avatar")
    path = storage.object_path(ref, data["user"]["id"])
    if not path:
        raise HTTPException(404, "사진이 없습니다.")
    return Response(storage.request("GET", "authenticated/" + path),
                    media_type="image/webp", headers={"Cache-Control": "private, no-store"})


@router.post("/api/profile/photo")
def create(data: Session, file: UploadFile, payload: str = Form()):
    return me.persist("POST", parse(Profile, payload), data, file.file.read())


@router.patch("/api/profile/photo")
def update(data: Session, file: UploadFile, payload: str = Form()):
    return me.persist("PATCH", parse(Profile, payload), data, file.file.read())


@router.put("/api/admin/catalog/menus/photo")
def menu(who: Staff, file: UploadFile, payload: str = Form(), item_id: int | None = None):
    return admin.persist_menu(who, item_id, parse(Dish, payload), file.file.read())

