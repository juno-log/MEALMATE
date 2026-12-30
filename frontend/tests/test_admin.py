import pytest
from streamlit.testing.v1 import AppTest


@pytest.mark.parametrize(
    "section",
    ["summary", "users", "menus", "places", "reviews", "logs", "system", "ranking"],
)
def test_admin_views(section, monkeypatch):
    from views import admin

    def fake(path, *args, **kwargs):
        if path == "admin/me":
            return {"id": "owner", "role": "SUPER_ADMIN"}
        if path == "admin/ranking":
            return {"settings": {}, "feedback": []}
        if path == "admin/users":
            return [
                {
                    "id": "other",
                    "email": "demo@example.org",
                    "role": "USER",
                    "blocked": False,
                }
            ]
        if path == "admin/reviews":
            return [
                {
                    "id": "1",
                    "nickname": "test",
                    "place": "sample",
                    "body": "sample",
                    "reports": [],
                }
            ]
        if path == "admin/summary":
            return {"reviews": 1, "daily": []}
        return []

    monkeypatch.setattr(admin, "api", fake)
    code = (
        """from common import S
from views import admin
S.user={'id':'owner'}
S.section=%r
admin.show()"""
        % section
    )
    t = AppTest.from_string(code, default_timeout=15).run()
    assert not t.exception and t.header[0].value == "운영 센터"
