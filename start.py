from __future__ import annotations

import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Optional

IS_WINDOWS = os.name == "nt"


ROOT = Path(__file__).resolve().parent
BACKEND_DIR = ROOT / "telegram-sentinel" / "backend"
MINIAPP_DIR = ROOT / "telegram-miniapp"
BOT_DIR = ROOT / "telegram-sentinel" / "telegram-bot"


def _which(cmd: str) -> Optional[str]:
    from shutil import which

    return which(cmd)


def _run(cmd: list[str], cwd: Path) -> int:
    return subprocess.call(cmd, cwd=str(cwd))

def ensure_node_deps() -> None:
    if not (MINIAPP_DIR / "package.json").exists():
        raise RuntimeError(f"Missing {MINIAPP_DIR / 'package.json'}")
    node_modules = MINIAPP_DIR / "node_modules"
    if node_modules.exists():
        return
    npm = _which("npm.cmd") or _which("npm")
    if not npm:
        raise RuntimeError("npm not found (install Node.js)")
    print("[TeleSafe] Installing miniapp deps (npm install)...")
    rc = subprocess.call([npm, "install"], cwd=str(MINIAPP_DIR))
    if rc != 0:
        raise RuntimeError("npm install failed")

def ensure_python_deps() -> None:
    req = ROOT / "requirements.txt"
    if not req.exists():
        raise RuntimeError(f"Missing {req}")

    print("[TeleSafe] Installing python deps (once)...")
    rc = _run([sys.executable, "-m", "pip", "install", "-r", str(req)], cwd=ROOT)
    if rc != 0:
        raise RuntimeError("pip install failed")


def _extract_vite_local_url(line: str) -> Optional[str]:
    if "Local:" not in line:
        return None
    i = line.find("http")
    if i == -1:
        return None
    return line[i:].strip()

_last_miniapp_url: Optional[str] = None

def _pipe(prefix: str, p: subprocess.Popen) -> None:
    assert p.stdout is not None
    for line in iter(p.stdout.readline, ""):
        if not line:
            break
        sys.stdout.write(f"{prefix}{line}")
        sys.stdout.flush()
        global _last_miniapp_url
        if prefix.startswith("[miniapp] "):
            url = _extract_vite_local_url(line)
            if url:
                _last_miniapp_url = url


def spawn(name: str, cmd: list[str], cwd: Path) -> subprocess.Popen:
    kwargs = {}
    if IS_WINDOWS:
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP

    p = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        **kwargs,
    )
    t = threading.Thread(target=_pipe, args=(f"[{name}] ", p), daemon=True)
    t.start()
    return p


def main() -> int:
    print("[TeleSafe] Simple start")
    print(f"[TeleSafe] Root: {ROOT}")

    if not (BACKEND_DIR / "main.py").exists():
        print("[TeleSafe] ERROR: backend not found:", BACKEND_DIR / "main.py")
        return 1
    if not (BOT_DIR / "bot.py").exists():
        print("[TeleSafe] ERROR: bot not found:", BOT_DIR / "bot.py")
        return 1
    if not (MINIAPP_DIR / "package.json").exists():
        print("[TeleSafe] ERROR: miniapp not found:", MINIAPP_DIR / "package.json")
        return 1

    try:
        _cleanup_leftovers()
    except Exception:
        pass

    try:
        ensure_python_deps()
        ensure_node_deps()
    except Exception as e:
        print(f"[TeleSafe] ERROR during install: {e}")
        print("[TeleSafe] Try manually:")
        print("  py -m pip install -r requirements.txt")
        print("  cd telegram-miniapp && npm install")
        return 1

    npm = _which("npm.cmd") or _which("npm")
    if not npm:
        print("[TeleSafe] ERROR: npm not found")
        return 1

    print("[TeleSafe] Starting backend http://localhost:8020 ...")
    backend = spawn(
        "backend",
        [sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8020", "--reload"],
        BACKEND_DIR,
    )
    time.sleep(1.5)

    print("[TeleSafe] Starting miniapp (requested http://localhost:5173) ...")
    miniapp = spawn("miniapp", [npm, "run", "dev", "--", "--port", "5173"], MINIAPP_DIR)

    for _ in range(40):
        if _last_miniapp_url:
            break
        time.sleep(0.25)

    if _last_miniapp_url:
        print(f"[TeleSafe] Miniapp is running at {_last_miniapp_url}")
        if ":5173/" not in _last_miniapp_url:
            print("[TeleSafe] NOTE: 5173 was busy, Vite picked another port.")
            print("[TeleSafe] Run ngrok for THAT port and put HTTPS into telegram-sentinel/telegram-bot/config.py MINI_APP_URL.")
    else:
        print("[TeleSafe] NOTE: couldn't detect Vite Local URL yet; check the [miniapp] logs above.")

    print("[TeleSafe] Starting bot ...")
    bot = spawn("bot", [sys.executable, "bot.py"], BOT_DIR)

    procs = {"backend": backend, "miniapp": miniapp, "bot": bot}
    try:
        while True:
            time.sleep(0.5)
            for name, p in list(procs.items()):
                if p.poll() is None:
                    continue
                print(f"[TeleSafe] {name} exited with code {p.returncode}: {p.args}")
                if name in ("backend", "miniapp"):
                    return p.returncode or 1
                del procs[name]
    except KeyboardInterrupt:
        print("\n[TeleSafe] Stopping...")
        for p in procs.values():
            try:
                if p.poll() is None:
                    if IS_WINDOWS:
                        try:
                            p.send_signal(signal.CTRL_BREAK_EVENT)
                        except Exception:
                            pass
                    p.terminate()
            except Exception:
                pass
        for p in procs.values():
            try:
                p.wait(timeout=5)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass
        return 0


if __name__ == "__main__":
    raise SystemExit(main())


def _pids_listening_on_port(port: int) -> list[int]:
    if not IS_WINDOWS:
        return []
    try:
        out = subprocess.check_output(["netstat", "-ano"], text=True, encoding="utf-8", errors="ignore")
    except Exception:
        out = subprocess.check_output(["netstat", "-ano"], text=True, errors="ignore")
    pids: set[int] = set()
    for line in out.splitlines():
        if f":{port}" not in line:
            continue
        parts = line.split()
        if len(parts) < 4:
            continue
        local = parts[1]
        if not (local.endswith(f":{port}") or local.endswith(f"]:{port}")):
            continue
        pid_str = parts[-1]
        try:
            pids.add(int(pid_str))
        except Exception:
            continue
    return sorted(pids)


def _kill_pid(pid: int) -> None:
    if not IS_WINDOWS:
        return
    subprocess.call(["taskkill", "/F", "/PID", str(pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _kill_bot_duplicates() -> None:
    if not IS_WINDOWS:
        return
    try:
        ps = (
            "(Get-CimInstance Win32_Process | "
            "Where-Object { $_.CommandLine -match 'telegram-bot[\\\\/]+bot\\.py' } | "
            "Select-Object -ExpandProperty ProcessId)"
        )
        out = subprocess.check_output(["powershell", "-NoProfile", "-Command", ps], text=True, errors="ignore")
    except Exception:
        return
    for token in out.split():
        if token.isdigit():
            _kill_pid(int(token))


def _cleanup_leftovers() -> None:
    for port in (8020, 5173):
        for pid in _pids_listening_on_port(port):
            _kill_pid(pid)
    _kill_bot_duplicates()


