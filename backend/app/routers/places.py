from fastapi import APIRouter, Depends, Request, Response
from .. import sessions
from ..deps import get_optional_user
from ..schemas import MapView, Search
from ..google_maps_client import image
from ..services.places import restaurants

router = APIRouter(tags=["주변 음식점"])


@router.post("/api/places/map", response_class=Response)
def map_image(view: MapView, request: Request):
    sessions.rate_limit(request, "place-map", 30, 60)
    return Response(image(view), media_type="image/png")


@router.post("/api/places")
def search(q: Search, request: Request, user=Depends(get_optional_user)):
    return restaurants(q, request, user)
