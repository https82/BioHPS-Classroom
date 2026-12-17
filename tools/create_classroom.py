"""Teacher-only terminal setup for the optional local BioHPS classroom."""
import argparse
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import classroom


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="BioHPS 本机单班试用。仅在教师管理的私有终端使用，勿向公网开放。",
        epilog="默认在项目外相邻的 BioHPS_local_class 目录保存数据。可提前设置 BIOHPS_CLASS_DIR 指向专用私有目录。"
    )
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--students", type=int, metavar="人数", help="首次创建，1 至 60 人，不覆盖已有课堂")
    action.add_argument("--rotate", metavar="编号", help="重发单人邀请码，例如 03 或 teacher，旧登录下次操作时失效")
    action.add_argument("--run", action="store_true", help="在 127.0.0.1 启动独立课堂服务")
    args = parser.parse_args(argv)
    try:
        path = classroom.database_path()
        if args.students is not None:
            codes = classroom.create_classroom(args.students)
        elif args.rotate is not None:
            if not re.fullmatch(r"teacher|[0-9]{1,2}", args.rotate):
                parser.error("重发时请输入 teacher 或学生座号。")
            sid = "teacher" if args.rotate == "teacher" else f"s{int(args.rotate)}"
            codes = {sid: classroom.rotate_code(sid)}
        else:
            if not path.is_file():
                parser.error("请先运行 python tools/create_classroom.py --students 30，按实际人数调整。")
            classroom.members(path)
            return subprocess.call([sys.executable, "-m", "streamlit", "run", "classroom.py",
                                    "--server.address", "127.0.0.1", "--server.port", "8511",
                                    "--browser.gatherUsageStats", "false", "--server.fileWatcherType", "none"], cwd=ROOT)
    except FileExistsError:
        parser.error("已存在课堂，已拒绝覆盖。请运行 --run 或用 --rotate 重发单人邀请码。")
    except (OSError, sqlite3.Error):
        parser.error("无法读写课堂。请确认已创建课堂，并检查私有目录及读写权限。")
    except ValueError as exc:
        parser.error(str(exc))
    print(f"本机数据库　{path}")
    print("以下个人邀请码仅在此显示。请单独分发，不要投屏、拍照或上传。遗失时用 --rotate 重发。")
    for sid, code in codes.items():
        label = "教师" if sid == "teacher" else f"{int(sid[1:]):02d}号"
        print(f"{label}　{code}")
    print("启动本机试用　python tools/create_classroom.py --run")
    print("访问地址　http://127.0.0.1:8511　仅限本机，非生产部署。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
