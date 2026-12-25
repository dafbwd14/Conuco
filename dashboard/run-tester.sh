#!/bin/bash
# Conuco Dashboard tester package: check, self-test and start on this machine (Linux or macOS, never Windows).
#   bash run-tester.sh           check the files, run the self-test, start on http://127.0.0.1:8770 (Ctrl+C stops it)
#   bash run-tester.sh --check   check the files and run the self-test only
#   bash run-tester.sh --remove  show what to delete to remove it (nothing is deleted for you)
#   bash run-tester.sh --restore FILE   put back a backup made under Settings (stop the dashboard first)
set -euo pipefail
cd "$(dirname "$0")"
case "$(uname -s)" in Linux|Darwin) ;; *) echo "REFUSED: Linux or macOS only"; exit 2;; esac
# Everything the dashboard keeps (accounts, settings, agents, board, logs) is in this one folder.
CH="${CONUCO_HOME:-$HOME/.conuco}"
case "$CH" in /*) ;; "~/"*) CH="$HOME/${CH#??}";; *) CH="$(pwd)/$CH";; esac
export CONUCO_HOME="$CH"
if [ "${1:-}" = "--remove" ]; then
  echo "To remove the dashboard: stop it (Ctrl+C), then delete this folder ($(pwd))"
  echo "and, to remove your accounts and settings too, the folder $CH"
  exit 0
fi
PY=$(command -v python3 || true)
[ -n "$PY" ] || { echo "REFUSED: python3 is not installed"; exit 2; }
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' || { echo "REFUSED: Python 3.9 or newer is needed"; exit 2; }
[ "$(tr -d '\n' < EDITION.txt)" = "tester" ] || { echo "REFUSED: this is not the tester package"; exit 2; }
if command -v sha256sum >/dev/null; then SUM="sha256sum"; else SUM="shasum -a 256"; fi
$SUM -c --quiet SHA256SUMS.txt || { echo "REFUSED: a file differs from SHA256SUMS.txt (changed or damaged copy)"; exit 3; }
echo "files: $(wc -l < SHA256SUMS.txt) checked"
# The release signature (an SSH signature over SHA256SUMS.txt), when the package carries one.
if [ -e SHA256SUMS.sig.txt ]; then
  command -v ssh-keygen >/dev/null || { echo "REFUSED: this package is signed and ssh-keygen (OpenSSH 8.1 or newer) is needed to check it"; exit 3; }
  [ -e allowed_signers.txt ] || { echo "REFUSED: this package is signed but allowed_signers.txt is missing"; exit 3; }
  ssh-keygen -Y verify -f allowed_signers.txt -I release-signer -n dashboard-release -s SHA256SUMS.sig.txt < SHA256SUMS.txt >/dev/null 2>&1 \
    || { echo "REFUSED: the release signature does not match SHA256SUMS.txt"; exit 3; }
  echo "signature: good (release-signer)"
else
  echo "signature: this package carries none"
fi
umask 077
if [ "${1:-}" = "--restore" ]; then
  [ -n "${2:-}" ] || { echo "usage: bash run-tester.sh --restore ~/.conuco/backups/<file>"; exit 2; }
  "$PY" -I -B adopter.py --restore "$2"
  exit $?
fi
# The sample agent, turned off, the first time only (Settings, Agents turns it on).
if [ ! -e "$CH/agents/hello" ]; then mkdir -p "$CH/agents" && cp -R examples/agents/hello "$CH/agents/hello"; fi
mkdir -p "$CH/data/brain" "$CH/data/db" "$CH/logs"
# A new box starts with an empty board: no cards, no approvals, no tasks. Existing files are never changed.
B="$CH/data/brain/board"
mkdir -p "$B/approvals" "$B/export/cards"
[ -e "$B/approvals/QUEUE.md" ] || printf '# Approvals queue\n' > "$B/approvals/QUEUE.md"
[ -e "$B/REGISTER.md" ] || printf '# Task register\n' > "$B/REGISTER.md"
[ -e "$B/export/last_run.json" ] || printf '{"card_count": 0, "exported_at": "%s"}\n' "$(TZ=UTC date "+%Y-%m-%dT%H:%M:%SZ")" > "$B/export/last_run.json"
"$PY" -I -B server.py --self-test > "$CH/logs/self-test.txt" 2>&1 || { tail -20 "$CH/logs/self-test.txt"; echo "REFUSED: self-test failed (full log: $CH/logs/self-test.txt)"; exit 4; }
echo "self-test: $(tail -1 "$CH/logs/self-test.txt")"
[ "${1:-}" = "--check" ] && exit 0
echo "Conuco Dashboard $(cat VERSION) starting on http://127.0.0.1:8770 (Ctrl+C stops it)"
export CONUCO_ERROR_LOG="$CH/logs/dashboard.err.log"
export CONUCO_REQUEST_LOG="$CH/logs/dashboard-requests.log"
exec "$PY" -I -B server.py 2> >(tee -a "$CONUCO_ERROR_LOG" >&2)
