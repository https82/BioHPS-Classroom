"""Public demo storage errors must leave an independent way to teach."""
from pathlib import Path
import sqlite3

import pytest
from streamlit.testing.v1 import AppTest

import demo_store


def open_demo(monkeypatch, path, view='studio'):
    monkeypatch.delenv('BIOHPS_LOCAL_CLASS', raising=False)
    monkeypatch.setenv('BIOHPS_DEMO_DB', str(path))
    app = AppTest.from_file(str(Path(__file__).parents[1] / 'app.py'), default_timeout=30)
    app.query_params['view'] = view
    return app.run()


def check_recovery(app, secret):
    assert not app.exception and not app.error
    assert any('暂时无法读写演示记录' in w.value for w in app.warning)
    assert any(w.label == '下载离线研究页' for w in app.get('download_button'))
    assert app.button(key='demo_storage_retry').label == '重新连接'
    page = ''.join(str(w.value) for name in ('markdown', 'caption', 'warning', 'info')
                   for w in getattr(app, name))
    assert str(secret) not in page


def test_blocked_parent_independent_trial_and_retry(tmp_path, monkeypatch):
    # A regular file in place of a parent directory reliably blocks mkdir on Windows and Unix.
    blocker = tmp_path / 'private_storage_name'
    blocker.write_bytes(b'original')
    app = open_demo(monkeypatch, blocker / 'records.sqlite')
    check_recovery(app, blocker.name)
    app.button(key='demo_storage_retry').click().run()
    check_recovery(app, blocker.name)
    app.button(key='demo_storage_trial').click().run()
    assert not app.exception and not app.error and not app.warning
    assert app.radio(key='sc_choice').value == 'H24'
    app.button(key='sc_exit').click().run()
    check_recovery(app, blocker.name)
    assert blocker.read_bytes() == b'original'
    # Restore the original location, keeping the same session and bookmark.
    blocker.rename(tmp_path / 'preserved_blocker')
    app.button(key='demo_storage_retry').click().run()
    assert not app.exception and not app.error
    assert app.radio(key='ix_active_s1_初中view').value == '自主研究'
    assert (blocker / 'records.sqlite').is_file()


@pytest.mark.parametrize('broken', ['directory', 'invalid'])
def test_existing_storage_never_replaced(tmp_path, monkeypatch, broken):
    path = tmp_path / 'private_storage_name.sqlite'
    if broken == 'directory':
        path.mkdir()
    else:
        path.write_bytes(b'Keep this damaged database unchanged.' * 100)
    app = open_demo(monkeypatch, path, 'review')
    check_recovery(app, path.name)
    if broken == 'directory':
        assert path.is_dir() and not list(path.iterdir())
    else:
        assert path.read_bytes() == b'Keep this damaged database unchanged.' * 100


def test_read_only_storage_after_startup_preserves_data(tmp_path, monkeypatch):
    path = tmp_path / 'private_storage_name.sqlite'
    demo_store.initialize(path)
    with demo_store.database(path) as db:
        db.execute("INSERT INTO assignments(created_at,stage,chapter,note) VALUES ('2026','初中','草地','保存原始记录')")

    def read_only(path=None):
        source = path or demo_store.db_path()
        db = sqlite3.connect(Path(source).as_uri()+'?mode=ro', uri=True)
        db.row_factory = sqlite3.Row
        return db

    # Main schema exists, but the first inquiry visit needs to create new tables.
    with monkeypatch.context() as patch:
        patch.setattr(demo_store, 'connect', read_only)
        app = open_demo(monkeypatch, path)
        check_recovery(app, path.name)
    app.button(key='demo_storage_retry').click().run()
    assert not app.exception and app.radio(key='ix_active_s1_初中view').value == '自主研究'
    # If writes fail during an explicit reset, retry must not replay the reset.
    app.button(key='db_role_switch').click().run()
    app.checkbox(key='db_reset_confirm').check().run()
    with monkeypatch.context() as patch:
        patch.setattr(demo_store, 'connect', read_only)
        app.button(key='db_reset_demo').click().run()
        check_recovery(app, path.name)
    app.button(key='demo_storage_retry').click().run()
    assert not app.exception and not app.error
    assert [x['note'] for x in demo_store.active_assignments()] == ['保存原始记录']
