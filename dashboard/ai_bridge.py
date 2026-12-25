#!/usr/bin/env python3
pass































import argparse
import datetime
import fcntl
import hashlib
import http.client
import json
import math
import os
import random
import re
import secrets
import shutil
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

VERSION = "1.1.4"
BASE = os.path.join(os.path.abspath(os.path.expanduser(os.environ.get("CONUCO_HOME") or "~/.conuco")), "bridge")
INBOX = os.path.join(BASE, "inbox")
OLLAMA = "http://127.0.0.1:11434"



QUEUE = os.environ.get("CONUCO_LLM_QUEUE_URL") or "http://127.0.0.1:11436"
QUEUE_HOSTS = (
    "127.0.0.1",
    "localhost",
    "::1",
    "host.docker.test",
)
MODEL_CHECK_TTL_S = 600
MODEL_CHECK_BAD_TTL_S = 90


def _queue_url(url):
    pass
    try:
        u = urllib.parse.urlsplit(str(url or ""))
        host = u.hostname
        u.port
    except ValueError:
        raise BridgeError("the local model queue address is not a valid URL: %r" % str(url)[:80])
    if (
        host is None
        or u.scheme != "http"
        or host not in QUEUE_HOSTS
        or u.username
        or u.password
        or u.path not in ("", "/")
    ):
        raise BridgeError("the local model queue address must be http on this Mac, got %r" % str(url)[:80])
    return "http://%s%s" % (u.netloc.split("@")[-1], "")


QUEUE_DOWN = "the local model queue is not reachable from this site"


def _plain(e):
    pass
    if isinstance(e, urllib.error.HTTPError):
        try:
            why = str(json.loads(e.read(65536).decode("utf-8")).get("error") or "")
        except Exception:
            why = ""
        if "remote did not answer" in why or "offline on this machine" in why:
            return "the machine that runs it did not answer"
        if e.code == 400:
            return "the local model queue turned the request down"
        return "the local model queue could not serve it right now"
    s = str(e)
    if (
        isinstance(e, ConnectionRefusedError)
        or isinstance(e, urllib.error.URLError)
        or "Connection refused" in s
        or "Errno 111" in s
        or "Errno 61" in s
    ):
        return QUEUE_DOWN
    if isinstance(e, TimeoutError) or "timed out" in s:
        return "it took too long to answer"
    if isinstance(e, http.client.HTTPException):
        return "its answer was cut off"
    if isinstance(e, ValueError):
        return "its answer was not in the expected form"
    return "it could not be reached"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


TRAIN_LOCK = os.path.expanduser("~/conuco/beta/train.lock")
NIGHT = ((0, 30), (6, 10))
SITES = ("admin", "dev", "preprod", "prod")
LADDER = ["Guatiao", "Naboria", "Nitaino", "Cacique", "Duho"]



LADDER_BAR = [0.50, 0.65, 0.75, 0.85]
MIN_SCORED = 30
TASK_TYPES = ("fix", "option", "stop-or-ask", "review", "research", "other")
OPT_IDS = "ABCDEFGH"
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
MODEL_RE = re.compile(r"^[a-z0-9][a-z0-9._:/-]{0,79}$")
AI_RE = re.compile(r"^[A-Za-z][A-Za-z0-9 ._-]{0,39}$")
PROVIDERS = [
    {"id": "claude", "title": "Claude", "url": "https://claude.ai/", "via": "browser and desktop app"},
    {"id": "chatgpt", "title": "ChatGPT", "url": "https://chatgpt.com/", "via": "browser"},
    {"id": "gemini", "title": "Gemini", "url": "https://gemini.google.com/", "via": "browser"},
    {"id": "grok", "title": "Grok", "url": "https://grok.com/", "via": "browser and Chat bot app app"},
    {"id": "perplexity", "title": "Perplexity", "url": "https://www.perplexity.ai/", "via": "browser"},
    {"id": "cursor", "title": "Cursor", "url": "https://cursor.com/", "via": "desktop app"},
    {
        "id": "notion",
        "title": "Notion work board",
        "url": "https://board.example/",
        "via": "browser",
        "keyref": "notion_keyref",
    },
    {
        "id": "github",
        "title": "GitHub",
        "url": "https://github.com/login",
        "via": "browser",
        "keyref": "github_keyref",
    },
]
PROVIDER_STATES = ("not started", "signed in", "skipped")




SEND_TARGETS = [
    {
        "id": "claude-chat",
        "short": "Claude",
        "label": "Claude app, new chat",
        "base": "claude://claude.ai/new?q=",
        "app": True,
    },
    {
        "id": "claude-cowork",
        "short": "Claude",
        "label": "Claude app, new Cowork session",
        "base": "claude://cowork/new?q=",
        "app": True,
    },
    {
        "id": "claude-code",
        "short": "Claude",
        "label": "Claude app, new Code session",
        "base": "claude://code/new?q=",
        "app": True,
    },
    {
        "id": "claude-web",
        "short": "Claude",
        "label": "claude.ai in the browser",
        "base": "https://claude.ai/new?q=",
        "app": False,
    },
]
SEND_DEFAULT = "claude-chat"




NEUTRAL = False
SEND_MAX_CHARS = 12000
LOG_MAX_CHARS = 200000
SEND_VIA = ("link", "copy")
LEAKSHAPE_RE = re.compile(r"(ghp_|github_pat_|sk-[A-Za-z0-9]{20}|ntn_[A-Za-z0-9]{20}|tskey-|-----BEGIN)")
UPSCALE_ID_RE = re.compile(r"^u-[a-z]{2,8}-\d{14}-[0-9a-f]{6}$")


class BridgeError(Exception):
    pass


def _now():
    return datetime.datetime.now().astimezone()


def _iso(t=None):
    return (t or _now()).isoformat(timespec="seconds")


def _private_dir(path):
    os.makedirs(path, mode=0o700, exist_ok=True)
    os.chmod(path, 0o700)
    return path


def _write_json(path, obj, mode=0o600):
    _private_dir(os.path.dirname(path))
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=os.path.dirname(path))
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    os.chmod(tmp, mode)
    os.replace(tmp, path)


def _read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _append(path, obj):
    _private_dir(os.path.dirname(path))
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    with os.fdopen(fd, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, sort_keys=True) + "\n")


def _jsonl(path, limit=None):
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.readlines()
    except OSError:
        return []
    out = []
    for line in lines[-limit:] if limit else lines:
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def est_tokens(text):
    pass
    return int(math.ceil(len(text or "") / 4.0))





def default_config():
    if NEUTRAL:
        return {
            "schema": "conuco-bridge/1",
            "local_models": [],
            "connections": [],
            "shadow": {
                "enabled": False,
                "period_days": 7,
                "models": [],
                "task_types": list(TASK_TYPES),
                "max_per_run": 40,
            },
            "upscale": {"enabled": True, "model": ""},
        }
    return {
        "schema": "conuco-bridge/1",
        "local_models": [
            {"id": "alpha", "label": "Alpha", "model": "alpha:latest"},
            {"id": "beta", "label": "Beta", "model": "beta:latest"},
        ],
        "connections": [
            {
                "id": "board",
                "local": "alpha",
                "peer": "Notion work board",
                "route": "board",
                "enabled": True,
                "note": "Handoffs travel as board cards; the local model reads and writes through Claude.",
            },
            {
                "id": "claude-app",
                "local": "alpha",
                "peer": "Claude",
                "route": "app",
                "enabled": True,
                "note": "Claude records each decision for shadowing (inbox on the home server).",
            },
        ],
        "shadow": {
            "enabled": True,
            "period_days": 7,
            "models": ["alpha", "beta"],
            "task_types": list(TASK_TYPES),
            "max_per_run": 40,
        },
        "upscale": {"enabled": True, "model": "alpha", "send_to": SEND_DEFAULT},
    }


def load_config(base=BASE):
    cfg = _read_json(os.path.join(base, "bridge.json"))
    if not (isinstance(cfg, dict) and cfg.get("schema") == "conuco-bridge/1"):
        return default_config()
    if NEUTRAL and isinstance(cfg.get("upscale"), dict) and "send_to" in cfg["upscale"]:


        cfg = dict(cfg, upscale={k: v for k, v in cfg["upscale"].items() if k != "send_to"})
    return cfg


def validate_config(cfg):
    if not isinstance(cfg, dict) or cfg.get("schema") != "conuco-bridge/1":
        raise BridgeError("bridge settings must have schema conuco-bridge/1")
    locals_ = cfg.get("local_models") or []
    ids = set()
    for m in locals_:
        if not (isinstance(m, dict) and ID_RE.match(str(m.get("id", ""))) and MODEL_RE.match(str(m.get("model", "")))):
            raise BridgeError("each local model needs an id and an Ollama model name")
        ids.add(m["id"])
    for c in cfg.get("connections") or []:
        if not (
            isinstance(c, dict)
            and ID_RE.match(str(c.get("id", "")))
            and c.get("local") in ids
            and AI_RE.match(str(c.get("peer", "")))
            and c.get("route") in ("board", "app")
        ):
            raise BridgeError("each connection needs an id, a local model, a peer AI and a route (board or app)")
    sh = cfg.get("shadow") or {}
    if not all(m in ids for m in sh.get("models") or []):
        raise BridgeError("shadow models must be local models")
    pd = sh.get("period_days")
    if not isinstance(pd, int) or isinstance(pd, bool) or not 1 <= pd <= 31:
        raise BridgeError("the shadow period is 1 to 31 days")
    if not all(t in TASK_TYPES for t in sh.get("task_types") or []):
        raise BridgeError("task types must be from: " + ", ".join(TASK_TYPES))
    mpr = sh.get("max_per_run", 40)
    if not isinstance(mpr, int) or not 1 <= mpr <= 500:
        raise BridgeError("max_per_run is 1 to 500")
    up = cfg.get("upscale") or {}
    if NEUTRAL and up.get("send_to"):
        raise BridgeError("send_to is not used here: copy the prompt into any app you like")
    if "send_to" in up and up.get("send_to") not in [t["id"] for t in SEND_TARGETS] + [""]:
        raise BridgeError("send_to must be one of " + ", ".join(t["id"] for t in SEND_TARGETS))
    raw = json.dumps(cfg)
    if re.search(r"(?i)(password|token|api[_-]?key|secret)\"\s*:", raw):
        raise BridgeError("no credentials in the bridge settings; sign-ins happen on the provider's own page")
    return cfg


def save_config(cfg, base=BASE):
    cfg = validate_config(cfg)
    _write_json(os.path.join(base, "bridge.json"), cfg)
    return {"saved_at": _iso()}





def period_of(t, days=7):
    pass
    if days == 7:
        y, w, _ = t.isocalendar()
        return "%d-W%02d" % (y, w)
    n = (t.date() - datetime.date(2026, 1, 5)).days // days
    return "P%dd-%d" % (days, n)


def period_end(period, days=7):
    pass
    tz = _now().tzinfo
    m = re.match(r"^(\d{4})-W(\d{2})$", period)
    if m:
        start = datetime.date.fromisocalendar(int(m.group(1)), int(m.group(2)), 1)
        return datetime.datetime.combine(start + datetime.timedelta(days=7), datetime.time(0, 0), tz)
    m = re.match(r"^P(\d+)d-(-?\d+)$", period)
    if m:
        d, n = int(m.group(1)), int(m.group(2))
        start = datetime.date(2026, 1, 5) + datetime.timedelta(days=d * n)
        return datetime.datetime.combine(start + datetime.timedelta(days=d), datetime.time(0, 0), tz)
    raise BridgeError("not a period")


def _site_dir(base, site):
    if site not in SITES:
        raise BridgeError("site must be one of " + ", ".join(SITES))
    return os.path.join(base, "shadow", site)


def make_task(body, site, cfg, t=None):
    pass
    if not isinstance(body, dict):
        raise BridgeError("send a JSON object")
    ttype = str(body.get("type") or "")
    if ttype not in (cfg.get("shadow") or {}).get("task_types", TASK_TYPES):
        raise BridgeError("type must be one of " + ", ".join(TASK_TYPES))
    owner = str(body.get("owner_ai") or "")
    if not AI_RE.match(owner):
        raise BridgeError("owner_ai names the AI that owns the task, for example Claude")
    ctx = str(body.get("context") or "").strip()
    if not 10 <= len(ctx) <= 6000:
        raise BridgeError("context is 10 to 6000 characters")
    opts = body.get("options")
    if not isinstance(opts, list) or not 2 <= len(opts) <= len(OPT_IDS):
        raise BridgeError("options: 2 to 8 choices")
    options = []
    for i, o in enumerate(opts):
        text = str(o.get("text") if isinstance(o, dict) else o).strip()
        if not 1 <= len(text) <= 600:
            raise BridgeError("each option is 1 to 600 characters")
        options.append({"id": OPT_IDS[i], "text": text})
    choice = str(body.get("owner_choice") or "")
    if choice not in [o["id"] for o in options]:
        raise BridgeError("owner_choice is the id (A, B, ...) of the option the owner took")
    words = str(body.get("owner_words") or "").strip()[:600]
    for field in (ctx, words) + tuple(o["text"] for o in options):
        if LEAKSHAPE_RE.search(field):
            raise BridgeError("a task must never carry a credential")
    t = t or _now()
    days = int((cfg.get("shadow") or {}).get("period_days", 7))
    return {
        "id": "t-%s-%s-%s" % (site, t.strftime("%Y%m%d%H%M%S"), secrets.token_hex(3)),
        "at": _iso(t),
        "site": site,
        "period": period_of(t, days),
        "type": ttype,
        "owner_ai": owner,
        "context": ctx,
        "options": options,
        "owner_choice": choice,
        "owner_words": words,
        "source": str(body.get("source") or "api")[:40],
    }


def add_task(body, site, base=BASE, cfg=None, t=None):
    cfg = cfg or load_config(base)
    if not (cfg.get("shadow") or {}).get("enabled", True):
        raise BridgeError("shadow mode is off on the admin site")
    task = make_task(body, site, cfg, t)
    _append(os.path.join(_site_dir(base, site), "tasks.jsonl"), task)
    return {"id": task["id"], "period": task["period"]}


def tasks(base, site):
    return _jsonl(os.path.join(_site_dir(base, site), "tasks.jsonl"))


def ingest_inbox(site, base=BASE, inbox=INBOX, cfg=None, now=None):
    pass

    d = os.path.join(inbox, site)
    if not os.path.isdir(d):
        return {"added": 0, "rejected": 0}
    added = rejected = 0
    for name in sorted(os.listdir(d)):
        path = os.path.join(d, name)
        if not name.endswith(".json") or not os.path.isfile(path) or os.path.islink(path):
            continue
        try:
            if os.path.getsize(path) > 64 * 1024:
                raise BridgeError("file over 64 KB")
            with open(path, encoding="utf-8") as f:
                body = json.load(f)
            body.setdefault("source", "inbox")
            add_task(body, site, base, cfg, t=now)
            dest = os.path.join(d, "done")
            added += 1
        except (BridgeError, ValueError, OSError) as error:
            dest = os.path.join(d, "rejected")
            os.makedirs(dest, exist_ok=True)
            with open(os.path.join(dest, name + ".why"), "w", encoding="utf-8") as f:
                f.write(str(error)[:300] + "\n")
            rejected += 1
        os.makedirs(dest, exist_ok=True)
        os.replace(path, os.path.join(dest, name))
    return {"added": added, "rejected": rejected}


def _sealed_path(base, site, task_id, model_id):
    return os.path.join(_site_dir(base, site), "sealed", "%s.%s.json" % (task_id, model_id))


def blind_prompt(task, perm):
    pass
    lines = [
        "You are shadowing a decision. Read the situation and pick the option you would take.",
        "Answer with one letter only, or ABSTAIN if you cannot decide. Nothing you answer is acted on.",
        "",
        "Situation:",
        task["context"],
        "",
        "Options:",
    ]
    by = {o["id"]: o["text"] for o in task["options"]}
    for i, oid in enumerate(perm):
        lines.append("%s. %s" % (OPT_IDS[i], by[oid]))
    lines += ["", "Answer:"]
    return "\n".join(lines)


def parse_answer(raw, perm):
    pass
    text = re.sub(r"<think>.*?</think>", "", raw or "", flags=re.S).strip()
    m = re.match(r"^\W*(ABSTAIN)\b", text, re.I)
    if m:
        return "ABSTAIN"
    m = re.match(r"^\W*([A-H])\b", text)
    if m and OPT_IDS.index(m.group(1)) < len(perm):
        return perm[OPT_IDS.index(m.group(1))]
    return "INVALID"


def seal(base, site, task, model_id, perm, raw, answer):
    rec = {
        "task": task["id"],
        "model": model_id,
        "at": _iso(),
        "perm": perm,
        "raw": (raw or "")[:400],
        "answer": answer,
    }
    rec["sha256"] = hashlib.sha256(json.dumps(rec, sort_keys=True).encode()).hexdigest()
    _write_json(_sealed_path(base, site, task["id"], model_id), rec)
    return rec


def is_sealed(base, site, task_id, model_id):
    return os.path.isfile(_sealed_path(base, site, task_id, model_id))


class Ollama:
    pass

    def __init__(self, url=QUEUE):
        self.url = _queue_url(url)

    def chat(self, model, prompt, num_predict=8, temperature=0, timeout=180, job="dashboard", skip_lookup=False):
        pass
        body = json.dumps(
            {
                "model": model,
                "stream": False,
                "think": False,
                "messages": [{"role": "user", "content": prompt}],
                "options": {"temperature": temperature, "num_predict": num_predict},
            }
        ).encode()
        headers = {"Content-Type": "application/json", "X-Conuco-Job": job}
        if skip_lookup:
            headers["X-Conuco-Lookup"] = "skip"
        req = urllib.request.Request(self.url + "/api/chat", data=body, headers=headers)
        with urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect()).open(
            req, timeout=timeout
        ) as r:
            d = json.loads(r.read(4 * 2**20).decode("utf-8"))
        if not isinstance(d, dict) or not isinstance(d.get("message"), dict):
            raise ValueError("the queue answered without a message")
        content, n = d["message"].get("content"), d.get("eval_count", 0)
        if not isinstance(content, str):
            raise ValueError("the queue's answer is not text")
        return content.strip(), (n if isinstance(n, int) and not isinstance(n, bool) and n >= 0 else 0)

    def generate(self, model, prompt, timeout=180):
        return self.chat(model, prompt, num_predict=8, temperature=0, timeout=timeout, job="dashboard-shadow")


_MODEL_CHECK = {"at": 0.0, "result": None, "key": None, "running": False}
_MODEL_CHECK_LOCK = threading.Lock()


def _model_check_run(models, client, upscale_model_id=""):
    out = {"at": _iso(), "models": {}, "unchecked": []}
    picked = list(models)
    up = next((m for m in models if m["id"] == upscale_model_id), None)
    for m in picked:
        try:
            text, _ = client.chat(
                m["model"], "Reply with the single word OK.", num_predict=40, timeout=60, job="dashboard-check"
            )

            ok = bool(text)
            note = "" if re.sub(r"[^a-z]", "", text.lower()) == "ok" else "answered, but not with OK: %s" % text[:40]
            out["models"][m["id"]] = {"ok": ok, "why": "" if ok else "empty answer", "note": note if ok else ""}
        except Exception as e:
            out["models"][m["id"]] = {"ok": False, "why": _plain(e)}
    out["unchecked"] = [m["id"] for m in models if m not in picked]
    out["upscale_model"] = upscale_model_id
    out["upscale_ok"] = bool(up is not None and out["models"].get(upscale_model_id, {}).get("ok"))
    if up is None:
        out["why"] = "the Upscale model %r is not one of the local models" % upscale_model_id
        out["kind"] = "config"
    out["ok"] = bool(out["models"]) and all(v["ok"] for v in out["models"].values()) and up is not None
    if out["models"] and all(v["why"] == QUEUE_DOWN for v in out["models"].values()):
        out.update(kind="queue", why="the local model queue is not answering at this site", models={})
        if up is None:
            out["why"] += "; also, the Upscale model %r is not one of the local models" % upscale_model_id
    return out


def model_check(cfg=None, base=BASE, client=None, now=time.time, wait=False):
    pass


    cfg = cfg or load_config(base)
    models = [m for m in (cfg.get("local_models") or []) if isinstance(m, dict) and m.get("id") and m.get("model")]
    up_id = (cfg.get("upscale") or {}).get("model") or "alpha"
    key = json.dumps([[m["id"], m["model"]] for m in models] + [up_id])
    with _MODEL_CHECK_LOCK:
        fresh = (
            _MODEL_CHECK["result"] is not None
            and _MODEL_CHECK["key"] == key


            and now() - _MODEL_CHECK["at"]
            < (MODEL_CHECK_TTL_S if (_MODEL_CHECK["result"] or {}).get("ok") is not False else MODEL_CHECK_BAD_TTL_S)
        )
        if fresh:
            return _MODEL_CHECK["result"]
        if _MODEL_CHECK["running"] and not wait:
            return (
                _MODEL_CHECK["result"] if _MODEL_CHECK["key"] == key and _MODEL_CHECK["result"] else {"pending": True}
            )
        if not wait:
            _MODEL_CHECK["running"] = True
    try:
        client = client or Ollama()
    except BridgeError as e:
        res = {"at": _iso(), "models": {}, "ok": False, "why": str(e), "upscale_model": up_id, "kind": "queue"}
        if not any(m["id"] == up_id for m in models):
            res["why"] += "; also, the Upscale model %r is not one of the local models" % up_id
        with _MODEL_CHECK_LOCK:
            _MODEL_CHECK.update(at=now(), result=res, key=key)
            if not wait:
                _MODEL_CHECK["running"] = False
        return res

    def job():
        try:
            res = _model_check_run(models, client, up_id)
        except Exception as e:
            res = {"at": _iso(), "models": {}, "ok": False, "why": type(e).__name__, "upscale_model": up_id}
        with _MODEL_CHECK_LOCK:
            _MODEL_CHECK.update(at=now(), result=res, key=key)
            if not wait:
                _MODEL_CHECK["running"] = False
        return res

    if wait:
        return job()
    threading.Thread(target=job, daemon=True).start()
    with _MODEL_CHECK_LOCK:
        return _MODEL_CHECK["result"] if _MODEL_CHECK["key"] == key and _MODEL_CHECK["result"] else {"pending": True}


def _lock_busy(path):
    if not os.path.lexists(path):
        return False
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    except OSError:
        return True
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(fd, fcntl.LOCK_UN)
        return False
    except OSError:
        return True
    finally:
        os.close(fd)


def in_night(t):
    (h0, m0), (h1, m1) = NIGHT
    mins = t.hour * 60 + t.minute
    return h0 * 60 + m0 <= mins < h1 * 60 + m1


def work(site, base=BASE, inbox=INBOX, cfg=None, client=None, now=None, train_lock=TRAIN_LOCK, rng=None):
    pass

    cfg = cfg or load_config(base)




    out = {"site": site, "ingest": ingest_inbox(site, base, inbox, cfg, now=now or _now()), "sealed": {}, "skipped": ""}
    t = now or _now()
    if in_night(t):
        out["skipped"] = "Beta training window"
        return out
    if _lock_busy(train_lock):
        out["skipped"] = "Beta train.lock is held"
        return out
    sh = cfg.get("shadow") or {}
    if not sh.get("enabled", True):
        out["skipped"] = "shadow mode is off"
        return out
    client = client or Ollama()
    rng = rng or random.SystemRandom()
    models = {m["id"]: m for m in cfg.get("local_models") or []}
    todo = tasks(base, site)
    for mid in sh.get("models") or []:
        m = models.get(mid)
        if not m:
            continue
        done = 0
        for task in todo:
            if done >= int(sh.get("max_per_run", 40)) or is_sealed(base, site, task["id"], mid):
                continue
            perm = [o["id"] for o in task["options"]]
            rng.shuffle(perm)
            try:
                raw, _ = client.generate(m["model"], blind_prompt(task, perm))
                answer = parse_answer(raw, perm)
            except Exception as error:
                out.setdefault("errors", []).append("%s %s: %s" % (mid, task["id"], type(error).__name__))
                break
            seal(base, site, task, mid, perm, raw, answer)
            done += 1
        out["sealed"][mid] = done
    return out





def score(rows):
    pass
    n = len(rows)
    matches = sum(1 for t, a in rows if a == t["owner_choice"])
    abstain = sum(1 for _, a in rows if a == "ABSTAIN")
    invalid = sum(1 for _, a in rows if a == "INVALID")
    rate = matches / n if n else None
    pe = sum(1.0 / len(t["options"]) for t, _ in rows) / n if n else None
    cc = (rate - pe) / (1 - pe) if n and pe is not None and pe < 1 else None
    return {
        "n": n,
        "matches": matches,
        "abstain": abstain,
        "invalid": invalid,
        "rate": round(rate, 3) if rate is not None else None,
        "chance_corrected": round(cc, 3) if cc is not None and n >= MIN_SCORED else None,
        "enough": n >= MIN_SCORED,
    }


def reveal(site, period, base=BASE, cfg=None, now=None):
    pass
    cfg = cfg or load_config(base)
    days = int((cfg.get("shadow") or {}).get("period_days", 7))
    t = now or _now()
    if site == "prod" and t < period_end(period, days):
        raise BridgeError("the prod period %s ends %s; reveal after that" % (period, _iso(period_end(period, days))))
    rdir = os.path.join(_site_dir(base, site), "revealed")
    if os.path.isfile(os.path.join(rdir, period + ".json")):
        raise BridgeError("period %s is already revealed" % period)
    ptasks = [x for x in tasks(base, site) if x.get("period") == period]
    if not ptasks:
        raise BridgeError("no tasks in period %s" % period)
    models = [m["id"] for m in cfg.get("local_models") or []]
    per_model, rows_out = {}, []
    for x in ptasks:
        answers = {}
        for mid in models:
            rec = _read_json(_sealed_path(base, site, x["id"], mid))
            if rec:
                answers[mid] = rec.get("answer")
        rows_out.append(
            {
                "id": x["id"],
                "type": x["type"],
                "owner_ai": x["owner_ai"],
                "owner_choice": x["owner_choice"],
                "answers": answers,
            }
        )
    for mid in models:
        scored = [(x, r["answers"][mid]) for x, r in zip(ptasks, rows_out) if mid in r["answers"]]
        s = score(scored)
        s["by_type"] = {}
        for ty in sorted({x["type"] for x, _ in scored}):
            s["by_type"][ty] = score([(x, a) for x, a in scored if x["type"] == ty])
        per_model[mid] = s
    doc = {
        "site": site,
        "period": period,
        "revealed_at": _iso(t),
        "counts": site == "prod",
        "per_model": per_model,
        "tasks": rows_out,
        "unsealed": sum(1 for r in rows_out for m in models if m not in r["answers"]),
    }
    _write_json(os.path.join(rdir, period + ".json"), doc)
    if site == "prod":
        _auto_demote(base, doc)
    return doc


def revealed(base, site):
    rdir = os.path.join(_site_dir(base, site), "revealed")
    out = []
    for name in sorted(os.listdir(rdir), reverse=True) if os.path.isdir(rdir) else []:
        if name.endswith(".json"):
            d = _read_json(os.path.join(rdir, name))
            if d:
                out.append({k: d[k] for k in ("site", "period", "revealed_at", "counts", "per_model", "unsealed")})
    return out


def ladder(base=BASE, cfg=None):
    cfg = cfg or load_config(base)
    lad = _read_json(os.path.join(base, "ladder.json"), {}) or {}
    for m in cfg.get("local_models") or []:
        lad.setdefault(m["id"], {"level": 0, "history": []})
    return lad


def _auto_demote(base, doc):
    lad = ladder(base)
    changed = False
    for mid, s in doc["per_model"].items():
        cur = lad.get(mid, {}).get("level", 0)
        if cur > 0 and s["enough"] and s["rate"] is not None and s["rate"] < LADDER_BAR[cur - 1]:
            lad[mid]["level"] = cur - 1
            lad[mid]["history"].append(
                {
                    "at": doc["revealed_at"],
                    "from": cur,
                    "to": cur - 1,
                    "period": doc["period"],
                    "why": "automatic demotion: rate %.2f below %.2f" % (s["rate"], LADDER_BAR[cur - 1]),
                }
            )
            changed = True
    if changed:
        _write_json(os.path.join(base, "ladder.json"), lad)


def eligibility(base=BASE, cfg=None):
    pass
    lad = ladder(base, cfg)
    latest = (revealed(base, "prod") or [None])[0]
    out = {}
    for mid, st in lad.items():
        lv = int(st.get("level", 0))
        s = (latest or {}).get("per_model", {}).get(mid) if latest else None
        nxt = lv + 1 if lv + 1 < len(LADDER) else None
        bar = LADDER_BAR[lv] if nxt is not None else None
        ok = bool(s and s.get("enough") and s.get("rate") is not None and bar is not None and s["rate"] >= bar)
        out[mid] = {
            "level": lv,
            "name": LADDER[lv],
            "next": nxt,
            "next_name": LADDER[nxt] if nxt is not None else "",
            "bar": bar,
            "period": latest["period"] if latest else "",
            "rate": s.get("rate") if s else None,
            "n": s.get("n") if s else 0,
            "eligible": ok,
            "history": st.get("history", [])[-5:],
        }
    return out


def promote(model_id, words, base=BASE, cfg=None):
    pass
    words = str(words or "").strip()
    if len(words) < 2:
        raise BridgeError("a promotion needs Owner's words")
    el = eligibility(base, cfg)
    e = el.get(model_id)
    if not e:
        raise BridgeError("not a local model")
    if not e["eligible"]:
        raise BridgeError(
            "%s is not eligible: needs %s scored prod tasks at %s or better" % (model_id, MIN_SCORED, e["bar"])
        )
    lad = ladder(base, cfg)
    lad[model_id]["level"] = e["next"]
    lad[model_id]["history"].append(
        {
            "at": _iso(),
            "from": e["level"],
            "to": e["next"],
            "period": e["period"],
            "words": words[:300],
            "why": "promotion decided on the admin site",
        }
    )
    _write_json(os.path.join(base, "ladder.json"), lad)
    return {"model": model_id, "level": e["next"], "name": LADDER[e["next"]]}





def shadow_view(base, site, cfg=None, admin=False):
    pass
    cfg = cfg or load_config(base)
    models = [m["id"] for m in cfg.get("local_models") or []]
    ts = tasks(base, site)
    periods = {}
    for x in ts:
        p = periods.setdefault(
            x["period"], {"period": x["period"], "tasks": 0, "by_type": {}, "sealed": {m: 0 for m in models}}
        )
        p["tasks"] += 1
        p["by_type"][x["type"]] = p["by_type"].get(x["type"], 0) + 1
        for m in models:
            if is_sealed(base, site, x["id"], m):
                p["sealed"][m] += 1
    days = int((cfg.get("shadow") or {}).get("period_days", 7))
    done = {r["period"] for r in revealed(base, site)}
    now = _now()
    for p in periods.values():
        end = period_end(p["period"], days)
        p["ends"] = _iso(end)
        p["revealed"] = p["period"] in done
        p["can_reveal"] = admin and not p["revealed"] and (site != "prod" or now >= end)
    recent = [
        {
            "id": x["id"],
            "at": x["at"],
            "type": x["type"],
            "owner_ai": x["owner_ai"],
            "options": len(x["options"]),
            "sealed": [m for m in models if is_sealed(base, site, x["id"], m)],
        }
        for x in ts[-25:]
    ][::-1]
    return {
        "site": site,
        "counts": site == "prod",
        "models": models,
        "periods": sorted(periods.values(), key=lambda p: p["period"], reverse=True),
        "recent": recent,
        "revealed": revealed(base, site) if admin else [],
        "min_scored": MIN_SCORED,
    }


def bridge_view(base=BASE, site="prod", admin=False):
    cfg = load_config(base)
    v = {
        "config": cfg,
        "configured": os.path.isfile(os.path.join(base, "bridge.json")),
        "site": site,
        "ladder_names": LADDER,
        "ladder_bar": LADDER_BAR,
        "task_types": list(TASK_TYPES),
        "send_targets": [] if NEUTRAL else [{"id": t["id"], "label": t["label"]} for t in SEND_TARGETS],
        "neutral": NEUTRAL,
        "shadow": shadow_view(base, site, cfg, admin),
        "upscale": upscale_summary(base),
        "model_check": model_check(cfg, base),
    }
    if admin:
        v["eligibility"] = eligibility(base, cfg)
        v["shadow_by_site"] = {s: shadow_view(base, s, cfg, True) for s in SITES if s != "admin"}
    return v











UPSCALE_INSTRUCTION = (
    "Rewrite the request below as one complete, specific prompt that the owner will paste into {peer_intro}. "
    'Address {peer} directly as "you". Do not name yourself or the local models '
    "({models}), and do not tell {peer} to act as or impersonate a local model. Keep any role the "
    "request itself asks {peer} to take. Keep every fact and constraint; add the context and output "
    "format the request implies; do not answer it. Reply with the prompt only.\n\nRequest:\n"
)


def upscale_instruction(cfg):
    pass
    names, seen = [], set()
    for m in (cfg.get("local_models") or [])[:10]:
        for v in (m.get("label"), m.get("id")):
            v = str(v or "").strip()[:60]
            if v and v.lower() not in seen:
                seen.add(v.lower())
                names.append(v)
    t = send_target(cfg)
    peer = (t or {}).get("short") or ""
    intro, peer = (peer + ", an AI assistant", peer) if peer else ("an AI assistant", "the assistant")
    return (
        UPSCALE_INSTRUCTION.replace("{models}", ", ".join(names) or "none")
        .replace("{peer_intro}", intro)
        .replace("{peer}", peer)
    )


def send_target(cfg=None, base=BASE):
    pass

    cfg = cfg or load_config(base)
    if NEUTRAL:
        return None
    want = (cfg.get("upscale") or {}).get("send_to") or SEND_DEFAULT
    t = next((x for x in SEND_TARGETS if x["id"] == want), SEND_TARGETS[0])
    return dict(t, max_chars=SEND_MAX_CHARS)


def upscale(prompt, site, base=BASE, cfg=None, client=None):
    cfg = cfg or load_config(base)
    up = cfg.get("upscale") or {}
    if not up.get("enabled", True):
        raise BridgeError("upscaling is off on the admin site")
    prompt = str(prompt or "").strip()
    if not 3 <= len(prompt) <= 4000:
        raise BridgeError("prompt is 3 to 4000 characters")
    if LEAKSHAPE_RE.search(prompt):
        raise BridgeError("a prompt must never carry a credential")
    models = {m["id"]: m for m in cfg.get("local_models") or []}
    m = models.get(up.get("model") or "alpha")
    if not m:
        raise BridgeError("the upscale model is not a local model")
    client = client or Ollama()
    instr = upscale_instruction(cfg)
    if isinstance(client, Ollama):
        try:
            text, evals = client.chat(
                m["model"], instr + prompt, num_predict=900, temperature=0.2, timeout=240, job="dashboard-upscale"
            )
        except (OSError, ValueError, http.client.HTTPException) as e:

            raise BridgeError("%s: %s. Try again in a few minutes." % (m.get("label") or m["id"], _plain(e)))
        if not text:
            raise BridgeError("%s returned an empty answer" % (m.get("label") or m["id"]))
    else:
        text, evals = client.generate(m["model"], instr + prompt)
    uid = "u-%s-%s-%s" % (site, _now().strftime("%Y%m%d%H%M%S"), secrets.token_hex(3))
    log_upscale(base, site, m["id"], prompt, text, evals, uid)
    return {
        "id": uid,
        "upscaled": text,
        "raw_tokens": est_tokens(prompt),
        "upscaled_tokens": est_tokens(text),
        "model_tokens": evals,
        "send": send_target(cfg),
        "credential_in_output": bool(LEAKSHAPE_RE.search(text)),
    }


def log_upscale(base, site, model_id, raw, upscaled, model_tokens=0, uid=""):
    pass
    _append(
        os.path.join(base, "upscale.jsonl"),
        {
            "at": _iso(),
            "id": uid,
            "site": site,
            "model": model_id,
            "raw_tokens": est_tokens(raw),
            "upscaled_tokens": est_tokens(upscaled),
            "model_tokens": int(model_tokens or 0),
            "measure": "estimate, 4 characters a token",
        },
    )


def upscale_sent(body, site, base=BASE):
    pass


    if not isinstance(body, dict):
        raise BridgeError("send a JSON object")
    uid = str(body.get("id") or "")
    if not UPSCALE_ID_RE.match(uid):
        raise BridgeError("id is the one the Upscale call returned")
    owner = {r.get("id"): r.get("site") for r in _jsonl(os.path.join(base, "upscale.jsonl"))}
    if owner.get(uid) != site or not uid.startswith("u-%s-" % site):
        raise BridgeError("no upscaled prompt with that id on this site")
    target = str(body.get("target") or "")
    via = str(body.get("via") or "")
    if via not in SEND_VIA:
        raise BridgeError("via is link or copy")
    if (NEUTRAL and target != "none") or (
        target not in [t["id"] for t in SEND_TARGETS] and not (target == "none" and via == "copy")
    ):
        raise BridgeError(
            "target must be one of " + ", ".join(t["id"] for t in SEND_TARGETS) + " (or none, for a copy)"
        )
    edited, chars = body.get("edited"), body.get("chars")
    if not isinstance(edited, bool):
        raise BridgeError("edited is true or false")
    limit = SEND_MAX_CHARS if via == "link" else LOG_MAX_CHARS
    if not isinstance(chars, int) or isinstance(chars, bool) or not 1 <= chars <= limit:
        raise BridgeError("chars is 1 to %d for a %s" % (limit, via))
    if set(body) - {"id", "target", "via", "edited", "chars"}:
        raise BridgeError("only the id, target, via, edited and chars are kept")
    _append(
        os.path.join(base, "upscale-sent.jsonl"),
        {"at": _iso(), "site": site, "id": uid, "target": target, "via": via, "edited": edited, "chars": chars},
    )
    return {"id": uid, "target": target, "via": via}


def upscale_summary(base=BASE, limit=30):
    rows = _jsonl(os.path.join(base, "upscale.jsonl"))
    raw = sum(int(r.get("raw_tokens") or 0) for r in rows)
    ups = sum(int(r.get("upscaled_tokens") or 0) for r in rows)
    sends = {}
    for s in _jsonl(os.path.join(base, "upscale-sent.jsonl")):
        cur = sends.setdefault(s.get("id"), {"via": "copy", "target": "", "edited": False})
        if s.get("via") == "link":
            cur["via"], cur["target"] = "link", s.get("target", "")
        elif not cur["target"]:
            cur["target"] = s.get("target", "")
        cur["edited"] = cur["edited"] or bool(s.get("edited"))
    labels = {t["id"]: t["label"] for t in SEND_TARGETS}
    known = {r.get("id") for r in rows if r.get("id")}
    sent = [v for k, v in sends.items() if k in known and v["via"] == "link"]
    copied = [v for k, v in sends.items() if k in known and v["via"] == "copy"]
    recent = []
    for r in rows[-limit:][::-1]:
        r = dict(r)
        s = sends.get(r.get("id")) if r.get("id") else None
        r["sent"] = (
            (("sent to " + labels.get(s["target"], s["target"])) if s["via"] == "link" else "copied") if s else ""
        )
        r["edited"] = bool(s and s["edited"])
        recent.append(r)
    return {
        "prompts": len(rows),
        "raw_tokens": raw,
        "upscaled_tokens": ups,
        "ratio": round(ups / raw, 2) if raw else None,
        "recent": recent,
        "sent": len(sent),
        "copied": len(copied),
        "edited": sum(1 for v in sent + copied if v["edited"]),
        "send_rate": round(len(sent) / len(known), 2) if known else None,
        "measure": "estimate, 4 characters a token",
    }





def onboarding(path=None):
    path = path or os.path.join(BASE, "onboarding.json")
    st = _read_json(path, {}) or {}
    return {
        "providers": [
            dict(
                p,
                state=(st.get(p["id"]) or {}).get("state", "not started"),
                plan=(st.get(p["id"]) or {}).get("plan", ""),
                at=(st.get(p["id"]) or {}).get("at", ""),
            )
            for p in PROVIDERS
        ],
        "rules": [
            "Sign in on the provider's own page, yourself. Conuco never asks for or keeps a password.",
            "Current plans through the browser or the desktop app. No paid API connectors.",
            "Tokens that a component needs (Notion, GitHub) are typed once in Setup and go straight to the Keychain.",
        ],
    }


def onboarding_save(body, path=None):
    path = path or os.path.join(BASE, "onboarding.json")
    pid, state = str(body.get("provider") or ""), str(body.get("state") or "")
    if pid not in [p["id"] for p in PROVIDERS]:
        raise BridgeError("unknown provider")
    if state not in PROVIDER_STATES:
        raise BridgeError("state must be one of " + ", ".join(PROVIDER_STATES))
    plan = str(body.get("plan") or "").strip()[:40]
    if re.search(r"(?i)(password|token|key|secret)", plan) or set(body) - {"provider", "state", "plan"}:
        raise BridgeError("only the provider, the state and the plan name are kept")
    st = _read_json(path, {}) or {}
    st[pid] = {"state": state, "plan": plan, "at": _iso()}
    _write_json(path, st)
    return {"provider": pid, "state": state}





def self_test():

    _MODEL_CHECK.update(at=time.time(), result={"at": "test", "via": "test", "models": {}, "ok": True})
    global NEUTRAL
    neutral_in, NEUTRAL = NEUTRAL, False
    try:
        return _self_test()
    finally:
        NEUTRAL = neutral_in


def _self_test():
    global NEUTRAL
    results = []

    def check(name, cond):
        results.append((name, bool(cond)))
        print(("PASS " if cond else "FAIL ") + name)

    tmp = tempfile.mkdtemp(prefix="conuco-bridge-")
    try:
        base, inbox = os.path.join(tmp, "bridge"), os.path.join(tmp, "inbox")
        cfg = default_config()
        check("t01 default settings validate", validate_config(cfg) is cfg)
        bad = json.loads(json.dumps(cfg))
        bad["connections"][0]["api_key"] = secrets.token_hex(4)
        try:
            validate_config(bad)
            check("t02 settings with a credential field are refused", False)
        except BridgeError:
            check("t02 settings with a credential field are refused", True)
        save_config(cfg, base)
        check(
            "t03 settings are kept owner-only",
            oct(os.stat(os.path.join(base, "bridge.json")).st_mode & 0o777) == "0o600"
            and oct(os.stat(base).st_mode & 0o777) == "0o700",
        )
        body = {
            "type": "option",
            "owner_ai": "Claude",
            "context": "Which fix should go in first for the share?",
            "options": ["Remount", "Reboot", "Ask Sam"],
            "owner_choice": "A",
            "owner_words": "Fix what you can",
        }
        t0 = datetime.datetime(2026, 11, 10, 12, 0, tzinfo=_now().tzinfo)
        r = add_task(body, "prod", base, cfg, t=t0)
        check("t04 a task gets an id and a weekly period", r["period"] == "2026-W46")
        for bad_body in (
            {**body, "owner_choice": "D"},
            {**body, "options": ["one"]},
            {**body, "context": "ghp_" + "a" * 36 + " leaked"},
            {**body, "type": "chat"},
        ):
            try:
                make_task(bad_body, "prod", cfg)
                check("t05 malformed task refused", False)
                break
            except BridgeError:
                pass
        else:
            check("t05 malformed tasks are refused (choice, options, credential, type)", True)
        task = tasks(base, "prod")[0]
        prompt = blind_prompt(task, ["C", "A", "B"])
        check(
            "t06 the blind copy carries the context and options but never the owner's choice or words",
            "Remount" in prompt
            and "owner" not in prompt.lower()
            and "Fix what you can" not in prompt
            and "A. Ask Sam" in prompt,
        )
        check(
            "t07 the answer letter maps back through the shuffle; abstain and junk stay apart",
            parse_answer("B.", ["C", "A", "B"]) == "A"
            and parse_answer("ABSTAIN", ["A", "B"]) == "ABSTAIN"
            and parse_answer("I think", ["A", "B"]) == "INVALID"
            and parse_answer("<think>x</think> C", ["B", "C", "A"]) == "A",
        )

        class FakeModel:
            def __init__(self, answers):
                self.answers, self.calls = answers, []

            def generate(self, model, prompt, timeout=180):
                self.calls.append(model)
                return self.answers(prompt), 1

        def answer_owner(prompt):
            for line in prompt.splitlines():
                if line.endswith("Remount"):
                    return line[0]
            return "ABSTAIN"

        os.makedirs(os.path.join(inbox, "prod"))
        with open(os.path.join(inbox, "prod", "d1.json"), "w") as f:
            json.dump(dict(body, context="Second decision about the same share"), f)
        with open(os.path.join(inbox, "prod", "bad.json"), "w") as f:
            f.write("{not json")
        fm = FakeModel(answer_owner)
        day = datetime.datetime(2026, 11, 10, 14, 0, tzinfo=_now().tzinfo)
        w = work("prod", base, inbox, cfg, fm, now=day, train_lock=os.path.join(tmp, "none.lock"), rng=random.Random(7))
        check(
            "t08 the worker takes the inbox (bad files rejected with a reason) and seals one answer per model",
            w["ingest"] == {"added": 1, "rejected": 1}
            and w["sealed"] == {"alpha": 2, "beta": 2}
            and os.path.isfile(os.path.join(inbox, "prod", "rejected", "bad.json.why")),
        )
        check(
            "t09 one model at a time: every Alpha call before any Beta call",
            fm.calls == ["alpha:latest"] * 2 + ["beta:latest"] * 2,
        )
        sealed = _read_json(_sealed_path(base, "prod", task["id"], "alpha"))
        check(
            "t10 sealed answers are owner-only files with the shuffle kept",
            oct(os.stat(_sealed_path(base, "prod", task["id"], "alpha")).st_mode & 0o777) == "0o600"
            and sealed["answer"] == "A"
            and sorted(sealed["perm"]) == ["A", "B", "C"],
        )
        w2 = work("prod", base, inbox, cfg, fm, now=day, train_lock=os.path.join(tmp, "none.lock"))
        check("t11 a sealed task is never asked twice", w2["sealed"] == {"alpha": 0, "beta": 0})
        night = datetime.datetime(2026, 11, 10, 2, 0, tzinfo=_now().tzinfo)
        check(
            "t12 no shadow work in the Beta training window",
            work("prod", base, inbox, cfg, fm, now=night)["skipped"] == "Beta training window",
        )
        lockp = os.path.join(tmp, "train.lock")
        held = open(lockp, "w")
        fcntl.flock(held, fcntl.LOCK_EX)
        check(
            "t13 no shadow work while Beta holds train.lock",
            work("prod", base, inbox, cfg, fm, now=day, train_lock=lockp)["skipped"] == "Beta train.lock is held",
        )
        held.close()
        view = shadow_view(base, "prod", cfg, admin=False)
        check(
            "t14 the prod view shows counts and never an answer",
            view["periods"][0]["sealed"] == {"alpha": 2, "beta": 2}
            and "answer" not in json.dumps(view)
            and "Remount" not in json.dumps(view),
        )
        try:
            reveal("prod", "2026-W46", base, cfg, now=day)
            check("t15 a prod period cannot be revealed before it ends", False)
        except BridgeError:
            check("t15 a prod period cannot be revealed before it ends", True)
        after = datetime.datetime(2026, 11, 17, 9, 0, tzinfo=_now().tzinfo)
        doc = reveal("prod", "2026-W46", base, cfg, now=after)
        b = doc["per_model"]["alpha"]
        check(
            "t16 reveal scores each model: match rate, abstain apart, no chance-corrected figure under 30 tasks",
            b["n"] == 2 and b["rate"] == 1.0 and b["chance_corrected"] is None and not b["enough"],
        )
        rows = [({"owner_choice": "A", "options": [1, 2, 3, 4]}, "A")] * 24 + [
            ({"owner_choice": "A", "options": [1, 2, 3, 4]}, "B")
        ] * 6
        s = score(rows)
        check(
            "t17 chance-corrected agreement uses 1/k chance per task",
            s["rate"] == 0.8 and s["chance_corrected"] == 0.733,
        )

        rdoc = {
            "site": "prod",
            "period": "2026-W47",
            "revealed_at": _iso(after),
            "counts": True,
            "unsealed": 0,
            "per_model": {"alpha": dict(score(rows), by_type={}), "beta": dict(score(rows[:10]), by_type={})},
        }
        _write_json(os.path.join(base, "shadow", "prod", "revealed", "2026-W47.json"), dict(rdoc, tasks=[]))
        el = eligibility(base, cfg)
        check(
            "t18 eligible only with 30 scored prod tasks over the bar",
            el["alpha"]["eligible"] and not el["beta"]["eligible"] and el["alpha"]["next_name"] == "Naboria",
        )
        try:
            promote("alpha", "", base, cfg)
            check("t19 a promotion needs Owner's words", False)
        except BridgeError:
            check("t19 a promotion needs Owner's words", True)
        p = promote("alpha", "Promote Alpha", base, cfg)
        check(
            "t20 a promotion moves one rung and keeps the words",
            p["level"] == 1 and ladder(base)["alpha"]["history"][-1]["words"] == "Promote Alpha",
        )
        low = [({"owner_choice": "A", "options": [1, 2]}, "B")] * 30
        _auto_demote(base, {"revealed_at": _iso(after), "period": "2026-W48", "per_model": {"alpha": score(low)}})
        check("t21 a revealed prod period under the bar demotes automatically", ladder(base)["alpha"]["level"] == 0)
        add_task(body, "dev", base, cfg)
        dv = reveal("dev", period_of(_now()), base, cfg)
        check("t22 dev periods can be revealed any time and never count", dv["counts"] is False)
        seen = []
        um = FakeModel(
            lambda p: seen.append(p) or "Please check the share mount and remount it with the saved account."
        )
        u = upscale("fix the share", "prod", base, cfg, um)
        us = upscale_summary(base)
        check(
            "t23 an upscaled prompt logs raw and upscaled token counts, never the text",
            u["raw_tokens"] == 4
            and us["prompts"] == 1
            and us["upscaled_tokens"] > us["raw_tokens"]
            and "share" not in json.dumps(us["recent"]),
        )
        st0 = send_target(cfg)
        check(
            "t26 the default send target is a new chat in the Claude app, prefilled and never sent",
            st0["id"] == "claude-chat"
            and st0["base"] == "claude://claude.ai/new?q="
            and st0["max_chars"] < 14000
            and u["send"]["id"] == "claude-chat",
        )
        check(
            "t35 the upscale instruction writes to Claude as you, rules out naming or impersonating a local model and keeps a requested role",
            len(seen) == 1
            and "paste into Claude" in seen[0]
            and 'as "you"' in seen[0]
            and "(Alpha, Beta)" in seen[0]
            and "impersonate a local model" in seen[0]
            and "Keep any role the request itself asks" in seen[0]
            and "role-play" not in seen[0]
            and seen[0].endswith("Request:\nfix the share")
            and "{models}" not in seen[0],
        )
        two = {
            "local_models": [
                {"id": "local-writer", "label": "Writer", "model": "w:latest"},
                {"id": "alpha", "label": "Alpha", "model": "alpha:latest"},
            ]
        }
        check(
            "t36 the instruction names each local model's label and id once (ChatGPT review F10)",
            "(Writer, local-writer, Alpha)" in upscale_instruction(two),
        )
        check(
            "t27 each upscaled prompt gets an id that the log keeps",
            UPSCALE_ID_RE.match(u["id"]) and _jsonl(os.path.join(base, "upscale.jsonl"))[-1]["id"] == u["id"],
        )
        try:
            upscale("use ghp_" + "b" * 36 + " to push", "prod", base, cfg, um)
            check("t28 a prompt carrying a credential is refused before the model sees it", False)
        except BridgeError:
            check("t28 a prompt carrying a credential is refused before the model sees it", len(um.calls) == 1)
        upscale_sent(
            {"id": u["id"], "target": "claude-chat", "via": "copy", "edited": False, "chars": 70}, "prod", base
        )
        upscale_sent({"id": u["id"], "target": "claude-chat", "via": "link", "edited": True, "chars": 82}, "prod", base)
        upscale_sent(
            {"id": u["id"], "target": "claude-chat", "via": "link", "edited": False, "chars": 70}, "prod", base
        )
        us2 = upscale_summary(base)
        sent_log = open(os.path.join(base, "upscale-sent.jsonl")).read()
        check(
            "t29 a send is counted once per prompt (opened beats copied, edited once is edited), never with its text",
            us2["sent"] == 1
            and us2["copied"] == 0
            and us2["edited"] == 1
            and us2["send_rate"] == 1.0
            and us2["recent"][0]["sent"] == "sent to Claude app, new chat"
            and "remount" not in sent_log.lower(),
        )
        bad_sends = (
            {"id": "u-prod-20261114000000-abcdef", "target": "claude-chat", "via": "link", "edited": False, "chars": 5},
            {"id": u["id"], "target": "chatgpt", "via": "link", "edited": False, "chars": 5},
            {"id": u["id"], "target": "claude-chat", "via": "email", "edited": False, "chars": 5},
            {"id": u["id"], "target": "claude-chat", "via": "link", "edited": "no", "chars": 5},
            {"id": u["id"], "target": "claude-chat", "via": "link", "edited": False, "chars": 20000},
            {"id": u["id"], "target": "claude-chat", "via": "copy", "edited": False, "chars": 300000},
            {"id": u["id"], "target": "claude-chat", "via": "link", "edited": False, "chars": 5, "text": "x"},
        )
        refused = 0
        for bs in bad_sends:
            try:
                upscale_sent(bs, "prod", base)
            except BridgeError:
                refused += 1
        check(
            "t30 a send with an unknown id, target or field, no edited flag, or a length over its limit, is refused",
            refused == len(bad_sends),
        )
        try:
            upscale_sent(
                {"id": u["id"], "target": "claude-chat", "via": "link", "edited": False, "chars": 5}, "dev", base
            )
            check("t34 a prod upscale id is refused when logged from another site (ChatGPT review F8)", False)
        except BridgeError:
            check("t34 a prod upscale id is refused when logged from another site (ChatGPT review F8)", True)
        upscale_sent(
            {"id": u["id"], "target": "claude-chat", "via": "copy", "edited": True, "chars": 18000}, "prod", base
        )
        check(
            "t33 a copy keeps its real length past the link limit (ChatGPT review F3)",
            _jsonl(os.path.join(base, "upscale-sent.jsonl"))[-1]["chars"] == 18000,
        )
        badt = json.loads(json.dumps(cfg))
        badt["upscale"]["send_to"] = "somewhere"
        try:
            validate_config(badt)
            check("t31 settings with an unknown send target are refused", False)
        except BridgeError:
            check("t31 settings with an unknown send target are refused", True)
        old = json.loads(json.dumps(cfg))
        del old["upscale"]["send_to"]
        check(
            "t32 settings saved before 1.1.0 (no send_to) still validate and default to the Claude app chat",
            validate_config(old) is old and send_target(old)["id"] == "claude-chat",
        )
        op = os.path.join(base, "onboarding.json")
        onboarding_save({"provider": "chatgpt", "state": "signed in", "plan": "Plus"}, op)
        ob = {p["id"]: p for p in onboarding(op)["providers"]}
        check(
            "t24 the sign-in checklist keeps the state and plan only",
            ob["chatgpt"]["state"] == "signed in" and ob["gemini"]["state"] == "not started",
        )
        try:
            onboarding_save({"provider": "chatgpt", "state": "signed in", "password": secrets.token_hex(4)}, op)
            check("t25 the checklist refuses anything that is not state or plan", False)
        except BridgeError:
            check("t25 the checklist refuses anything that is not state or plan", True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    was = NEUTRAL
    try:
        NEUTRAL = True
        nc = default_config()
        ni = upscale_instruction(nc)
        check(
            "t40 adopter edition: no send target, peer or local model is assumed, and the instruction names no assistant",
            send_target(nc) is None
            and nc["connections"] == []
            and nc["local_models"] == []
            and "Claude" not in ni
            and "the assistant" in ni
            and "{peer" not in ni
            and validate_config(dict(nc, upscale={"enabled": True, "model": "", "send_to": ""})) is not None,
        )
        picked = dict(nc, upscale={"enabled": True, "model": "", "send_to": "claude-web"})
        try:
            validate_config(picked)
            refused = False
        except BridgeError:
            refused = True
        oldb = tempfile.mkdtemp()
        with open(os.path.join(oldb, "bridge.json"), "w", encoding="utf-8") as f:
            json.dump(dict(nc, upscale={"enabled": True, "model": "", "send_to": "claude-chat"}), f)
        back = load_config(oldb)
        back["upscale"]["enabled"] = False
        check(
            "t43 adopter edition: settings saved with a destination by an earlier build still round-trip without it",
            "send_to" not in back["upscale"] and validate_config(back) is back,
        )
        shutil.rmtree(oldb, ignore_errors=True)
        check(
            "t41 adopter edition: no provider is offered or accepted as a destination; Copy works with any app",
            refused
            and send_target(picked) is None
            and bridge_view(tempfile.mkdtemp())["send_targets"] == []
            and "Claude" not in upscale_instruction(picked),
        )
    finally:
        NEUTRAL = was
    check(
        "t42 owner edition: the instruction still addresses Claude, word for word as before",
        upscale_instruction(default_config()).startswith(
            "Rewrite the request below as one complete, specific prompt that "
            "the owner will paste into Claude, an AI assistant. Address Claude directly"
        ),
    )

    import http.server
    import threading

    seen = []

    class Q(http.server.BaseHTTPRequestHandler):
        def log_message(self, *x):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)))
            seen.append((self.path, body.get("model"), body.get("messages", [{}])[0].get("role")))
            if body.get("model") == "weird:latest":
                out, code = {"message": {"role": "assistant", "content": {"x": 1}}, "eval_count": {"n": 1}}, 200
            elif body.get("model") == "down:latest":
                out, code = (
                    {"error": "llm-queue: alpha is offline on this machine and its remote did not answer (timeout)"},
                    503,
                )
            else:
                said = "OK." if "single word OK" in body["messages"][0]["content"] else "OK upscaled"
                out, code = {"message": {"role": "assistant", "content": said}, "eval_count": 3}, 200
            data = json.dumps(out).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    srv = http.server.HTTPServer(("127.0.0.1", 0), Q)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    qc = Ollama("http://127.0.0.1:%d" % srv.server_port)
    tmpq = tempfile.mkdtemp()
    cfg_ok = dict(default_config(), local_models=[{"id": "alpha", "label": "Alpha", "model": "alpha:latest"}])
    cfg_down = dict(default_config(), local_models=[{"id": "alpha", "label": "Alpha", "model": "down:latest"}])
    out = upscale("plan my week", "dev", tmpq, cfg_ok, qc)
    check(
        "t44 upscale asks the queue's /api/chat (not Ollama /api/generate) and returns the text",
        out["upscaled"] == "OK upscaled" and seen[-1] == ("/api/chat", "alpha:latest", "user"),
    )
    try:
        upscale("plan my week", "dev", tmpq, cfg_down, qc)
        msg = ""
    except BridgeError as e:
        msg = str(e)
    check(
        "t45 a queue refusal reaches the owner with its reason, not a bare HTTP error",
        msg.startswith("Alpha: the machine that runs it did not answer") and "llm-queue" not in msg,
    )
    _MODEL_CHECK.update(at=0.0, result=None, key=None, running=False)
    two = dict(
        default_config(),
        local_models=cfg_ok["local_models"] + [{"id": "beta", "label": "Beta", "model": "down:latest"}],
    )
    mc = model_check(two, tmpq, qc, wait=True)
    check(
        "t46 the model check names each local model and fails when one does not answer",
        mc["models"]["alpha"]["ok"]
        and not mc["models"]["beta"]["ok"]
        and not mc["ok"]
        and mc["models"]["beta"]["why"] == "the machine that runs it did not answer",
    )
    check("t46b the Upscale model's own result is reported", mc["upscale_model"] == "alpha" and mc["upscale_ok"])
    odd = _model_check_run(
        [{"id": "x", "model": "odd:latest"}], type("C", (), {"chat": lambda *a, **k: ("Sure, OK", 1)})(), "x"
    )
    empty = _model_check_run(
        [{"id": "x", "model": "e:latest"}], type("C", (), {"chat": lambda *a, **k: ("", 1)})(), "x"
    )
    check(
        "t46e any reply means the model answers (an odd reply is noted); an empty reply does not",
        odd["upscale_ok"] and odd["models"]["x"]["note"] and not empty["upscale_ok"],
    )
    many = dict(
        default_config(),
        local_models=[{"id": "m%d" % i, "label": "M", "model": "ok%d:latest" % i} for i in range(12)]
        + [{"id": "alpha", "label": "Alpha", "model": "down:latest"}],
    )
    mm = model_check(many, tmpq, qc, wait=True)
    check(
        "t46c every model is checked (13 here, none unchecked), and an Upscale model failure means Upscale fails",
        len(mm["models"]) == 13 and not mm["unchecked"] and "alpha" in mm["models"] and not mm["upscale_ok"],
    )
    gone = dict(default_config(), local_models=[{"id": "beta", "label": "Beta", "model": "ok:latest"}])
    mg = model_check(gone, tmpq, qc, wait=True)
    check(
        "t46d a missing Upscale model is reported, never 'still works'",
        not mg["upscale_ok"] and "not one of" in mg["why"],
    )
    mc = model_check(two, tmpq, qc, wait=True)
    n = len(seen)
    check(
        "t47 the model check is cached for its configuration (no calls inside the TTL)",
        model_check(two, tmpq, qc) is mc and len(seen) == n,
    )
    _MODEL_CHECK.update(at=0.0, result=None, key=None, running=False)
    t0 = time.time()
    first = model_check(two, tmpq, qc)
    deadline = time.time() + 10
    while _MODEL_CHECK["running"] and time.time() < deadline:
        time.sleep(0.05)
    check(
        "t48 a page view never waits: the first view says pending and one background refresh fills the cache",
        first == {"pending": True} and time.time() - t0 < 10 and (_MODEL_CHECK["result"] or {}).get("models"),
    )
    bad = []
    for u in (
        "http://example.com:11436",
        "https://127.0.0.1:11436",
        "http://u:p@127.0.0.1:11436",
        "http://127.0.0.1:11436/x",
    ):
        try:
            Ollama(u)
            bad.append(u)
        except BridgeError:
            pass
    for u in ("http://127.0.0.1:99999", "http://[::1", "http://127.0.0.1:abc"):
        try:
            Ollama(u)
            bad.append(u)
        except BridgeError:
            pass
    check(
        "t49 the queue address must be http on this Mac (no other host, no credentials, no path, no bad URL)",
        not bad and Ollama("http://host.docker.test:11436").url == "http://host.docker.test:11436",
    )
    cfg_weird = dict(default_config(), local_models=[{"id": "alpha", "label": "Alpha", "model": "weird:latest"}])
    try:
        upscale("plan my week", "dev", tmpq, cfg_weird, qc)
        msg = ""
    except BridgeError as e:
        msg = str(e)
    check(
        "t50 an answer that is not text (or a bad token count) is a clear refusal, never a crash or a fake success",
        msg.startswith("Alpha: its answer was not in the expected form"),
    )
    try:
        upscale("plan my week", "dev", tmpq, cfg_ok, Ollama("http://127.0.0.1:1"))
        msg = ""
    except BridgeError as e:
        msg = str(e)
    check(
        "t51 a refused connection is one plain sentence naming the model (no raw error text)",
        msg == "Alpha: %s. Try again in a few minutes." % QUEUE_DOWN,
    )
    dns = _model_check_run(cfg_ok["local_models"], Ollama("http://host.docker.test:1"), "alpha")
    check(
        "t51b an unreachable queue host (refused or not resolving) is reported once as the queue, not per model",
        _plain(urllib.error.URLError(OSError(8, "nodename nor servname provided"))) == QUEUE_DOWN
        and dns["kind"] == "queue"
        and not dns["models"],
    )
    dq = _model_check_run(cfg_ok["local_models"], Ollama("http://127.0.0.1:1"), "alpha")
    check(
        "t52 a queue that refuses connections is one 'queue not answering' line, not a list of models",
        dq["kind"] == "queue" and "not answering" in dq["why"] and not dq["models"],
    )
    dq2 = _model_check_run(cfg_ok["local_models"], Ollama("http://127.0.0.1:1"), "missing")
    check("t53 a down queue still names a missing Upscale model", dq2["kind"] == "queue" and "not one of" in dq2["why"])
    srv.shutdown()
    _MODEL_CHECK.update(at=time.time(), result={"at": "test", "via": "test", "models": {}, "ok": True})
    passed = sum(1 for _, ok in results if ok)
    print("ai_bridge self-test: %d of %d passed" % (passed, len(results)))
    return 0 if passed == len(results) else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Conuco AI bridge")
    ap.add_argument("cmd", nargs="?", choices=("work",))
    ap.add_argument("--site", choices=SITES, default="prod")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.cmd == "work":
        sites = [a.site] if a.site != "admin" else []
        for s in sites:
            print(json.dumps(work(s)))
        return 0
    ap.print_help()
    return 64


if __name__ == "__main__":
    sys.exit(main())
