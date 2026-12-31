from fastapi import HTTPException, APIRouter, Depends, Request, Response
from .. import sessions, operations as ops
from ..deps import get_optional_user
from ..schemas import MapView, Search, Decision
from ..services import decisions
from ..google_maps_client import image
from ..services.places import restaurants

router = APIRouter(tags=["주변 음식점"])


@router.post("/api/places/map", response_class=Response)
def map_image(view: MapView, request: Request):
    sessions.rate_limit(request, "place-map", 30, 60)
    return Response(image(view), media_type="image/png")


@router.post("/api/places")
def search(
    q: Search, request: Request, response: Response, user=Depends(get_optional_user)
):
    try:
        result = restaurants(q, request, user)
    except HTTPException as error:
        if error.status_code != 429:
            ops.count("place_error")
        raise
    if "places" in result:
        ops.count("place_found" if result["places"] else "place_empty")
        if result["places"]:
            result["search_id"] = decisions.offer(
                result["places"], q.dish, request, response, user
            )
    return result


@router.post("/api/places/decision")
def decide(q: Decision, request: Request, user=Depends(get_optional_user)):
    sessions.rate_limit(request, "decision", 25, 60)
    return decisions.save(q, request, user)
