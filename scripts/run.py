"""Portable launcher. Bootstrap needs only a Python interpreter and Node with npm."""

from __future__ import annotations

import argparse
import asyncio
import os
import platform
import shutil
import socket
import subprocess
import sys
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
LOCAL = ROOT / ".local"
TOOLS = ROOT / ".tools"
WINDOWS = os.name == "nt"
UV_VERSION = "0.14.0"
HOST = "127.0.0.1"


def python_path(venv: Path, windows: bool) -> Path:
    return venv / "Scripts/python.exe" if windows else venv / "bin/python"


def parse_port(value: str) -> int:
    if not value.isascii() or not value.isdigit() or not 1024 <= int(value) <= 65535:
        raise ValueError("MYOBENCH_PORT must be an integer between 1024 and 65535")
    return int(value)


def configure() -> Path:
    os.chdir(ROOT)
    env = os.environ
    env["NEXT_TELEMETRY_DISABLED"] = "1"
    env["PYTHONUTF8"] = "1"
    env.setdefault("MYOBENCH_HOME", str(Path.home() / ".local/share/myobench"))
    env.setdefault("UV_CACHE_DIR", str(LOCAL / "uv-cache"))
    venv = Path(env.setdefault("UV_PROJECT_ENVIRONMENT", str(ROOT / ".venv")))
    return python_path(venv.absolute(), WINDOWS)


def uv_path() -> str | None:
    local = python_path(TOOLS, WINDOWS).with_name("uv.exe" if WINDOWS else "uv")
    return str(local) if local.is_file() else shutil.which("uv")


def doctor() -> str:
    node = shutil.which("node")
    npm = shutil.which("npm.cmd" if WINDOWS else "npm")
    if not node or not npm:
        raise RuntimeError("Install Node.js 22 or later with npm and add both to PATH")
    version = subprocess.check_output([node, "-v"], text=True).strip()
    if int(version.lstrip("v").split(".")[0]) < 22:
        raise RuntimeError(f"Node.js 22 or later is required (found {version})")
    npm_version = subprocess.check_output([npm, "-v"], text=True).strip()
    print(
        f"MyoBench on {platform.system()} {platform.machine()}, Node {version}, npm {npm_version}",
        flush=True,
    )
    uv = uv_path()
    if uv:
        subprocess.run([uv, "--version"], check=True)
    else:
        print(f"Setup will install uv {UV_VERSION} under {TOOLS}")
    print("Data directory", os.environ["MYOBENCH_HOME"], flush=True)
    return npm


def setup(python: Path, npm: str) -> None:
    LOCAL.mkdir(exist_ok=True)
    uv = uv_path()
    if not uv:
        subprocess.run([sys.executable, "-m", "venv", str(TOOLS)], check=True)
        helper = python_path(TOOLS, WINDOWS)
        subprocess.run([str(helper), "-m", "pip", "install", f"uv=={UV_VERSION}"], check=True)
        uv = uv_path()
        if not uv:
            raise RuntimeError("Could not install uv. Install uv separately and retry.")
    extra = ["--extra", "profile"] if os.environ.get("MYOBENCH_PROFILE") == "1" else []
    subprocess.run([uv, "sync", "--frozen", *extra], check=True)
    subprocess.run([str(python), "-c", "from myobench.storage import init; init()"], check=True)
    stamp = LOCAL / "npm.stamp"
    next_bin = WEB / "node_modules/.bin" / ("next.cmd" if WINDOWS else "next")
    if not next_bin.exists() or stale(stamp, [WEB / "package.json", WEB / "package-lock.json"]):
        subprocess.run([npm, "ci", "--no-fund", "--no-audit"], cwd=WEB, check=True)
        stamp.touch()


def stale(output: Path, sources: list[Path]) -> bool:
    if not output.is_file():
        return True
    built = output.stat().st_mtime_ns
    return any(path.stat().st_mtime_ns > built for path in sources)


def needs_build() -> bool:
    sources = [
        LOCAL / "npm.stamp",
        WEB / "next.config.ts",
        WEB / "postcss.config.mjs",
        WEB / "tsconfig.json",
    ]
    for folder in (WEB / "app", WEB / "public"):
        if folder.exists():
            sources.extend([folder, *folder.rglob("*")])
    return stale(WEB / "out/index.html", sources)


def check_port(port: int) -> None:
    with socket.socket() as sock:
        try:
            sock.bind((HOST, port))
        except OSError as exc:
            raise RuntimeError(f"Cannot bind {HOST}:{port}. Set MYOBENCH_PORT to a free port.") from exc


def marker_for(port: int) -> Path:
    return LOCAL / f"server-{port}.pid"


def stop(port: int) -> None:
    """Request graceful shutdown without signalling a possibly reused OS PID."""
    marker = marker_for(port)
    if not marker.is_file() or not marker.read_text().startswith("myobench "):
        raise RuntimeError(f"No active MyoBench launcher on port {port}. Check MYOBENCH_PORT.")
    marker.unlink()
    print(f"Requested shutdown of MyoBench on port {port}")


async def serve(port: int) -> None:
    """Run inside the synced environment. Only the owner of the bound socket writes a marker."""
    import httpx
    import uvicorn

    server = uvicorn.Server(uvicorn.Config("myobench.api:app", host=HOST, port=port, access_log=False))
    marker = marker_for(port)
    token = f"myobench {os.getpid()}"
    url = f"http://{HOST}:{port}"
    worker = asyncio.create_task(server.serve())
    try:
        async with httpx.AsyncClient(base_url=url, trust_env=False, timeout=2) as client:
            for _ in range(180):
                if worker.done():
                    await worker
                    raise RuntimeError("Local server stopped before startup")
                if server.started:
                    try:
                        api = await client.get("/api/v1/health")
                        ui = await client.get("/")
                        if api.is_success and api.json().get("status") == "ok" and ui.is_success:
                            break
                    except httpx.TransportError:
                        pass
                await asyncio.sleep(0.25)
            else:
                raise RuntimeError("Health check timed out for the API and the static app")
        marker.write_text(token)
        print(f"MyoBench ready at {url} | API {url}/docs", flush=True)
        if os.environ.get("MYOBENCH_OPEN", "1") == "1":
            try:
                await asyncio.to_thread(webbrowser.open, url)
            except (OSError, webbrowser.Error):
                print("Open the URL above in your browser.")
        while not worker.done() and marker.exists():
            await asyncio.sleep(0.25)
    finally:
        server.should_exit = True
        try:
            await worker
        finally:
            if marker.exists() and marker.read_text() == token:
                marker.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    actions = ["run", "setup", "build", "doctor", "dev", "stop", "test"]
    parser.add_argument("action", nargs="?", choices=actions, default="run")
    action = parser.parse_args().action
    python = configure()
    port = parse_port(os.environ.get("MYOBENCH_PORT", "8000"))
    if action == "stop":
        stop(port)
        return
    if action in {"run", "dev"}:
        check_port(port)
    npm = doctor()
    if action == "doctor":
        return
    setup(python, npm)
    if action == "setup":
        return
    if action == "test":
        subprocess.run([str(python), "-m", "pytest", "-q"], check=True)
        subprocess.run([npm, "run", "check"], cwd=WEB, check=True)
        subprocess.run([npm, "test"], cwd=WEB, check=True)
        return
    if action == "build" or needs_build():
        subprocess.run([npm, "run", "build"], cwd=WEB, check=True)
    if action == "build":
        return
    if action == "dev":
        os.environ["MYOBENCH_OPEN"] = "0"
    command = [str(python), "-m", "scripts.run", "_serve"]
    if WINDOWS:
        subprocess.run(command, check=True)
    else:
        os.execv(python, command)


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["_serve"]:
            # Re-enter only after synchronizing the project environment.
            asyncio.run(serve(parse_port(os.environ.get("MYOBENCH_PORT", "8000"))))
        else:
            main()
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        sys.exit(f"MyoBench: {exc}")
