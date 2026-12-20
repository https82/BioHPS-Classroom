"""Optional offline classroom entry point. Run this separately from app.py.

One local database per class. No Streamlit imports, database creation, or
environment changes on import: tools/create_classroom.py also uses this API.
"""
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import re
import secrets
import sqlite3

ROOT = Path(__file__).resolve().parent
SESSION = "_local_class_identity"
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
ROUNDS = 600_000


def database_path():
    """Never place a runtime classroom next to source files or inside demo_data."""
    folder = os.environ.get("BIOHPS_CLASS_DIR", "").strip()
    directory = Path(folder).expanduser() if folder else ROOT.parent / "BioHPS_local_class"
    path = directory.resolve() / "classroom.sqlite3"
    if path.is_symlink() or path.is_relative_to(ROOT):
        raise ValueError("请将 BIOHPS_CLASS_DIR 设为项目目录以外的专用私有目录。")
    return path


@contextmanager
def _open(path):
    # mode=rw intentionally fails on missing databases. Opening the classroom
    # should never initialize a fresh user store or open the demo database.
    conn = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=10)
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def _derive(secret, salt):
    return hashlib.pbkdf2_hmac("sha256", secret.encode("ascii"), salt, ROUNDS)


def _new_code(sid):
    prefix = "T" if sid == "teacher" else f"{int(sid[1:]):02d}"
    groups = ["".join(secrets.choice(ALPHABET) for _ in range(4)) for _ in range(4)]
    secret = prefix + "".join(groups)
    salt = secrets.token_bytes(16)
    return "-".join([prefix] + groups), salt, _derive(secret, salt)


def create_classroom(count):
    if type(count) is not int or not 1 <= count <= 60:
        raise ValueError("学生人数必须为 1 至 60 的整数。")
    path = database_path()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    # An exclusive create, even if two teachers run setup at the same time.
    os.close(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
    credentials = {}
    with _open(path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            "CREATE TABLE class_access (sid TEXT PRIMARY KEY, salt BLOB NOT NULL, "
            "digest BLOB NOT NULL)"
        )
        for sid in ["teacher"] + [f"s{i}" for i in range(1, count + 1)]:
            code, salt, digest = _new_code(sid)
            conn.execute("INSERT INTO class_access VALUES (?,?,?)", (sid, salt, digest))
            credentials[sid] = code
    return credentials


def rotate_code(sid):
    """Revoke one code and its sessions without replacing classwork or other users."""
    path = database_path()
    with _open(path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        if not conn.execute("SELECT 1 FROM class_access WHERE sid=?", (sid,)).fetchone():
            raise ValueError("本班没有这个编号。")
        code, salt, digest = _new_code(sid)
        conn.execute("UPDATE class_access SET salt=?, digest=? WHERE sid=?", (salt, digest, sid))
    return code


def authenticate(path, entered):
    if not isinstance(entered, str) or len(entered) > 40 or not entered.isascii():
        return None
    secret = entered.replace("-", "").replace(" ", "").upper()
    match = re.fullmatch(r"(T|[0-9]{2})[" + ALPHABET + r"]{16}", secret)
    if not match:
        return None
    sid = "teacher" if match[1] == "T" else "s" + str(int(match[1]))
    with _open(path) as conn:
        found = conn.execute("SELECT salt, digest FROM class_access WHERE sid=?", (sid,)).fetchone()
    if found and secrets.compare_digest(found[1], _derive(secret, found[0])):
        # Only a session identity and rotation marker survive successful sign-in.
        return sid, found[0].hex()
    return None


def members(path):
    with _open(path) as conn:
        salts = {sid: salt.hex() for sid, salt in conn.execute("SELECT sid, salt FROM class_access")}
    count = len(salts) - 1
    if not 1 <= count <= 60 or set(salts) != {"teacher", *(f"s{i}" for i in range(1, count + 1))}:
        raise ValueError("课堂名单不完整，请联系本机管理员。")
    return salts


def _clear(st):
    st.session_state.clear()
    st.query_params.clear()


def _login(st, path):
    _, center, _ = st.columns([1, 2, 1])
    with center:
        st.caption("探知 · BIOHPS　 /　校内单班试用")
        st.title("进入探究课堂")
        st.write("请使用老师单独发给你的邀请码。系统会识别对应的座号或教师身份。")
        with st.form("class_signin", clear_on_submit=True):
            entered = st.text_input("个人邀请码", type="password", max_chars=40,
                                    autocomplete="off", key="_class_code")
            submit = st.form_submit_button("进入课堂", type="primary", use_container_width=True)
        if submit:
            identity = authenticate(path, entered)
            if identity:
                _clear(st)
                st.session_state[SESSION] = identity
                st.rerun()
            st.error("邀请码无效或已更换，请检查完整编号。")
        st.caption("仅填匿名学习内容。请勿输入姓名、联系方式或健康记录。共用设备时请先退出再换人。")


def main():
    import streamlit as st

    st.set_page_config(page_title="探知 · BioHPS 探究课堂", layout="wide")
    try:
        path = database_path()
        if not path.is_file():
            _clear(st)
            st.title("探知 · 课堂尚未创建")
            st.info("请教师在本机项目目录中运行以下命令，按班级人数替换 30，创建后刷新。")
            st.code("python tools/create_classroom.py --students 30")
            return
        salts = members(path)
    except (OSError, ValueError, sqlite3.Error):
        _clear(st)
        st.error("课堂数据暂时不可用。请教师检查私有目录和已创建的课堂，系统不会改用演示数据。")
        return

    identity = st.session_state.get(SESSION)
    if identity is None:
        _login(st, path)
        return
    if (not isinstance(identity, tuple) or len(identity) != 2 or
            identity[0] not in salts or salts[identity[0]] != identity[1]):
        _clear(st)
        st.rerun()
        return

    sid = identity[0]
    roster = {f"s{i}": f"{i:02d}号" for i in range(1, len(salts))}
    st.sidebar.caption("探知 · 单班试用")
    st.sidebar.subheader("教师工作台" if sid == "teacher" else f"学生 · {roster[sid]}")
    if st.sidebar.button("退出课堂", use_container_width=True):
        _clear(st)
        st.rerun()
        return
    st.sidebar.caption("仅限本机试用。记录保存在本机，切换使用者前请退出。")

    # The Streamlit server is dedicated to one fixed classroom per process.
    os.environ["BIOHPS_DEMO_DB"] = str(path)
    os.environ["BIOHPS_LOCAL_CLASS"] = "1"
    from inquiry.ui import student, teacher
    from inquiry.interior import styles
    st.html("<style>"+styles()+"</style>")
    if sid == "teacher":
        with st.container(key="interior_review"):
            teacher(roster)
    else:
        stage = st.sidebar.radio("学段", ("初中", "高中"),key='class_stage')
        with st.container(key="interior_lab"):
            student(sid, stage)


if __name__ == "__main__":
    main()
