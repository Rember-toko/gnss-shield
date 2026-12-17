"""Local dashboard launcher. No downloads, installations or bulk generation."""
import argparse
import importlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import threading
import urllib.error
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'src' / 'gnss_shield' / 'app.py'


def dependencies():
    failures = []
    for name in ('gnss_shield', 'streamlit', 'numpy', 'scipy', 'pandas',
                 'sklearn', 'pyarrow', 'plotly', 'pynmea2', 'cryptography.hazmat.primitives.ciphers.aead'):
        try:
            importlib.import_module(name)
        except Exception as exc:
            failures.append(f'{name}: {exc}')
    return failures


def healthy(port):
    try:
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/_stcore/health', timeout=1) as response:
            return response.status == 200 and response.read(32).strip() == b'ok'
    except (OSError, urllib.error.URLError):
        return False


def project_server(port, app=APP):
    """Recognize our existing Windows Streamlit command, including legacy launches."""
    if sys.platform != 'win32':
        return False
    command = ("Get-CimInstance Win32_Process | Where-Object { "
               "$_.Name -eq 'python.exe' -or $_.Name -eq 'pythonw.exe' } | "
               "Select-Object -ExpandProperty CommandLine | ConvertTo-Json -Compress")
    try:
        result = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive',
                                 '-Command', command], capture_output=True, text=True,
                                timeout=10, creationflags=subprocess.CREATE_NO_WINDOW)
        commands = json.loads(result.stdout or '[]')
        if isinstance(commands, str):
            commands = [commands]
        for value in commands:
            value = (value or '').replace('\\', '/').lower()
            correct_app = str(app).replace('\\', '/').lower() in value or app.relative_to(ROOT).as_posix().lower() in value
            explicit_port = f'--server.port {port}' in value or f'--server.port={port}' in value
            default_port = port == 8501 and '--server.port' not in value
            if '-m streamlit run' in value and correct_app and (explicit_port or default_port):
                return True
    except (OSError, subprocess.TimeoutExpired, ValueError):
        pass
    return False


def open_when_ready(port, stopped):
    for _ in range(60):
        if stopped.is_set():
            return
        if healthy(port):
            webbrowser.open(f'http://127.0.0.1:{port}')
            return
        stopped.wait(.5)
    print('Automatic browser launch timed out; open the printed URL manually.')


def main(app=APP, default_port=8501):
    parser = argparse.ArgumentParser(description='Start the GNSS Shield simulator dashboard')
    parser.add_argument('--check', action='store_true', help='validate startup dependencies without starting anything')
    parser.add_argument('--no-browser', action='store_true', help='do not open a browser automatically')
    parser.add_argument('--port', type=int, default=default_port)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error('port must be between 1024 and 65535')
    failures = dependencies()
    if failures:
        print('Startup dependencies failed:\n' + '\n'.join(failures))
        print('Repair the project environment using README.md; no automatic installation was attempted.')
        return 1
    if args.check:
        print('PASS: dashboard, simulator, I/Q and data dependencies import successfully.')
        print('Check only: no server, browser, downloads or bulk generation started.')
        return 0
    url = f'http://127.0.0.1:{args.port}'
    if healthy(args.port) and project_server(args.port, app):
        print(f'GNSS Shield is already running: {url}')
        print('Reusing the existing server; no duplicate process started.')
        if not args.no_browser:
            webbrowser.open(url)
        return 0
    with socket.socket() as probe:
        if probe.connect_ex(('127.0.0.1', args.port)) == 0:
            print(f'Port {args.port} is occupied by an unverified service.')
            print('Choose another local port with --port or stop that service yourself.')
            return 1
    print(f'Starting GNSS Shield: {url}', flush=True)
    print('Select scenarios inside the dashboard. Bulk generation is not started.', flush=True)
    print('Keep this window open. Press Ctrl+C to stop the server.', flush=True)
    stopped = threading.Event()
    if not args.no_browser:
        threading.Thread(target=open_when_ready, args=(args.port, stopped), daemon=True).start()
    process = None
    try:
        process = subprocess.Popen([sys.executable, '-m', 'streamlit', 'run', str(app),
                                    '--server.address', '127.0.0.1', '--server.port', str(args.port),
                                    '--server.headless', 'true', '--browser.gatherUsageStats', 'false'], cwd=ROOT)
        return process.wait()
    except KeyboardInterrupt:
        return 0
    finally:
        stopped.set()
        if process is not None and process.poll() is None:
            if sys.platform == 'win32':
                # The venv executable can have a child interpreter: clean the
                # exact process tree created here, never unrelated dashboards.
                subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               creationflags=subprocess.CREATE_NO_WINDOW)
            else:
                process.terminate()
            process.wait(timeout=10)


if __name__ == '__main__':
    raise SystemExit(main())
