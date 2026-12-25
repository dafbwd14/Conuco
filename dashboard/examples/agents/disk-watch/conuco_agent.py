"""Helpers for writing the Conuco agent data contract, version 1 (standard library only).

Import this from any Python agent:

    from conuco_agent import Agent
    a = Agent("disk-watch", name="Disk watch")
    with a.run("check") as r:
        r.act("read", "/", kind="read")
"""

import hashlib
import json
import os
import re
import stat
import tempfile
import time
from datetime import datetime, timedelta, timezone

__version__ = "0.1.0"
V = 1
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
MAX_LINE = 8192
MAX_FILE = 262144  # contract rule 0: files over 256 KB are not read
ROTATE_BYTES = 5 * 1024 * 1024
SHAPE_RE = re.compile(
    r"(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|xox[abp]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}|"
    r"-----BEGIN [A-Z ]*PRIVATE[ ]KEY-----|(?i:password|passwd|secret|token)\"?\s*[:=]\s*\"?[^\s\",}]{6,})"
)


def now(dt=None):
    return (dt or datetime.now(timezone.utc)).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_time(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def _when(s):
    try:
        return parse_time(s) if isinstance(s, str) else None
    except ValueError:
        return None


def home():
    return os.path.expanduser(os.environ.get("CONUCO_HOME", "~/.conuco"))


def check_id(x):
    if not isinstance(x, str) or not ID_RE.match(x):
        raise ValueError("bad id %r: use lowercase letters, digits and -, 1 to 64 characters" % (x,))
    return x


def no_secrets(obj):
    text = json.dumps(obj)
    if SHAPE_RE.search(text):
        raise ValueError("refusing to write something that looks like a secret; use a keyref instead")
    return text


def linked(path):
    """True when path, or a folder on the way to it from CONUCO_HOME, is a symlink (contract rule 0)."""
    base, p = os.path.abspath(home()), os.path.abspath(path)
    if not p.startswith(base + os.sep):
        return os.path.islink(p)
    cur = base
    for part in os.path.relpath(p, base).split(os.sep):
        cur = os.path.join(cur, part)
        if os.path.islink(cur):
            return True
    return False


def write_json(path, obj):
    if linked(os.path.dirname(path)):
        raise ValueError("refusing to write through a linked folder: " + path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    text = no_secrets(obj)
    if linked(path):
        raise ValueError("refusing to write through a link: " + path)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".", suffix=".tmp")  # random name, created exclusively
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text + "\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def _raw(path):
    """A file's bytes (up to the contract limit), or None when missing, linked, not a plain file or too big."""
    if linked(path):
        return None
    try:  # non-blocking and no links: a pipe or device in its place is refused before any read
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    except OSError:
        return None
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            return None
        b = f.read(MAX_FILE + 1)
    return None if len(b) > MAX_FILE else b


def read_json(path, default=None):
    raw = _raw(path)
    try:
        return default if raw is None else json.loads(raw.decode("utf-8"))
    except ValueError:
        return default


def append_line(path, obj):
    if linked(os.path.dirname(path)):
        raise ValueError("refusing to append through a linked folder: " + path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    line = no_secrets(obj) + "\n"
    if linked(path):
        raise ValueError("refusing to append through a link: " + path)
    if len(line.encode()) > MAX_LINE:
        raise ValueError("line over 8 KB; put long output in a file and point to it")
    try:
        if os.path.getsize(path) > ROTATE_BYTES:
            stem = path[:-6]
            os.replace(path, "%s-%s.jsonl" % (stem, datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")))
    except OSError:
        pass
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        os.write(fd, line.encode())
    finally:
        os.close(fd)


# Same flags and presets as the dashboard's Settings, Guardrails (conuco_core 1.39.1).
FLOOR = {"sanitize_outbound": True, "sensitive_stays_local": True, "no_logins_to_bots": True}
_FLAGS = (
    "approve_outbound",
    "approve_irreversible",
    "approve_new_automation",
    "local_model_only",
    "cross_family_review",
    "log_every_action",
    "block_public_posting",
)
PRESETS = {
    "low": dict(zip(_FLAGS, (True, True, False, False, False, True, False))),
    "medium": dict(zip(_FLAGS, (True, True, True, False, True, True, True))),
    "high": dict(zip(_FLAGS, (True, True, True, True, True, True, True))),
}
KINDS = ("read", "write_local", "irreversible", "outbound", "public_post", "cloud_model", "new_automation")


class Stopped(Exception):
    """The kill switch is on."""


class Blocked(Exception):
    """Guardrails do not allow this action."""


class Agent:
    def __init__(
        self,
        agent_id,
        name=None,
        description="",
        version="0.1.0",
        model=None,
        jobs=None,
        tools=None,
        every_s=300,
        root=None,
    ):
        self.id = check_id(agent_id)
        self.root = root or home()
        self.dir = os.path.join(self.root, "agents", self.id)
        self.every_s = every_s
        self.tools = list(tools or [])
        write_json(
            os.path.join(self.dir, "agent.json"),
            {
                "v": V,
                "id": self.id,
                "name": name or self.id,
                "description": description,
                "version": version,
                "model": model,
                "jobs": jobs or [],
                "tools": self.tools,
            },
        )

    # control
    def stopped(self):
        p = os.path.join(self.root, "control", "KILL.json")
        if not os.path.lexists(p):
            return False  # a missing file means not stopped
        k = read_json(p, None)
        if not (isinstance(k, dict) and k.get("v") == V and isinstance(k.get("stopped"), bool)):
            return True  # there but unreadable or not a v1 true/false: counts as stopped
        return k["stopped"]

    def guardrails(self):
        """Effective guardrails. Reads core/guardrails.json ({preset, custom}, as the dashboard saves it) and
        works out the effective flags the same way the dashboard does. Missing or unreadable means High."""
        g = read_json(os.path.join(self.root, "core", "guardrails.json"), {})
        if not isinstance(g, dict):
            g = {}  # unreadable or the wrong shape: High
        p = g.get("preset")
        preset = (
            p if isinstance(p, str) and p in PRESETS else "high"
        )  # anything else, even a list or object, means High
        eff = dict(PRESETS[preset])
        custom = g.get("custom") if isinstance(g.get("custom"), dict) else {}
        for k, v in custom.items():
            if k in eff and v is True:  # custom can only tighten
                eff[k] = True
        saved = g.get("effective") if isinstance(g.get("effective"), dict) else {}
        for k, v in saved.items():  # the dashboard's own result can only tighten too, never loosen
            if k in eff and v is True:
                eff[k] = True
        eff.update(FLOOR)
        return eff

    def policy(self, kind):
        """What the guardrails say about an action of this kind: 'allow', 'ask' (needs approval) or 'block'.
        Kinds: read, write_local, irreversible, outbound, public_post, cloud_model, new_automation."""
        if kind not in KINDS:
            raise ValueError("unknown action kind %r" % (kind,))
        g = self.guardrails()
        if kind == "public_post" and g.get("block_public_posting"):
            return "block"
        if kind == "cloud_model" and g.get("local_model_only"):
            return "block"
        if kind in ("outbound", "public_post", "cloud_model") and g.get("approve_outbound"):
            return "ask"
        if kind == "irreversible" and g.get("approve_irreversible"):
            return "ask"
        if kind == "new_automation" and g.get("approve_new_automation"):
            return "ask"
        return "allow"

    def heartbeat(self, state="ok", note=""):
        if self.stopped():
            state, note = "degraded", "kill switch on"
        write_json(
            os.path.join(self.dir, "heartbeat.json"),
            {"v": V, "at": now(), "state": state, "note": note, "every_s": self.every_s},
        )

    def run(self, job):
        return Run(self, check_id(job))

    def propose_lesson(self, lesson_id, title, body, evidence=None, tags=None):
        check_id(lesson_id)
        write_json(
            os.path.join(self.dir, "lessons", "pending", lesson_id + ".json"),
            {
                "v": V,
                "id": lesson_id,
                "created": now(),
                "title": title,
                "body": body,
                "evidence": evidence or [],
                "tags": tags or [],
            },
        )

    def adopted_lessons(self):
        d = os.path.join(self.dir, "lessons", "adopted")
        out = []
        for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if n.endswith(".json"):
                x = read_json(os.path.join(d, n))
                if x:
                    out.append(x)
        return out


class Run:
    def __init__(self, agent, job):
        self.agent, self.job = agent, job
        self.id = "r-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-") + os.urandom(2).hex()
        self.status, self.summary, self.next_run = "ok", "", None
        self.runs = os.path.join(agent.dir, "runs.jsonl")
        self.activity = os.path.join(agent.dir, "activity.jsonl")

    def __enter__(self):
        append_line(self.runs, {"v": V, "run": self.id, "job": self.job, "at": now(), "event": "start"})
        if self.agent.stopped():
            self.status, self.summary = "skipped", "kill switch on"
            self.__exit__(None, None, None)
            raise Stopped()
        return self

    def __exit__(self, et, ev, tb):
        if et is Stopped:
            self.status, self.summary = "stopped", "kill switch on"
        elif et is not None:
            self.status, self.summary = "failed", self.summary or ("%s: %s" % (et.__name__, ev))[:500]
        end = {
            "v": V,
            "run": self.id,
            "job": self.job,
            "at": now(),
            "event": "end",
            "status": self.status,
            "summary": self.summary,
        }
        if self.next_run:
            end["next_run"] = self.next_run
        append_line(self.runs, end)
        return et is Stopped

    def act(self, action, target, result="ok", detail="", kind=None):
        """Log an action. With kind, checks the kill switch and guardrails first: raises Stopped or Blocked,
        and returns 'ask' when the action needs approval first (call ask() before doing it)."""
        if kind is not None:
            if self.agent.stopped():
                self._log(action, target, "blocked", "kill switch on")
                raise Stopped()
            p = self.agent.policy(kind)
            if p == "block":
                self._log(action, target, "blocked", "guardrails block %s" % kind)
                raise Blocked(kind)
            if p == "ask":
                return "ask"
        self._log(action, target, result, detail)
        return "done"

    def _log(self, action, target, result, detail):
        append_line(
            self.activity,
            {
                "v": V,
                "at": now(),
                "run": self.id,
                "action": action,
                "target": target,
                "result": result,
                "detail": detail,
            },
        )

    def ask(self, title, detail, action, risk="low", ttl_s=86400, wait_s=0, poll_s=5):
        """Ask for approval. Returns 'approve', 'reject', 'expired' or 'waiting' (when wait_s runs out first)."""
        aid = "a-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-") + os.urandom(2).hex()
        created = datetime.now(timezone.utc)
        expires = created + timedelta(seconds=ttl_s)
        pending = os.path.join(self.agent.dir, "approvals", "pending", aid + ".json")
        write_json(
            pending,
            {
                "v": V,
                "id": aid,
                "created": now(created),
                "run": self.id,
                "title": title,
                "detail": detail,
                "risk": risk,
                "expires": now(expires),
                "action": action,
            },
        )
        self._log("ask", aid, "ok", title)
        self.pending_approval = aid
        return self.wait(aid, wait_s, poll_s)

    def wait(self, aid, wait_s=0, poll_s=5):
        decided = os.path.join(self.agent.dir, "approvals", "decided", aid + ".json")
        pending = os.path.join(self.agent.dir, "approvals", "pending", aid + ".json")
        raw = _raw(pending)
        try:
            p = json.loads(raw.decode("utf-8")) if raw is not None else None
        except ValueError:
            p = None
        ok = isinstance(p, dict) and p.get("v") == V and p.get("id") == aid
        exp, created = (_when(p.get("expires")), _when(p.get("created"))) if ok else (None, None)
        if not (exp and created and created < exp):  # no valid request of ours: nothing can approve it
            self._log(
                "decision",
                aid,
                "blocked",
                "request missing or without valid created and expires times, treated as reject",
            )
            return "expired"
        rev = hashlib.sha256(raw).hexdigest()[:16]
        deadline = time.monotonic() + wait_s
        while True:
            if self.agent.stopped():
                raise Stopped()
            if _raw(pending) != raw:  # replaced, removed or unreadable: an answer may be to something else
                self._log("decision", aid, "blocked", "the request file changed while waiting, treated as reject")
                return "expired"
            d = read_json(decided)
            dat = _when(d.get("at")) if isinstance(d, dict) else None
            if not (
                isinstance(d, dict)
                and d.get("v") == V
                and d.get("id") == aid
                and dat
                and d.get("rev") == rev
                and d.get("decision") in ("approve", "reject")
            ):
                d = None  # not a complete answer to this request: ignore it
            elif dat > exp or created - dat > timedelta(minutes=5):  # compared as a difference: never overflows
                self._log("decision", aid, "ok", "answered outside the request window, treated as reject")
                return "expired"
            if d:
                self._log("decision", aid, "ok", d["decision"])
                return d["decision"]
            if datetime.now(timezone.utc) > exp:
                self._log("decision", aid, "ok", "expired, treated as reject")
                return "expired"
            if self.agent.stopped():
                raise Stopped()
            if time.monotonic() >= deadline:
                return "waiting"
            time.sleep(poll_s)
