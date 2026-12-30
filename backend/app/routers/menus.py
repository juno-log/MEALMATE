from fastapi import APIRouter
from .. import operations as ops
from ..menu import Choice, recommend

router = APIRouter(tags=["메뉴"])


@router.post("/api/recommend")
def suggest(choice: Choice):
    ops.count("recommend")
    return recommend(choice)
