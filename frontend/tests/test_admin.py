import pytest
from streamlit.testing.v1 import AppTest


@pytest.mark.parametrize(
    "section",
    ["summary", "users", "menus", "reviews", "logs", "system", "ranking"],
)
def test_admin_views(section, monkeypatch):
    from views import admin

    def fake(path, *args, **kwargs):
        if path == "admin/me":
            return {"id": "owner", "role": "SUPER_ADMIN"}
        if path == "admin/ranking":
            return {"settings": {"weights": {"menu": 60, "category": 40}, "rules": {"국밥": {}}}, "feedback": []}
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
            return {"reviews": 1, "daily": [{"day":"2026-12-29", "search": 2}], "maps": {
                "enabled": True, "limits": {key: {"used":8, "limit":10} for key in ("places","routes","static")}
            }}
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
    assert not t.json
    if section == "ranking":
        assert not t.text_area
        t.number_input[0].set_value(0).run()
        assert t.warning and t.button[-1].disabled
    if section == "summary":
        assert any("한도 임박" in item.proto.body for item in t.get("html"))
