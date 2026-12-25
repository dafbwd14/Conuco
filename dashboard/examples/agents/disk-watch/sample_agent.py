#!/usr/bin/env python3
"""Disk watch: a sample Conuco agent that follows the agent data contract, version 1.

It checks free disk space. When space is low it asks for approval before writing a report of the largest folders
in your home directory, and it proposes a lesson when it sees space drop fast. Optionally it asks a local model
(any OpenAI-compatible endpoint, such as Ollama) for a one-line summary; it never sends anything to a cloud model.

    python3 sample_agent.py --once                  one run, then exit
    python3 sample_agent.py --every 3600            run hourly until stopped (Ctrl+C)
    python3 sample_agent.py --once --low 101        force the low-space path (to try approvals)

Standard library only. Writes under $CONUCO_HOME/agents/disk-watch (default ~/.conuco).
"""

import argparse
import ipaddress
import json
import os
import shutil
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conuco_agent import Agent, Blocked, Stopped, now, read_json, write_json  # noqa: E402

VERSION = "0.1.0"
AGENT_ID = "disk-watch"


def largest_folders(top, limit=10, max_entries=20000):
    sizes, seen = [], 0
    for name in sorted(os.listdir(top)):
        p = os.path.join(top, name)
        if name.startswith(".") or not os.path.isdir(p) or os.path.islink(p):
            continue
        total = 0
        for dp, dn, fn in os.walk(p):
            for f in fn:
                seen += 1
                if seen > max_entries:
                    break
                try:
                    total += os.lstat(os.path.join(dp, f)).st_size
                except OSError:
                    pass
        sizes.append((total, name))
    return sorted(sizes, reverse=True)[:limit]


def local_summary(endpoint, model, text):
    """One-line summary from a local OpenAI-compatible endpoint. Returns None on any failure."""
    url = loopback_url(endpoint)
    body = json.dumps(
        {"model": model, "messages": [{"role": "user", "content": "In one short sentence: " + text}], "max_tokens": 60}
    ).encode()
    req = urllib.request.Request(url + "/chat/completions", data=body, headers={"Content-Type": "application/json"})

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None  # a redirect could point off this machine

    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)  # no proxy: stay on this machine
    try:
        with opener.open(req, timeout=30) as r:
            return json.loads(r.read(65536))["choices"][0]["message"]["content"].strip()[:300]
    except Exception:
        return None


def loopback_url(endpoint):
    """The endpoint with its host pinned to a loopback address, or SystemExit for anything else (a setup error)."""
    try:
        u = urllib.parse.urlsplit(endpoint or "")
        host, port = u.hostname, u.port
    except ValueError as e:
        raise SystemExit("--model-endpoint is not a valid URL: %s" % e)
    if host == "localhost":
        host = "127.0.0.1"  # never resolve a name: pin the address
    try:
        ok = ipaddress.ip_address(host or "").is_loopback
    except ValueError:
        ok = False
    if u.scheme not in ("http", "https") or not ok or "@" in u.netloc:  # no user or sign-in in the URL
        raise SystemExit("--model-endpoint must be http(s) on this machine (127.0.0.1, ::1 or localhost)")
    netloc = ("[%s]" % host if ":" in host else host) + (":%d" % port if port else "")
    return urllib.parse.urlunsplit((u.scheme, netloc, u.path.rstrip("/"), "", ""))


def one_run(agent, args):
    state_path = os.path.join(agent.dir, "state.json")
    state = read_json(state_path, {}) or {}
    with agent.run("check") as r:
        r.next_run = now(datetime.now(timezone.utc) + timedelta(seconds=args.every)) if args.every else None
        r.act("read", args.path, detail="disk usage", kind="read")
        u = shutil.disk_usage(args.path)
        free = round(100.0 * u.free / u.total, 1)
        r.summary = "%s%% free on %s" % (free, args.path)

        prev = state.get("free")
        if prev is not None and prev - free >= 5:
            agent.propose_lesson(
                "l-%s-fast-drop" % datetime.now(timezone.utc).strftime("%Y%m%d%H%M"),
                "Free space dropped %.1f points between runs" % (prev - free),
                "Free space went from %s%% to %s%% on %s. Consider checking more often or warning "
                "earlier." % (prev, free, args.path),
                evidence=[r.id],
                tags=["disk"],
            )
            r.act("propose_lesson", "fast drop", detail="%.1f points" % (prev - free))
        state["free"] = free
        write_json(state_path, {"v": 1, "free": free, "at": now(), "pending": state.get("pending")})

        if args.model_endpoint:
            r.act(
                "check", "local model", detail="policy check", kind="read"
            )  # a local model: nothing leaves this machine
            s = local_summary(args.model_endpoint, args.model, r.summary)  # (this also checked the kill switch)
            r.act("ask_local_model", args.model_endpoint, "ok" if s else "failed", s or "no answer")

        if free >= args.low:
            return
        report = os.path.join(agent.dir, "report.txt")
        if agent.policy("irreversible") == "block":  # writing the report replaces the last one
            raise Blocked("irreversible")
        if state.get("pending"):  # an approval asked in an earlier run
            decision = r.wait(state["pending"])
        else:
            decision = r.ask(
                "Write a disk report",
                "Free space is %s%% (warn below %s%%). Write the 10 largest "
                "folders in %s to %s?" % (free, args.low, os.path.expanduser("~"), report),
                {"kind": "write_file", "target": report},
                risk="low",
                wait_s=args.wait,
            )
        state["pending"] = (
            r.pending_approval
            if decision == "waiting" and not state.get("pending")
            else (state.get("pending") if decision == "waiting" else None)
        )
        write_json(state_path, {"v": 1, "free": free, "at": now(), "pending": state["pending"]})
        if decision == "approve":
            r.act("scan", os.path.expanduser("~"), kind="read")
            rows = largest_folders(os.path.expanduser("~"))
            r.act("check", report, detail="policy check before writing", kind="irreversible")  # approved above
            fd, tmp = tempfile.mkstemp(dir=agent.dir, prefix=".report-", suffix=".tmp")  # random name, made exclusively
            try:
                with os.fdopen(fd, "w") as f:
                    f.write("Largest folders in your home directory, %s\n" % now())
                    for size, name in rows:
                        f.write("%10.1f MB  %s\n" % (size / 1e6, name))
                if agent.stopped() or os.path.islink(report):  # checked again right before the report is published
                    raise Stopped()
                os.replace(tmp, report)
            finally:
                if os.path.exists(tmp):
                    os.unlink(tmp)
            r.act("write", report, detail="%d folders" % len(rows))
            r.summary += "; report written"
        elif decision == "waiting":
            r.status, r.summary = "ok", r.summary + "; report waiting for approval"
        else:
            r.status, r.summary = (
                "skipped",
                r.summary + "; report %s" % ("rejected" if decision == "reject" else "expired"),
            )


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--every", type=int, default=0, help="seconds between runs (0 = once)")
    ap.add_argument("--path", default="/")
    ap.add_argument("--low", type=float, default=10.0, help="warn below this percent free")
    ap.add_argument("--wait", type=int, default=0, help="seconds to wait for an approval in this run")
    ap.add_argument(
        "--model-endpoint",
        default=os.environ.get("CONUCO_LOCAL_MODEL", ""),
        help="local OpenAI-compatible URL, e.g. http://127.0.0.1:11434/v1 (localhost only)",
    )
    ap.add_argument("--model", default=os.environ.get("CONUCO_LOCAL_MODEL_NAME", "gemma4:12b"))
    args = ap.parse_args()
    if args.once:
        args.every = 0
    model = {"endpoint": args.model_endpoint, "name": args.model, "keyref": None} if args.model_endpoint else None
    agent = Agent(
        AGENT_ID,
        name="Disk watch",
        description="Checks free disk space; asks before writing a report.",
        version=VERSION,
        model=model,
        jobs=[{"id": "check", "every_s": args.every or None}],
        tools=["disk:read", "home:read", "own-folder:write"],
        every_s=args.every or 300,
    )
    while True:
        agent.heartbeat("ok", "running check")
        try:
            one_run(agent, args)
        except (Blocked, Stopped):
            pass
        agent.heartbeat("ok", "idle")
        if not args.every:
            return 0
        try:
            time.sleep(args.every)
        except KeyboardInterrupt:
            agent.heartbeat("down", "stopped by user")
            return 0


if __name__ == "__main__":
    sys.exit(main())
