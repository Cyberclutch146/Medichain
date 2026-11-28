@where uv >nul 2>nul || (echo MediChain needs uv: https://docs.astral.sh/uv/ & exit /b 1) & uv run --quiet --project "%~dp0backend" python -x "%~f0" %* & exit /b
"""med: start the whole local MediChain demo with one command.

    med            (from the repository root)

This one file is both a Windows batch file and a Python script: cmd runs the line above, which
hands this same file to Python with -x (skip the first line). Elsewhere run `python med.cmd`.

Frees ports 3000/8000/8545 (stopping whatever is left over there), checks the tools, writes a
local-only backend/.env if there is none, installs what is missing, starts a local Hardhat chain with
the registry on it (or, on a Node too old for Hardhat, uses a chain inside the API), migrates the
database, starts the API, seeds the synthetic demo, starts the frontend, and streams every log into
this terminal. Chain settings of your own in backend/.env are left alone. Ctrl+C stops everything.
Synthetic data only; not for a shared or deployed environment.
"""

import base64
import json
import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND, FRONTEND, CONTRACTS = ROOT / "backend", ROOT / "frontend", ROOT / "contracts"
NEXT_BIN = FRONTEND / "node_modules" / "next" / "dist" / "bin" / "next"
HARDHAT_BIN = CONTRACTS / "node_modules" / "hardhat" / "dist" / "src" / "cli.js"
API_PORT, WEB_PORT, CHAIN_PORT = 8000, 3000, 8545
CHAIN_URL = f"http://127.0.0.1:{CHAIN_PORT}"
HARDHAT_MIN_NODE = (22, 13, 0)  # also in contracts/package.json "engines"
API, WEB = f"http://localhost:{API_PORT}", f"http://localhost:{WEB_PORT}"
WINDOWS = os.name == "nt"

if WINDOWS:
    os.system("")  # switches the Windows console into ANSI-colour mode
sys.stdout.reconfigure(errors="replace")  # a log line in an odd encoding must never crash the launcher

STYLE = {"reset": "\033[0m", "dim": "\033[2m", "bold": "\033[1m", "red": "\033[31m", "green": "\033[32m", "yellow": "\033[33m", "blue": "\033[34m", "magenta": "\033[35m", "cyan": "\033[36m"}
_print_lock = threading.Lock()


def paint(text: str, *styles: str) -> str:
    return "".join(STYLE[s] for s in styles) + text + STYLE["reset"]


def say(tag: str, colour: str, line: str) -> None:
    with _print_lock:
        print(f"{paint(f'{tag:>6} |', colour)} {line}", flush=True)


def step(n: int, total: int, title: str) -> None:
    with _print_lock:
        print(f"\n{paint(f'[{n}/{total}]', 'yellow', 'bold')} {paint(title, 'bold')}", flush=True)


def fail(message: str) -> None:
    say("med", "red", paint(message, "red", "bold"))
    raise SystemExit(1)


# ---- the banner --------------------------------------------------------------------------------

GLYPHS = {  # figlet "standard", one letter per entry so the columns always line up
    "M": [" __  __ ", "|  \\/  |", "| |\\/| |", "| |  | |", "|_|  |_|"],
    "e": ["      ", "  ___ ", " / _ \\", "|  __/", " \\___|"],
    "d": ["     _ ", "  __| |", " / _` |", "| (_| |", " \\__,_|"],
    "i": [" _ ", "(_)", "| |", "| |", "|_|"],
    "C": ["  ____ ", " / ___|", "| |    ", "| |___ ", " \\____|"],
    "h": [" _     ", "| |__  ", "| '_ \\ ", "| | | |", "|_| |_|"],
    "a": ["       ", "  __ _ ", " / _` |", "| (_| |", " \\__,_|"],
    "n": ["       ", " _ __  ", "| '_ \\ ", "| | | |", "|_| |_|"],
}
HELIX = [
    r" \  /\  /\  /\  /\  /\  /\  /\  /\  /\  /\  /\  /",
    r"  \/  \/  \/  \/  \/  \/  \/  \/  \/  \/  \/  \/ ",
    r"  /\  /\  /\  /\  /\  /\  /\  /\  /\  /\  /\  /\ ",
    " /  \\/  \\/  \\/  \\/  \\/  \\/  \\/  \\/  \\/  \\/  \\/  \\",
]


def banner() -> None:
    word = "MediChain"
    lines = ["".join(GLYPHS[c][row] for c in word) for row in range(5)]
    print()
    for i, line in enumerate(lines):
        print("  " + paint(line, "cyan" if i < 3 else "blue", "bold"))
    for line in HELIX:
        print("  " + paint(line, "green"))
    print("  " + paint("Provably unaltered health records  -  local demo, synthetic data only", "dim"))
    print("  " + paint("Local blockchain + API + Next.js, in one terminal. Ctrl+C stops it all.", "dim"))


# ---- processes ---------------------------------------------------------------------------------

def exe(name: str) -> str:
    path = shutil.which(name)
    if not path:
        hints = {"uv": "https://docs.astral.sh/uv/", "node": "https://nodejs.org (v20+)", "npm": "it ships with Node.js"}
        fail(f"'{name}' was not found on PATH. Install it: {hints.get(name, '')}")
    return path


def _pump(proc: subprocess.Popen, tag: str, colour: str) -> None:
    for raw in iter(proc.stdout.readline, b""):
        line = raw.decode("utf-8", "replace").rstrip()
        if line and "Mined empty block" not in line:  # piped, Hardhat prints one every 2 s
            say(tag, colour, line)


def _popen(args: list[str], cwd: Path, env: dict | None) -> subprocess.Popen:
    # Own process group, so Ctrl+C reaches only the launcher, which then stops each tree cleanly.
    group = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if WINDOWS else {"start_new_session": True}
    return subprocess.Popen(args, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **group)


def run(tag: str, colour: str, args: list[str], cwd: Path, env: dict | None = None) -> None:
    """Run a command to completion, echoing it and streaming its output; stop on failure."""
    say(tag, colour, paint("$ " + " ".join([Path(args[0]).stem, *args[1:]]), "dim"))
    proc = _popen(args, cwd, env)
    _pump(proc, tag, colour)
    if proc.wait() != 0:
        fail(f"'{' '.join([Path(args[0]).stem, *args[1:]])}' failed (exit {proc.returncode}). The lines above say why.")


RUNNING: list[tuple[str, subprocess.Popen]] = []


def start(tag: str, colour: str, args: list[str], cwd: Path, env: dict) -> subprocess.Popen:
    """Start a long-running server whose output keeps streaming in the background."""
    say(tag, colour, paint("$ " + " ".join([Path(args[0]).stem, *args[1:]]), "dim"))
    proc = _popen(args, cwd, env)
    RUNNING.append((tag, proc))
    threading.Thread(target=_pump, args=(proc, tag, colour), daemon=True).start()
    return proc


def kill_tree(pid: int) -> None:
    if WINDOWS:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True)
    else:
        try:
            os.killpg(os.getpgid(pid), signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            pass


def stop_all() -> None:
    for tag, proc in RUNNING:
        if proc.poll() is None:
            say("med", "yellow", f"stopping {tag} ...")
            kill_tree(proc.pid)


def wait_for(url: str, proc: subprocess.Popen, tag: str, seconds: int) -> None:
    """Poll until the server answers; give up if it exits or takes too long."""
    deadline = time.time() + seconds
    while time.time() < deadline:
        if proc.poll() is not None:
            fail(f"{tag} exited before it was ready (exit {proc.returncode}). The lines above say why.")
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                if r.status < 500:
                    return
        except urllib.error.HTTPError as e:
            if e.code < 500:
                return
        except OSError:
            pass
        time.sleep(0.5)
    fail(f"{tag} did not answer at {url} within {seconds} s.")


def port_free(port: int) -> bool:
    for family, host in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):  # Next listens on IPv6
        with socket.socket(family) as s:
            s.settimeout(0.5)
            if s.connect_ex((host, port)) == 0:
                return False
    return True


def listener_pids(port: int) -> set[int]:
    """PIDs listening on a TCP port (netstat on Windows, lsof elsewhere)."""
    if not WINDOWS:
        out = subprocess.run(["lsof", "-ti", f"tcp:{port}", "-sTCP:LISTEN"], capture_output=True, text=True).stdout
        return {int(p) for p in out.split()}
    out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True).stdout
    out += subprocess.run(["netstat", "-ano", "-p", "TCPv6"], capture_output=True, text=True).stdout
    pids = set()
    for cols in (line.split() for line in out.splitlines()):  # Proto  Local  Foreign  State  PID
        if len(cols) == 5 and cols[3] == "LISTENING" and cols[1].rsplit(":", 1)[-1] == str(port):
            pids.add(int(cols[4]))
    return pids - {0}


def free_port(port: int, what: str) -> None:
    """A leftover server (an earlier run closed without Ctrl+C, a stray `npm run dev`) is stopped."""
    if not port_free(port):
        pids = listener_pids(port)
        if not pids:
            fail(f"Port {port} ({what}) is in use and its process could not be found. Stop it, then run med again.")
        for pid in pids:
            say("ports", "yellow", f"port {port} is held by PID {pid}; stopping it")
            kill_tree(pid)
        for _ in range(20):
            if port_free(port):
                break
            time.sleep(0.5)
        else:
            fail(f"Port {port} ({what}) is still in use after stopping PID {', '.join(map(str, pids))}.")
    say("ports", "blue", f"{port} free for the {what}")


def wait_for_port(port: int, proc: subprocess.Popen, tag: str, seconds: int) -> None:
    deadline = time.time() + seconds
    while time.time() < deadline:
        if proc.poll() is not None:
            fail(f"{tag} exited before it was ready (exit {proc.returncode}). The lines above say why.")
        if not port_free(port):
            return
        time.sleep(0.5)
    fail(f"{tag} did not open port {port} within {seconds} s.")


def api_json(path: str, body: dict | None = None, token: str | None = None):
    req = urllib.request.Request(API + "/api/v1" + path, data=json.dumps(body).encode() if body is not None else None, method="POST" if body is not None else "GET")
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


# ---- setup -------------------------------------------------------------------------------------

def dotenv_values(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    pairs = (line.split("=", 1) for line in path.read_text(encoding="utf-8").splitlines() if "=" in line and not line.lstrip().startswith("#"))
    return {key.strip(): value.strip().strip("\"'") for key, value in pairs}


def write_dotenv(path: Path, values: dict[str, str]) -> None:
    """Set these keys and keep every other line. Replaced in one step: the file also holds MASTER_KEK,
    and a half-written copy would lose the key to every stored report."""
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    missing = dict(values)
    for i, line in enumerate(lines):
        key = line.split("=", 1)[0].strip()
        if "=" in line and key in values:
            lines[i] = f"{key}={values[key]}"
            missing.pop(key, None)
    lines += [f"{key}={value}" for key, value in missing.items()]
    temp = path.with_name(path.name + ".tmp")
    temp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.replace(temp, path)


def backend_env() -> dict:
    """backend/.env for the local demo (written once, never overwritten) and the API's environment."""
    env_file = BACKEND / ".env"
    if env_file.exists():
        say("env", "magenta", f"using {env_file.relative_to(ROOT)}")
    else:
        env_file.write_text(
            "# Local demo settings, written by med. Synthetic data only; never commit this file.\n"
            "DATABASE_URL=sqlite+aiosqlite:///./medichain-dev.db\n"
            f"SUPABASE_JWT_SECRET={secrets.token_hex(32)}\n"
            f"MASTER_KEK={base64.b64encode(os.urandom(32)).decode()}\n"
            "DEV_LOGIN=true\n"
            "CHAIN_RPC_URL=memory\n",
            encoding="utf-8",
        )
        say("env", "magenta", f"wrote {env_file.relative_to(ROOT)} with fresh local-only keys")
    keys = set(dotenv_values(env_file))
    missing = [k for k in ("SUPABASE_JWT_SECRET", "MASTER_KEK") if k not in keys and k not in os.environ]
    if missing:
        fail(f"backend/.env has no {', '.join(missing)}. Add them (see backend/.env.example) or delete the file and run med again.")
    env = {**os.environ, "PYTHONUNBUFFERED": "1"}
    for key, value in {"DEV_LOGIN": "true", "CHAIN_RPC_URL": "memory"}.items():
        if key not in keys and key not in os.environ:  # the demo's defaults; a value you set wins
            env[key] = value
            say("env", "magenta", f"{key}={value} (demo default)")
    return env


def node_version(node: str) -> tuple[int, ...]:
    out = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip().lstrip("v")
    return tuple(int(part) for part in out.split("-")[0].split("."))


def start_local_chain(uv: str, node: str, npm: str, env: dict) -> None:
    """Start a Hardhat node, put the registry on it and point the API at it. Your own chain settings
    are left alone (CHAIN_RPC_URL=memory set in the shell keeps the in-process chain)."""
    env_file = BACKEND / ".env"
    saved = dotenv_values(env_file)
    rpc = os.environ.get("CHAIN_RPC_URL") or saved.get("CHAIN_RPC_URL", "")
    if os.environ.get("CHAIN_RPC_URL") == "memory" or rpc not in ("", "memory", CHAIN_URL):
        say("chain", "green", "using the CHAIN_RPC_URL you set; not starting a local node")
        return
    if node_version(node) < HARDHAT_MIN_NODE:
        env["CHAIN_RPC_URL"] = "memory"
        needed = ".".join(map(str, HARDHAT_MIN_NODE))
        say("chain", "yellow", f"Hardhat needs Node {needed} or later; using the chain inside the API instead")
        return

    free_port(CHAIN_PORT, "local blockchain")
    if not HARDHAT_BIN.exists():
        run("chain", "green", [npm, "ci"], CONTRACTS)
    chain = start("chain", "green", [node, str(HARDHAT_BIN), "node", "--network", "localPolygon"], CONTRACTS, {**os.environ})
    wait_for_port(CHAIN_PORT, chain, "The local blockchain", 90)

    deployed = subprocess.run([uv, "run", "python", "scripts/deploy_contract.py", "--local"], cwd=BACKEND, capture_output=True, text=True)
    if deployed.returncode != 0:
        for line in deployed.stderr.splitlines():
            say("chain", "red", line)
        fail("Deploying the registry to the local node failed. The lines above say why.")
    settings = dict(line.split("=", 1) for line in deployed.stdout.splitlines() if "=" in line)
    env.update(settings)
    if saved.get("RELAYER_PRIVATE_KEY") in (None, "", settings["RELAYER_PRIVATE_KEY"]):
        write_dotenv(env_file, settings)
    else:
        say("chain", "yellow", "backend/.env has your own RELAYER_PRIVATE_KEY, so it is left unchanged")
    say("chain", "green", f"registry     {settings['REGISTRY_ADDRESS']}  on {CHAIN_URL} (chain {settings['CHAIN_ID']})")


def show_chain(token: str) -> None:
    """Proves the chain is live: a real receipt read back from the registry contract."""
    docs = api_json("/documents", token=token)
    sealed = [d for d in docs if d["status"] == "registered"]
    if not sealed:
        say("chain", "green", "no sealed reports yet; confirm one in the dashboard to write its commitment")
        return
    v = api_json(f"/documents/{sealed[0]['id']}/verification", token=token)
    reg, on_chain = v["registration"], v["on_chain"] or {}
    where = "an EVM inside the API process" if reg["network"] == "local-evm" else "the node started above"
    say("chain", "green", f"network      {reg['network']}  ({where}; reset on restart, then restored)")
    say("chain", "green", f"registry     {reg['contract']}")
    say("chain", "green", f"report       {sealed[0]['title']}  ->  block {reg['block']}")
    say("chain", "green", f"commitment   {v['commitment'][:18]}...{v['commitment'][-8:]}")
    say("chain", "green", f"tx           {(reg['tx_hash'] or '-')[:18]}...")
    state = "not read" if not on_chain else "registered" if on_chain["registered"] else "NOT FOUND"
    say("chain", "green", f"on chain     {state}  ({len(sealed)} of {len(docs)} reports sealed)")


def ready_box() -> None:
    rows = [
        ("Patient dashboard", f"{WEB}/dashboard"),
        ("Doctor's view", f"{WEB}/doctor"),
        ("Landing page", f"{WEB}/"),
        ("API docs", f"{API}/docs"),
    ]
    width = max(len(a) + len(b) for a, b in rows) + 6
    with _print_lock:
        print("\n  " + paint("+" + "-" * width + "+", "green"))
        print("  " + paint("|", "green") + paint(" MediChain is running".ljust(width), "bold") + paint("|", "green"))
        for label, url in rows:
            text = f" {label.ljust(18)} {url}".ljust(width)
            print("  " + paint("|", "green") + text.replace(url, paint(url, "cyan")) + paint("|", "green"))
        print("  " + paint("+" + "-" * width + "+", "green"))
        print("  " + paint("Signed in as the demo patient (Asha) and doctor (Dr. Rao). Ctrl+C stops everything.\n", "dim"))


# ---- main --------------------------------------------------------------------------------------

def main() -> None:
    banner()
    total = 9
    uv, node, npm = exe("uv"), exe("node"), exe("npm")

    step(1, total, "Checking tools")
    run("tools", "blue", [uv, "--version"], ROOT)
    run("tools", "blue", [node, "--version"], ROOT)
    run("tools", "blue", [npm, "--version"], ROOT)

    step(2, total, "Freeing ports")
    free_port(API_PORT, "API")
    free_port(WEB_PORT, "frontend")

    step(3, total, "Backend settings")
    env = backend_env()

    step(4, total, "Installing dependencies")
    run("api", "cyan", [uv, "sync"], BACKEND)
    if NEXT_BIN.exists() and (FRONTEND / "node_modules" / ".bin").exists():
        say("web", "magenta", "node_modules present; skipping npm install (run it yourself after a package change)")
    else:  # a missing or half-finished install
        run("web", "magenta", [npm, "install"], FRONTEND)

    step(5, total, "Starting the local blockchain")
    start_local_chain(uv, node, npm, env)

    step(6, total, "Migrating the database")
    run("db", "yellow", [uv, "run", "alembic", "upgrade", "head"], BACKEND, env)

    step(7, total, "Starting the API")
    api = start("api", "cyan", [uv, "run", "uvicorn", "app.main:app", "--port", str(API_PORT), "--use-colors"], BACKEND, env)
    wait_for(f"{API}/docs", api, "The API", 120)
    say("api", "cyan", paint(f"ready at {API}", "bold"))

    step(8, total, "Seeding the demo and checking the chain")
    run("seed", "yellow", [uv, "run", "python", "scripts/seed_demo.py", API], BACKEND, env)
    show_chain(api_json("/dev/token", {"as": "patient"})["access_token"])

    step(9, total, "Starting the frontend")
    next_dir = FRONTEND / ".next"
    if (next_dir / "BUILD_ID").exists() or (next_dir / "server" / "chunks").exists():
        shutil.rmtree(next_dir, ignore_errors=True)
    web_env = {**os.environ, "NEXT_PUBLIC_API_URL": os.environ.get("NEXT_PUBLIC_API_URL", f"{API}/api/v1"), "FORCE_COLOR": "1"}
    # The repo's own Next, by path: `npm run dev` would fall back to any `next` in a parent folder.
    web = start("web", "magenta", [node, str(NEXT_BIN), "dev", "--port", str(WEB_PORT)], FRONTEND, web_env)
    wait_for(WEB, web, "The frontend", 180)
    for page in ("/dashboard", "/doctor"):  # compile now, so the first click is fast
        if web.poll() is not None:
            say("web", "yellow", f"frontend exited before warmup; skipping {page} compile")
            break
        say("web", "magenta", f"compiling {page} ...")
        try:
            wait_for(WEB + page, web, "The frontend", 180)
        except SystemExit:
            if web.poll() is None:
                say("web", "yellow", f"{page} was slow to compile; continuing anyway")
            else:
                raise

    ready_box()
    while all(proc.poll() is None for _, proc in RUNNING):
        time.sleep(0.5)
    tag = next(t for t, p in RUNNING if p.poll() is not None)
    fail(f"{tag} stopped unexpectedly; shutting the rest down.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        say("med", "yellow", "Ctrl+C: shutting down")
    finally:
        stop_all()
