"""Launcher tests do not open a browser, install packages or start a real service."""
from pathlib import Path
import socket
import sys
from unittest.mock import Mock

import pytest
from tools import start_demo as demo


@pytest.fixture
def project(tmp_path, monkeypatch):
    root = tmp_path / '课堂 演示 & 测试'
    (root / 'inquiry').mkdir(parents=True)
    for filename in ('app.py', 'requirements.txt', 'inquiry/studio.py'):
        (root / filename).touch()
    monkeypatch.setattr(demo, 'ROOT', root)
    monkeypatch.setenv('BIOHPS_DEMO_DB', str(tmp_path / '匿名 演示.sqlite'))
    monkeypatch.setenv('PYTHONPATH', 'prepared')
    return root


def test_check_only_never_installs_or_starts(project, monkeypatch):
    monkeypatch.setattr(demo, 'available', lambda *args: False)
    monkeypatch.setattr(demo.subprocess, 'run', lambda *a, **kw: pytest.fail('unexpected install'))
    with pytest.raises(RuntimeError, match='依赖'):
        demo.main(['--check'])
    monkeypatch.setattr(demo, 'available', lambda *args: True)
    assert demo.main(['--check']) == 0
    assert not (project / '.cache').exists()


def test_choose_a_free_port_even_if_first_is_another_app(monkeypatch):
    with socket.socket() as taken, socket.socket() as other:
        taken.bind((demo.HOST, 0))
        taken.listen()
        first = taken.getsockname()[1]
        other.bind((demo.HOST, 0))
        second = other.getsockname()[1]
        other.close()
        monkeypatch.setattr(demo, 'PORTS', [first, second])
        assert demo.free_port() == second
        monkeypatch.setattr(demo, 'PORTS', [first])
        with pytest.raises(RuntimeError, match='端口'):
            demo.free_port()


def test_repeat_launch_reuses_live_process_only(project, monkeypatch):
    started = []
    seen = []
    monkeypatch.setattr(demo, 'available', lambda *args: True)
    monkeypatch.setattr(demo, 'healthy', lambda port: port == 8520)
    monkeypatch.setattr(demo, 'reopen', lambda *args: seen.append(args))

    def serve(executable, env, marker, browser):
        assert not marker.exists()
        assert env['PYTHONPATH'] == 'prepared' and env['BIOHPS_DEMO_DB'].endswith('匿名 演示.sqlite')
        assert not browser
        started.append(marker)
        marker.write_text('8520', encoding='ascii')
        assert demo.main([]) == 0
        return 0

    monkeypatch.setattr(demo, 'serve', serve)
    assert demo.main(['--no-browser']) == 0
    assert seen == [(8520, True)]
    # Simulate abrupt termination by leaving an old port file without a lock.
    assert demo.main(['--no-browser']) == 0
    assert len(started) == 2 and started[0] == started[1]
    monkeypatch.setenv('BIOHPS_DEMO_DB', str(project / '样例 匿名 演示.sqlite'))
    assert demo.main(['--no-browser']) == 0
    assert started[-1] != started[0]


@pytest.mark.parametrize('script_ok', [False, True])
def test_health_must_cover_page_before_opening(project, monkeypatch, script_ok):
    checks = []
    opened = []
    server = Mock()
    server.poll.return_value = None
    server.wait.return_value = 0
    marker = project / 'test.port'
    popen = Mock(return_value=server)
    monkeypatch.setattr(demo.subprocess, 'Popen', popen)
    monkeypatch.setattr(demo, 'free_port', lambda: 8521)
    monkeypatch.setattr(demo.webbrowser, 'open', lambda url: opened.append(url) or True)

    def healthy(port, script=False):
        assert not marker.exists() and not opened
        checks.append((port, script))
        return not script or script_ok

    monkeypatch.setattr(demo, 'healthy', healthy)
    if script_ok:
        assert demo.serve(Path(sys.executable), {}, marker, True) == 0
        assert opened == ['http://127.0.0.1:8521/?view=studio']
    else:
        with pytest.raises(RuntimeError, match='页面载入失败'):
            demo.serve(Path(sys.executable), {}, marker, True)
        assert not opened
    assert not marker.exists()
    assert checks == [(8521, False), (8521, True)]
    command = popen.call_args.args[0]
    assert command[command.index('--server.address') + 1] == '127.0.0.1'
    assert command[command.index('--server.port') + 1] == '8521'
    server.terminate.assert_called_once()


def test_probe_uses_project_requirements():
    # Catch malformed line parsing and dependency mismatches on release builds.
    assert demo.available(Path(sys.executable), dict(demo.os.environ))
