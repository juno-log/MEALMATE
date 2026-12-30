import time
import pytest
from fastapi import HTTPException

from app import operations as ops, sessions
from app.seed import defaults
from test_sessions import env


def test_idempotent_seed_and_atomic_catalog():
    assert ops.rpc('seed', **defaults()) is False
    menus = ops.catalog('menus')
    same = [m for m in menus if m['category']=='한식' and m['style']=='가볍게']
    for m in same[:-1]:
        ops.change('owner', 'menus', m['id'])
    before = ops.revision(), ops.history(), ops.catalog('menus')
    with pytest.raises(HTTPException) as error:
        ops.change('owner', 'menus', same[-1]['id'])
    assert error.value.status_code == 409
    assert before == (ops.revision(), ops.history(), ops.catalog('menus'))


def test_daily_limit_and_sessions(env):
    now = int(time.time())
    sessions.track('a', 'one', now+300)
    sessions.track('a', 'one', now+400)
    sessions.track('b', 'one', now+400)
    sessions.track('c', 'two', now+300)
    sessions.track('d', 'two', now-3)
    assert sessions.active_count() == 3
    sessions.forget('one')
    assert sessions.active_count() == 1
    sessions.forget('two','c')
    assert sessions.active_count() == 0
    ops.reserve('kakao_keyword', 1)
    with pytest.raises(HTTPException) as error:
        ops.reserve('kakao_keyword', 1)
    assert error.value.status_code == 429
    assert ops.totals()['daily'][-1]['kakao_keyword'] == 1


def test_config_and_error_history():
    ops.save_ranking({'weight': 2}, 'owner')
    assert ops.ranking() == {'weight': 2}
    assert len(ops.history()) == 1
    for i in range(52):
        ops.failure('/api/test', 400+i)
    assert [r['status'] for r in ops.failures()] == list(range(451,431,-1))
