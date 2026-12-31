"""Session and role dependencies share FastAPI's per-request dependency cache."""

from typing import Annotated
from fastapi import Depends, HTTPException, Request
from . import sessions

get_current_user = sessions.session
Session = Annotated[dict, Depends(get_current_user)]


def get_optional_user(request: Request):
    if sessions.cookie_key(request):
        return get_current_user(request)
    return None


def get_staff(data: Session):
    from .routers.admin import role

    level = role(data)
    if level == "USER":
        raise HTTPException(403, "운영 권한이 필요합니다.")
    return {"id": data["user"]["id"], "role": level}


Staff = Annotated[dict, Depends(get_staff)]
