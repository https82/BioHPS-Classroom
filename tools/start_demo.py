"""Start one local demo per project and database. Keep the console open while using it."""
import argparse
from contextlib import contextmanager
from hashlib import sha256
import http.client
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
HOST = '127.0.0.1'
PORTS = range(8518, 8550)
PROBE = """
import streamlit, pptx, requests
from importlib.metadata import version
from packaging.requirements import Requirement
for line in open('requirements.txt', encoding='utf-8-sig'):
    if line.strip() and not line.lstrip().startswith('#'):
        req = Requirement(line.strip())
        if req.name != 'pytest' and version(req.name) not in req.specifier:
            raise RuntimeError(line)
"""


def available(executable, env):
    try:
        return subprocess.run([executable, '-c', PROBE], cwd=ROOT, env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=30).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def interpreter(env, check):
    venv = ROOT / '.venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    for candidate in dict.fromkeys((venv, Path(sys.executable))):
        if candidate.is_file() and available(candidate, env):
            return candidate
    if check:
        raise RuntimeError('当前 Python 未找到完整依赖。双击 Start_BioHPS.cmd 可联网准备独立环境。')
    print('正在准备独立运行环境。首次安装依赖需要联网，请保持窗口打开。', flush=True)
    # A partial portable bundle or a foreign PYTHONPATH must not shadow this venv.
    env.pop('PYTHONPATH', None)
    if not venv.is_file():
        subprocess.run([sys.executable, '-m', 'venv', ROOT / '.venv'], check=True, env=env)
    subprocess.run([venv, '-m', 'pip', 'install', '--disable-pip-version-check',
                    '-r', 'requirements.txt'], cwd=ROOT, check=True, env=env)
    if not available(venv, env):
        raise RuntimeError('依赖仍无法载入，请将完整压缩包解压到新目录后重试。')
    return venv


def free_port():
    for port in PORTS:
        with socket.socket() as probe:
            if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            try:
                probe.bind((HOST, port))
            except OSError:
                continue
            return port
    raise RuntimeError('本机 8518 至 8549 端口均不可用，请检查本机网络设置或关闭不用的服务。')


def healthy(port, script=False):
    client = http.client.HTTPConnection(HOST, port, timeout=25 if script else 1)
    try:
        client.request('GET', '/_stcore/' + ('script-health-check' if script else 'health'))
        response = client.getresponse()
        return response.status == 200 and response.read(16).strip() == b'ok'
    except (OSError, http.client.HTTPException):
        return False
    finally:
        client.close()


@contextmanager
def launch_lock(file):
    """The OS releases this lock even if the window was abruptly closed."""
    with file.open('a+b') as handle:
        handle.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except (PermissionError, BlockingIOError):
            yield False
        else:
            yield True


def reopen(port, browser):
    dest = '' if (ROOT / 'inquiry' / 'atlas.py').is_file() else '?view=studio'
    url = f'http://{HOST}:{port}/'+dest
    print('本机学习入口　' + url, flush=True)
    if browser:
        try:
            if webbrowser.open(url):
                return
        except (OSError, webbrowser.Error):
            pass
        print('未能调用默认浏览器，请复制上面的网址打开。')


def serve(executable, env, marker, browser):
    port = free_port()
    command = [executable, '-m', 'streamlit', 'run', 'app.py',
               '--server.address', HOST, '--server.port', str(port),
               '--server.headless', 'true', '--server.fileWatcherType', 'none',
               '--server.scriptHealthCheckEnabled', 'true', '--browser.gatherUsageStats', 'false']
    print('正在启动本机演示并检查首页，请稍候。', flush=True)
    server = subprocess.Popen(command, cwd=ROOT, env=env)
    try:
        deadline = time.monotonic() + 45
        while not healthy(port):
            if server.poll() is not None or time.monotonic() >= deadline:
                raise RuntimeError('本机服务启动失败，请检查上方提示后再试。')
            time.sleep(0.25)
        if server.poll() is not None or not healthy(port, script=True):
            raise RuntimeError('服务已响应，但页面载入失败。请检查上方报错及演示目录的读写权限。')
        marker.write_text(str(port), encoding='ascii')
        print('请保持本窗口打开。关闭后，重新双击 Start_BioHPS.cmd 即可恢复访问。')
        reopen(port, browser)
        return server.wait()
    finally:
        if server.poll() is None:
            server.terminate()
            server.wait()
        marker.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description='探知 · BioHPS 本机演示')
    parser.add_argument('--check', action='store_true', help='仅检查依赖，不安装或启动')
    parser.add_argument('--no-browser', action='store_true', help='仅打印网址，不打开浏览器')
    args = parser.parse_args(argv)
    if sys.version_info < (3, 10):
        raise RuntimeError('需 Python 3.10 或更高版本，建议 3.12。')
    if not all((ROOT / f).is_file() for f in ('app.py', 'requirements.txt', 'inquiry/studio.py')):
        raise RuntimeError('文件不全，请先完整解压项目，再从解压目录双击启动。')
    env = dict(os.environ, PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
    if (ROOT / 'runtime' / 'streamlit').is_dir():
        env['PYTHONPATH'] = os.pathsep.join(filter(None, (str(ROOT / 'runtime'), env.get('PYTHONPATH'))))
    if args.check:
        print('依赖可用　' + str(interpreter(env, True)))
        return 0
    db = env.get('BIOHPS_DEMO_DB', '').strip() or 'demo_data/class_demo.sqlite'
    identity = os.path.normcase(str((ROOT / Path(db).expanduser()).resolve()))
    # Reuse an existing server only when it actually serves this code version.
    # An earlier classroom can remain connected while its current session finishes.
    key = sha256(identity.encode())
    for folder in (ROOT, ROOT / 'inquiry'):
        for source in sorted(folder.glob('*.py')):
            key.update(source.name.encode())
            key.update(source.read_bytes())
    marker = ROOT / '.cache' / ('local-' + key.hexdigest()[:16] + '.port')
    marker.parent.mkdir(exist_ok=True)
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        with launch_lock(marker.with_suffix('.lock')) as owner:
            if owner:
                marker.unlink(missing_ok=True)
                print('正在检查 BioHPS 运行环境……', flush=True)
                return serve(interpreter(env, False), env, marker, not args.no_browser)
            try:
                port = int(marker.read_text(encoding='ascii'))
            except (OSError, ValueError):
                port = None
            if port in PORTS and healthy(port):
                reopen(port, not args.no_browser)
                return 0
        time.sleep(0.3)
    raise RuntimeError('另一个启动窗口尚未就绪，请检查该窗口中的进度和错误提示。')


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print('已停止本机演示。')
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        print(f'启动失败　{exc}', file=sys.stderr)
        print('如需立即查看研究课，请用浏览器打开配套的 BioHPS_Studio.html。', file=sys.stderr)
        raise SystemExit(1)
