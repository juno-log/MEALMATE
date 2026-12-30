"""Initialize a fresh operations schema once with the bundled catalog."""
from .menu import MENU, TAGS


def defaults():
    rows = []

    def add(kind, **data):
        rows.append(dict(id=len(rows)+1, kind=kind, content=dict(data, active=True)))

    for category, dishes in MENU.items():
        for i, name in enumerate(dishes):
            add('menus', name=name, category=category, style='든든하게' if i<3 else '가볍게',
                tags=[t for t,names in TAGS.items() if name in names.split()])
    return dict(meta=[dict(key='revision',value=1)], catalog=rows)


if __name__ == '__main__':
    from .main import ops
    print('초기화 완료' if ops.rpc('seed', **defaults()) else '기존 운영 데이터 유지')
