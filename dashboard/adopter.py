pass

















import datetime
import hashlib
import json
import stat
import os
import re
import shutil
import signal
import subprocess
import tarfile
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,47}$")
KEYREF_RE = re.compile(r"^[A-Z][A-Z0-9_]{1,63}$")
MAY = ("read files", "write files", "network", "run commands", "spend money")
MAX_OUT = 20000
MAX_FILE = 262144
LOCK = threading.RLock()
PROCS = {}
PROBES = {}
LAST_ERR = {}
STARTED = time.time()
PROBE_EVERY_S = 300
_SCHED = {"thread": None, "last": {}}


def home():
    return os.path.abspath(os.path.expanduser(os.environ.get("CONUCO_HOME") or "~/.conuco"))


def path(*parts):
    return os.path.join(home(), *parts)


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def iso(t=None):
    return (t or now()).isoformat(timespec="seconds")


def zulu(t=None):
    pass
    return (t or now()).astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse(ts):
    try:
        t = datetime.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)
    except (TypeError, ValueError):
        return None


def _rooted(p):
    pass


    base, q = home(), os.path.abspath(p)
    if not q.startswith(base + os.sep):
        return not os.path.islink(q)
    cur = base
    for part in os.path.relpath(q, base).split(os.sep):
        cur = os.path.join(cur, part)
        if os.path.islink(cur):
            return False
    return True


def _listdir(d):
    pass
    if not _rooted(d) or not os.path.isdir(d):
        return []
    try:
        return os.listdir(d)
    except OSError:
        return []


def _open_dir(*parts, create=True):
    pass

    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(home(), os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        for part in parts:
            if not part or part in (".", "..") or os.sep in part:
                raise ValueError("refused: bad folder name")
            try:
                nfd = os.open(part, flags, dir_fd=fd)
            except FileNotFoundError:
                if not create:
                    raise
                os.mkdir(part, 0o700, dir_fd=fd)
                nfd = os.open(part, flags, dir_fd=fd)
            except OSError as e:
                raise ValueError("refused: " + part + " is a link or not a folder") from e
            os.close(fd)
            fd = nfd
        return fd
    except BaseException:
        os.close(fd)
        raise


def _write_at(dfd, name, obj, exclusive=False):
    pass

    data = (json.dumps(obj, indent=1) + "\n").encode("utf-8")
    tmp = ".tmp-%s" % os.urandom(8).hex()
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600, dir_fd=dfd)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        if exclusive:
            os.link(tmp, name, src_dir_fd=dfd, dst_dir_fd=dfd, follow_symlinks=False)
        else:
            os.rename(tmp, name, src_dir_fd=dfd, dst_dir_fd=dfd)
    finally:
        try:
            os.unlink(tmp, dir_fd=dfd)
        except OSError:
            pass


def _read_at(dfd, name, limit=MAX_FILE):
    pass
    try:
        fd = os.open(name, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0), dir_fd=dfd)
    except OSError:
        return None
    return _read_fd(fd, limit)


def _read_fd(fd, limit=MAX_FILE):
    pass
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            return None
        raw = f.read(limit + 1)
    return None if len(raw) > limit else raw


def _present_at(dfd, name):
    pass
    try:
        os.stat(name, dir_fd=dfd, follow_symlinks=False)
        return True
    except FileNotFoundError:
        return False


def _rev(raw):
    pass
    return hashlib.sha256(raw).hexdigest()[:16] if raw is not None else ""


def _need_rooted(p):
    if not _rooted(p):
        raise ValueError("refused: a folder or file on the way to " + os.path.basename(p) + " is a link")


def read_json(p, default=None):
    try:
        if not _rooted(p):
            return default
        raw = _read_fd(os.open(p, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)))
        if raw is None:
            return default
        return json.loads(raw.decode("utf-8"), parse_constant=lambda c: None)
    except (OSError, ValueError):
        return default


def write_json(p, obj):
    _need_rooted(os.path.dirname(p))
    os.makedirs(os.path.dirname(p), mode=0o700, exist_ok=True)
    _need_rooted(p)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(p), prefix=".tmp-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=1)
            f.write("\n")
        os.chmod(tmp, 0o600)
        os.replace(tmp, p)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def read_lines(p, limit=500):
    out = []
    try:
        if not _rooted(p):
            return out
        fd = os.open(p, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            os.close(fd)
            return out
        with os.fdopen(fd, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - MAX_FILE))
            raw = f.read(MAX_FILE).split(b"\n")
        if size > MAX_FILE:
            raw = raw[1:]
        for b in raw[-limit:]:
            if not b.strip() or len(b) > 8192:
                continue
            try:
                o = json.loads(b.decode("utf-8"), parse_constant=lambda c: None)
                if isinstance(o, dict):
                    out.append(o)
            except ValueError:
                continue
    except OSError:
        pass
    return out


def append_line(p, obj):
    _need_rooted(os.path.dirname(p))
    os.makedirs(os.path.dirname(p), mode=0o700, exist_ok=True)
    _need_rooted(p)
    fd = os.open(p, os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, separators=(",", ":")) + "\n")


def _s(x, n=200):
    return str(x if x is not None else "")[:n]


def need_id(x, what="id"):
    x = str(x or "")
    if not ID_RE.match(x):
        raise ValueError("%s must be 1-48 lowercase letters, digits, - or _" % what)
    return x


def log(who, action, detail=""):
    pass
    append_line(
        path("activity.jsonl"),
        {"at": iso(), "who": _s(who, 64) or "dashboard", "action": _s(action, 80), "detail": _s(detail, 300)},
    )





def settings(name):
    d = read_json(path("settings", name + ".json"), {})
    return d if isinstance(d, dict) else {}


def save_settings(name, obj):
    write_json(path("settings", name + ".json"), obj)





def killed():
    k = read_json(path("KILL.json"), {})
    cp = path("control", "KILL.json")
    if not os.path.lexists(cp):
        return bool(isinstance(k, dict) and k.get("active"))
    c = read_json(cp, None)
    valid = isinstance(c, dict) and c.get("v") == 1 and isinstance(c.get("stopped"), bool)
    return bool(isinstance(k, dict) and k.get("active")) or not valid or c["stopped"]


def kill_state():
    k = read_json(path("KILL.json"), {})
    k = k if isinstance(k, dict) else {}
    with LOCK:
        running = [r for r, p in PROCS.items() if p.poll() is None]
    return {
        "active": killed(),
        "at": k.get("at"),
        "by": k.get("by"),
        "running": running,
        "stops": [
            "Every run the dashboard starts: scheduled and Run now. Running ones are stopped at once.",
            "Every agent that follows the contract: it checks control/KILL.json before each run and each action and stops.",
        ],
        "cannot": "Programs that do not follow the contract are not stopped by this switch; stop them by hand.",
    }


def set_kill(active, who):
    _no_link(home(), "control")
    stopped = []
    with LOCK:
        dfd = _open_dir("control")
        try:
            _write_at(dfd, "KILL.json", {"v": 1, "stopped": bool(active), "at": zulu(), "by": _s(who, 64), "note": ""})
        finally:
            os.close(dfd)
        write_json(path("KILL.json"), {"active": bool(active), "at": iso(), "by": _s(who, 64)})
        if active:
            for rid, p in list(PROCS.items()):
                if p.poll() is None:
                    _stop(p)
                    stopped.append(rid)
    log(who, "kill switch " + ("on" if active else "off"), ("stopped " + ", ".join(stopped)) if stopped else "")
    return {"saved": True, "active": bool(active), "stopped": stopped}


def _stop(p):
    try:
        os.killpg(p.pid, signal.SIGTERM)
    except (OSError, AttributeError):
        p.terminate()
    try:
        p.wait(5)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except (OSError, AttributeError):
            p.kill()





def _agent_dirs():
    base = path("agents")
    try:
        names = sorted(_listdir(base))
    except OSError:
        return []
    return [
        n
        for n in names
        if ID_RE.match(n) and os.path.isdir(os.path.join(base, n)) and not os.path.islink(os.path.join(base, n))
    ]


def agent_spec(aid):
    a = read_json(path("agents", aid, "agent.json"), None)
    if not isinstance(a, dict):
        return None
    run = (
        a.get("run") if a.get("v") != 1 else None
    )
    run = [str(x) for x in run][:20] if isinstance(run, list) and run and all(isinstance(x, str) for x in run) else None
    try:
        timeout = max(5, min(3600, int(a.get("timeout_s") or 600)))
    except (TypeError, ValueError, OverflowError):
        timeout = 600
    m = a.get("model") if isinstance(a.get("model"), dict) else {}
    return {
        "id": aid,
        "name": _clean(a.get("name") or aid, 80),
        "description": _clean(a.get("description"), 400),
        "run": run,
        "timeout_s": timeout,
        "version": _clean(a.get("version") if isinstance(a.get("version"), str) else "", 20),
        "contract": a.get("v") == 1,
        "tools": [_clean(x, 60) for x in a.get("tools") or [] if isinstance(x, str)][:20]
        if isinstance(a.get("tools"), list)
        else [],
        "model": _clean(m.get("name") if isinstance(m.get("name"), str) else "", 80) or None,
        "jobs": [
            _clean(j.get("id") if isinstance(j.get("id"), str) else "", 40)
            + (
                " (" + _clean(j.get("schedule"), 40) + ")"
                if isinstance(j.get("schedule"), str) and j.get("schedule")
                else ""
            )
            for j in a.get("jobs") or []
            if isinstance(j, dict)
        ][:20]
        if isinstance(a.get("jobs"), list)
        else [],
        "heartbeat": heartbeat(aid),
    }


def _clean(x, n):
    pass
    t = _s(x, n)
    return (
        "hidden: this looked like it held a key" if t and SHAPE_RE.search(str(x)) else t
    )


def _ts(x):
    pass
    return x if isinstance(x, str) and len(x) <= 40 and parse(x) else None


def heartbeat(aid):
    pass
    hb = read_json(path("agents", aid, "heartbeat.json"), None)
    if not isinstance(hb, dict):
        return None
    try:
        every = max(10, min(86400, int(hb.get("every_s") or 300)))
    except (TypeError, ValueError, OverflowError):
        every = 300
    at = parse(hb.get("at"))
    st = hb.get("state").lower() if isinstance(hb.get("state"), str) else "missing"
    st = st if st in ("ok", "degraded", "down") else "degraded"
    age = (now() - at).total_seconds() if at else None
    if age is None or age > 2 * every or age < -300:
        st = "stale"
    return {"state": st, "at": _ts(hb.get("at")), "note": _clean(hb.get("note"), 160), "every_s": every}


def agent_settings():
    a = settings("agents").get("agents")
    return a if isinstance(a, dict) else {}


def runs(aid=None, limit=200):
    out = []
    for a in [aid] if aid else _agent_dirs():
        d = path("agents", a, "runs")
        try:
            names = [n for n in _listdir(d) if n.endswith(".json")]
        except OSError:
            names = []
        for n in sorted(names)[-limit:]:
            r = read_json(os.path.join(d, n), None)
            if isinstance(r, dict):
                out.append(
                    {
                        "id": _s(r.get("id") or n[:-5], 80),
                        "agent": a,
                        "status": _s(r.get("status") or "unknown", 20),
                        "started": r.get("started"),
                        "finished": r.get("finished"),
                        "trigger": _s(r.get("trigger"), 20),
                        "summary": _s(r.get("summary"), 300),
                        "output": _s(r.get("output"), MAX_OUT),
                    }
                )
        out.extend(_contract_runs(a, limit))
    out.sort(key=lambda r: (str(r.get("started") or ""), r["id"]), reverse=True)
    return out[:limit]


CID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


def _contract_runs(a, limit=200):
    pass
    by, order = {}, []
    for e in read_lines(path("agents", a, "runs.jsonl"), 4 * limit):
        rid = e.get("run") if isinstance(e.get("run"), str) else ""
        ev = e.get("event")
        if not rid or len(rid) > 80 or ev not in ("start", "end") or SHAPE_RE.search(rid):
            continue
        if rid not in by:
            by[rid] = {
                "id": rid,
                "agent": a,
                "status": "running",
                "started": None,
                "finished": None,
                "trigger": _clean(e.get("job") if isinstance(e.get("job"), str) else "agent", 20),
                "summary": "",
                "output": "",
                "source": "agent",
                "problems": [],
            }
            order.append(rid)
        r = by[rid]
        if ev == "start":
            if r["started"] or r["finished"]:
                r["problems"].append("more than one start line")
            r["started"] = _ts(e.get("at"))
        else:
            if r["finished"]:
                r["problems"].append("more than one end line")
            st = (
                e.get("status").lower() if isinstance(e.get("status"), str) else "unknown"
            )
            r.update(
                status=st if st in ("ok", "failed", "skipped", "stopped") else "unknown",
                finished=_ts(e.get("at")) or r["finished"],
                summary=_clean(e.get("summary"), 300),
                next_run=_ts(e.get("next_run")),
            )
    day = now() - datetime.timedelta(hours=24)
    for r in by.values():
        if r["status"] == "running" and (parse(r["started"]) or day) < day:
            r["status"] = "lost"
        if r["finished"] and not r["started"]:
            r["problems"].append("no start line in the current log")
        r["problems"] = sorted(set(r["problems"]))
    return [by[k] for k in order][-limit:]


def agents():
    st, out = agent_settings(), []
    sched = {s.get("agent"): s for s in schedules_list()}
    for a in _agent_dirs():
        spec = agent_spec(a)
        if not spec:
            out.append({"id": a, "name": a, "state": "broken", "note": "agent.json is missing or not valid JSON"})
            continue
        cfg = st.get(a) if isinstance(st.get(a), dict) else {}
        rr = runs(a, 20)
        last = rr[0] if rr else None
        hb0 = spec["heartbeat"]
        enabled = (
            (bool(hb0) and hb0["state"] in ("ok", "degraded")) if spec["contract"] else bool(cfg.get("enabled"))
        )
        if not enabled:
            state = "off"
        elif last is None:
            state = "never ran"
        elif last["status"] == "running":
            state = "running"
        elif last["status"] in ("ok", "skipped"):
            state = "ok"
        else:
            state = "failing"
        hb = spec["heartbeat"]
        if not spec["run"] and hb and hb["state"] in ("stale", "down"):
            state = hb["state"]
        s = sched.get(a)
        out.append(
            dict(
                spec,
                enabled=enabled,
                may=[m for m in cfg.get("may", []) if m in MAY],
                state=state,
                last_run=last and {k: last[k] for k in ("id", "status", "started", "finished", "summary")},
                schedule=s and {"every_minutes": s.get("every_minutes"), "paused": s.get("paused")},
                runnable=bool(spec["run"]),
            )
        )
    return out


def save_agent(body, who):
    aid = need_id(body.get("id"), "agent")
    if not agent_spec(aid):
        raise ValueError("no agent folder with a valid agent.json for %s" % aid)
    may = body.get("may", [])
    if not isinstance(may, list) or any(m not in MAY for m in may):
        raise ValueError("may must be a list from: " + ", ".join(MAY))
    allc = settings("agents")
    a = allc.get("agents") if isinstance(allc.get("agents"), dict) else {}
    a[aid] = {"enabled": bool(body.get("enabled")), "may": sorted(set(may), key=MAY.index)}
    allc["agents"] = a
    save_settings("agents", allc)
    log(
        who,
        "agent " + aid + (" on" if a[aid]["enabled"] else " off"),
        "may: " + (", ".join(a[aid]["may"]) or "nothing"),
    )
    return {"saved": True, "agent": aid}





def run_agent(aid, trigger, who="dashboard"):
    aid = need_id(aid, "agent")
    spec = agent_spec(aid)
    if not spec or not spec["run"]:
        raise ValueError("%s has no run command in its agent.json" % aid)
    if killed():
        raise ValueError("the kill switch is on; turn it off in Settings first")
    cfg = agent_settings().get(aid) or {}
    if not cfg.get("enabled"):
        raise ValueError("%s is turned off in Settings, Agents" % aid)
    with LOCK:
        if killed():
            raise ValueError("the kill switch is on; turn it off in Settings first")
        for rid, p in PROCS.items():
            if rid.startswith(aid + "-") and p.poll() is None:
                raise ValueError("%s is already running" % aid)
        adir = path("agents", aid)
        argv = list(spec["run"])
        if argv[0].startswith("./"):
            argv[0] = os.path.join(adir, argv[0][2:])
        rid = "%s-%s" % (aid, now().strftime("%Y%m%d-%H%M%S-%f"))
        rec = {"id": rid, "agent": aid, "status": "running", "started": iso(), "trigger": trigger}
        rpath = path("agents", aid, "runs", rid + ".json")
        write_json(rpath, rec)
        env = dict(
            os.environ,
            CONUCO_HOME=home(),
            CONUCO_AGENT_ID=aid,
            CONUCO_AGENT_DIR=adir,
            CONUCO_RUN_ID=rid,
            CONUCO_MAY=",".join(cfg.get("may", [])),
            CONUCO_KILL=path("KILL.json"),
            CONUCO_GUARDRAILS=path("guardrails.json"),
        )
        try:
            p = subprocess.Popen(
                argv,
                cwd=adir,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        except OSError as e:
            rec.update(status="failed", finished=iso(), summary="could not start: %s" % type(e).__name__)
            write_json(rpath, rec)
            return {"started": False, "run": rid, "error": rec["summary"]}
        PROCS[rid] = p
    log(who, "run " + aid, trigger)
    threading.Thread(target=_watch, args=(rid, p, rpath, rec, spec["timeout_s"]), daemon=True).start()
    return {"started": True, "run": rid}


def _watch(rid, p, rpath, rec, timeout):
    try:
        out, _ = p.communicate(timeout=timeout)
        note = ""
    except subprocess.TimeoutExpired:
        _stop(p)
        note = "stopped after %d s (timeout_s)" % timeout
        try:
            out, _ = p.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            out = b""
            if p.stdout:
                p.stdout.close()
            p.wait()
    text = (out or b"").decode("utf-8", "replace")[-MAX_OUT:]
    prev = read_json(rpath, {}) or {}
    status = "ok" if p.returncode == 0 and not note else "failed"
    if killed() and p.returncode != 0:
        note = note or "stopped by the kill switch"
    lines = [ln for ln in text.splitlines() if ln.strip()]
    rec.update(
        status=status,
        finished=iso(),
        exit_code=p.returncode,
        output=text,
        summary=_s(prev.get("summary") if prev.get("summary") else (note or (lines[-1] if lines else "")), 300),
    )
    write_json(rpath, rec)
    with LOCK:
        PROCS.pop(rid, None)





def schedules_list():
    s = settings("schedules").get("schedules")
    return (
        [x for x in s if isinstance(x, dict) and ID_RE.match(str(x.get("agent") or ""))] if isinstance(s, list) else []
    )


def schedules():
    out = []
    for s in schedules_list():
        rr = runs(s["agent"], 5)
        lr = rr[0] if rr else None
        every = int(s.get("every_minutes") or 0)
        base = parse(lr["started"]) if lr else None
        nxt = (
            None
            if s.get("paused") or killed()
            else (iso(base + datetime.timedelta(minutes=every)) if base else "at next check")
        )
        out.append(
            {
                "agent": s["agent"],
                "every_minutes": every,
                "paused": bool(s.get("paused")),
                "next": nxt,
                "last": lr and {"status": lr["status"], "started": lr["started"]},
            }
        )
    return {"schedules": out, "killed": killed(), "agents": [a["id"] for a in agents()]}


def save_schedule(body, who):
    aid = need_id(body.get("agent"), "agent")
    if not agent_spec(aid):
        raise ValueError("no agent called %s" % aid)
    allc = settings("schedules")
    cur = [x for x in schedules_list() if x.get("agent") != aid]
    if not body.get("remove"):
        try:
            every = int(body.get("every_minutes"))
        except (TypeError, ValueError):
            raise ValueError("every_minutes must be a whole number")
        if not 5 <= every <= 10080:
            raise ValueError("every_minutes must be between 5 and 10080 (a week)")
        cur.append({"agent": aid, "every_minutes": every, "paused": bool(body.get("paused"))})
    allc["schedules"] = cur
    save_settings("schedules", allc)
    log(
        who,
        "schedule " + aid,
        "removed"
        if body.get("remove")
        else ("every %s min%s" % (body.get("every_minutes"), ", paused" if body.get("paused") else "")),
    )
    return {"saved": True}


def tick():
    pass
    if killed():
        return []
    started = []
    for s in schedules_list():
        if s.get("paused"):
            continue
        aid, every = s["agent"], int(s.get("every_minutes") or 0)
        if every < 5:
            continue
        rr = runs(aid, 1)
        last = parse(rr[0]["started"]) if rr else None
        if last and now() - last < datetime.timedelta(minutes=every):
            continue
        try:
            r = run_agent(aid, "schedule", "scheduler")
            if r.get("started"):
                started.append(aid)
        except ValueError:
            continue
    _SCHED["last"]["tick"] = iso()
    return started


def start_scheduler(period=30):
    if _SCHED["thread"]:
        return

    def loop():
        last_probe = 0.0
        while True:
            try:
                tick()
            except Exception:
                pass
            if time.time() - last_probe >= PROBE_EVERY_S:
                last_probe = time.time()
                try:
                    probe_all()
                except Exception:
                    pass
            time.sleep(period)

    _SCHED["thread"] = threading.Thread(target=loop, daemon=True)
    _SCHED["thread"].start()





def approvals(limit=5000):
    pend, done = [], []
    for a in _agent_dirs():
        d = path("agents", a, "approvals")
        try:
            names = sorted(n for n in _listdir(d) if n.endswith(".json") and not n.endswith(".decision.json"))
        except OSError:
            continue
        for n in names:
            q = read_json(os.path.join(d, n), None)
            if not isinstance(q, dict):
                continue
            qid = n[:-5]
            if not ID_RE.match(qid):
                continue
            dec = read_json(os.path.join(d, qid + ".decision.json"), None)
            item = {
                "agent": a,
                "id": qid,
                "title": _s(q.get("title") or qid, 160),
                "detail": _s(q.get("detail"), 2000),
                "risk": _s(q.get("risk") or "normal", 20),
                "asked": q.get("asked"),
            }
            if isinstance(dec, dict):
                item.update(
                    decision=_s(dec.get("decision"), 20),
                    by=_s(dec.get("by"), 64),
                    at=dec.get("at"),
                    note=_s(dec.get("note"), 300),
                )
                done.append(item)
            else:
                pend.append(item)
        _contract_approvals(a, pend, done)
    pend.sort(key=lambda x: str(x.get("asked") or ""))
    done.sort(key=lambda x: str(x.get("at") or ""), reverse=True)
    return {"waiting": pend[:limit], "decided": done[:limit], "waiting_count": len(pend)}


def _no_link(base, *parts):
    pass
    p = base
    for x in ("",) + parts:
        p = os.path.join(p, x) if x else p
        if os.path.islink(p):
            raise ValueError("refused: " + os.path.basename(p) + " is a link, not a folder")


def _contract_approvals(a, pend, done):
    pass
    d = path("agents", a, "approvals", "pending")
    try:
        names = sorted(n for n in _listdir(d) if n.endswith(".json"))
    except OSError:
        return

    def mtime(n):
        try:
            return os.lstat(os.path.join(d, n)).st_mtime
        except OSError:
            return 0

    names = sorted(names, key=mtime)
    for n in names:
        try:
            _one_request(a, d, n, pend, done)
        except (OverflowError, ValueError, TypeError, OSError):
            done.append(
                {
                    "agent": a,
                    "id": n[:-5],
                    "title": n[:-5],
                    "detail": "",
                    "risk": "",
                    "asked": None,
                    "contract": 1,
                    "decision": "cannot answer",
                    "by": "",
                    "at": None,
                    "note": "this request has a value the dashboard cannot read, so it cannot be answered",
                }
            )
    _decided_only(a, names, done)


def _one_request(a, d, n, pend, done):
    qid = n[:-5]
    raw = None
    if _rooted(os.path.join(d, n)):
        try:
            raw = _read_fd(
                os.open(os.path.join(d, n), os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
            )
        except OSError:
            raw = None
    try:
        q = json.loads(raw.decode("utf-8"), parse_constant=lambda c: None) if raw and len(raw) <= MAX_FILE else None
    except ValueError:
        q = None
    if not CID_RE.match(qid) or not isinstance(q, dict):
        return
    act = q.get("action") if isinstance(q.get("action"), dict) else {}
    whole = " ".join(str(act.get(k) or "") for k in ("kind", "target"))
    item = {
        "agent": a,
        "id": qid,
        "title": _clean(q.get("title") or qid, 160),
        "detail": _clean(q.get("detail"), 2000),
        "risk": _clean(q.get("risk") or "normal", 20),
        "asked": _ts(q.get("created")),
        "expires": _ts(q.get("expires")),
        "action": (_clean(whole, 10**6)[:240].strip() or None),
        "contract": 1,
        "rev": _rev(raw),
    }
    dec = read_json(path("agents", a, "approvals", "decided", n), None)
    bad = _request_problem(q, qid)
    if isinstance(dec, dict):
        word = _decision_word(dec, qid)
        at = parse(dec.get("at"))
        why = ""
        if word in ("approved", "rejected"):
            if bad:
                why = "the request itself is not valid, so the agent ignores this answer"
            elif dec.get("rev") != _rev(raw):
                why = "this answer is for an earlier version of the request, so the agent ignores it"
            elif not (parse(q.get("created")) - at <= datetime.timedelta(minutes=5) and at <= parse(q.get("expires"))):
                why = "this answer is dated outside the request's time window, so the agent ignores it"
        elif word == "invalid answer":
            why = "this answer file is missing its version, id or time, so the agent ignores it"
        item.update(
            decision="invalid answer" if why else word,
            by=_clean(dec.get("by"), 64),
            at=_ts(dec.get("at")),
            note=why or _clean(dec.get("note"), 300),
        )
        done.append(item)
    elif bad:
        item.update(decision="cannot answer", by="", at=None, note=bad)
        done.append(item)
    elif parse(q.get("expires")) <= now():
        item.update(
            decision="expired",
            by="",
            at=q.get("expires"),
            note="no answer before it expired, so the agent took it as a no",
        )
        done.append(item)
    else:
        pend.append(item)


def _decided_only(a, names, done):
    seen = set(names)
    dd = path("agents", a, "approvals", "decided")
    try:
        gone = sorted(n for n in _listdir(dd) if n.endswith(".json") and n not in seen)
    except OSError:
        gone = []

    def mtime(n):
        try:
            return os.lstat(os.path.join(dd, n)).st_mtime
        except OSError:
            return 0

    for n in sorted(gone, key=mtime)[-200:]:
        dec = read_json(os.path.join(dd, n), None)
        if CID_RE.match(n[:-5]) and isinstance(dec, dict):
            word = _decision_word(dec, n[:-5])
            done.append(
                {
                    "agent": a,
                    "id": n[:-5],
                    "title": _clean(dec.get("question") or n[:-5], 160),
                    "detail": "",
                    "risk": "",
                    "asked": None,
                    "contract": 1,
                    "decision": word,
                    "by": _clean(dec.get("by"), 64),
                    "at": _ts(dec.get("at")),
                    "history_only": True,
                    "note": "the agent has removed its request; this is the answer as recorded"
                    if word in ("approved", "rejected")
                    else "this answer file is missing its version, id or time",
                }
            )


def _request_problem(q, qid):
    pass
    if not isinstance(q, dict) or q.get("v") != 1:
        return "this request is not a version 1 request file, so it cannot be answered"
    if q.get("id") != qid:
        return "the id inside this request does not match its file name, so it cannot be answered"
    if not parse(q.get("expires")) or not parse(q.get("created")):
        return "this request has no valid created or expires time, so it cannot be answered; the agent has to ask again"
    if parse(q.get("expires")) <= parse(q.get("created")):
        return "this request expires before it was created, so it cannot be answered; the agent has to ask again"
    return ""


def _decision_word(dec, qid=None):
    pass
    if qid is not None and (dec.get("v") != 1 or dec.get("id") != qid or not _ts(dec.get("at"))):
        return "invalid answer"
    d = dec.get("decision")
    return {"approve": "approved", "reject": "rejected"}.get(d, "unknown") if isinstance(d, str) else "unknown"


def decide(body, who):
    decision = body.get("decision")
    if decision not in ("approved", "rejected"):
        raise ValueError("decision must be approved or rejected")
    aid, qid = str(body.get("agent") or ""), str(body.get("id") or "")
    if (
        CID_RE.match(aid)
        and CID_RE.match(qid)
        and os.path.isfile(path("agents", aid, "approvals", "pending", qid + ".json"))
    ):
        with LOCK:
            try:
                pfd = _open_dir("agents", aid, "approvals", "pending", create=False)
            except FileNotFoundError:
                raise ValueError("no such approval")
            try:
                raw = _read_at(pfd, qid + ".json")
            finally:
                os.close(pfd)
            try:
                q = json.loads(raw.decode("utf-8"), parse_constant=lambda c: None) if raw is not None else None
            except ValueError:
                q = None
            bad = _request_problem(q, qid)
            if bad:
                raise ValueError(bad[0].upper() + bad[1:] + ".")
            if parse(q.get("expires")) <= now():
                raise ValueError("This request expired before you answered, so the agent took it as a no.")
            if str(body.get("rev") or "") != _rev(raw):
                raise ValueError("This request changed after you opened it. Reload the page and decide again.")
            dfd = _open_dir("agents", aid, "approvals", "decided")
            try:
                _write_at(
                    dfd,
                    qid + ".json",
                    {
                        "v": 1,
                        "id": qid,
                        "decision": "approve" if decision == "approved" else "reject",
                        "by": _s(who, 64),
                        "at": zulu(),
                        "note": _s(body.get("note"), 300),
                        "question": _clean(q.get("title") or qid, 160),
                        "rev": _rev(raw),
                    },
                    exclusive=True,
                )
            except FileExistsError:
                raise ValueError("already decided")
            finally:
                os.close(dfd)
        log(who, decision + " " + aid + "/" + qid, _s(body.get("note"), 200))
        return {"saved": True, "decision": decision}
    aid, qid = need_id(body.get("agent"), "agent"), need_id(body.get("id"))
    q = path("agents", aid, "approvals", qid + ".json")
    if not os.path.isfile(q):
        raise ValueError("no such approval")
    dp = path("agents", aid, "approvals", qid + ".decision.json")
    _no_link(path("agents"), aid, "approvals")
    if os.path.lexists(dp):
        raise ValueError("already decided")
    write_json(dp, {"decision": decision, "by": _s(who, 64), "at": iso(), "note": _s(body.get("note"), 300)})
    log(who, decision + " " + aid + "/" + qid, _s(body.get("note"), 200))
    return {"saved": True, "decision": decision}





def activity(limit=300):
    out = []
    for a in _agent_dirs():
        for e in read_lines(path("agents", a, "activity.jsonl"), limit):
            res = _s(e.get("result"), 20)
            det = " ".join(
                x
                for x in (
                    _s(e.get("target"), 200),
                    "" if res in ("", "ok") else "(" + res + ")",
                    _s(e.get("detail"), 300),
                )
                if x
            )
            act = _s(e.get("action"), 80)
            at = _ts(e.get("at"))
            if SHAPE_RE.search(json.dumps(e, default=str)):
                det, act, res = "hidden: this line looked like it held a key", "hidden", ""
            out.append(
                {"at": at, "who": a, "kind": "agent", "action": act, "detail": _s(det, 300), "result": res or None}
            )
    for e in read_lines(path("activity.jsonl"), limit):
        out.append(
            {
                "at": e.get("at"),
                "who": _s(e.get("who"), 64),
                "kind": "settings",
                "action": _s(e.get("action"), 80),
                "detail": _s(e.get("detail"), 300),
            }
        )
    out.sort(key=lambda e: str(e.get("at") or ""), reverse=True)
    return {"events": out[:limit]}





def lessons():
    dec = read_json(path("lessons", "decisions.json"), {})
    dec = dec if isinstance(dec, dict) else {}
    out = []
    for a in _agent_dirs():
        with LOCK:
            claims = _recover_claims(a)
        for lid, why in claims.items():
            out.append(
                {
                    "key": a + "/" + lid + "/set-aside",
                    "agent": a,
                    "id": lid,
                    "title": "Set-aside copy of " + lid,
                    "body": "",
                    "at": None,
                    "status": "conflict",
                    "conflict": why,
                    "contract": 1,
                }
            )
        d = path("agents", a, "lessons")
        try:
            names = sorted(n for n in _listdir(d) if n.endswith(".json"))
        except OSError:
            continue
        for n in names:
            lid = n[:-5]
            ln = read_json(os.path.join(d, n), None)
            if not ID_RE.match(lid) or not isinstance(ln, dict):
                continue
            key = a + "/" + lid
            dd = dec.get(key) if isinstance(dec.get(key), dict) else {}
            out.append(
                {
                    "key": key,
                    "agent": a,
                    "id": lid,
                    "title": _s(ln.get("title") or lid, 160),
                    "body": _s(ln.get("body"), 4000),
                    "at": ln.get("at"),
                    "status": dd.get("status") or "proposed",
                    "by": dd.get("by"),
                    "decided": dd.get("at"),
                }
            )
        for folder, status in (("pending", "proposed"), ("adopted", "adopted"), ("rejected", "rejected")):
            dd = path("agents", a, "lessons", folder)
            try:
                nn = sorted(n for n in _listdir(dd) if n.endswith(".json"))
            except OSError:
                continue
            for n in nn[-500:]:
                lid, ln = n[:-5], read_json(os.path.join(dd, n), None)
                if not CID_RE.match(lid) or not isinstance(ln, dict):
                    continue
                dc = ln.get("decided") if isinstance(ln.get("decided"), dict) else {}
                twin = next((x for x in out if x["key"] == a + "/" + lid and x.get("contract")), None)
                if twin is not None:
                    twin["conflict"] = "also in %s; deciding it again finishes the move or says what to fix" % folder
                    continue
                out.append(
                    {
                        "key": a + "/" + lid,
                        "agent": a,
                        "id": lid,
                        "title": _clean(ln.get("title") or lid, 160),
                        "body": _clean(ln.get("body"), 4000),
                        "at": _ts(ln.get("created")),
                        "status": status,
                        "by": _clean(dc.get("by"), 64) or None,
                        "decided": _ts(dc.get("at")),
                        "contract": 1,
                    }
                )
    out.sort(key=lambda x: (x["status"] != "proposed", str(x.get("at") or "")))
    counts = {s: sum(1 for x in out if x["status"] == s) for s in ("proposed", "adopted", "rejected")}
    return {"lessons": out, "counts": counts}


def _move_contract_lesson(a, lid, status, who):
    pass
    folders = {"proposed": "pending", "adopted": "adopted", "rejected": "rejected"}
    if not (CID_RE.match(str(a)) and CID_RE.match(str(lid)) and status in folders):
        raise ValueError("bad lesson")
    with LOCK:
        _recover_claims(a)
        try:
            lfd = _open_dir("agents", a, "lessons", create=False)
        except FileNotFoundError:
            return False
        try:
            return _move_lesson_at(lfd, a, lid, folders[status] if status in folders else "", status, who)
        finally:
            os.close(lfd)


def _take(dfd, name, raw):
    pass

    private = ".taken-%s--%s" % (
        name[:-5],
        _rev(raw),
    )
    try:
        os.rename(name, private, src_dir_fd=dfd, dst_dir_fd=dfd)
    except FileNotFoundError:
        raise ValueError("the agent removed that lesson while you were deciding; reload")
    if _read_at(dfd, private) != raw:
        _give_back(dfd, name, private)
        raise ValueError("the agent changed that lesson while you were deciding; reload and decide again")
    return private


def _give_back(dfd, name, private):
    try:
        os.link(private, name, src_dir_fd=dfd, dst_dir_fd=dfd, follow_symlinks=False)
        os.unlink(private, dir_fd=dfd)
    except FileExistsError:
        pass


def _recover_claims(a):
    pass


    problems = {}
    try:
        lfd = _open_dir("agents", a, "lessons", create=False)
    except (FileNotFoundError, ValueError):
        return problems
    try:
        try:
            pfd = os.open(
                "pending", os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0), dir_fd=lfd
            )
        except OSError:
            return problems
        try:
            for n in os.listdir(pfd):
                if not n.startswith(".taken-") or "--" not in n:
                    continue
                lid, _, rv = n[len(".taken-") :].rpartition("--")
                if not CID_RE.match(lid):
                    continue
                rawc = _read_at(pfd, n)
                body = _lesson_body(rawc)
                if (
                    body is None or rv != _rev(rawc) or body.get("id") != lid
                ):
                    problems[lid] = (
                        "a set-aside copy of this lesson could not be checked (" + n + "); it was left in "
                        "lessons/pending for you to look at"
                    )
                    continue
                finals = []
                for f in ("adopted", "rejected"):
                    try:
                        ffd = os.open(
                            f, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0), dir_fd=lfd
                        )
                    except OSError:
                        continue
                    try:
                        x = _lesson_body(_read_at(ffd, lid + ".json"))
                    finally:
                        os.close(ffd)
                    if x is not None and body is not None and {k: v for k, v in x.items() if k != "decided"} == body:
                        finals.append(f)
                if finals:
                    os.unlink(n, dir_fd=pfd)
                    continue
                try:
                    os.link(n, lid + ".json", src_dir_fd=pfd, dst_dir_fd=pfd, follow_symlinks=False)
                    os.unlink(n, dir_fd=pfd)
                except FileExistsError:
                    problems[lid] = (
                        "an older copy of this lesson was set aside when a decision was cut short and the agent "
                        "has written a newer one; the older copy is lessons/pending/" + n
                    )
        finally:
            os.close(pfd)
    finally:
        os.close(lfd)
    return problems


def _lesson_body(raw):
    try:
        x = json.loads(raw.decode("utf-8"), parse_constant=lambda c: None) if raw is not None else None
    except ValueError:
        return None
    return x if isinstance(x, dict) else None


def _move_lesson_at(lfd, a, lid, dest, status, who):
    name = lid + ".json"
    sub = {}
    for f in ("pending", "adopted", "rejected"):
        try:
            sub[f] = os.open(f, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0), dir_fd=lfd)
        except FileNotFoundError:
            if f != "pending":
                os.mkdir(f, 0o700, dir_fd=lfd)
                sub[f] = os.open(
                    f, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0), dir_fd=lfd
                )
        except OSError as e:
            for x in sub.values():
                os.close(x)
            raise ValueError("refused: lessons/" + f + " is a link or not a folder") from e
    try:
        raw = _read_at(sub["pending"], name) if "pending" in sub else None
        present = {f: _present_at(sub[f], name) for f in ("adopted", "rejected")}
        finals = {f: _lesson_body(_read_at(sub[f], name)) for f in ("adopted", "rejected")}
        decided = [f for f in ("adopted", "rejected") if present[f]]
        if raw is None:
            if decided:
                raise ValueError(
                    "that lesson was already %s; only a pending lesson can be adopted or rejected" % decided[0]
                )
            return False
        if status == "proposed":
            raise ValueError("that lesson is already pending")
        ln = _lesson_body(raw)
        if ln is None:
            raise ValueError("that lesson file is not valid JSON")
        if decided:
            same = [
                f
                for f in decided
                if finals[f] is not None and {k: v for k, v in finals[f].items() if k != "decided"} == ln
            ]
            if len(decided) > 1 or not same:
                raise ValueError(
                    "this lesson is already in %s and does not match; it was left as it is, decide it by hand"
                    % " and ".join(decided)
                )
            os.unlink(
                _take(sub["pending"], name, raw), dir_fd=sub["pending"]
            )
            log(
                who,
                "lesson " + same[0],
                a + "/" + lid + " (finished a move that was cut short; kept the earlier decision)",
            )
            if same[0] != dest:
                raise ValueError("that lesson was already %s before; the earlier decision was kept" % same[0])
            return True
        ln["decided"] = {"by": _s(who, 64), "at": zulu()}
        taken = _take(sub["pending"], name, raw)
        try:
            _write_at(sub[dest], name, ln, exclusive=True)
        except BaseException as e:
            _give_back(sub["pending"], name, taken)
            if isinstance(e, FileExistsError):
                raise ValueError("a lesson with that id is already there; it was not overwritten")
            raise
        try:
            os.unlink(taken, dir_fd=sub["pending"])
        except OSError:
            pass
    finally:
        for x in sub.values():
            os.close(x)
    log(who, "lesson " + status, a + "/" + lid)
    return True


def decide_lesson(body, who):
    key = str(body.get("key") or "")
    a, _, lid = key.partition("/")
    status = body.get("status")
    if status not in ("adopted", "rejected", "proposed"):
        raise ValueError("status must be adopted, rejected or proposed")
    if CID_RE.match(a) and CID_RE.match(lid) and _move_contract_lesson(a, lid, status, who):
        return {"saved": True}
    need_id(a, "agent")
    need_id(lid, "lesson")
    if not os.path.isfile(path("agents", a, "lessons", lid + ".json")):
        raise ValueError("no such lesson")
    status = body.get("status")
    if status not in ("adopted", "rejected", "proposed"):
        raise ValueError("status must be adopted, rejected or proposed")
    with LOCK:
        dec = read_json(path("lessons", "decisions.json"), {})
        dec = dec if isinstance(dec, dict) else {}
        dec[key] = {"status": status, "by": _s(who, 64), "at": iso()}
        write_json(path("lessons", "decisions.json"), dec)
    log(who, "lesson " + status, key)
    return {"saved": True}





def _check_url(u):
    p = urllib.parse.urlparse(str(u or ""))
    if p.scheme not in ("http", "https") or not p.hostname or "@" in p.netloc:
        raise ValueError("url must be http:// or https:// with a host and no user or password in it")
    return u.rstrip("/")


def _check_keyref(k):
    k = str(k or "")
    if k and not KEYREF_RE.match(k):
        raise ValueError(
            "key reference must be the NAME of an environment variable (like OPENAI_API_KEY), never the key"
        )
    return k


def models():
    m = settings("models").get("models")
    m = [x for x in m if isinstance(x, dict)] if isinstance(m, list) else []
    out = []
    for x in m:
        out.append(
            {
                "id": _s(x.get("id"), 48),
                "kind": _s(x.get("kind"), 10),
                "url": _s(x.get("url"), 300),
                "model": _s(x.get("model"), 120),
                "keyref": _s(x.get("keyref"), 64),
                "key_set": bool(x.get("keyref") and os.environ.get(str(x.get("keyref")))),
                "default": bool(x.get("default")),
                "test": PROBES.get("model:" + str(x.get("id"))),
            }
        )
    return {"models": out, "kinds": ["ollama", "openai"]}


def save_model(body, who):
    mid = need_id(body.get("id"), "model id")
    cur = [x for x in (settings("models").get("models") or []) if isinstance(x, dict) and x.get("id") != mid]
    if not body.get("remove"):
        kind = body.get("kind")
        if kind not in ("ollama", "openai"):
            raise ValueError("kind must be ollama or openai (any OpenAI-compatible endpoint)")
        rec = {
            "id": mid,
            "kind": kind,
            "url": _check_url(body.get("url")),
            "model": _s(body.get("model"), 120),
            "keyref": _check_keyref(body.get("keyref")),
            "default": bool(body.get("default")),
        }
        if rec["default"]:
            for x in cur:
                x["default"] = False
        cur.append(rec)
    save_settings("models", {"models": cur})
    PROBES.pop("model:" + mid, None)
    log(
        who,
        "model " + mid + (" removed" if body.get("remove") else " saved"),
        "" if body.get("remove") else body.get("url"),
    )
    return {"saved": True}


def _get(url, keyref="", timeout=5):
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "conuco-dashboard"})
    if keyref and os.environ.get(keyref):
        req.add_header("Authorization", "Bearer " + os.environ[keyref])
    t0 = time.monotonic()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read(MAX_FILE)
        return r.status, body, int((time.monotonic() - t0) * 1000)


def test_model(body, who):
    mid = need_id(body.get("id"), "model id")
    m = next((x for x in models()["models"] if x["id"] == mid), None)
    if not m:
        raise ValueError("no model called %s" % mid)
    url = m["url"] + ("/api/tags" if m["kind"] == "ollama" else "/v1/models")
    try:
        st, raw, ms = _get(url, m["keyref"])
        names = []
        try:
            j = json.loads(raw)
            names = [
                x.get("name") or x.get("id") for x in (j.get("models") or j.get("data") or []) if isinstance(x, dict)
            ]
        except ValueError:
            pass
        has = (not m["model"]) or m["model"] in names
        res = {
            "ok": st == 200 and has,
            "ms": ms,
            "at": iso(),
            "note": ("reachable, %d models" % len(names)) if has else ("reachable, but %s is not listed" % m["model"]),
        }
    except urllib.error.HTTPError as e:
        res = {
            "ok": False,
            "at": iso(),
            "note": "HTTP %d%s" % (e.code, " (check the key reference)" if e.code in (401, 403) else ""),
        }
    except (urllib.error.URLError, OSError, ValueError) as e:
        res = {"ok": False, "at": iso(), "note": "not reachable (%s)" % type(getattr(e, "reason", e)).__name__}
    PROBES["model:" + mid] = res
    if not res["ok"]:
        LAST_ERR["model:" + mid] = {"note": res["note"], "at": res["at"]}
    return {"test": res}





def connectors():
    c = settings("connectors").get("connectors")
    c = [x for x in c if isinstance(x, dict)] if isinstance(c, list) else []
    out = []
    for x in c:
        kind = x.get("kind")
        if kind == "stdio":
            cmd = x.get("command") if isinstance(x.get("command"), list) else []
            found = bool(cmd) and bool(shutil.which(str(cmd[0])))
            status = "ready" if found else "command not found"
        else:
            status = (PROBES.get("conn:" + str(x.get("id"))) or {}).get("note") or "not tested"
        out.append(
            {
                "id": _s(x.get("id"), 48),
                "kind": _s(kind, 10),
                "url": _s(x.get("url"), 300),
                "command": [_s(a, 200) for a in (x.get("command") or [])][:20]
                if isinstance(x.get("command"), list)
                else [],
                "keyref": _s(x.get("keyref"), 64),
                "enabled": bool(x.get("enabled")),
                "status": status,
                "agents": [a for a in (x.get("agents") or []) if isinstance(a, str) and ID_RE.match(a)],
            }
        )
    return {"connectors": out, "kinds": ["stdio", "http"]}


def save_connector(body, who):
    cid = need_id(body.get("id"), "connector id")
    cur = [x for x in (settings("connectors").get("connectors") or []) if isinstance(x, dict) and x.get("id") != cid]
    if not body.get("remove"):
        kind = body.get("kind")
        rec = {
            "id": cid,
            "kind": kind,
            "keyref": _check_keyref(body.get("keyref")),
            "enabled": bool(body.get("enabled")),
        }
        if kind == "stdio":
            cmd = body.get("command")
            if isinstance(cmd, str):
                cmd = cmd.split()
            if not isinstance(cmd, list) or not cmd or not all(isinstance(a, str) and a for a in cmd) or len(cmd) > 20:
                raise ValueError(
                    "command must be the program and its arguments, like: npx -y @modelcontextprotocol/server-filesystem /data"
                )
            rec["command"] = cmd
        elif kind == "http":
            rec["url"] = _check_url(body.get("url"))
        else:
            raise ValueError("kind must be stdio (a local program) or http (a URL)")
        ag = body.get("agents") or []
        if not isinstance(ag, list) or any(not ID_RE.match(str(a)) for a in ag):
            raise ValueError("agents must be a list of agent ids")
        rec["agents"] = ag
        cur.append(rec)
    save_settings("connectors", {"connectors": cur})
    PROBES.pop("conn:" + cid, None)
    log(who, "connector " + cid + (" removed" if body.get("remove") else " saved"), "")
    return {"saved": True}


def test_connector(body, who):
    cid = need_id(body.get("id"), "connector id")
    c = next((x for x in connectors()["connectors"] if x["id"] == cid), None)
    if not c:
        raise ValueError("no connector called %s" % cid)
    if c["kind"] == "stdio":
        res = {"ok": c["status"] == "ready", "note": c["status"], "at": iso()}
    else:
        try:
            st, _, ms = _get(c["url"], c["keyref"], 4)
            res = {"ok": True, "note": "reachable (HTTP %d, %d ms)" % (st, ms), "at": iso()}
        except urllib.error.HTTPError as e:
            res = {"ok": e.code in (400, 405, 406), "note": "reachable (HTTP %d)" % e.code, "at": iso()}
        except (urllib.error.URLError, OSError, ValueError) as e:
            res = {"ok": False, "note": "not reachable (%s)" % type(getattr(e, "reason", e)).__name__, "at": iso()}
        PROBES["conn:" + cid] = res
    if not res["ok"]:
        LAST_ERR["conn:" + cid] = {"note": res["note"], "at": res["at"]}
    return {"test": res}




SKIP_IN_BACKUP = ("backups", "logs")


def backups():
    d = path("backups")
    out = []
    try:
        for n in sorted(os.listdir(d), reverse=True):
            p = os.path.join(d, n)
            if n.startswith("conuco-backup-") and n.endswith(".tar.gz") and os.path.isfile(p):
                out.append(
                    {
                        "name": n,
                        "bytes": os.path.getsize(p),
                        "at": iso(datetime.datetime.fromtimestamp(os.path.getmtime(p), datetime.timezone.utc)),
                    }
                )
    except OSError:
        pass
    return {
        "backups": out,
        "folder": "~/.conuco/backups",
        "restore": "bash run-tester.sh --restore ~/.conuco/backups/<name>   (stop the dashboard first)",
    }


def make_backup(who):
    os.makedirs(path("backups"), mode=0o700, exist_ok=True)
    name = "conuco-backup-%s.tar.gz" % now().strftime("%Y%m%d-%H%M%S")
    out = path("backups", name)
    root = home()

    def keep(ti):
        first = ti.name.split("/", 2)[1] if ti.name.count("/") else ""
        if first in SKIP_IN_BACKUP or not (ti.isfile() or ti.isdir()):
            return None
        return ti

    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f, tarfile.open(fileobj=f, mode="w:gz") as t:
        t.add(root, arcname="conuco", filter=keep)
    log(who, "backup made", name)
    return {"saved": True, "name": name, "bytes": os.path.getsize(out)}


def restore(archive):
    pass
    archive = os.path.abspath(os.path.expanduser(archive))
    root = home()
    with tarfile.open(archive, "r:gz") as t:
        members = t.getmembers()
        for m in members:
            parts = m.name.split("/")
            if parts[0] != "conuco" or m.name.startswith("/") or ".." in parts or not (m.isfile() or m.isdir()):
                raise SystemExit("refused: %s is not a Conuco backup (bad member %r)" % (archive, m.name))
        keep = root + ".before-restore-" + now().strftime("%Y%m%d-%H%M%S")
        if os.path.exists(root):
            shutil.copytree(root, keep, symlinks=True, ignore=shutil.ignore_patterns("backups"))
        tmp = tempfile.mkdtemp(prefix="conuco-restore-")
        try:
            for m in members:
                t.extract(m, tmp)
            src = os.path.join(tmp, "conuco")
            for dirpath, _, files in os.walk(src):
                rel = os.path.relpath(dirpath, src)
                os.makedirs(os.path.join(root, rel), mode=0o700, exist_ok=True)
                for fn in files:
                    dst = os.path.join(root, rel, fn)
                    shutil.copy2(os.path.join(dirpath, fn), dst)
                    os.chmod(dst, 0o600)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return keep





def home_status():
    ag = agents()
    rr = runs(None, 500)
    day = now() - datetime.timedelta(hours=24)
    recent = [
        r
        for r in rr
        if (parse(r.get("started")) or parse(r.get("finished")) or day - datetime.timedelta(seconds=1)) >= day
    ]
    ms = models()["models"]
    bk = backups()["backups"]
    ap = approvals(5)
    return {
        "models": {
            "total": len(ms),
            "up": sum(1 for m in ms if (m.get("test") or {}).get("ok")),
            "down": sum(1 for m in ms if m.get("test") and not m["test"].get("ok")),
            "untested": sum(1 for m in ms if not m.get("test")),
        },
        "agents": {
            "total": len(ag),
            "on": sum(1 for a in ag if a.get("enabled")),
            "failing": sum(1 for a in ag if a.get("state") == "failing"),
            "running": sum(1 for a in ag if a.get("state") == "running"),
            "alive": sum(1 for a in ag if (a.get("heartbeat") or {}).get("state") in ("ok", "degraded")),
            "stale": sum(1 for a in ag if (a.get("heartbeat") or {}).get("state") == "stale"),
            "down": sum(1 for a in ag if (a.get("heartbeat") or {}).get("state") == "down"),
        },
        "runs_24h": {
            "total": len(recent),
            "failed": sum(1 for r in recent if r["status"] == "failed"),
            "lost": sum(1 for r in recent if r["status"] == "lost"),
            "unknown": sum(1 for r in recent if r["status"] == "unknown"),
            "window": "the last 24 hours of the current run logs",
            "last_failed": next(
                (
                    {"agent": r["agent"], "id": r["id"], "summary": r["summary"]}
                    for r in recent
                    if r["status"] == "failed"
                ),
                None,
            ),
        },
        "approvals": {"waiting": ap["waiting_count"], "oldest": ap["waiting"][0] if ap["waiting"] else None},
        "lessons": lessons()["counts"],
        "backup": bk[0] if bk else None,
        "killed": killed(),
    }







WORK_STATUS = {
    "backlog": "Ready",
    "ready": "Ready",
    "new": "New",
    "queued": "Queued",
    "blocked": "Blocked",
    "waiting": "Awaiting approval",
    "active": "Working",
    "working": "Working",
    "review": "Review",
    "done": "Done",
    "closed": "Closed",
}
WORK_LANES = {
    "backlog": ("Ready", "New", "Queued", "Blocked", "Awaiting approval"),
    "active": ("Working", "Review"),
    "done": ("Done", "Closed"),
}


def _work_files():
    yield "you", path("work")
    for a in _agent_dirs():
        yield a, path("agents", a, "work")


def work_items():
    out = []
    for owner, d in _work_files():
        try:
            names = sorted(n for n in _listdir(d) if n.endswith(".json"))
        except OSError:
            continue
        for n in names[-500:]:
            wid = n[:-5]
            w = read_json(os.path.join(d, n), None)
            if not ID_RE.match(wid) or not isinstance(w, dict):
                continue
            st = WORK_STATUS.get(str(w.get("status") or "backlog").lower(), "Ready")
            nxt = str(w.get("next") or "").lower()
            cid = "W-%s-%s" % (owner, wid)
            if not re.fullmatch(r"[A-Za-z0-9-]{1,40}", cid):
                cid = "W-" + hashlib.sha1(("%s/%s" % (owner, wid)).encode()).hexdigest()[:12]
            card = {
                "ID": cid,
                "Task": _s(w.get("title") or wid, 200),
                "Status": st,
                "Updated": w.get("updated")
                or iso(datetime.datetime.fromtimestamp(os.path.getmtime(os.path.join(d, n)), datetime.timezone.utc)),
                "Lane": "You" if owner == "you" else owner,
                "Next owner": "Owner"
                if (nxt in ("you", "owner") or st == "Awaiting approval")
                else ("You" if owner == "you" else owner),
                "Notes": _s(w.get("note"), 2000),
                "Result": _s(w.get("result"), 2000),
            }
            v = str(w.get("check") or "").upper()
            if v in ("PASS", "FAIL"):
                card["Verification result"] = v
            card["_owner"], card["_id"] = owner, wid
            out.append(card)
    out.sort(key=lambda c: str(c.get("Updated") or ""), reverse=True)
    return out


def work_cards():
    return {
        "cards": [{k: v for k, v in c.items() if not k.startswith("_")} for c in work_items()],
        "source": "~/.conuco/work and each agent's work folder",
    }


def work_card(cid):
    for c in work_items():
        if c["ID"] == cid:
            props = {k: v for k, v in c.items() if not k.startswith("_") and v}
            return {
                "id": cid,
                "props": props,
                "last_edited": c.get("Updated"),
                "url": None,
                "file": ("~/.conuco/work/" if c["_owner"] == "you" else "~/.conuco/agents/%s/work/" % c["_owner"])
                + c["_id"]
                + ".json",
            }
    raise ValueError("no such work item")


def work_view():
    items = work_items()
    mine = [
        {k: v for k, v in c.items() if not k.startswith("_")} | {"id": c["_id"]} for c in items if c["_owner"] == "you"
    ]
    lanes = {k: sum(1 for c in items if c["Status"] in v) for k, v in WORK_LANES.items()}
    return {
        "mine": mine[:200],
        "lanes": lanes,
        "waiting_on_you": sum(1 for c in items if c["Next owner"] == "Owner"),
        "statuses": ["backlog", "blocked", "active", "review", "done"],
        "folder": "~/.conuco/work",
    }


def save_work(body, who):
    pass
    title = _s(body.get("title"), 200).strip()
    st = str(body.get("status") or "backlog").lower()
    if st not in WORK_STATUS:
        raise ValueError("status must be one of " + ", ".join(sorted(WORK_STATUS)))
    with LOCK:
        if body.get("id"):
            wid = need_id(body.get("id"), "work item")
            p = path("work", wid + ".json")
            w = read_json(p, None)
            if not isinstance(w, dict):
                raise ValueError("no such work item")
        else:
            if not title:
                raise ValueError("give the work item a title")
            wid = "w" + now().strftime("%Y%m%d%H%M%S%f")
            p, w = path("work", wid + ".json"), {"created": iso(), "by": _s(who, 64)}
        if title:
            w["title"] = title
        if "note" in body:
            w["note"] = _s(body.get("note"), 2000)
        w.update(status=st, updated=iso())
        write_json(p, w)
    log(who, "work " + st, wid + " " + _s(w.get("title"), 120))
    return {"saved": True, "id": wid}





def usage(days=14):
    rr = runs(None, 5000)
    t0 = now() - datetime.timedelta(days=days)
    by_agent, by_day = {}, {}
    for r in rr:
        s, f = parse(r.get("started")), parse(r.get("finished"))
        if not s or s < t0:
            continue
        a = by_agent.setdefault(
            r["agent"], {"agent": r["agent"], "runs": 0, "ok": 0, "failed": 0, "seconds": 0.0, "last": None}
        )
        a["runs"] += 1
        a["ok"] += r["status"] == "ok"
        a["failed"] += r["status"] == "failed"
        if s and f:
            a["seconds"] += max(0.0, (f - s).total_seconds())
        a["last"] = max(a["last"] or "", r.get("started") or "")
        d = by_day.setdefault(s.date().isoformat(), {"day": s.date().isoformat(), "runs": 0, "failed": 0})
        d["runs"] += 1
        d["failed"] += r["status"] == "failed"
    rows = sorted(by_agent.values(), key=lambda a: -a["runs"])
    for a in rows:
        a["avg_s"] = round(a["seconds"] / a["runs"], 1) if a["runs"] else None
        a["seconds"] = round(a["seconds"], 1)
    days_out = []
    for i in range(days - 1, -1, -1):
        k = (now() - datetime.timedelta(days=i)).date().isoformat()
        days_out.append(by_day.get(k, {"day": k, "runs": 0, "failed": 0}))
    tot = {
        "runs": sum(a["runs"] for a in rows),
        "failed": sum(a["failed"] for a in rows),
        "seconds": round(sum(a["seconds"] for a in rows), 1),
    }
    return {
        "days": days,
        "agents": rows,
        "by_day": days_out,
        "total": tot,
        "note": "Counted from the runs the dashboard started. Model tokens and cost are not tracked: the dashboard "
        "never sees what an agent sends to a model.",
    }






DOC_EXT = (".md", ".txt")
DOC_MAX = 200000


def _doc_title(p):
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            for _ in range(20):
                ln = f.readline()
                if not ln:
                    break
                if ln.startswith("# "):
                    return ln[2:].strip()[:160]
    except OSError:
        pass
    return os.path.splitext(os.path.basename(p))[0][:160]


def docs(here, limit=300):
    root = path("docs")
    files = []
    for dp, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for n in names:
            if n.startswith(".") or not n.lower().endswith(DOC_EXT):
                continue
            p = os.path.join(dp, n)
            if os.path.islink(p):
                continue
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            st = os.stat(p)
            files.append(
                {
                    "path": rel,
                    "folder": rel.split("/")[0] if "/" in rel else "",
                    "title": _doc_title(p),
                    "bytes": st.st_size,
                    "modified": iso(datetime.datetime.fromtimestamp(st.st_mtime, datetime.timezone.utc)),
                }
            )
        if len(files) > 5000:
            break
    files.sort(key=lambda f: f["modified"], reverse=True)
    shelves = {}
    for f in files:
        s = shelves.setdefault(
            f["folder"],
            {"name": f["folder"] or "(top)", "folder": f["folder"], "count": 0, "bytes": 0, "newest": f["modified"]},
        )
        s["count"] += 1
        s["bytes"] += f["bytes"]
    shipped = []
    for n in sorted(os.listdir(os.path.join(here, "docs"))) if os.path.isdir(os.path.join(here, "docs")) else []:
        if n.lower().endswith(DOC_EXT):
            shipped.append({"path": n, "title": _doc_title(os.path.join(here, "docs", n))})
    return {
        "root": "~/.conuco/docs",
        "count": len(files),
        "files": files[:limit],
        "shelves": sorted(shelves.values(), key=lambda s: -s["count"]),
        "shipped": shipped,
    }


def read_doc(body, here):
    rel = str(body.get("path") or "")
    base = os.path.realpath(os.path.join(here, "docs") if body.get("shipped") else path("docs"))
    p = os.path.realpath(os.path.join(base, rel))
    if not rel or not p.startswith(base + os.sep) or not p.lower().endswith(DOC_EXT) or not os.path.isfile(p):
        raise ValueError("no such document")
    with open(p, encoding="utf-8", errors="replace") as f:
        text = f.read(DOC_MAX + 1)
    return {"path": rel, "title": _doc_title(p), "text": text[:DOC_MAX], "cut": len(text) > DOC_MAX}





def runbook(here):
    sc = schedules()
    ag = agents()
    procs = [
        {
            "title": "Start and stop",
            "steps": [
                "bash run-tester.sh in the package folder checks the signature and the files, runs the self-test, then starts the dashboard on http://127.0.0.1:8770.",
                "Ctrl-C in that terminal stops it. Runs it started are stopped with it.",
            ],
        },
        {
            "title": "Stop every agent now",
            "steps": [
                "Settings, Kill switch: turn it on. Running agents are stopped and no new run starts until you turn it off."
            ],
        },
        {
            "title": "Install an update",
            "steps": [
                "Settings, Backups and updates: make a backup first.",
                "Unpack the new signed package next to the old one and start it with bash run-tester.sh; it refuses a package whose signature or files do not match.",
                "Your data stays in ~/.conuco, so the old folder can be kept until the new one works.",
            ],
        },
        {
            "title": "Restore a backup",
            "steps": [
                "Stop the dashboard, then bash run-tester.sh --restore ~/.conuco/backups/<file>.tar.gz.",
                "The folder it replaces is kept beside it; the restored files are readable by you only.",
            ],
        },
        {
            "title": "Add an agent",
            "steps": [
                "Copy examples/agents/hello to ~/.conuco/agents/<name>/ and edit its agent.json (Library, How it works has the contract).",
                "It starts turned off: Settings, Agents turns it on and says what it may do.",
            ],
        },
        {
            "title": "Report a bug",
            "steps": [
                "Settings, Report a bug: build the report, read it, then send it as a GitHub issue or save it as a file."
            ],
        },
    ]
    runs_ = [
        {
            "what": "Scheduler",
            "how": "checks every 30 seconds; probes models and connectors every 5 minutes",
            "state": "stopped" if killed() else "on",
        }
    ]
    for s in sc["schedules"]:
        runs_.append(
            {
                "what": "Agent " + s["agent"],
                "how": "every %d min" % s["every_minutes"],
                "state": "paused" if s["paused"] else "next " + str(s["next"] or ""),
            }
        )
    return {
        "version": None,
        "procedures": procs,
        "runs": runs_,
        "agents_on": sum(1 for a in ag if a.get("enabled")),
        "agents": len(ag),
        "home": "~/.conuco",
        "docs": [d["path"] for d in docs(here)["shipped"]],
        "built": iso(),
    }







ADDONS = {
    "upscaler": {
        "label": "Prompt upscaler",
        "tab": "upscaler",
        "needs_model": True,
        "about": "A rough idea goes in; your model rewrites it as one clear prompt. Copy it, or put it on your Backlog.",
    },
    "console": {
        "label": "Console",
        "tab": "console",
        "needs_model": True,
        "about": "Chat with your own model from the dashboard. The conversation stays in the page; nothing is saved.",
    },
    "roster": {
        "label": "Agent roster",
        "tab": "roster",
        "needs_model": False,
        "about": "Every agent at a glance: awake, on or off, what it waits on, its work and its lessons.",
    },
}
ADDON_TABS = {v["tab"]: k for k, v in ADDONS.items()}
SHAPE_RE = re.compile(
    r"(sk-[A-Za-z0-9_-]{16,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|gh[pousr]_[A-Za-z0-9]{30,}|xox[abprs]-[A-Za-z0-9-]{10,})"
)
LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1")
UPSCALE_TEXT = (
    "Rewrite the request below as one complete, specific prompt for an AI assistant. Address the assistant "
    "directly as \"you\". Keep every fact and constraint; add the context and output format the request "
    "implies; do not answer it. Reply with the prompt only.\n\nRequest:\n"
)


def addon_state():
    st = picks_state()
    return {k: st[k] for k in ADDONS}


def addons():
    on, ms = addon_state(), models()["models"]
    dflt = next((m for m in ms if m["default"]), ms[0] if ms else None)
    out = []
    for k, v in ADDONS.items():
        cfg = settings("addons").get(k) or {}
        m = next((x for x in ms if x["id"] == cfg.get("model")), dflt) if v["needs_model"] else None
        out.append(
            {
                "id": k,
                "label": v["label"],
                "about": v["about"],
                "enabled": on[k],
                "tab": v["tab"],
                "needs_model": v["needs_model"],
                "model": m and m["id"],
                "ready": (not v["needs_model"]) or bool(m),
            }
        )
    return {"addons": out, "models": [m["id"] for m in ms], "default_model": dflt and dflt["id"]}


def save_addon(body, who):
    k = str(body.get("id") or "")
    if k not in ADDONS:
        raise ValueError("no such add-on")
    if "enabled" in body:
        save_picks({"picks": {k: bool(body.get("enabled"))}}, who)
    with LOCK:
        s = settings("addons")
        cur = dict(s.get(k) or {})
        cur["enabled"] = addon_state()[k]
        if "model" in body:
            mid = str(body.get("model") or "")
            if mid and mid not in [m["id"] for m in models()["models"]]:
                raise ValueError("no model called %s under Settings, Models" % mid)
            cur["model"] = mid
        s[k] = cur
        save_settings("addons", s)
    log(who, "add-on %s %s" % (k, "on" if cur["enabled"] else "off"), cur.get("model") or "")
    return {"saved": True}


def hidden_tabs():
    pass
    on = addon_state()
    return {v["tab"] for k, v in ADDONS.items() if not on[k]}


def _guard_local_only():
    g = read_json(path("guardrails.json"), {}) or {}
    return bool((g.get("effective") or {}).get("local_model_only"))


def _addon_model(k, mid=None):
    if not addon_state().get(k):
        raise ValueError("turn the %s on under Settings, Add-ons first" % ADDONS[k]["label"])
    a = next(x for x in addons()["addons"] if x["id"] == k)
    mid = mid or a["model"]
    m = next((x for x in models()["models"] if x["id"] == mid), None)
    if not m:
        raise ValueError("add a model under Settings, Models first")
    if not m["model"]:
        raise ValueError("give %s a model name under Settings, Models (for Ollama, a name from ollama list)" % m["id"])
    host = (urllib.parse.urlparse(m["url"]).hostname or "").lower()
    if _guard_local_only() and host not in LOCAL_HOSTS:
        raise ValueError("the local-model-only guardrail is on and %s is not on this machine" % m["id"])
    return m


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    pass


    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def _complete(m, messages, max_tokens=900, timeout=180):
    if m["kind"] == "ollama":
        url, payload = (
            m["url"] + "/api/chat",
            {
                "model": m["model"],
                "messages": messages,
                "stream": False,
                "options": {"temperature": 0.2, "num_predict": max_tokens},
            },
        )
    else:
        url, payload = (
            m["url"] + "/v1/chat/completions",
            {"model": m["model"], "messages": messages, "temperature": 0.2, "max_tokens": max_tokens},
        )
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        method="POST",
        headers={"Content-Type": "application/json", "User-Agent": "conuco-dashboard"},
    )
    if m["keyref"] and os.environ.get(m["keyref"]):
        req.add_header("Authorization", "Bearer " + os.environ[m["keyref"]])
    t0 = time.monotonic()
    try:
        with _OPENER.open(req, timeout=timeout) as r:
            d = json.loads(r.read(4 * MAX_FILE).decode("utf-8"))
    except urllib.error.HTTPError as e:
        err = "HTTP %d%s" % (
            e.code,
            " (check the key reference)"
            if e.code in (401, 403)
            else " (redirects are refused; give the final URL)"
            if 300 <= e.code < 400
            else "",
        )
        LAST_ERR["model:" + m["id"]] = {"note": err, "at": iso()}
        raise ValueError("%s answered %s" % (m["id"], err))
    except (urllib.error.URLError, OSError, ValueError) as e:
        err = "not reachable (%s)" % type(getattr(e, "reason", e)).__name__
        LAST_ERR["model:" + m["id"]] = {"note": err, "at": iso()}
        raise ValueError("%s is %s" % (m["id"], err))
    ms = int((time.monotonic() - t0) * 1000)
    if m["kind"] == "ollama":
        text, toks = str((d.get("message") or {}).get("content") or ""), int(d.get("eval_count") or 0)
    else:
        ch = (d.get("choices") or [{}])[0]
        text, toks = (
            str((ch.get("message") or {}).get("content") or ""),
            int((d.get("usage") or {}).get("completion_tokens") or 0),
        )
    PROBES["model:" + m["id"]] = {"ok": True, "ms": ms, "at": iso(), "note": "answered in %d ms" % ms}
    return text.strip(), toks, ms


def upscale(body, who):
    prompt = str(body.get("prompt") or "").strip()
    if not 3 <= len(prompt) <= 4000:
        raise ValueError("write 3 to 4000 characters")
    if SHAPE_RE.search(prompt):
        raise ValueError("that looks like a key or password; take it out first")
    m = _addon_model("upscaler", body.get("model"))
    text, toks, ms = _complete(m, [{"role": "user", "content": UPSCALE_TEXT + prompt}])
    append_line(
        path("upscale.jsonl"),
        {
            "at": iso(),
            "model": m["id"],
            "raw_tokens": len(prompt) // 4,
            "upscaled_tokens": len(text) // 4,
            "model_tokens": toks,
            "ms": ms,
        },
    )
    return {
        "upscaled": text,
        "model": m["id"],
        "ms": ms,
        "raw_tokens": len(prompt) // 4,
        "upscaled_tokens": len(text) // 4,
        "key_in_output": bool(SHAPE_RE.search(text)),
    }


def upscale_view():
    rows = read_lines(path("upscale.jsonl"), 2000)
    day = now() - datetime.timedelta(days=7)
    wk = [r for r in rows if (parse(r.get("at")) or day) > day]
    return {
        "enabled": addon_state()["upscaler"],
        "model": next(a["model"] for a in addons()["addons"] if a["id"] == "upscaler"),
        "prompts": len(rows),
        "week": len(wk),
        "raw_tokens": sum(int(r.get("raw_tokens") or 0) for r in rows),
        "upscaled_tokens": sum(int(r.get("upscaled_tokens") or 0) for r in rows),
        "avg_ms": int(sum(int(r.get("ms") or 0) for r in rows) / len(rows)) if rows else None,
        "note": "Counts only: the dashboard keeps no prompt text.",
    }


def chat(body, who):
    msgs = body.get("messages")
    if not isinstance(msgs, list) or not 1 <= len(msgs) <= 40:
        raise ValueError("The conversation is empty or too long. Press New conversation and try again.")
    clean = []
    for x in msgs:
        if (
            not isinstance(x, dict)
            or x.get("role") not in ("user", "assistant")
            or not isinstance(x.get("content"), str)
        ):
            raise ValueError("each message is a role (user or assistant) and its text")
        if len(x["content"]) > 8000 and x["role"] == "user":
            raise ValueError("a message is at most 8000 characters")
        clean.append({"role": x["role"], "content": x["content"][:8000]})
    if clean[-1]["role"] != "user":
        raise ValueError("the last message is yours")
    if any(x["role"] == "user" and SHAPE_RE.search(x["content"]) for x in clean):
        raise ValueError("that looks like a key or password; take it out first")
    m = _addon_model("console", body.get("model"))
    text, toks, ms = _complete(m, clean, max_tokens=1500)
    append_line(
        path("console.jsonl"), {"at": iso(), "model": m["id"], "turns": len(clean), "model_tokens": toks, "ms": ms}
    )
    return {"reply": text, "model": m["id"], "ms": ms, "tokens": toks}


def console_view():
    a = next(x for x in addons()["addons"] if x["id"] == "console")
    rows = read_lines(path("console.jsonl"), 2000)
    return {
        "enabled": a["enabled"],
        "model": a["model"],
        "models": addons()["models"],
        "replies": len(rows),
        "avg_ms": int(sum(int(r.get("ms") or 0) for r in rows) / len(rows)) if rows else None,
        "local_only": _guard_local_only(),
        "note": "The conversation lives in this page only. The dashboard logs counts, never the text.",
    }


def roster():
    rr = runs(None, 1000)
    ap = approvals()["waiting"]
    ls = lessons()["lessons"]
    wk = work_items()
    sched = {s["agent"]: s for s in schedules()["schedules"]}
    hour = now() - datetime.timedelta(hours=1)
    out = []
    for a in agents():
        mine = [r for r in rr if r["agent"] == a["id"]]
        last = mine[0] if mine else None
        awake = bool(last and (last["status"] == "running" or (parse(last.get("started")) or hour) > hour))
        out.append(
            {
                "id": a["id"],
                "name": a.get("name") or a["id"],
                "enabled": bool(a.get("enabled")),
                "awake": awake,
                "state": a.get("state"),
                "may": a.get("may", []),
                "every": (sched.get(a["id"]) or {}).get("every_minutes"),
                "last": last and {"status": last["status"], "started": last["started"], "summary": last.get("summary")},
                "runs": len(mine),
                "failed": sum(1 for r in mine if r["status"] == "failed"),
                "waiting": sum(1 for q in ap if q["agent"] == a["id"]),
                "lessons": sum(1 for x in ls if x["agent"] == a["id"]),
                "work": sum(1 for c in wk if c["_owner"] == a["id"] and c["Status"] not in ("Done", "Closed")),
            }
        )
    return {
        "agents": out,
        "total": len(out),
        "on": sum(1 for x in out if x["enabled"]),
        "awake": sum(1 for x in out if x["awake"]),
        "failing": sum(1 for x in out if x["state"] == "failing"),
        "killed": killed(),
    }






PICK_GROUPS = [("work", "Your work"), ("model", "With your own model"), ("setup", "Needs extra setup")]
PICKS = [

    ("work", "Work board: Backlog, Active, Done", "work", ["ad-work", "work-lanes"], True, ""),
    ("usage", "Runs and usage", "work", ["ad-usage"], True, ""),
    ("roster", "Agent roster", "work", ["ad-roster"], True, ""),
    ("docs", "Docs and research notes", "work", ["ad-docs"], True, ""),
    ("runbook", "Runbook", "work", ["ad-runbook"], True, ""),
    ("branding", "Branding", "work", ["branding"], True, ""),
    ("intake", "Customer intake", "work", ["customer-intake"], True, ""),
    ("seeds", "The Seeds: research topics", "work", ["suggestion-box"], False, ""),
    ("roles", "Users and roles", "work", ["roles-view"], False, ""),
    ("friends", "Friends onboarding", "work", ["friends-onboarding"], False, ""),
    ("updates", "Update channel, window and release history", "work", ["updates", "release-notes"], False, ""),
    (
        "phone",
        "Phone app over your private network",
        "setup",
        ["phone-access"],
        False,
        "this machine on its own Headscale network, then mobile/phone-setup.sh apply (its own private CA)",
    ),
    (
        "upscaler",
        "Prompt upscaler",
        "model",
        ["ad-upscale"],
        False,
        "a model under Settings, Models (Ollama or OpenAI-compatible)",
    ),
    (
        "console",
        "Console: chat with your model",
        "model",
        ["ad-console"],
        False,
        "a model under Settings, Models (Ollama or OpenAI-compatible)",
    ),
    (
        "investments",
        "Investments watch",
        "setup",
        ["investments"],
        False,
        "a holdings CSV in ~/.conuco/data/db/investments/drop; quotes need internet",
    ),
    (
        "metrics",
        "Metrics (Grafana)",
        "setup",
        ["metrics-grafana"],
        False,
        "Grafana and Prometheus running on this machine",
    ),
    (
        "usage-cost",
        "Usage and cost per platform",
        "setup",
        ["usage-cost"],
        False,
        "a usage collector writing ~/.conuco/data/db/usage/rollup.json",
    ),
    (
        "bridge",
        "AI bridge, handoffs and shadow scores",
        "setup",
        ["ai-bridge", "shadow-scores", "handoffs", "upscale-usage"],
        False,
        "local models through Ollama, configured in ~/.conuco/bridge, and CONUCO_LOCAL_MODELS=1 when you start the dashboard",
    ),
    (
        "conuco-console",
        "Conuco Console service",
        "setup",
        ["conuco-console"],
        False,
        "the Conuco Console service on this machine and CONUCO_LOCAL_MODELS=1",
    ),
    (
        "training",
        "Local model training",
        "setup",
        ["training"],
        False,
        "local model training runs and CONUCO_LOCAL_MODELS=1",
    ),
    (
        "bots",
        "Bot farm: roster, tree and scores",
        "setup",
        ["farm-roster", "conuco-tree", "scores-promotion"],
        False,
        "a bot farm: a bot directory and board cards",
    ),
    (
        "brain",
        "Brain library and research boards",
        "setup",
        [
            "brain-board",
            "brain-catalog",
            "brain-status",
            "brain-library",
            "brain-graph",
            "brain-consensus",
            "brain-llm-wiki",
            "brain-org",
            "brain-takeaways",
            "brain-repos",
            "brain-sources",
        ],
        False,
        "a Brain library: notes on shelves in ~/.conuco/data/brain and its library index",
    ),
    (
        "lessons-exchange",
        "Lessons exchange: queue, rules, library summary",
        "setup",
        ["lessons-queue", "lessons-rules", "library-summary"],
        False,
        "the shared lessons store from the lessons exchange (board/lessons/lessons.json in the data folder)",
    ),
    (
        "radar",
        "Adoption radar",
        "setup",
        ["adoption-radar"],
        False,
        "a radar export or board export in the data folder",
    ),
    (
        "incidents",
        "Incidents and the register",
        "setup",
        ["incident-timeline", "where-what"],
        False,
        "incident notes and REGISTER.md under ~/.conuco/data/brain/board",
    ),
    (
        "board",
        "Board approvals summary",
        "setup",
        ["approval-summary"],
        False,
        "a board approvals file (board/approvals/QUEUE.md in the data folder)",
    ),
    ("jobs", "Launchd jobs", "setup", ["scheduled-tasks"], False, "macOS launchd jobs named com.conuco.*"),
    (
        "hardware",
        "Hardware and backup tiles",
        "setup",
        ["backup-recovery", "health-summary"],
        False,
        "a hardware registry (hardware.json) and the metrics stack",
    ),
    (
        "sites",
        "Sites and release pipeline",
        "setup",
        ["site-control", "release-pipeline"],
        False,
        "a multi-site install: dev and pre-prod sites and the admin site",
    ),
    ("infra", "Infra as code", "setup", ["infra-status"], False, "the admin site of a multi-site install"),
    (
        "integrations",
        "Integrations and keys",
        "setup",
        ["cloud-onboarding"],
        False,
        "the admin site of a multi-site install",
    ),
    (
        "accounts",
        "Sign-in accounts for several people",
        "setup",
        ["accounts"],
        False,
        "a multi-user sign-in; this package has one admin, so adding accounts is refused",
    ),
    (
        "farm-ops",
        "Owner runbook, kill switch and guardrail presets",
        "setup",
        ["runbook", "killswitch", "guardrails"],
        False,
        "the owner's runner and its scheduled jobs on this machine",
    ),
]
PICK_ABOUT = {
    "work": "Your work from Backlog to Active to Done",
    "usage": "Runs per agent and per day, with failures",
    "roster": "Every agent, whether it is on, and its last check-in",
    "docs": "Your notes and docs, sorted into shelves",
    "runbook": "How-to steps for running this install",
    "branding": "Set your name, colors and logo",
    "intake": "A form your customers fill in",
    "seeds": "Research topics to watch and grow",
    "roles": "Who can see and change what",
    "friends": "Invite friends and help them set up",
    "updates": "Update channel, update window and release history",
    "phone": "Open the dashboard as an app on your phones, over your own private network",
    "upscaler": "Turn rough prompts into clear ones with your model",
    "console": "Chat with your own model",
    "investments": "Holdings and a watchlist, for research only",
    "metrics": "Grafana charts for this machine",
    "usage-cost": "Usage and cost for each AI platform",
    "bridge": "Handoffs and shadow scores between your AIs",
    "conuco-console": "A local model workbench service",
    "training": "Local model training runs",
    "bots": "Bot roster, tree and scores",
    "brain": "Brain library and research boards",
    "lessons-exchange": "A shared lessons queue, its rules and library",
    "radar": "Ideas worth adopting, ranked",
    "incidents": "Incident timeline and register",
    "board": "A summary of board approvals",
    "jobs": "macOS scheduled jobs (launchd)",
    "hardware": "Hardware status and backup checks",
    "sites": "Dev, pre-prod and prod sites and the release pipeline",
    "infra": "Infrastructure as code for a multi-site install",
    "integrations": "Integrations and their keys",
    "accounts": "Separate sign-ins for several people",
    "farm-ops": "Owner runbook, kill switch and guardrail presets",
}
PICK_BY_ID = {p[0]: p for p in PICKS}
PICKED_WIDGETS = {w for p in PICKS for w in p[3]}
WIDGET_NEEDS = {w: p[5] for p in PICKS for w in p[3] if p[5]}


def picks_state():
    s = settings("widgets").get("picks")
    s = s if isinstance(s, dict) else {}
    return {p[0]: bool(s[p[0]]) if p[0] in s else p[4] for p in PICKS}


def widget_on(wid):
    pass
    if wid not in PICKED_WIDGETS:
        return True
    st = picks_state()
    return any(st[p[0]] for p in PICKS if wid in p[3])


def picks():
    st = picks_state()
    has_model = bool(models()["models"])
    out = []
    for gid, glabel in PICK_GROUPS:
        out.append(
            {
                "id": gid,
                "label": glabel,
                "items": [
                    {
                        "id": p[0],
                        "label": p[1],
                        "about": PICK_ABOUT.get(p[0], ""),
                        "on": st[p[0]],
                        "default": p[4],
                        "needs": p[5],
                        "widgets": p[3],
                        "ready": (has_model if p[2] == "model" else not p[5]),
                    }
                    for p in PICKS
                    if p[2] == gid
                ],
            }
        )
    return {
        "groups": out,
        "on": sum(1 for v in st.values() if v),
        "total": len(PICKS),
        "has_model": has_model,
        "saved": bool(settings("widgets").get("picks")),
    }


def save_picks(body, who):
    want = body.get("picks")
    if not isinstance(want, dict) or not want or set(want) - set(PICK_BY_ID):
        raise ValueError("No widgets were sent. Reload the page and press Save again.")
    with LOCK:
        s = settings("widgets")
        cur = dict(picks_state())
        cur.update({k: bool(v) for k, v in want.items()})
        s["picks"] = cur
        save_settings("widgets", s)
    log(who, "widgets picked", ", ".join(k for k, v in cur.items() if v)[:300])
    return {"saved": True, "on": sum(1 for v in cur.values() if v)}


def filter_layout(doc):
    pass
    if not isinstance(doc, dict):
        return doc
    doc = dict(doc)
    pages = {}
    for k, slots in (doc.get("pages") or {}).items():
        keep = (
            [s for s in slots if not isinstance(s, dict) or widget_on(str(s.get("widget")))]
            if isinstance(slots, list)
            else slots
        )
        pages[k] = keep
    doc["pages"] = pages
    if isinstance(doc.get("nav"), list):
        doc["nav"] = [n for n in doc["nav"] if n == "home" or pages.get(n) or n not in pages]
    return doc





def runs_view(limit=200):
    rr = runs(None, limit)
    ag = agents()
    return {
        "runs": rr,
        "counts": {
            s: sum(1 for r in rr if r["status"] == s)
            for s in ("ok", "failed", "running", "lost", "stopped", "skipped", "unknown")
        },
        "window": "the newest %d runs in the current run logs; older, rotated logs are not read" % limit,
        "agents": [
            {"id": a["id"], "name": a.get("name"), "enabled": a.get("enabled"), "runnable": a.get("runnable")}
            for a in ag
        ],
        "killed": killed(),
    }


def agents_view():
    return {
        "agents": agents(),
        "may": list(MAY),
        "killed": killed(),
        "folder": "~/.conuco/agents",
        "note": "The runner enforces on/off, the timeout and the kill switch. What an agent may do is passed to it "
        "in CONUCO_MAY; an agent that follows the contract keeps to it, the dashboard cannot check that.",
    }




ENFORCED, ADVISORY, PARTLY = "enforced", "advisory", "partly enforced"
GUARD_ENFORCEMENT = {
    "no_logins_to_bots": (
        PARTLY,
        "Settings takes key references only (the name of an environment variable); "
        "what an agent sends is up to the agent.",
    ),
    "log_every_action": (
        PARTLY,
        "Every run, approval and Settings change is logged by the dashboard; what an agent "
        "does inside a run is logged when it writes its activity.jsonl.",
    ),
    "sanitize_outbound": (ADVISORY, "Agents read it from guardrails.json; the dashboard sends nothing out itself."),
    "sensitive_stays_local": (ADVISORY, "Agents read it from guardrails.json."),
    "approve_outbound": (ADVISORY, "An agent that follows the contract asks on the Approvals page first."),
    "approve_irreversible": (ADVISORY, "An agent that follows the contract asks on the Approvals page first."),
    "approve_new_automation": (
        PARTLY,
        "New agents start turned off and an admin turns each one on; a dry run is up to the agent.",
    ),
    "local_model_only": (ADVISORY, "Agents read it from guardrails.json and pick a local model."),
    "cross_family_review": (ADVISORY, "Agents read it from guardrails.json."),
    "block_public_posting": (ADVISORY, "Agents read it from guardrails.json."),
}
RUNNER_RULES = [
    {"text": "The kill switch stops every run the dashboard started and refuses new ones", "level": ENFORCED},
    {"text": "An agent that is turned off never runs (new agents start off)", "level": ENFORCED},
    {"text": "A run that passes its timeout_s is stopped", "level": ENFORCED},
    {"text": "Models and connectors store key references, never keys", "level": ENFORCED},
    {"text": "What an agent may do (CONUCO_MAY) is kept to by the agent", "level": ADVISORY},
]


def guardrail_enforcement():
    return {
        "rules": RUNNER_RULES,
        "guardrails": {k: {"level": v[0], "how": v[1]} for k, v in GUARD_ENFORCEMENT.items()},
        "legend": {
            ENFORCED: "the dashboard makes it so",
            PARTLY: "the dashboard covers part of it",
            ADVISORY: "written to guardrails.json for agents to follow; the dashboard cannot check it",
        },
    }


def write_guardrails(g, preset):
    pass
    _no_link(home(), "core")
    _need_rooted(path("core", "guardrails.json"))
    write_json(
        path("guardrails.json"),
        {
            "preset": preset,
            "effective": dict(g.get("effective") or {}),
            "saved_at": iso(),
            "levels": {k: v[0] for k, v in GUARD_ENFORCEMENT.items()},
        },
    )
    dfd = _open_dir("core")
    try:
        _write_at(
            dfd,
            "guardrails.json",
            {
                "v": 1,
                "preset": preset,
                "custom": dict(g.get("custom") or {}),
                "effective": dict(g.get("effective") or {}),
                "saved_at": zulu(),
            },
        )
    finally:
        os.close(dfd)





def probe_all():
    for m in models()["models"]:
        test_model({"id": m["id"]}, "health check")
    for c in connectors()["connectors"]:
        if c["kind"] == "http" and c["enabled"]:
            test_connector({"id": c["id"]}, "health check")


def _age_s(ts):
    t = parse(ts)
    return None if t is None else max(0, int((now() - t).total_seconds()))


def _dir_bytes(root, cap=20000):
    n, total = 0, 0
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if not os.path.islink(os.path.join(dp, d))]
        for fn in fns:
            n += 1
            if n > cap:
                return total
            try:
                total += os.lstat(os.path.join(dp, fn)).st_size
            except OSError:
                pass
    return total


def machine():
    pass
    out = {"host_os": os.uname().sysname if hasattr(os, "uname") else "", "cpus": os.cpu_count()}
    try:
        du = shutil.disk_usage(home() if os.path.isdir(home()) else os.path.expanduser("~"))
        out["disk"] = {
            "total": du.total,
            "free": du.free,
            "used_pct": round(100.0 * (du.total - du.free) / du.total, 1) if du.total else None,
        }
    except OSError:
        pass
    try:
        out["load"] = [round(x, 2) for x in os.getloadavg()]
    except (OSError, AttributeError):
        pass
    try:
        with open("/proc/meminfo", encoding="ascii") as f:
            mi = {ln.split(":")[0]: int(ln.split()[1]) * 1024 for ln in f if ln.split() and ln.split()[1].isdigit()}
        if mi.get("MemTotal"):
            out["memory"] = {"total": mi["MemTotal"], "available": mi.get("MemAvailable", mi.get("MemFree", 0))}
    except (OSError, ValueError, IndexError):
        pass
    if "memory" not in out:
        try:
            tot = int(
                subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True, timeout=3).stdout.strip()
            )
            out["memory"] = {"total": tot}
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
    out["conuco_bytes"] = _dir_bytes(home()) if os.path.isdir(home()) else 0
    return out


def _state(ok, warn=False):
    return "ok" if ok and not warn else ("warn" if ok else "fail")


def health():
    pass
    items = []
    for m in models()["models"]:
        t = m.get("test") or {}
        err = LAST_ERR.get("model:" + m["id"])
        st = "warn" if not t else _state(t.get("ok"))
        if m["keyref"] and not m["key_set"]:
            st, note = "fail", "key variable %s is not set" % m["keyref"]
        else:
            note = t.get("note") or "not checked yet"
        items.append(
            {
                "kind": "model",
                "id": m["id"],
                "state": st,
                "note": note,
                "checked": t.get("at"),
                "ms": t.get("ms"),
                "last_error": err,
                "detail": "%s %s%s" % (m["kind"], m["url"], (" " + m["model"]) if m["model"] else ""),
            }
        )
    rr = runs(None, 500)
    day = now() - datetime.timedelta(hours=24)
    for a in agents():
        mine = [r for r in rr if r["agent"] == a["id"]]
        recent = [r for r in mine if (parse(r.get("started")) or day) >= day]
        fails = [r for r in mine if r["status"] == "failed"]
        durs = [
            (parse(r["finished"]) - parse(r["started"])).total_seconds()
            for r in recent
            if parse(r.get("finished")) and parse(r.get("started"))
        ]
        if a.get("state") == "broken":
            st, note = "fail", a.get("note")
        elif not a.get("enabled"):
            st, note = "off", "turned off"
        elif a.get("state") == "failing":
            st, note = "fail", "last run failed"
        elif a.get("state") == "never ran":
            st, note = "warn", "on, has not run yet"
        else:
            st, note = "ok", a.get("state")
        items.append(
            {
                "kind": "agent",
                "id": a["id"],
                "state": st,
                "note": note,
                "checked": (a.get("last_run") or {}).get("finished") or (a.get("last_run") or {}).get("started"),
                "ms": int(1000 * sum(durs) / len(durs)) if durs else None,
                "last_error": fails
                and {"note": fails[0].get("summary") or "failed", "at": fails[0].get("started")}
                or None,
                "detail": "%d runs in 24 h, %d failed"
                % (len(recent), sum(1 for r in recent if r["status"] == "failed")),
            }
        )
    for c in connectors()["connectors"]:
        p = PROBES.get("conn:" + c["id"]) or {}
        if not c["enabled"]:
            st = "off"
        elif c["kind"] == "stdio":
            st = _state(c["status"] == "ready")
        else:
            st = "warn" if not p else _state(p.get("ok"))
        items.append(
            {
                "kind": "connector",
                "id": c["id"],
                "state": st,
                "note": c["status"],
                "checked": p.get("at"),
                "ms": None,
                "last_error": LAST_ERR.get("conn:" + c["id"]),
                "detail": " ".join(c["command"]) if c["kind"] == "stdio" else c["url"],
            }
        )
    for s in schedules()["schedules"]:
        every = s["every_minutes"]
        last = s.get("last") or {}
        age = _age_s(last.get("started"))
        overdue = not s["paused"] and not killed() and age is not None and age > (every * 60 + 600)
        if s["paused"]:
            st, note = "off", "paused"
        elif last.get("status") == "failed":
            st, note = "fail", "last run failed"
        elif overdue:
            st, note = "warn", "overdue: last run %d min ago, every %d min" % (age // 60, every)
        else:
            st, note = "ok", "every %d min" % every
        items.append(
            {
                "kind": "schedule",
                "id": s["agent"],
                "state": st,
                "note": note,
                "checked": last.get("started"),
                "ms": None,
                "last_error": None,
                "detail": "next: %s" % (s.get("next") or "paused"),
            }
        )
    for ad in addons()["addons"]:
        if not ad["enabled"]:
            continue
        if not ad["needs_model"]:
            items.append(
                {
                    "kind": "add-on",
                    "id": ad["label"],
                    "state": "ok",
                    "note": "on",
                    "checked": None,
                    "ms": None,
                    "last_error": None,
                    "detail": ad["about"],
                }
            )
            continue
        t_ = PROBES.get("model:" + str(ad["model"])) or {}
        st = "fail" if not ad["model"] else ("warn" if not t_ else _state(t_.get("ok")))
        items.append(
            {
                "kind": "add-on",
                "id": ad["label"],
                "state": st,
                "note": ("uses %s: %s" % (ad["model"], t_.get("note") or "not checked yet"))
                if ad["model"]
                else "no model: add one under Settings, Models",
                "checked": t_.get("at"),
                "ms": t_.get("ms"),
                "last_error": LAST_ERR.get("model:" + str(ad["model"])),
                "detail": ad["about"],
            }
        )
    mc = machine()
    bk = backups()["backups"]
    bage = _age_s(bk[0]["at"]) if bk else None
    disk = mc.get("disk") or {}
    sched_age = _age_s(_SCHED["last"].get("tick"))
    sysi = [
        {
            "kind": "system",
            "id": "scheduler",
            "state": "ok" if sched_age is not None and sched_age < 120 else ("warn" if _SCHED["thread"] else "off"),
            "note": ("last check %d s ago" % sched_age) if sched_age is not None else "not running in this process",
            "checked": _SCHED["last"].get("tick"),
        },
        {
            "kind": "system",
            "id": "kill switch",
            "state": "fail" if killed() else "ok",
            "note": "on: nothing runs" if killed() else "off",
        },
        {
            "kind": "system",
            "id": "disk",
            "state": "ok" if (disk.get("used_pct") or 0) < 85 else ("warn" if disk.get("used_pct") < 95 else "fail"),
            "note": ("%s%% used, %d GB free" % (disk.get("used_pct"), disk.get("free", 0) // 2**30))
            if disk
            else "unknown",
        },
        {
            "kind": "system",
            "id": "backup",
            "state": "warn" if bage is None or bage > 7 * 86400 else "ok",
            "note": "never made"
            if bage is None
            else ("%d days old" % (bage // 86400) if bage >= 86400 else "made today"),
            "checked": bk[0]["at"] if bk else None,
        },
    ]
    items += sysi
    counts = {s: sum(1 for i in items if i["state"] == s) for s in ("ok", "warn", "fail", "off")}
    by = {}
    for i in items:
        b = by.setdefault(i["kind"], {"ok": 0, "warn": 0, "fail": 0, "off": 0, "total": 0})
        b[i["state"]] += 1
        b["total"] += 1
    return {
        "items": items,
        "counts": counts,
        "by_kind": by,
        "machine": mc,
        "uptime_s": int(time.time() - STARTED),
        "probe_every_s": PROBE_EVERY_S,
    }




ONBOARD_STEPS = ("account", "agent", "guardrails", "widgets", "model")


def onboarding():
    st = settings("onboarding")
    marks = st.get("steps") if isinstance(st.get("steps"), dict) else {}
    ms, ag = models()["models"], agents()
    ok = {
        "account": True,
        "model": bool(ms),
        "agent": any(a.get("enabled") for a in ag),
        "guardrails": os.path.isfile(path("guardrails.json")),
        "widgets": bool(settings("widgets").get("picks")),
    }
    steps = [
        {"id": s, "status": "done" if ok[s] else ("skipped" if marks.get(s) == "skipped" else "todo")}
        for s in ONBOARD_STEPS
    ]
    return {
        "done": bool(st.get("done")),
        "at": st.get("at"),
        "steps": steps,
        "sample": next(
            ({"id": a["id"], "name": a.get("name"), "enabled": a.get("enabled")} for a in ag if a["id"] == "hello"),
            None,
        ),
        "agents": len(ag),
        "folder": "~/.conuco/agents",
    }


def save_onboarding(body, who):
    act = body.get("action")
    st = settings("onboarding")
    marks = st.get("steps") if isinstance(st.get("steps"), dict) else {}
    if act == "skip":
        step = body.get("step")
        if step not in ONBOARD_STEPS[1:]:
            raise ValueError("step must be model, agent, guardrails or widgets")
        marks[step] = "skipped"
    elif act == "finish":
        st.update(done=True, at=iso())
        log(who, "setup guide finished", ", ".join(s["id"] + " " + s["status"] for s in onboarding()["steps"]))
    elif act == "restart":
        st.update(done=False, at=None)
        marks = {}
    else:
        raise ValueError("action must be skip, finish or restart")
    st["steps"] = marks
    save_settings("onboarding", st)
    return {"saved": True}


def help_doc(here):
    pass
    try:
        with open(os.path.join(here, "docs", "AGENT-CONTRACT.md"), encoding="utf-8") as f:
            contract = f.read(60000)
    except OSError:
        contract = ""
    return {"contract": contract, "home": "~/.conuco"}





def self_test(check):
    old = os.environ.get("CONUCO_HOME")
    tmp = tempfile.mkdtemp(prefix="conuco-adopter-test-")
    os.environ["CONUCO_HOME"] = tmp
    try:
        check(
            "adopter: an empty home answers every feed",
            home_status()["agents"]["total"] == 0
            and approvals()["waiting"] == []
            and activity()["events"] == []
            and lessons()["lessons"] == []
            and schedules()["schedules"] == []
            and models()["models"] == []
            and connectors()["connectors"] == [],
        )
        ob = onboarding()
        check(
            "adopter: a new home opens the setup guide with the account done and the rest to do",
            ob["done"] is False and [s["status"] for s in ob["steps"]] == ["done", "todo", "todo", "todo", "todo"],
        )
        save_onboarding({"action": "skip", "step": "model"}, "tester")
        save_onboarding({"action": "finish"}, "tester")
        ob = onboarding()
        check(
            "adopter: the guide records a skipped step and finishing",
            ob["done"] and {s["id"]: s["status"] for s in ob["steps"]}.get("model") == "skipped",
        )
        save_onboarding({"action": "restart"}, "tester")
        check(
            "adopter: the guide can be opened again",
            onboarding()["done"] is False and onboarding()["steps"][1]["status"] == "todo",
        )
        ad = path("agents", "t1")
        os.makedirs(ad)
        write_json(
            os.path.join(ad, "agent.json"),
            {"name": "Test", "run": ["python3", "-c", "print('hello from t1')"], "timeout_s": 20},
        )
        try:
            run_agent("t1", "test")
            off = False
        except ValueError as e:
            off = "turned off" in str(e)
        check("adopter: an agent that is off never runs", off)
        save_agent({"id": "t1", "enabled": True, "may": ["read files"]}, "tester")
        r = run_agent("t1", "test", "tester")
        for _ in range(100):
            if runs("t1")[0]["status"] != "running":
                break
            time.sleep(0.05)
        rr = runs("t1")
        check(
            "adopter: Run now runs the agent and keeps its output",
            r["started"] and rr[0]["status"] == "ok" and "hello from t1" in rr[0]["output"],
        )
        set_kill(True, "tester")
        try:
            run_agent("t1", "test")
            refused = False
        except ValueError:
            refused = True
        check(
            "adopter: the kill switch refuses new runs and the scheduler starts nothing",
            refused and tick() == [] and kill_state()["active"],
        )
        set_kill(False, "tester")
        os.makedirs(os.path.join(ad, "approvals"))
        write_json(os.path.join(ad, "approvals", "q1.json"), {"title": "Delete old files?", "asked": iso()})
        check("adopter: an approval waits until decided", approvals()["waiting_count"] == 1)
        decide({"agent": "t1", "id": "q1", "decision": "approved"}, "tester")
        try:
            decide({"agent": "t1", "id": "q1", "decision": "rejected"}, "tester")
            twice = True
        except ValueError:
            twice = False
        check(
            "adopter: an approval is decided once, and the agent's answer file is written",
            approvals()["waiting_count"] == 0
            and not twice
            and read_json(os.path.join(ad, "approvals", "q1.decision.json"))["decision"] == "approved",
        )
        try:
            decide({"agent": "../x", "id": "q1", "decision": "approved"}, "tester")
            trav = False
        except ValueError:
            trav = True
        check("adopter: ids with a path in them are refused", trav)
        os.makedirs(os.path.join(ad, "lessons"))
        write_json(os.path.join(ad, "lessons", "l1.json"), {"title": "Back up first", "body": "x", "at": iso()})
        decide_lesson({"key": "t1/l1", "status": "adopted"}, "tester")
        check("adopter: a lesson is adopted and counted", lessons()["counts"]["adopted"] == 1)
        try:
            save_model(
                {"id": "m1", "kind": "openai", "url": "https://api.example.test", "keyref": "sk-abc123"}, "tester"
            )
            took = True
        except ValueError:
            took = False
        check("adopter: a model takes a key reference, never a key", not took)
        save_model({"id": "m1", "kind": "ollama", "url": "http://127.0.0.1:9", "default": True}, "tester")
        t = test_model({"id": "m1"}, "tester")["test"]
        check(
            "adopter: a model that does not answer tests as not reachable",
            t["ok"] is False and "not reachable" in t["note"],
        )
        save_connector({"id": "fs", "kind": "stdio", "command": ["python3", "-V"], "enabled": True}, "tester")
        check(
            "adopter: a local connector whose program exists is ready",
            connectors()["connectors"][0]["status"] == "ready",
        )
        save_schedule({"agent": "t1", "every_minutes": 5}, "tester")
        check(
            "adopter: a schedule that ran within its period waits",
            tick() == [] and schedules()["schedules"][0]["every_minutes"] == 5,
        )
        hl = health()
        kinds = {i["kind"] for i in hl["items"]}
        check(
            "adopter: Health covers models, agents, connectors, schedules and the system",
            {"model", "agent", "connector", "schedule", "system"} <= kinds
            and hl["counts"]["fail"] >= 1
            and next(i for i in hl["items"] if i["kind"] == "model")["last_error"] is not None
            and next(i for i in hl["items"] if i["id"] == "backup")["state"] == "warn",
        )
        b = make_backup("tester")
        check(
            "adopter: a backup holds the settings and leaves out the backups folder",
            b["saved"] and any(x["name"] == b["name"] for x in backups()["backups"]),
        )
        with tarfile.open(path("backups", b["name"])) as tf:
            names = tf.getnames()
        check(
            "adopter: backup members",
            "conuco/settings/models.json" in names and not any("/backups/" in n for n in names),
        )
        ev = activity()["events"]
        check(
            "adopter: settings changes, the kill switch and approvals are in the activity log",
            any(e["action"].startswith("kill switch") for e in ev)
            and any(e["action"].startswith("approved") for e in ev),
        )
        os.unlink(path("settings", "models.json"))
        keep = restore(path("backups", b["name"]))
        check(
            "adopter: restore brings the settings back and keeps a copy of the folder it replaced",
            os.path.isfile(path("settings", "models.json")) and os.path.isdir(keep),
        )
        shutil.rmtree(keep, ignore_errors=True)
        write_json(path("agents", "a_b", "work", "t1.json"), {"title": "Needs your OK", "status": "waiting"})
        r = save_work({"title": "Mine", "status": "active"}, "admin")
        cards = {c["Task"]: c for c in work_cards()["cards"]}
        check(
            "adopter: work items from you and from an agent become cards",
            cards["Mine"]["Status"] == "Working"
            and cards["Needs your OK"]["Next owner"] == "Owner"
            and cards["Needs your OK"]["ID"].startswith("W-")
            and work_card(cards["Needs your OK"]["ID"])["props"]["Task"] == "Needs your OK",
        )
        try:
            save_work({"title": "x", "status": "sideways"}, "admin")
            bad = False
        except ValueError:
            bad = True
        check(
            "adopter: a work item with an unknown status is refused",
            bad
            and work_view()["lanes"] == {"backlog": 1, "active": 1, "done": 0}
            and save_work({"id": r["id"], "status": "done"}, "admin")["saved"]
            and work_view()["lanes"]["done"] == 1,
        )
        os.makedirs(path("docs", "research"))
        with open(path("docs", "research", "idea.md"), "w") as f:
            f.write("# An idea\nText.\n")
        here = os.path.dirname(os.path.abspath(__file__))
        dd = docs(here)
        ok_read = read_doc({"path": "research/idea.md"}, here)["title"] == "An idea"
        try:
            read_doc({"path": "../KILL.json"}, here)
            esc = True
        except ValueError:
            esc = False
        check(
            "adopter: docs list your notes by shelf, read one, and refuse a path outside the folder",
            dd["count"] == 1 and dd["shelves"][0]["folder"] == "research" and ok_read and not esc,
        )
        check("adopter: the runbook is built from this install", len(runbook(here)["procedures"]) >= 5)
        check(
            "adopter: the model add-ons start off, the roster on",
            hidden_tabs() == {"upscaler", "console"}
            and [a["enabled"] for a in addons()["addons"]] == [False, False, True],
        )
        lay = filter_layout(
            {
                "nav": ["home", "upscaler", "brain"],
                "pages": {
                    "home": [],
                    "upscaler": [{"widget": "ad-upscale"}],
                    "brain": [{"widget": "ad-docs"}, {"widget": "brain-board"}],
                },
            }
        )
        check(
            "adopter: a widget that is not picked leaves the layout, and so does its empty tab",
            lay["nav"] == ["home", "brain"]
            and lay["pages"]["brain"] == [{"widget": "ad-docs"}]
            and widget_on("ad-home")
            and not widget_on("brain-board")
            and picks()["total"] == len(PICKS),
        )
        try:
            upscale({"prompt": "make me a plan"}, "admin")
            refused = False
        except ValueError as e:
            refused = "Add-ons" in str(e)
        save_addon({"id": "upscaler", "enabled": True}, "admin")
        try:
            upscale({"prompt": "use sk-" + "a" * 24 + " to call it"}, "admin")
            refused_key = False
        except ValueError as e:
            refused_key = "key or password" in str(e)
        try:
            upscale({"prompt": "make me a plan"}, "admin")
            nomodel = False
        except ValueError as e:
            nomodel = "Settings, Models" in str(e)
        check(
            "adopter: the upscaler refuses while off, refuses a key, and asks for a model",
            refused
            and refused_key
            and nomodel
            and "upscaler" not in hidden_tabs()
            and any(i["kind"] == "add-on" and i["state"] == "fail" for i in health()["items"]),
        )
        check("adopter: the roster lists the agents", roster()["total"] == len(agents()))
        save_picks({"picks": {"brain": True}}, "admin")
        check(
            "adopter: picking a widget group turns its widgets on",
            widget_on("brain-board") and widget_on("brain-sources"),
        )
        check("adopter: usage counts runs per agent and per day", len(usage()["by_day"]) == 14 and "total" in usage())

        cd = path("agents", "ct-agent")
        t0 = now() - datetime.timedelta(seconds=30)
        z = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")
        write_json(
            os.path.join(cd, "agent.json"),
            {
                "v": 1,
                "id": "ct-agent",
                "name": "Contract test",
                "version": "0.1.0",
                "model": {"endpoint": "http://127.0.0.1:11434/v1", "name": "gemma3", "keyref": None},
                "jobs": [{"id": "check", "schedule": "hourly"}],
                "tools": ["filesystem:read"],
            },
        )
        write_json(
            os.path.join(cd, "heartbeat.json"), {"v": 1, "at": z(t0), "state": "ok", "note": "idle", "every_s": 300}
        )
        old_start = z(now() - datetime.timedelta(hours=30))
        with open(os.path.join(cd, "runs.jsonl"), "w", encoding="utf-8") as f:
            f.write(json.dumps({"v": 1, "run": "r-ok", "job": "check", "at": z(t0), "event": "start"}) + "\n")
            f.write(
                json.dumps(
                    {
                        "v": 1,
                        "run": "r-ok",
                        "job": "check",
                        "at": z(t0),
                        "event": "end",
                        "status": "ok",
                        "summary": "42% free",
                    }
                )
                + "\n"
            )
            f.write(json.dumps({"v": 1, "run": "r-lost", "job": "check", "at": old_start, "event": "start"}) + "\n")
        with open(os.path.join(cd, "activity.jsonl"), "w", encoding="utf-8") as f:
            f.write(
                json.dumps(
                    {
                        "v": 1,
                        "at": z(t0),
                        "run": "r-ok",
                        "action": "read",
                        "target": "/",
                        "result": "ok",
                        "detail": "statvfs",
                    }
                )
                + "\n"
            )
            f.write(
                json.dumps(
                    {
                        "v": 1,
                        "at": z(t0),
                        "run": "r-ok",
                        "action": "send",
                        "target": "x",
                        "result": "blocked",
                        "detail": "token sk-" + "b" * 24,
                    }
                )
                + "\n"
            )
        write_json(
            os.path.join(cd, "approvals", "pending", "a-1.json"),
            {
                "v": 1,
                "id": "a-1",
                "created": z(t0),
                "title": "Write a report",
                "detail": "ok?",
                "risk": "low",
                "expires": z(now() + datetime.timedelta(hours=1)),
                "action": {"kind": "write_file", "target": "report.txt"},
            },
        )
        write_json(
            os.path.join(cd, "approvals", "pending", "a-old.json"),
            {
                "v": 1,
                "id": "a-old",
                "created": old_start,
                "title": "Old ask",
                "expires": z(now() - datetime.timedelta(hours=1)),
            },
        )
        write_json(
            os.path.join(cd, "lessons", "pending", "l-1.json"),
            {
                "v": 1,
                "id": "l-1",
                "created": z(t0),
                "title": "Warn at 15%",
                "body": "two runs dropped fast",
                "evidence": ["r-ok"],
                "tags": ["disk"],
            },
        )
        sp = agent_spec("ct-agent")
        check(
            "adopter: a contract agent shows its model, tools, jobs and a live heartbeat",
            sp["contract"]
            and sp["model"] == "gemma3"
            and sp["tools"] == ["filesystem:read"]
            and sp["jobs"] == ["check (hourly)"]
            and sp["heartbeat"]["state"] == "ok",
        )
        rr = {r["id"]: r for r in runs("ct-agent")}
        check(
            "adopter: runs.jsonl pairs start and end, and a start with no end after 24 hours is lost",
            rr.get("r-ok", {}).get("status") == "ok"
            and rr["r-ok"]["summary"] == "42% free"
            and rr.get("r-lost", {}).get("status") == "lost",
        )
        ct = next((a for a in agents() if a["id"] == "ct-agent"), {})
        hs = home_status()["agents"]
        check("adopter: a contract agent counts as on and alive on Home", ct.get("enabled") and hs.get("alive", 0) >= 1)
        ev = [e for e in activity()["events"] if e["who"] == "ct-agent"]
        check(
            "adopter: activity.jsonl shows each action and hides a line that looks like a key",
            len(ev) == 2
            and any(e["action"] == "hidden" and e["detail"].startswith("hidden") for e in ev)
            and any(e["detail"].startswith("/") for e in ev),
        )
        ap = approvals()
        check(
            "adopter: a contract approval waits and an expired one shows as expired",
            any(w["id"] == "a-1" and w.get("contract") for w in ap["waiting"])
            and any(d["id"] == "a-old" and d["decision"] == "expired" for d in ap["decided"]),
        )
        try:
            decide({"agent": "ct-agent", "id": "a-old", "decision": "approved"}, "admin")
            late = False
        except ValueError as e:
            late = "expired" in str(e)
        check(
            "adopter: answering a request after it expired is refused",
            late and not os.path.exists(os.path.join(cd, "approvals", "decided", "a-old.json")),
        )
        rev1 = next(w["rev"] for w in approvals()["waiting"] if w["id"] == "a-1")
        try:
            decide({"agent": "ct-agent", "id": "a-1", "decision": "approved", "rev": "0" * 16}, "admin")
            stale_ok = True
        except ValueError as e:
            stale_ok = "changed" not in str(e)
        check("adopter: an answer for a request that changed since the page showed it is refused", not stale_ok)
        decide({"agent": "ct-agent", "id": "a-1", "decision": "approved", "rev": rev1}, "admin")
        dj = read_json(os.path.join(cd, "approvals", "decided", "a-1.json"), {})
        try:
            decide({"agent": "ct-agent", "id": "a-1", "decision": "rejected", "rev": rev1}, "admin")
            twice = False
        except ValueError:
            twice = True
        check(
            "adopter: Approve writes approvals/decided/<id>.json with decision approve, once",
            dj.get("v") == 1
            and dj.get("decision") == "approve"
            and dj.get("by") == "admin"
            and twice
            and str(dj.get("at")).endswith("Z")
            and any(d["id"] == "a-1" and d["decision"] == "approved" for d in approvals()["decided"]),
        )
        decide_lesson({"key": "ct-agent/l-1", "status": "adopted"}, "admin")
        lj = read_json(os.path.join(cd, "lessons", "adopted", "l-1.json"), {})
        check(
            "adopter: Adopt moves the lesson to lessons/adopted and adds who and when",
            not os.path.exists(os.path.join(cd, "lessons", "pending", "l-1.json"))
            and lj.get("decided", {}).get("by") == "admin"
            and any(x["key"] == "ct-agent/l-1" and x["status"] == "adopted" for x in lessons()["lessons"]),
        )
        set_kill(True, "admin")
        kj = read_json(path("control", "KILL.json"), {})
        on = killed()
        set_kill(False, "admin")
        check(
            "adopter: the kill switch writes control/KILL.json for agents to read",
            kj.get("v") == 1
            and kj.get("stopped") is True
            and on
            and not killed()
            and read_json(path("control", "KILL.json"), {}).get("stopped") is False,
        )
        write_json(
            os.path.join(cd, "heartbeat.json"),
            {"v": 1, "at": z(now() - datetime.timedelta(hours=2)), "state": "ok", "every_s": 300},
        )

        write_json(
            os.path.join(cd, "agent.json"),
            dict(read_json(os.path.join(cd, "agent.json")), run=["python3", "-c", "print(1)"]),
        )
        try:
            run_agent("ct-agent", "manual")
            launched = True
        except ValueError:
            launched = False
        check(
            "adopter: a contract agent is never launched, even with a run command in its agent.json",
            not launched and agent_spec("ct-agent")["run"] is None,
        )
        write_json(
            os.path.join(cd, "approvals", "pending", "a-odd.json"),
            {"v": 1, "id": "a-odd", "title": "use sk-" + "c" * 24, "expires": z(now() + datetime.timedelta(hours=1))},
        )
        write_json(
            os.path.join(cd, "approvals", "decided", "a-odd.json"), {"v": 1, "id": "a-odd", "decision": ["approve"]}
        )
        write_json(
            os.path.join(cd, "approvals", "decided", "a-gone.json"),
            {"v": 1, "id": "a-gone", "decision": "reject", "by": "admin", "at": z(t0)},
        )
        ap = approvals()
        odd = next((d for d in ap["decided"] if d["id"] == "a-odd"), {})
        check(
            "adopter: a wrong-typed decision shows as unknown, a key-like title is hidden, history keeps answered requests",
            odd.get("decision") == "invalid answer"
            and odd.get("title", "").startswith("hidden")
            and any(d["id"] == "a-gone" and d["decision"] == "rejected" for d in ap["decided"]),
        )
        with open(os.path.join(cd, "runs.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"v": 1, "run": "r-odd", "at": z(t0), "event": "end", "status": "weird"}) + "\n")
        write_json(
            os.path.join(cd, "heartbeat.json"),
            {"v": 1, "at": z(now() + datetime.timedelta(hours=3)), "state": "ok", "every_s": 1e999},
        )
        check(
            "adopter: an unknown end status is not success, and a heartbeat from the future or with odd numbers is not healthy",
            {r["id"]: r for r in runs("ct-agent")}["r-odd"]["status"] == "unknown"
            and heartbeat("ct-agent")["state"] == "stale",
        )
        os.makedirs(path("control"), exist_ok=True)
        with open(path("control", "KILL.json"), "w") as f:
            f.write("{not json")
        bad_kill = killed()
        os.unlink(path("control", "KILL.json"))
        check(
            "adopter: an unreadable control/KILL.json counts as stopped; a missing one does not",
            bad_kill and not killed(),
        )

        with open(os.path.join(cd, "runs.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"v": 1, "at": z(t0), "event": "start"}) + "\n")
        write_json(os.path.join(cd, "heartbeat.json"), {"v": 1, "at": z(now()), "state": "crashed", "every_s": 300})
        write_json(os.path.join(cd, "lessons", "pending", "l-2.json"), {"v": 1, "id": "l-2", "title": "two"})
        write_json(os.path.join(cd, "lessons", "adopted", "l-2.json"), {"v": 1, "id": "l-2", "title": "older"})
        try:
            decide_lesson({"key": "ct-agent/l-2", "status": "adopted"}, "admin")
            clobbered = True
        except ValueError:
            clobbered = False
        try:
            _move_contract_lesson("../x", "l-2", "adopted", "admin")
            escaped = True
        except ValueError:
            escaped = False
        check(
            "adopter: no phantom run for lines without a run id, an unknown heartbeat state is a warning, "
            "a lesson move never overwrites and refuses odd ids",
            "None" not in {r["id"] for r in runs("ct-agent")}
            and heartbeat("ct-agent")["state"] == "degraded"
            and not clobbered
            and read_json(os.path.join(cd, "lessons", "adopted", "l-2.json"))["title"] == "older"
            and not escaped,
        )
        write_guardrails({"custom": {"approve_outbound": True}, "effective": {"approve_outbound": True}}, "low")
        gj = read_json(path("core", "guardrails.json"), {})
        check(
            "adopter: guardrails are written to core/guardrails.json for agents",
            gj.get("v") == 1 and gj.get("preset") == "low" and gj.get("custom") == {"approve_outbound": True},
        )
        write_json(
            os.path.join(cd, "heartbeat.json"),
            {"v": 1, "at": z(now() - datetime.timedelta(hours=2)), "state": "ok", "every_s": 300},
        )
        check(
            "adopter: a heartbeat older than twice its period shows the agent as stale",
            heartbeat("ct-agent")["state"] == "stale" and home_status()["agents"].get("stale", 0) >= 1,
        )

        write_json(path("control", "KILL.json"), {"v": 1})
        no_field = killed()
        write_json(path("control", "KILL.json"), {"v": 1, "stopped": False})
        check(
            "adopter: a control/KILL.json without a true or false stopped counts as stopped", no_field and not killed()
        )
        os.unlink(path("control", "KILL.json"))
        write_json(
            os.path.join(cd, "approvals", "pending", "a-noexp.json"), {"v": 1, "id": "a-noexp", "title": "No expiry"}
        )
        write_json(
            os.path.join(cd, "approvals", "pending", "a-wrongid.json"),
            {"v": 1, "id": "a-other", "title": "Wrong id", "expires": z(now() + datetime.timedelta(hours=1))},
        )
        refused = 0
        for q in ("a-noexp", "a-wrongid"):
            try:
                decide({"agent": "ct-agent", "id": q, "decision": "approved"}, "admin")
            except ValueError as e:
                refused += "cannot be answered" in str(e)
        ap = approvals()
        check(
            "adopter: a request with no valid expiry or a mismatched id cannot be answered and says why",
            refused == 2
            and not os.path.exists(os.path.join(cd, "approvals", "decided", "a-noexp.json"))
            and all(
                any(d["id"] == q and d["decision"] == "cannot answer" for d in ap["decided"])
                for q in ("a-noexp", "a-wrongid")
            ),
        )
        check(
            "adopter: a decision keeps the question, so history survives the agent deleting its request",
            read_json(os.path.join(cd, "approvals", "decided", "a-1.json"), {}).get("question") == "Write a report",
        )
        with open(os.path.join(cd, "runs.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"v": 1, "run": "r-endonly", "at": z(t0), "event": "end"}) + "\n")
            f.write(json.dumps({"v": 1, "run": "r-twice", "at": z(t0), "event": "start"}) + "\n")
            f.write(json.dumps({"v": 1, "run": "r-twice", "at": z(t0), "event": "start"}) + "\n")
            f.write("x" * 9000 + "\n")
        rr = {r["id"]: r for r in runs("ct-agent")}
        check(
            "adopter: an end with no status is unknown, a missing start stays missing, a doubled start is flagged",
            rr["r-endonly"]["status"] == "unknown"
            and rr["r-endonly"]["started"] is None
            and "no start line in the current log" in rr["r-endonly"]["problems"]
            and "more than one start line" in rr["r-twice"]["problems"],
        )
        hid = [e for e in activity()["events"] if e["who"] == "ct-agent" and e["action"] == "hidden"]
        check(
            "adopter: a hidden activity line keeps nothing of the agent's text",
            hid and all(e["result"] is None for e in hid),
        )
        write_json(
            os.path.join(cd, "agent.json"),
            {
                "v": 1,
                "id": "ct-agent",
                "name": "Contract test",
                "version": "sk-" + "d" * 20,
                "tools": ["ok", "sk-" + "e" * 20],
                "model": {"name": "sk-" + "f" * 20},
                "jobs": [{"id": "sk-" + "g" * 20}],
            },
        )
        sp = agent_spec("ct-agent")
        check(
            "adopter: every agent.json field is screened for key-like text",
            all(str(x).startswith("hidden") for x in (sp["version"], sp["tools"][1], sp["model"], sp["jobs"][0])),
        )
        with open(os.path.join(cd, "agent.json"), "w") as f:
            f.write('{"v": 0, "id": "ct-agent", "run": ["true"], "timeout_s": Infinity}')
        check(
            "adopter: a non-finite number in agent.json does not break the page",
            agent_spec("ct-agent")["timeout_s"] == 600,
        )
        other = os.path.join(tmp, "elsewhere")
        os.makedirs(os.path.join(other, "pending"))
        with open(os.path.join(other, "pending", "a-link.json"), "w") as f:
            json.dump(
                {"v": 1, "id": "a-link", "title": "Through a link", "expires": z(now() + datetime.timedelta(hours=1))},
                f,
            )
        ld = path("agents", "ct-link")
        os.makedirs(ld)
        with open(os.path.join(ld, "agent.json"), "w") as f:
            json.dump({"v": 1, "id": "ct-link", "name": "Linked"}, f)
        os.symlink(other, os.path.join(ld, "approvals"))
        try:
            decide({"agent": "ct-link", "id": "a-link", "decision": "approved"}, "admin")
            wrote = True
        except ValueError:
            wrote = False
        check(
            "adopter: files behind a linked folder are neither shown nor answered",
            not any(w["id"] == "a-link" for w in approvals()["waiting"])
            and not wrote
            and not os.path.exists(os.path.join(other, "decided")),
        )
        write_json(os.path.join(cd, "lessons", "pending", "l-3.json"), {"v": 1, "id": "l-3", "title": "three"})
        decide_lesson({"key": "ct-agent/l-3", "status": "rejected"}, "admin")
        try:
            decide_lesson({"key": "ct-agent/l-3", "status": "adopted"}, "admin")
            redecided = True
        except ValueError:
            redecided = False
        cut = read_json(os.path.join(cd, "lessons", "rejected", "l-3.json"))
        write_json(os.path.join(cd, "lessons", "pending", "l-3.json"), {k: v for k, v in cut.items() if k != "decided"})
        decide_lesson({"key": "ct-agent/l-3", "status": "rejected"}, "admin")
        check(
            "adopter: a decided lesson is not decided again, and a move cut short is finished on the next try",
            not redecided
            and not os.path.exists(os.path.join(cd, "lessons", "pending", "l-3.json"))
            and read_json(os.path.join(cd, "lessons", "rejected", "l-3.json"))["decided"] == cut["decided"],
        )
        write_json(os.path.join(cd, "lessons", "pending", "l-4.json"), {"v": 1, "id": "l-4", "title": "four"})
        decide_lesson({"key": "ct-agent/l-4", "status": "adopted"}, "admin")
        write_json(
            os.path.join(cd, "lessons", "pending", "l-4.json"), {"v": 1, "id": "l-4", "title": "four"}
        )
        try:
            decide_lesson({"key": "ct-agent/l-4", "status": "rejected"}, "admin")
            flipped = True
        except ValueError as e:
            flipped = "already adopted" not in str(e)
        check(
            "adopter: a cut-short Adopt retried as Reject keeps the Adopt and never leaves the lesson in both folders",
            not flipped
            and not os.path.exists(os.path.join(cd, "lessons", "rejected", "l-4.json"))
            and os.path.exists(os.path.join(cd, "lessons", "adopted", "l-4.json"))
            and not os.path.exists(os.path.join(cd, "lessons", "pending", "l-4.json")),
        )
        write_json(
            os.path.join(cd, "approvals", "pending", "a-nocreated.json"),
            {"v": 1, "id": "a-nocreated", "title": "No created", "expires": z(now() + datetime.timedelta(hours=1))},
        )
        check(
            "adopter: a request with no created time cannot be answered",
            any(d["id"] == "a-nocreated" and d["decision"] == "cannot answer" for d in approvals()["decided"]),
        )
        os.makedirs(path("agents", "ct-many", "approvals", "pending"))
        write_json(path("agents", "ct-many", "agent.json"), {"v": 1, "id": "ct-many", "name": "Many"})
        for i in range(520):
            write_json(
                path("agents", "ct-many", "approvals", "pending", "q-%03d.json" % i),
                {
                    "v": 1,
                    "id": "q-%03d" % i,
                    "created": z(t0),
                    "expires": z(now() + datetime.timedelta(hours=1)),
                    "title": "q",
                },
            )

        if hasattr(os, "mkfifo"):
            os.mkfifo(os.path.join(cd, "approvals", "pending", "a-pipe.json"))
            os.mkfifo(os.path.join(cd, "lessons", "pending", "l-pipe.json"))
            done_in_time = []

            def poke():
                approvals()
                lessons()
                try:
                    decide({"agent": "ct-agent", "id": "a-pipe", "decision": "approved"}, "admin")
                except ValueError:
                    pass
                try:
                    decide_lesson({"key": "ct-agent/l-pipe", "status": "adopted"}, "admin")
                except ValueError:
                    pass
                done_in_time.append(LOCK.acquire(timeout=1) and (LOCK.release() or True))

            th = threading.Thread(target=poke, daemon=True)
            th.start()
            th.join(10)
            check(
                "adopter: a pipe where a request or lesson should be never blocks the pages or the lock",
                done_in_time == [True],
            )
            os.unlink(os.path.join(cd, "approvals", "pending", "a-pipe.json"))
            os.unlink(os.path.join(cd, "lessons", "pending", "l-pipe.json"))
        write_json(os.path.join(cd, "lessons", "pending", "l-5.json"), {"v": 1, "id": "l-5", "title": "five"})
        with open(os.path.join(cd, "lessons", "adopted", "l-5.json"), "w") as f:
            f.write("{broken")
        try:
            decide_lesson({"key": "ct-agent/l-5", "status": "rejected"}, "admin")
            both = True
        except ValueError:
            both = False
        check(
            "adopter: a broken decided copy blocks the decision instead of leaving the lesson in two places",
            not both
            and not os.path.exists(os.path.join(cd, "lessons", "rejected", "l-5.json"))
            and os.path.exists(os.path.join(cd, "lessons", "pending", "l-5.json")),
        )
        write_json(
            os.path.join(cd, "approvals", "pending", "a-rev.json"),
            {
                "v": 1,
                "id": "a-rev",
                "title": "Rev",
                "created": z(t0),
                "expires": z(now() + datetime.timedelta(hours=1)),
            },
        )
        write_json(
            os.path.join(cd, "approvals", "decided", "a-rev.json"),
            {"v": 1, "id": "a-rev", "decision": "approve", "by": "admin", "at": z(now()), "rev": "0" * 16},
        )
        row = next((x for x in approvals()["decided"] if x["id"] == "a-rev"), {})
        check(
            "adopter: an answer for another version of the request shows as invalid, not approved",
            row.get("decision") == "invalid answer" and "earlier version" in row.get("note", ""),
        )

        lp = os.path.join(cd, "lessons", "pending")
        write_json(os.path.join(lp, "l-6.json"), {"v": 1, "id": "l-6", "title": "six"})
        raw6 = open(os.path.join(lp, "l-6.json"), "rb").read()
        os.rename(
            os.path.join(lp, "l-6.json"), os.path.join(lp, ".taken-l-6--" + _rev(raw6))
        )
        back = any(x["id"] == "l-6" and x["status"] == "proposed" for x in lessons()["lessons"])
        write_json(os.path.join(lp, "l-7.json"), {"v": 1, "id": "l-7", "title": "seven"})
        raw7 = open(os.path.join(lp, "l-7.json"), "rb").read()
        write_json(
            os.path.join(cd, "lessons", "adopted", "l-7.json"),
            {"v": 1, "id": "l-7", "title": "seven", "decided": {"by": "admin", "at": z(t0)}},
        )
        os.rename(
            os.path.join(lp, "l-7.json"), os.path.join(lp, ".taken-l-7--" + _rev(raw7))
        )
        ls7 = lessons()["lessons"]
        write_json(os.path.join(lp, "l-8.json"), {"v": 1, "id": "l-8", "title": "eight, old"})
        raw8 = open(os.path.join(lp, "l-8.json"), "rb").read()
        os.rename(os.path.join(lp, "l-8.json"), os.path.join(lp, ".taken-l-8--" + _rev(raw8)))
        write_json(
            os.path.join(lp, "l-8.json"), {"v": 1, "id": "l-8", "title": "eight, newer"}
        )
        ls8 = lessons()["lessons"]
        check(
            "adopter: a lesson decision cut short is undone before publishing, finished after it, and a clash is reported",
            back
            and os.path.exists(os.path.join(lp, "l-6.json"))
            and not [n for n in os.listdir(lp) if n.startswith(".taken-l-6") or n.startswith(".taken-l-7")]
            and any(x["id"] == "l-7" and x["status"] == "adopted" for x in ls7)
            and any(x["id"] == "l-8" and x["status"] == "conflict" for x in ls8)
            and any(x["id"] == "l-8" and x["status"] == "proposed" and x["title"] == "eight, newer" for x in ls8),
        )
        with open(os.path.join(lp, ".taken-l-9--0000000000000000"), "w") as f:
            f.write("{broken")
        ls9 = lessons()["lessons"]
        check(
            "adopter: a broken set-aside lesson copy is never put back, only reported",
            not os.path.exists(os.path.join(lp, "l-9.json"))
            and any(x["id"] == "l-9" and x["status"] == "conflict" for x in ls9),
        )
        write_json(
            os.path.join(cd, "approvals", "pending", "a-early.json"),
            {
                "v": 1,
                "id": "a-early",
                "title": "Early",
                "created": "0001-01-01T00:00:00Z",
                "expires": z(now() + datetime.timedelta(hours=1)),
            },
        )
        re_ = next(w["rev"] for w in approvals()["waiting"] if w["id"] == "a-early")
        decide({"agent": "ct-agent", "id": "a-early", "decision": "approved", "rev": re_}, "admin")
        try:
            ok_feed = any(x["id"] == "a-early" for x in approvals()["decided"])
        except OverflowError:
            ok_feed = False
        write_json(os.path.join(cd, "heartbeat.json"), {"v": 1, "at": z(now()), "every_s": 300})
        check(
            "adopter: the earliest valid time does not break Approvals, and a heartbeat with no state is not ok",
            ok_feed and heartbeat("ct-agent")["state"] == "degraded",
        )
        check(
            "adopter: no waiting request is hidden by a cap",
            sum(1 for w in approvals(1000)["waiting"] if w["agent"] == "ct-many") == 520
            and approvals()["waiting_count"] >= 520,
        )
    finally:
        if old is None:
            os.environ.pop("CONUCO_HOME", None)
        else:
            os.environ["CONUCO_HOME"] = old
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    import sys

    if len(sys.argv) == 3 and sys.argv[1] == "--restore":
        kept = restore(sys.argv[2])
        print("restored into %s; the folder it replaced is kept at %s" % (home(), kept))
        sys.exit(0)
    sys.stderr.write("usage: python3 adopter.py --restore FILE\n")
    sys.exit(2)
