#!/usr/bin/env python3
"""Check agent folders against the Conuco agent data contract, version 1.

    python3 contract_check.py [CONUCO_HOME]       exit 0 when clean, 1 when anything breaks the contract
"""
import json
import os
import re
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conuco_agent import ID_RE, SHAPE_RE, home  # noqa: E402

TIME_RE = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
RUN_STATUS = {"ok", "failed", "skipped", "stopped"}


class Report:
    def __init__(self):
        self.problems, self.counts = [], {}

    def bad(self, where, msg):
        self.problems.append("%s: %s" % (where, msg))

    def n(self, k, by=1):
        self.counts[k] = self.counts.get(k, 0) + by


def t_ok(rep, where, obj, *keys):
    for k in keys:
        v = obj.get(k)
        if not isinstance(v, str) or not TIME_RE.match(v):
            rep.bad(where, "%s is not UTC ISO 8601 like 2026-11-20T23:30:00Z" % k)


def base(rep, where, obj):
    if not isinstance(obj, dict):
        rep.bad(where, "not a JSON object")
        return False
    if obj.get("v") != 1:
        rep.bad(where, '"v" must be 1')
    if SHAPE_RE.search(json.dumps(obj)):
        rep.bad(where, "looks like it holds a secret; use a keyref")
    return True


def load(rep, path):
    if os.path.islink(path):
        rep.bad(path, "is a link; the dashboard never reads links")
        return None
    try:
        if os.path.getsize(path) > 262144:
            rep.bad(path, "over 256 KB; the dashboard does not read it")
            return None
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        rep.bad(path, "unreadable JSON (%s)" % e.__class__.__name__)
        return None


def lines(rep, path):
    out = []
    try:
        with open(path, "rb") as f:
            for i, raw in enumerate(f, 1):
                where = "%s line %d" % (path, i)
                if len(raw) > 8192:
                    rep.bad(where, "over 8 KB")
                try:
                    out.append((where, json.loads(raw)))
                except ValueError:
                    rep.bad(where, "not JSON")
    except OSError:
        pass
    return out


def started_by_dashboard(d):
    """An agent.json with a "run" command and no "v" is one the dashboard starts itself (docs/AGENT-CONTRACT.md)."""
    try:
        with open(os.path.join(d, "agent.json"), encoding="utf-8") as f:
            x = json.load(f)
    except (OSError, ValueError):
        return False
    return isinstance(x, dict) and isinstance(x.get("run"), list) and "v" not in x


def check_agent(rep, d, aid):
    rep.n("agents")
    a = os.path.join(d, "agent.json")
    if not os.path.exists(a):
        rep.bad(d, "no agent.json")
    else:
        x = load(rep, a)
        if x is not None and base(rep, a, x) and x.get("id") != aid:
            rep.bad(a, "id %r does not match folder %r" % (x.get("id"), aid))
    hb = os.path.join(d, "heartbeat.json")
    if os.path.exists(hb):
        x = load(rep, hb)
        if x is not None and base(rep, hb, x):
            t_ok(rep, hb, x, "at")
            ev = x.get("every_s")
            if not (isinstance(ev, int) and not isinstance(ev, bool) and 10 <= ev <= 86400):
                rep.bad(hb, "every_s must be a whole number from 10 to 86400")
            if x.get("state") not in ("ok", "degraded", "down"):
                rep.bad(hb, "state must be ok, degraded or down")
    else:
        rep.bad(d, "no heartbeat.json")
    starts, ends = {}, {}
    for where, x in lines(rep, os.path.join(d, "runs.jsonl")):
        if not base(rep, where, x):
            continue
        t_ok(rep, where, x, "at")
        ev, rid = x.get("event"), x.get("run")
        if not isinstance(rid, str) or not rid or len(rid) > 80:
            rep.bad(where, "run must be a run id (text, up to 80 characters)")
            continue
        if ev == "start":
            if rid in starts:
                rep.bad(where, "run id %s started twice; run ids must be unique" % rid)
            starts[rid] = x
        elif ev == "end":
            if rid in ends:
                rep.bad(where, "run id %s ended twice" % rid)
            ends[rid] = x
            if x.get("status") not in RUN_STATUS:
                rep.bad(where, "status must be one of %s" % ", ".join(sorted(RUN_STATUS)))
            else:
                rep.n("runs_" + x["status"])
            if x.get("run") not in starts:
                rep.bad(where, "end with no start")
        else:
            rep.bad(where, "event must be start or end")
    for rid in set(starts) - set(ends):
        rep.n("runs_open")
    for where, x in lines(rep, os.path.join(d, "activity.jsonl")):
        if base(rep, where, x):
            t_ok(rep, where, x, "at")
            if x.get("result") not in ("ok", "failed", "blocked"):
                rep.bad(where, "result must be ok, failed or blocked")
            else:
                rep.n("activity_" + x["result"])
    for sub, need in (("approvals/pending", ("created", "expires")), ("approvals/decided", ("at",)),
                      ("lessons/pending", ("created",)), ("lessons/adopted", ("created",)),
                      ("lessons/rejected", ("created",))):
        p = os.path.join(d, sub)
        for n in sorted(os.listdir(p)) if os.path.isdir(p) else []:
            if n.endswith(".tmp"):
                continue
            f = os.path.join(p, n)
            if not n.endswith(".json") or not ID_RE.match(n[:-5]):
                rep.bad(f, "file name must be <id>.json with a valid id")
                continue
            x = load(rep, f)
            if x is None or not base(rep, f, x):
                continue
            if x.get("id") != n[:-5]:
                rep.bad(f, "id does not match file name")
            t_ok(rep, f, x, *need)
            if sub == "approvals/decided" and x.get("decision") not in ("approve", "reject"):
                rep.bad(f, "decision must be approve or reject")
            if sub == "approvals/decided" and not (isinstance(x.get("rev"), str) and re.match(r"^[0-9a-f]{16}$", x["rev"])):
                rep.bad(f, "rev must be the 16-character revision of the request it answers")
            if sub == "approvals/pending" and x.get("risk") not in ("low", "medium", "high"):
                rep.bad(f, "risk must be low, medium or high")
            if sub == "approvals/pending" and isinstance(x.get("created"), str) and isinstance(x.get("expires"), str) \
                    and TIME_RE.match(x["created"]) and TIME_RE.match(x["expires"]) and x["expires"] <= x["created"]:
                rep.bad(f, "expires must be after created")
            if sub == "approvals/pending" and not isinstance(x.get("action"), dict):
                rep.bad(f, "action must be an object with kind and target")
            rep.n(sub.replace("/", "_"))


def main(argv):
    root = os.path.expanduser(argv[1]) if len(argv) > 1 else home()
    rep = Report()
    agents = os.path.join(root, "agents")
    for aid in sorted(os.listdir(agents)) if os.path.isdir(agents) else []:
        d = os.path.join(agents, aid)
        if not os.path.isdir(d):
            continue
        if not ID_RE.match(aid):
            rep.bad(d, "folder name is not a valid agent id")
            continue
        if started_by_dashboard(d):
            rep.n("started_by_dashboard")
            print("skipped %s: the dashboard starts it (a \"run\" command in agent.json), so this contract does not apply" % d)
            continue
        check_agent(rep, d, aid)
    k = os.path.join(root, "control", "KILL.json")
    if os.path.exists(k):
        x = load(rep, k)
        if x is not None and base(rep, k, x) and not isinstance(x.get("stopped"), bool):
            rep.bad(k, "stopped must be true or false (anything else reads as stopped)")
    print("checked %s at %s" % (root, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")))
    print("counts: " + (", ".join("%s %d" % kv for kv in sorted(rep.counts.items())) or "no agents"))
    for p in rep.problems:
        print("PROBLEM " + p)
    print("%d problem(s)" % len(rep.problems))
    return 1 if rep.problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
