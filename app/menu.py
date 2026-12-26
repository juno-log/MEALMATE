from typing import Literal
from pydantic import BaseModel, Field

MENU = {
    "한식": ("돼지국밥", "갈비탕", "들깨수제비", "비빔밥", "도토리묵", "콩국수"),
    "중식": ("짬뽕", "짜장면", "마파두부덮밥", "중국냉면", "청경채볶음", "완탕"),
    "일식": ("돈카츠", "규동", "라멘", "냉소바", "초밥", "두부샐러드"),
    "양식": ("치즈버거", "라자냐", "크림파스타", "시저샐러드", "토마토수프", "샌드위치"),
    "아시안": ("팟타이", "나시고렝", "카오팟", "월남쌈", "쌀국수", "분짜"),
    "분식": ("떡볶이", "라볶이", "치즈김밥", "어묵탕", "잔치국수", "야채김밥"),
}
TAGS = {
    "국물": "돼지국밥 갈비탕 들깨수제비 짬뽕 완탕 라멘 토마토수프 쌀국수 어묵탕 잔치국수",
    "매콤": "짬뽕 마파두부덮밥 떡볶이 라볶이",
    "시원": "냉소바 중국냉면 콩국수 도토리묵",
}
KEYWORDS = {"국물": ("국물", "뜨끈", "따뜻"), "매콤": ("매콤", "매운", "맵게"),
            "시원": ("시원", "차가운", "더워")}


class Choice(BaseModel):
    style: Literal["자동", "가볍게", "든든하게"] = "자동"
    category: Literal["전체", "한식", "중식", "일식", "양식", "아시안", "분식"] = "전체"
    message: str = Field("", max_length=200)
    turn: int = Field(0, ge=0)


PLACES = [
        ("정성식당", 25, 18, 22, (4.7, 381), (4.8, 512)),
        ("오늘의 부엌", 14, 12, 18, (4.9, 212), (4.6, 327)),
        ("소담 한 상", 42, 28, 24, (4.5, 593), (4.7, 611)),
    ]


def recommend(q: Choice, dishes=None):
    from .operations import catalog
    category = next((c for c in MENU if c in q.message), q.category)
    style = next((s for s in ("가볍게", "든든하게") if s[:2] in q.message), q.style)
    tags = [t for t,keys in KEYWORDS.items() if any(k in q.message for k in keys)]
    ranked, positions = [], {}
    for item in (catalog('menus') if dishes is None else dishes):
        cuisine,weight,dish=item['category'],item['style'],item['name']
        if not item['active'] or category not in ('전체',cuisine) or style not in ('자동',weight):
            continue
        matches = [tag for tag in tags if tag in item['tags']]
        score=len(matches)+3*(dish in q.message)
        i=positions.get(cuisine,0)
        positions[cuisine]=i+1
        ranked.append((-score,i,dict(name=dish,category=cuisine,style=weight,tags=matches,**({"image":item["image"]} if item.get("image") else {}))))
    ranked.sort(key=lambda x:x[:2])
    return [ranked[(q.turn+i)%len(ranked)][2] for i in range(min(5,len(ranked)))]


def places(platform, minutes, mode, sort):
    from .operations import catalog
    rows=[]
    source='naver' if platform=='네이버' else 'google'
    for p in catalog('places'):
        time=p[{'도보':'walk','버스':'bus','지하철':'rail'}[mode]]
        if p['active'] and time<=minutes:
            rows.append(dict(id=p['id'],name=p['name'],minutes=time,rating=p[source],count=p[source+'_count']))
    return sorted(rows,key=lambda p:p['minutes'] if sort=='시간' else -p[sort])
