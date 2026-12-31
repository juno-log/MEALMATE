from .schemas import Choice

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
