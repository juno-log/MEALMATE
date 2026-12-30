"""Shared input contracts. Reject unexpected authentication and catalog fields."""

from typing import Annotated, Literal
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    StringConstraints,
    field_validator,
    model_validator,
)

Nickname = Annotated[str, Field(pattern=r"^[가-힣a-zA-Z0-9_]{2,16}$")]
Email = Annotated[str, Field(max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")]


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(Payload):
    email: Email
    password: SecretStr = Field(min_length=1, max_length=512)
    keep: bool = False


class Password(Payload):
    password: SecretStr

    @field_validator("password")
    @classmethod
    def check_length(cls, password):
        raw = password.get_secret_value()
        if len(raw) < 8 or len(raw.encode()) > 72:
            raise ValueError("비밀번호 길이 오류")
        return password


class Signup(Password):
    email: Email
    nickname: Nickname


class EmailAction(Payload):
    email: Email
    reset: bool


class Social(Payload):
    provider: Literal["google", "custom:naver"]
    keep: bool = False


class Exchange(Payload):
    code: str = Field(min_length=1, max_length=1024)


class Profile(Payload):
    nickname: Nickname
    likes: str = Field("", max_length=100)
    dislikes: str = Field("", max_length=100)
    station: str = Field("", max_length=50)
    avatar: str = Field("", pattern=r"^(?:[0-9a-f-]{36}/[0-9a-f]{32}\.webp)?$")


class Review(Payload):
    ordered_menu: str | None = Field(None, min_length=1, max_length=60, pattern=r"\S")
    menu_available: bool | None = None
    recommendation_helpful: bool | None = None
    rating: int = Field(ge=1, le=5)
    body: str = Field(min_length=1, max_length=500, pattern=r"\S")
    published: bool = False


class NewReview(Review):
    suggested_menu: str | None = Field(None, min_length=1, max_length=36, pattern=r"\S")
    place: str = Field(pattern=r"^google:g[0-9a-f]{64}$")


class Choice(BaseModel):
    style: Literal["자동", "가볍게", "든든하게"] = "자동"
    category: Literal["전체", "한식", "중식", "일식", "양식", "아시안", "분식"] = "전체"
    message: str = Field("", max_length=200)
    turn: int = Field(0, ge=0)


class Chat(Choice):
    model_config = ConfigDict(extra="forbid")
    action: Literal["start", "ask", "again"] = "ask"
    local_only: bool = False


class Point(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    x: float = Field(ge=124, le=132)
    y: float = Field(ge=33, le=39)


class Search(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    dish: str = Field(
        min_length=1, max_length=36, pattern=r"^[가-힣ㄱ-ㅎㅏ-ㅣa-zA-Z0-9 ·()_-]+$"
    )
    origin: str = Field(default="", max_length=50)
    point: Point | None = None
    radius: Literal[500, 1000, 2000, 3000, 5000, 10000] = 2000
    include_map: bool = False
    sort: Literal["accuracy", "distance", "time", "rating", "count", "verified"] = (
        "accuracy"
    )
    mode: Literal["none", "walk", "transit"] = "none"
    minutes: Literal[10, 20, 30, 45] = 30

    @field_validator("origin", "dish")
    @classmethod
    def clean_query(cls, value):
        return " ".join(value.split())

    @model_validator(mode="after")
    def origin_required(self):
        if self.sort == "time" and self.mode == "none":
            raise ValueError("Select a route mode")
        if bool(self.origin) == bool(self.point):
            raise ValueError("Choose one origin")
        return self


class MapView(BaseModel):
    model_config = ConfigDict(extra="forbid")
    center: Point
    level: int = Field(ge=1, le=19, strict=True)
    markers: list[Point] = Field(default_factory=list, max_length=10)


class Transfer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(min_length=3, max_length=320)
    confirm: Literal["위임"]


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["logout", "suspend", "restore", "USER", "MANAGER", "ADMIN"]


Name = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=36,
        pattern=r"^[가-힣ㄱ-ㅎㅏ-ㅣa-zA-Z0-9 ·()_-]+$",
    ),
]



class Dish(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Name
    active: bool
    image: str = Field("", max_length=512, pattern=r"^(?:https://[a-zA-Z0-9.-]+/storage/v1/object/public/meal-menus/[0-9a-f]{32}\.webp)?$")
    category: Literal["한식", "중식", "일식", "양식", "아시안", "분식"]
    style: Literal["가볍게", "든든하게"]
    tags: list[Literal["국물", "매콤", "시원"]] = Field(max_length=3)


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    search_id: str = Field(pattern=r"^[A-Za-z0-9_-]{32}$")
    place: str = Field(pattern=r"^google:g[a-f0-9]{64}$")
