"""Use private temporary classes. Never read an installed classroom or issue real codes."""
import os
import sqlite3
import sys
import types

import pytest

import classroom
from tools import create_classroom as cli


@pytest.fixture
def private(tmp_path, monkeypatch):
    monkeypatch.setenv("BIOHPS_CLASS_DIR", str(tmp_path / "private"))
    monkeypatch.setenv("BIOHPS_DEMO_DB", str(tmp_path / "demo.sqlite"))
    monkeypatch.setenv("BIOHPS_LOCAL_CLASS", "0")
    return classroom.database_path()


@pytest.mark.parametrize("count", [0, -1, 61, True, 1.0, "3"])
def test_class_size_guard(private, count):
    with pytest.raises(ValueError):
        classroom.create_classroom(count)
    assert not private.exists()


def test_project_directory_refused(monkeypatch):
    monkeypatch.setenv("BIOHPS_CLASS_DIR", str(classroom.ROOT / "demo_data"))
    with pytest.raises(ValueError):
        classroom.database_path()


def test_separate_credentials_and_no_overwrite(private):
    codes = classroom.create_classroom(2)
    assert set(codes) == {"teacher", "s1", "s2"}
    assert len(set(codes.values())) == 3
    assert private.is_file()
    assert not (private.parent.parent / "demo.sqlite").exists()
    data = private.read_bytes()
    assert all(code.encode() not in data and code.replace("-", "").encode() not in data
               for code in codes.values())
    conn = sqlite3.connect(private)
    try:
        rows = list(conn.execute("SELECT * FROM class_access"))
        assert len({salt for _, salt, _ in rows}) == 3
        assert all(len(salt) == 16 and len(digest) == 32 for _, salt, digest in rows)
    finally:
        conn.close()
    assert classroom.authenticate(private, codes["s1"].lower().replace("-", ""))[0] == "s1"
    assert classroom.authenticate(private, "T" + codes["s1"][2:]) is None
    assert classroom.authenticate(private, "02" + codes["s1"][2:]) is None
    for bad in (None, "", "s1", "teacher", "T" + "#" * 16, "A" * 100, "邀请码"):
        assert classroom.authenticate(private, bad) is None
    with pytest.raises(FileExistsError):
        classroom.create_classroom(2)
    assert private.read_bytes() == data


def test_capacity_and_cli(private, monkeypatch, capsys):
    # Check all seat numbers without spending 61 full production derivations.
    monkeypatch.setattr(classroom, "ROUNDS", 1000)
    assert cli.main(["--students", "60"]) == 0
    output = capsys.readouterr().out
    assert "教师" in output and "60号" in output
    assert len(classroom.members(private)) == 61
    assert cli.main(["--rotate", "60"]) == 0
    assert "60号" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        cli.main(["--students", "1"])
    with pytest.raises(SystemExit):
        cli.main(["--rotate", "61"])
    jobs = []
    monkeypatch.setattr(cli.subprocess, "call", lambda args, **kw: jobs.append(args) or 0)
    assert cli.main(["--run"]) == 0
    assert "127.0.0.1" in jobs[0] and "8511" in jobs[0] and "classroom.py" in jobs[0]


def test_guided_classroom_start(private, monkeypatch, capsys):
    monkeypatch.setattr(classroom, "ROUNDS", 1000)
    calls=[]
    monkeypatch.setattr(cli.subprocess, "call", lambda args, **kw: calls.append(args) or 0)
    answers=iter(['0','xc','61','2','n','2','y',''])
    monkeypatch.setattr('builtins.input',lambda _: next(answers))
    assert cli.main(['--start']) == 0 and not private.exists()
    assert cli.main(['--start']) == 0 and not calls
    before=classroom.members(private)
    assert len(before)==3 and '02号' in capsys.readouterr().out
    assert cli.main(['--start'])==0 and len(calls)==1 and '127.0.0.1' in calls[0]
    assert '02号' not in capsys.readouterr().out and classroom.members(private)==before


def test_rotation_preserves_records_and_other_sessions(private, monkeypatch):
    monkeypatch.setattr(classroom, "ROUNDS", 1000)
    codes = classroom.create_classroom(1)
    old = classroom.members(private)
    monkeypatch.setenv("BIOHPS_DEMO_DB", str(private))
    from inquiry import records
    records.initialize()
    conn = sqlite3.connect(private)
    try:
        conn.execute("INSERT INTO inquiry_reports(student,lesson,version,step,updated,data) "
                     "VALUES ('s1','J01','test',0,'now','{}')")
        conn.commit()
    finally:
        conn.close()
    new = classroom.rotate_code("s1")
    salts = classroom.members(private)
    assert old["teacher"] == salts["teacher"] and old["s1"] != salts["s1"]
    assert classroom.authenticate(private, codes["s1"]) is None
    assert classroom.authenticate(private, new) == ("s1", salts["s1"])
    assert len(records.reports("s1")) == 1


def test_app_signin_signout_and_revocation(private, monkeypatch):
    st = pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    routes = []
    mock_ui = types.ModuleType("inquiry.ui")
    mock_ui.student = lambda sid, stage: routes.append((sid, stage))
    mock_ui.teacher = lambda roster: routes.append(("teacher", roster))
    monkeypatch.setitem(sys.modules, "inquiry.ui", mock_ui)
    app = AppTest.from_file(str(classroom.ROOT / "classroom.py"), default_timeout=12)
    app.run()
    assert not app.exception and not private.exists() and not routes
    codes = classroom.create_classroom(2)
    app.run()

    def sign_in(code):
        app.text_input[0].set_value(code)
        app.button[0].click().run()
        assert not app.exception

    sign_in("teacher")
    assert not routes and app.error
    app.session_state["leftover"] = "do not retain"
    sign_in(codes["s2"])
    assert routes[-1] == ("s2", "初中")
    assert os.environ["BIOHPS_DEMO_DB"] == str(private)
    assert os.environ["BIOHPS_LOCAL_CLASS"] == "1"
    assert "leftover" not in app.session_state and "_class_code" not in app.session_state
    assert not app.text_input
    app.radio[0].set_value("高中").run()
    assert routes[-1] == ("s2", "高中")
    app.session_state["draft"] = "sample student explanation"
    app.sidebar.button[0].click().run()
    assert classroom.SESSION not in app.session_state and "draft" not in app.session_state
    sign_in(codes["teacher"])
    assert routes[-1] == ("teacher", {"s1": "01号", "s2": "02号"})
    assert not app.radio
    n = len(routes)
    classroom.rotate_code("teacher")
    app.run()
    assert not app.exception and len(routes) == n
    assert classroom.SESSION not in app.session_state and app.text_input
