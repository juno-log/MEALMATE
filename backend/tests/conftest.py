import json
import subprocess
from threading import Lock

import pytest
import fakeredis
from fastapi import HTTPException
from app import main
from app.seed import defaults


@pytest.fixture(scope='session')
def postgres():
    # Run the real SQL in a single isolated PGlite instance, never the .env project.
    process = subprocess.Popen(['node', 'tests/operations.mjs'], stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, text=True, encoding='utf8')
    try:
        assert process.stdout.readline().strip() == 'ready'
        yield process
    finally:
        process.stdin.close()
        process.wait(timeout=15)


@pytest.fixture(autouse=True)
def isolated_catalog(monkeypatch, postgres):
    store = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr(main.sessions, 'store', store)
    monkeypatch.setattr(main, 'cache', store)
    lock = Lock()

    def rpc(op, **payload):
        with lock:
            postgres.stdin.write(json.dumps([op, payload])+'\n')
            postgres.stdin.flush()
            reply = json.loads(postgres.stdout.readline())
        if reply.get('code') in ('PT409', '23505'):
            main.ops.conflict(reply['code'])
        if reply.get('code') == 'PT404':
            raise HTTPException(404)
        assert 'result' in reply, reply
        return reply['result']

    monkeypatch.setattr(main.ops, 'rpc', rpc)
    rpc('reset')
    assert rpc('seed', **defaults())
