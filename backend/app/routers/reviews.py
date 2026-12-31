from typing import Annotated
from uuid import UUID
from fastapi import APIRouter
from pydantic import Field
from .. import sessions as s
from ..deps import Session
from ..schemas import Review, NewReview
from ..db import rpc, REST, write

router = APIRouter(prefix="/api", tags=["reviews"])


@router.get("/reviews/public")
def public_reviews(restaurant: Annotated[str, Field(min_length=1, max_length=80)]):
    return rpc("public_reviews", {"restaurant": restaurant})


@router.get("/reviews")
def mine(data: Session):
    return s.upstream(
        "GET",
        REST + "meal_reviews",
        token=data["access"],
        params={"owner_id": "eq." + data["user"]["id"], "order": "created_at.desc"},
    )


@router.post("/reviews")
def new_review(payload: NewReview, data: Session):
    return write("POST", "meal_reviews", data, payload.model_dump())


@router.patch("/reviews/{review_id}")
def edit_review(review_id: UUID, payload: Review, data: Session):
    return write(
        "PATCH",
        "meal_reviews",
        data,
        payload.model_dump(exclude_unset=True),
        {"id": "eq." + str(review_id), "owner_id": "eq." + data["user"]["id"]},
    )


@router.delete("/reviews/{review_id}")
def delete_review(review_id: UUID, data: Session):
    return write(
        "DELETE",
        "meal_reviews",
        data,
        filters={"id": "eq." + str(review_id), "owner_id": "eq." + data["user"]["id"]},
    )
