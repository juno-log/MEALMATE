"""Initialize a fresh operations schema once with the bundled catalog."""
from .menu import MENU, TAGS, PLACES


def defaults():
    rows = []

    def add(kind, **data):
        rows.append(dict(id=len(rows)+1, kind=kind, content=dict(data, active=True)))

    for category, dishes in MENU.items():
        for i, name in enumerate(dishes):
            add('menus', name=name, category=category, style='든든하게' if i<3 else '가볍게',
                tags=[t for t,names in TAGS.items() if name in names.split()])
    for name,walk,bus,rail,n,g in PLACES:
        add('places', name=name, walk=walk, bus=bus, rail=rail,
            naver=n[0], naver_count=n[1], google=g[0], google_count=g[1])
    return dict(meta=[dict(key='revision',value=1)], catalog=rows)


if __name__ == '__main__':
    from .main import ops
    print('초기화 완료' if ops.rpc('seed', **defaults()) else '기존 운영 데이터 유지')
