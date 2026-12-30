from fastapi import APIRouter, Request, Response
from ..schemas import Chat
from ..services import chat as service

router = APIRouter(tags=["식사 추천"])


@router.post("/api/chat")
def chat(q: Chat, request: Request, response: Response):
    return service.chat(q, request, response)
