#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
echo "MyoBench • $(uname -s) $(uname -m)"
case "$(uname -s)" in Darwin|Linux) ;; *) echo "Use macOS or Linux with a POSIX shell."; exit 1 ;; esac
for tool in node npm curl; do
 command -v "$tool" >/dev/null || { echo "Missing $tool. Install Node.js 22+ with npm and curl first."; exit 1; }
done
node -e 'if(Number(process.versions.node.split(".")[0])<22){console.error("Install Node.js 22 or later");process.exit(1)}'
if ! command -v uv >/dev/null && ! command -v python3 >/dev/null; then
 echo "Install uv (brew install uv) or Python 3.11–3.13 first."; exit 1
fi
echo "Node $(node -v), npm $(npm -v)"
if command -v uv >/dev/null; then uv --version; else echo "setup will install uv locally with python3"; fi
echo "Data directory $MYOBENCH_HOME"
