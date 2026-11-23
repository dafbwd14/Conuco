#!/usr/bin/env python3
pass












import argparse
import csv
import concurrent.futures
import datetime
import errno
import fcntl
import hashlib
import inspect
import io
import ipaddress
import glob
import json
import logging
import logging.handlers
import math
import os
import plistlib
import re
import random
import shutil
import socket
import ssl
import secrets
import stat
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse, unquote

VERSION = "1.40.3"
RELEASE_NAME = "Conuco v1"
HERE = os.path.dirname(os.path.abspath(__file__))
CFG = {


    "host": os.environ.get("CONUCO_BIND") or "127.0.0.1",
    "port": 8770,
    "nas": "/mnt/BrainDrive",
    "db": "/mnt/DataDrive",
    "investments": "/mnt/DataDrive/investments",
    "quotes": True,
    "release": os.path.expanduser("~/conuco-code/release-repo"),
    "farm": os.path.expanduser("~/conuco-code/tools-repo"),
    "beta": os.path.expanduser("~/conuco/beta"),
    "brain": os.path.expanduser("~/brain-git"),
    "console": "http://127.0.0.1:8765",
    "agents": os.path.expanduser("~/Library/LaunchAgents"),
    "ollama": os.environ.get("CONUCO_OLLAMA_URL") or "http://127.0.0.1:11434",
    "layout": "owner",
    "hardware": os.path.join(HERE, "data", "hardware.json"),
    "site_dir": os.path.expanduser("~/.conuco/site"),

    "runner": os.path.expanduser("~/.conuco/runner"),
    "sites_base": os.path.expanduser("~/Library/Application Support/conuco-dashboard"),
    "bridge": os.path.expanduser("~/.conuco/bridge"),
    "bridge_inbox": os.path.expanduser("~/conuco/bridge/inbox"),
    "brand": os.path.expanduser("~/.conuco/brand.json"),
    "subscription": os.path.expanduser("~/.conuco/subscription.json"),

    "core": os.path.expanduser("~/.conuco/core"),

    "kill": os.path.expanduser("~/.conuco/runner/KILL.json"),

    "outage_feed": os.path.expanduser("~/conuco/health/outage-recovery/latest.json"),

    "request_log": os.environ.get("CONUCO_REQUEST_LOG"),

    "nas_server": (os.environ.get("CONUCO_NAS_SERVER") or "").strip().lower(),
}









def _overlay_dir():
    pass

    raw = os.environ.get("CONUCO_OVERLAY") or ""
    if not raw:
        return ""
    path = os.path.realpath(os.path.expanduser(raw))
    if not os.path.isdir(path):
        raise SystemExit("CONUCO_OVERLAY is not a folder: %s" % raw)
    for top, dirs, files in os.walk(path):
        for name in dirs + files:
            if os.path.islink(os.path.join(top, name)):
                raise SystemExit("CONUCO_OVERLAY holds a symbolic link, refused: %s" % os.path.join(top, name))
    return path


def _local_models():
    raw = os.environ.get("CONUCO_LOCAL_MODELS")
    if raw in (None, "", "1"):
        return True
    if raw == "0":
        return False
    raise SystemExit("CONUCO_LOCAL_MODELS must be 0 or 1, not %r" % raw)


def _inside(path, root):
    pass
    real, base = os.path.realpath(path), os.path.realpath(root)
    return real.startswith(base + os.sep)


def _overlay_exact(path):
    pass

    norm = os.path.normpath(path)
    return bool(OVERLAY) and norm.startswith(OVERLAY + os.sep) and os.path.realpath(norm) == norm


def _edition():
    pass
    for name in ("EDITION", "EDITION.txt"):
        try:
            with open(os.path.join(HERE, name), encoding="utf-8") as f:
                word = f.read().strip()
            break
        except OSError:
            continue
    else:
        return "owner"
    if word not in ("owner", "tester"):
        raise SystemExit("EDITION must say owner or tester, not %r" % word[:20])
    return word


EDITION = _edition()
if EDITION == "tester":


    CFG["nas"] = os.path.expanduser("~/.conuco/data/brain")
    CFG["db"] = os.path.expanduser("~/.conuco/data/db")
    CFG["investments"] = os.path.join(CFG["db"], "investments")
    CFG["layout"] = "starter"
    CFG["quotes"] = os.environ.get("CONUCO_QUOTES") == "1"
    os.environ.setdefault("CONUCO_LOCAL_MODELS", "0")

if os.environ.get("CONUCO_BRAIN_SHARE"):
    CFG["nas"] = os.path.expanduser(os.environ["CONUCO_BRAIN_SHARE"])
if os.environ.get("CONUCO_DB_SHARE"):
    CFG["db"] = os.path.expanduser(os.environ["CONUCO_DB_SHARE"])
    CFG["investments"] = os.path.join(CFG["db"], "investments")
OVERLAY = _overlay_dir()
OVERLAY_STATIC = frozenset(("tokens.css", "favicon.svg", "logo-mark.svg", "logo-tree.svg", "logo-trunk.svg",
                            "logo-trunk-noring.svg"))
LOCAL_MODELS = _local_models()
LOCAL_MODEL_DATA = frozenset(("console", "ollama", "training", "bridge", "handoffs", "upscale"))
LOCAL_MODEL_WIDGETS = frozenset(("conuco-console", "ai-bridge", "handoffs", "shadow-scores", "upscale-usage",
                                 "training"))
LOCAL_MODEL_WRITES = frozenset(("/api/bridge/save", "/api/bridge/task", "/api/bridge/upscale",
                                "/api/bridge/upscale-sent", "/api/shadow/reveal", "/api/shadow/promote"))
LOCAL_MODEL_LAUNCH = frozenset(("alpha", "beta"))
LOCAL_MODEL_PAGES = frozenset(("console", "handoffs", "bridge"))
if os.environ.get("CONUCO_LAYOUT"):
    if not re.fullmatch(r"[a-z0-9-]{1,40}", os.environ["CONUCO_LAYOUT"]):
        raise SystemExit("CONUCO_LAYOUT must be 1 to 40 of a-z, 0-9 and -")
    CFG["layout"] = os.environ["CONUCO_LAYOUT"]
if OVERLAY:
    for _key in ("hardware", "brand"):
        if os.path.isfile(os.path.join(OVERLAY, _key + ".json")):
            CFG[_key] = os.path.join(OVERLAY, _key + ".json")





LAN = {
    "port": int(os.environ.get("CONUCO_DASHBOARD_LAN_PORT") or 8771),
    "clients": [c.strip() for c in (os.environ.get("CONUCO_DASHBOARD_LAN_CLIENTS") or "").split(",") if c.strip()],
    "hosts": [h.strip().lower() for h in (os.environ.get("CONUCO_DASHBOARD_LAN_HOSTS") or "").split(",") if h.strip()],
    "cert": os.environ.get("CONUCO_DASHBOARD_TLS_CERT") or "",
    "key": os.environ.get("CONUCO_DASHBOARD_TLS_KEY") or "",
}
LOCAL_CLIENTS = {"127.0.0.1", "::1"} | {a.strip() for a in (os.environ.get("CONUCO_LOCAL_CLIENTS") or "").split(",") if a.strip()}


def local_client(ip):
    pass
    return ip in LOCAL_CLIENTS


LAN_BLOCKED_DATA = {"holdings", "console", "intake", "sites", "deployments", "bridge", "handoffs", "upscale",
                    "onboarding", "infra", "core_intake", "guardrails", "updates", "branding", "roles", "killswitch"}




GRAFANA = {
    "url": "http://127.0.0.1:3300",
    "prom": "http://127.0.0.1:9390",
    "lan_port": int(os.environ.get("CONUCO_DASHBOARD_GRAFANA_LAN_PORT") or 8772),
    "uid": "conuco-shop",
}

GRAFANA_PANELS = [
    {"id": 1, "title": "CPU busy (container VM)", "w": 6}, {"id": 2, "title": "Memory used (container VM)", "w": 6},
    {"id": 3, "title": "Disk used (container VM)", "w": 6}, {"id": 4, "title": "Network (container VM)", "w": 6},
    {"id": 5, "title": "Container CPU", "w": 6}, {"id": 6, "title": "Container memory", "w": 6},
]

GRAFANA_FARM = {"uid": "conuco-ops", "range": "now-7d"}
GRAFANA_FARM_PANELS = [
    {"id": 1, "title": "Usage: weekly burn by service", "w": 6}, {"id": 2, "title": "Usage: local share and plan use", "w": 6},
    {"id": 3, "title": "Scores: pass rate by bot (30 days)", "w": 6}, {"id": 4, "title": "Stall time: open cards", "w": 6},
    {"id": 5, "title": "Pipe health: jobs and probes", "w": 6}, {"id": 6, "title": "Brain telemetry", "w": 6},
]

METRICS_HOSTS = ("127.0.0.1", "localhost", "host.docker.test", "host.lima.test", "192.0.2.2")
GRAFANA_POST = re.compile(r"^/api/ds/query$")
GRAFANA_MAX_BODY = 256 * 1024
GRAFANA_MAX_REPLY = 16 * 1024 * 1024
GRAFANA_DEADLINE = 45

GRAFANA_FWD = ("Accept", "Accept-Encoding", "Accept-Language", "Content-Type", "If-None-Match", "If-Modified-Since")
GRAFANA_DS_UID = "conuco-prom"
GRAFANA_BOARDS = "conuco-shop|conuco-ops"


GRAFANA_GET_OK = re.compile(
    r"^/(?:d-solo|d)/(?:%s)/[a-z]{1,20}$"
    r"|^/public/[A-Za-z0-9_.@+~/-]{1,300}$"
    r"|^/favicon\.ico$"
    r"|^/api/(?:health|frontend/settings|user|user/orgs|user/preferences|annotations|dashboards/uid/(?:%s)"
    r"|plugins/[a-z0-9-]{1,60}/settings|live/[a-z]{1,20})$"
    r"|^/apis/dashboard\.grafana\.app/v[0-9a-z]{1,12}/namespaces/[a-z0-9-]{1,40}/dashboards/(?:%s)(?:/dto)?$"
    % (GRAFANA_BOARDS, GRAFANA_BOARDS, GRAFANA_BOARDS))
GRAFANA_ANNOT_KEYS = {"dashboardUID", "from", "to", "limit", "matchAny", "type"}


def grafana_get_query_ok(path, query):
    pass
    if path != "/api/annotations":
        return len(query) <= 600
    try:
        qs = parse_qs(query, strict_parsing=True, max_num_fields=8) if query else {}
    except ValueError:
        return False
    if set(qs) - GRAFANA_ANNOT_KEYS or any(len(v) != 1 for v in qs.values()):
        return False
    if qs.get("dashboardUID", [""])[0] not in GRAFANA_BOARDS.split("|"):
        return False
    if not all(re.fullmatch(r"[0-9]{1,16}", qs[k][0]) for k in ("from", "to", "limit") if k in qs) \
            or int(qs.get("limit", ["100"])[0]) > 200:
        return False
    if ("from" in qs) != ("to" in qs) or ("from" in qs and not 0 < int(qs["to"][0]) - int(qs["from"][0]) <= GRAFANA_MAX_RANGE_MS):
        return False
    return qs.get("matchAny", ["false"])[0] in ("true", "false") and qs.get("type", ["annotation"])[0] in ("annotation", "alert")


GRAFANA_LOC_OK = re.compile(r"/(?!/)[A-Za-z0-9_.~/?=&%+,:@-]{0,400}")
GRAFANA_MAX_QUERIES = 8
GRAFANA_MAX_POINTS = 5000
GRAFANA_MAX_RANGE_MS = 32 * 86400 * 1000
GRAFANA_SLOTS = threading.BoundedSemaphore(12)
GRAFANA_PER_CLIENT = 8
GRAFANA_MAX_CONNS = 48
GRAFANA_MAX_CONNS_PER_CLIENT = 8
GRAFANA_CONN_REQUESTS = 200
GRAFANA_CONN_SECONDS = 180
_GRAFANA_BUSY, _GRAFANA_BUSY_LOCK = {}, threading.Lock()


class GrafanaServer(ThreadingHTTPServer):
    pass


    daemon_threads = True

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._open, self._open_lock = {}, threading.Lock()

    def verify_request(self, request, client_address):
        who = client_address[0]
        with self._open_lock:
            if len(self._open) >= GRAFANA_MAX_CONNS or \
                    sum(1 for v in self._open.values() if v == who) >= GRAFANA_MAX_CONNS_PER_CLIENT:
                return False
            self._open[id(request)] = who
        return True

    def shutdown_request(self, request):
        with self._open_lock:
            self._open.pop(id(request), None)
        super().shutdown_request(request)

    def open_count(self, who=None):
        with self._open_lock:
            return len(self._open) if who is None else sum(1 for v in self._open.values() if v == who)


def grafana_exprs():
    pass
    def build():
        out = set()
        for path in glob.glob(os.path.join(HERE, "metrics", "grafana", "dashboards", "*.json")):
            try:
                for pan in read_json(path).get("panels") or []:
                    for t in pan.get("targets") or []:
                        if isinstance(t.get("expr"), str):
                            out.add(t["expr"])
            except Exception:
                pass
        return out
    return cached("grafana_exprs", 300, build)


GRAFANA_DS_ID = 1

GRAFANA_QUERY_FIELDS = {
    "refId": lambda v: isinstance(v, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,20}", v),
    "key": lambda v: isinstance(v, str) and len(v) <= 80,
    "requestId": lambda v: isinstance(v, str) and len(v) <= 80,
    "legendFormat": lambda v: isinstance(v, str) and len(v) <= 120,
    "interval": lambda v: isinstance(v, str) and re.fullmatch(r"(?:[0-9]{1,6}(?:ms|s|m|h|d))?", v),
    "editorMode": lambda v: v in ("code", "builder"),
    "queryType": lambda v: v in ("", "timeSeriesQuery"),
    "format": lambda v: v == "time_series",
    "range": lambda v: v is True,
    "instant": lambda v: v is False,
    "exemplar": lambda v: v is False,
    "hide": lambda v: v is False,
    "utcOffsetSec": lambda v: isinstance(v, int) and not isinstance(v, bool) and -86400 <= v <= 86400,
    "intervalFactor": lambda v: v in (1, 2),
    "adhocFilters": lambda v: v == [],
    "scopes": lambda v: v == [],
    "groupByKeys": lambda v: v == [],
}


def grafana_query_ok(raw):
    pass
    try:
        q = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError, RecursionError):
        return False, "not JSON"
    if not isinstance(q, dict) or set(q) - {"queries", "from", "to"}:
        return False, "request fields"
    if not isinstance(q.get("queries"), list) or not 1 <= len(q["queries"]) <= GRAFANA_MAX_QUERIES:
        return False, "query list"
    if not all(isinstance(q.get(k), str) and re.fullmatch(r"[0-9]{10,16}", q[k]) for k in ("from", "to")):
        return False, "time range"
    start, end = int(q["from"]), int(q["to"])
    if end <= start or end - start > GRAFANA_MAX_RANGE_MS:
        return False, "time range"
    allowed = grafana_exprs()
    for item in q["queries"]:
        if not isinstance(item, dict):
            return False, "query form"
        ds = item.get("datasource")
        if not isinstance(ds, dict) or set(ds) - {"type", "uid"} or ds.get("uid") != GRAFANA_DS_UID or ds.get("type", "prometheus") != "prometheus":
            return False, "datasource"
        if "datasourceId" in item and (isinstance(item["datasourceId"], bool) or item["datasourceId"] != GRAFANA_DS_ID):
            return False, "datasource"
        if not isinstance(item.get("expr"), str) or item["expr"] not in allowed:
            return False, "expression is not a panel query"
        pts = item.get("maxDataPoints")
        if pts is not None and (not isinstance(pts, int) or isinstance(pts, bool) or not 1 <= pts <= GRAFANA_MAX_POINTS):
            return False, "maxDataPoints"
        ms = item.get("intervalMs")
        if ms is not None and (not isinstance(ms, (int, float)) or isinstance(ms, bool) or not 1000 <= ms <= 86400000):
            return False, "intervalMs"
        for k, v in item.items():
            if k in ("datasource", "datasourceId", "expr", "maxDataPoints", "intervalMs"):
                continue
            check = GRAFANA_QUERY_FIELDS.get(k)
            if check is None or not check(v):
                return False, "field " + re.sub(r"[^A-Za-z0-9_]", "", str(k))[:30]
    return True, ""
GRAFANA_BACK = ("Content-Type", "Content-Encoding", "Cache-Control", "ETag", "Last-Modified", "Vary")


def lan_client_ok(ip, cidrs):
    try:
        addr = ipaddress.ip_address(ip)
        if addr.version == 6 and addr.ipv4_mapped:
            addr = addr.ipv4_mapped
        return any(addr in ipaddress.ip_network(c, strict=False) for c in cidrs)
    except ValueError:
        return False

CARD_FIELDS = ("ID", "Task", "Producer", "Verification result", "Updated", "Status", "Lane", "Owner",
               "Next owner", "Environment", "Result", "Pod")
LANES = ("System", "Vendor", "Admin", "Social", "Garden")
ROOTS = ["DataDrive", "BrainDrive", "Sources", "Alpha", "Beta"]
LAUNCH = {
    "claude": ("app", "Claude", "Claude"),
    "grok": ("app", "Chat bot app", "Grok (app)"),
    "grokweb": ("url", "https://grok.com", "grok.com"),
    "chatgpt": ("url", "https://chatgpt.com", "ChatGPT"),
    "gemini": ("url", "https://gemini.google.com", "Gemini"),
    "cursor": ("app", "Cursor", "Cursor"),
    "notion": ("url", "https://www.notion.com", "Notion board"),
    "github": ("url", "https://github.com/example-org", "GitHub"),
    "alpha": ("url", "http://127.0.0.1:8765", "Alpha console"),
    "beta": ("url", "http://127.0.0.1:8770/#status", "Beta training"),



    "keycloak": ("url", "https://keycloak.conuco.example/admin/", "Keycloak (sign-in admin)"),
    "tailscale": ("app", "Tailscale", "Tailscale"),
    "mca": ("url", "https://mca.conuco.example/", "MCA demo"),
    "academy": ("url", "https://academy.conuco.example/", "Academy demo"),
    "grafana": ("url", "http://127.0.0.1:3300/", "Grafana"),
    "unifi": ("url", "https://192.0.2.1/", "UniFi console"),
    "vscodium": ("app", "VSCodium", "VSCodium"),
}
PROC = {"claude": "/Applications/Claude.app/", "grok": "/Applications/Chat bot app.app/",
        "cursor": "/Applications/Cursor.app/", "tailscale": "/Applications/Tailscale.app/",
        "vscodium": "/Applications/VSCodium.app/"}

APP_PATH = {"tailscale": "/Applications/Tailscale.app", "vscodium": "/Applications/VSCodium.app"}


PROBE = ("keycloak", "mca", "academy", "grafana", "unifi")
WRITE_LOCK = threading.Lock()
_CACHE = {}
_CACHE_LOCK = threading.Lock()
TKT_RE = re.compile(r"\bTKT-(\d+)\b")
SHA_RE = re.compile(r"SHA-256:?\s*`?([0-9a-f]{64})")
ITEM_RE = re.compile(r"^## (A\d+[a-z]?)(\.|(?= )|$)\s*(.*)$")



STATE_RE = re.compile(r"^- State:\s*(.+)$", re.M)
HEAD_STATUS_RE = re.compile(r"^(?:\([^)]*\)\s*)?(APPROVED|APPLIED|DONE|CLOSED|FAILED|RECORDED|IN PROGRESS|OPEN|WAITING(?: ON)? OWNER)\b")
WAITS_RE = re.compile(r"WAITING(?: ON)? OWNER")


STATE_WAIT_RE = re.compile(r"^(?:A\d+[a-z]?-N\d+[:,]?\s+)?(?:WAITING(?: ON)? OWNER|OPEN)\b")
PAGE_ID_RE = re.compile(r"^[0-9a-f]{8}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{12}$")


def now_et():
    pass
    return datetime.datetime.now().astimezone()


def iso(t=None):
    return (t or now_et()).isoformat(timespec="seconds")


def cached(key, ttl, fn):
    with _CACHE_LOCK:
        hit = _CACHE.get(key)
        if hit and time.time() - hit[0] < ttl:
            return hit[1]
    value = fn()
    with _CACHE_LOCK:
        _CACHE[key] = (time.time(), value)
    return value


def read_text(path, limit=2_000_000):

    with open(path, "rb") as f:
        return f.read(limit).decode("utf-8", "replace")


def read_json(path):
    return json.loads(read_text(path))


def run(cmd, timeout=5):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout
    except Exception as error:
        return 99, str(error)






LESSONS_QUEUE_STALE_S = 12 * 3600


def d_lessons_queue():
    doc = optional_json(nas("db", "lessons.json"))
    if not isinstance(doc, dict) or doc.get("schema") != "farm-lessons/1":
        raise NotAvailable("db/lessons.json is not a farm-lessons/1 document")
    at = parse_ts(doc.get("checked_at"))
    age = (datetime.datetime.now(datetime.timezone.utc) - at).total_seconds() if at else None
    out = dict(doc)
    out["age_s"] = None if age is None else int(age)
    out["stale"] = age is None or age > LESSONS_QUEUE_STALE_S
    return out


def nas(*parts):
    return os.path.join(CFG["nas"], *parts)




def d_freeze():
    try:
        return read_json(nas("board", "FREEZE.json"))
    except FileNotFoundError:
        return {"active": False}


def d_board_meta():
    return read_json(nas("board", "export", "last_run.json"))


_CARD_FILES = {}
_CARDS_BUILD = threading.Lock()


def _card_row(path, d):
    p = d.get("properties") or {}
    return {"id": p.get("ID") or os.path.basename(path)[:-5], "page_id": d.get("page_id", ""),
            "task": (p.get("Task") or "")[:160], "lane": p.get("Lane") or "",
            "status": p.get("Status") or "", "owner": p.get("Owner") or "",
            "next_owner": p.get("Next owner") or "", "producer": p.get("Producer") or "",
            "verification": p.get("Verification result") or "",
            "updated": p.get("Updated") or d.get("last_edited_time") or "",
            "environment": p.get("Environment") or "",
            "props": {k: (p.get(k) or "")[-600:] for k in CARD_FIELDS}}


def _build_cards():
    out, seen = [], set()
    for path in glob.glob(nas("board", "export", "cards", "TKT-*.json")):
        try:
            st = os.stat(path)
        except OSError:
            continue
        seen.add(path)
        hit = _CARD_FILES.get(path)
        if hit and hit[0] == st.st_mtime and hit[1] == st.st_size:
            out.append(hit[2])
            continue
        try:
            row = _card_row(path, read_json(path))
        except Exception:
            continue
        _CARD_FILES[path] = (st.st_mtime, st.st_size, row)
        out.append(row)
    for path in list(_CARD_FILES):
        if path not in seen:
            del _CARD_FILES[path]
    return out


def load_cards():


    with _CACHE_LOCK:
        hit = _CACHE.get("cards")
        if hit and time.time() - hit[0] < 120:
            return hit[1]
    with _CARDS_BUILD:
        return cached("cards", 120, _build_cards)


def warm_cards(period=90):
    pass
    def loop():
        while True:
            try:
                with _CARDS_BUILD:
                    value = _build_cards()
                with _CACHE_LOCK:
                    _CACHE["cards"] = (time.time(), value)
            except Exception:
                pass
            time.sleep(period)
    threading.Thread(target=loop, daemon=True).start()








_WARM_LOCKS = {}


def _warm_lock(key):
    with _CACHE_LOCK:
        return _WARM_LOCKS.setdefault(key, threading.Lock())


_WARM_ERR = {}
_WARM_FAIL_AT = {}


def _warm_failed(value):
    return isinstance(value, dict) and value.get("ok") is False


def _warm_store(key, fn):
    pass

    try:
        value = fn()
    except Exception as error:
        with _CACHE_LOCK:
            _WARM_ERR[key] = (time.time(), error)
            _WARM_FAIL_AT[key] = time.monotonic()
        raise
    with _CACHE_LOCK:
        if _warm_failed(value):
            _WARM_ERR[key] = (time.time(), value)
            _WARM_FAIL_AT[key] = time.monotonic()
        else:
            _CACHE[key] = (time.time(), value)
            _WARM_ERR.pop(key, None)
            _WARM_FAIL_AT.pop(key, None)
    return value


_WARM_TLS = threading.local()


def _warm_refresh(key, fn, ttl=None):
    pass
    lock = _warm_lock(key)
    if not lock.acquire(blocking=False):
        return False


    with _CACHE_LOCK:
        hit = _CACHE.get(key)
        failed_at = _WARM_FAIL_AT.get(key)
    if (ttl is not None and hit and time.time() - hit[0] < ttl) or \
            (failed_at is not None and time.monotonic() - failed_at < WARM_RETRY_S):
        lock.release()
        return False

    def run():
        _WARM_TLS.bg = True
        with _CACHE_LOCK:
            _WARM_ERR.pop(key, None)
            _WARM_FAIL_AT.pop(key, None)
        try:
            _warm_store(key, fn)
        except Exception:
            pass
        finally:
            lock.release()
    try:
        threading.Thread(target=run, daemon=True).start()
    except Exception:
        lock.release()
        return False
    return True






WARM_WAIT_S = 20


WARM_BG_WAIT_S = 300

WARM_RETRY_S = 15


def cached_warm(key, ttl, fn, stale=1800, wait=None):
    with _CACHE_LOCK:
        hit = _CACHE.get(key)
    if hit and time.time() - hit[0] < ttl:
        return hit[1]
    if hit:
        _warm_refresh(key, fn, ttl)
        return hit[1]
    lock = _warm_lock(key)
    with _CACHE_LOCK:
        err = _WARM_ERR.get(key)
        failed_at = _WARM_FAIL_AT.get(key)
    if err and failed_at is not None and not lock.locked() and time.monotonic() - failed_at < WARM_RETRY_S:
        if isinstance(err[1], Exception):
            raise NotAvailable("last build failed: %s: %s" % (type(err[1]).__name__, str(err[1])[:120]))
        return err[1]
    _warm_refresh(key, fn, ttl)
    budget = WARM_BG_WAIT_S if getattr(_WARM_TLS, "bg", False) else WARM_WAIT_S
    budget = budget if wait is None else max(0.0, min(float(wait), budget))
    deadline = time.monotonic() + budget
    while True:
        with _CACHE_LOCK:
            hit = _CACHE.get(key)
        if hit:
            return hit[1]
        left = deadline - time.monotonic()
        if not lock.locked() or left <= 0:
            break
        time.sleep(min(0.05, left))
    with _CACHE_LOCK:
        hit = _CACHE.get(key)
        err = _WARM_ERR.get(key)
    if hit:
        return hit[1]
    if err and not lock.locked():
        if isinstance(err[1], Exception):
            raise NotAvailable("last build failed: %s: %s" % (type(err[1]).__name__, str(err[1])[:120]))
        return err[1]
    raise NotAvailable("still building (a share read is slow); try again shortly")


_WARM_STARTED = []


def warm_brain(period=120):
    pass

    with _CACHE_LOCK:
        todo = [f for f in (d_brain_index, d_brain_board, d_brain_graph, d_knowledge) if f.__name__ not in _WARM_STARTED]
        _WARM_STARTED.extend(f.__name__ for f in todo)

    def loop(fn, delay):
        time.sleep(delay)
        while True:
            try:
                fn()
            except Exception:
                pass
            time.sleep(period)
    for i, fn in enumerate(todo):
        try:
            threading.Thread(target=loop, args=(fn, 2 * i), daemon=True).start()
        except Exception:
            with _CACHE_LOCK:
                _WARM_STARTED.remove(fn.__name__)


def parse_ts(text):
    try:
        return datetime.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return None


def d_lanes():
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=7)
    rows = []
    for lane in LANES:
        cards = [c for c in load_cards() if c["lane"] == lane and (parse_ts(c["updated"]) or cutoff) >= cutoff]
        ok = sum(1 for c in cards if c["verification"] == "PASS")
        bad = sum(1 for c in cards if c["verification"] == "FAIL")
        pend = len(cards) - ok - bad
        score = round(100.0 * ok / (ok + bad)) if ok + bad else None
        state = "grey" if score is None else ("green" if score >= 85 else "amber" if score >= 55 else "red")
        rows.append({"lane": lane, "cards_7d": len(cards), "pass": ok, "fail": bad, "pending": pend,
                     "score": score, "state": state, "provisional": True})
    return rows


def d_tree():
    if adopter_cards():
        return {"roots": [], "branches": [], "card_count": 0}
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=60)
    awake = set()
    counts = {}
    for c in load_cards():
        for who in (c["producer"], c["next_owner"], c["owner"]):
            if not who:
                continue
            counts[who] = counts.get(who, 0) + 1
            ts = parse_ts(c["updated"])
            if ts and ts >= cutoff:
                awake.add(who.lower())
    branches = []
    for pod, bots in pod_groups():
        branches.append({"name": pod, "bots": [{"name": b, "awake": b.lower() in awake, "cards": counts.get(b, 0),
                                                 "env": bot_directory()[b]["env"]} for b in bots]})
    return {"roots": ROOTS, "branches": branches, "card_count": len(load_cards())}


def parse_queue(text):
    pass

    secs = []
    cur = None
    for line in text.splitlines():
        m = ITEM_RE.match(line)
        if m:
            if cur:
                secs.append(cur)
            cur = {"id": m.group(1), "legacy": m.group(2) == ".", "head": m.group(3), "body": []}
            continue
        if line.startswith("## ") and cur:
            secs.append(cur)
            cur = None
            continue
        if cur is not None:
            cur["body"].append(line)
    if cur:
        secs.append(cur)
    items, by_id = [], {}
    for s in secs:
        body = "\n".join(s["body"])
        head = s["head"]
        note = (not s["legacy"]) and head.startswith("NOTE")
        states = STATE_RE.findall(body)
        if s["legacy"]:
            status, _, title = head.partition(". ")
            status, title = status.strip(), title.strip() or head
            st = status.upper()
            pending = "Owner words: (pending)" in body or "Owner words: pending" in body
            needs = (("OPEN" in st or "WAITING" in st or pending)
                     and not st.startswith(("DONE", "CLOSED")) and "APPROVED" not in st)
            state = states[-1].strip() if states else status
            if states and state.upper().startswith(("CLOSED", "DONE", "APPLIED", "APPROVED")):
                needs = False
            decided = True
        else:
            title = re.sub(r"^NOTE\s*", "", head).strip() or head
            hm = HEAD_STATUS_RE.match(title)
            title = re.sub(r"^\([^)]*\)\s*", "", title).strip()
            state = states[-1].strip() if states else (hm.group(1) if hm else "")
            status = (hm.group(1) if hm else (WAITS_RE.search(state.upper()) and "WAITING ON OWNER") or
                      state.split(".")[0].split("(")[0].strip()[:40] or "NOTE")
            su = state.upper()
            needs = bool(STATE_WAIT_RE.match(su))

            decided = bool(states) or (bool(hm) and not note)
        it = by_id.get(s["id"])
        if it is None:
            it = {"id": s["id"], "status": status, "title": title, "state": state, "needs_owner": needs,
                  "notes": 0, "_bodies": [body], "_last": body}
            by_id[s["id"]] = it
            items.append(it)
            continue
        it["_bodies"].append(body)
        it["_last"] = body
        it["notes"] += 1
        if decided:
            it["needs_owner"], it["state"], it["status"] = needs, state, status
    for it in items:
        if it["needs_owner"] and WAITS_RE.search(it["state"].upper()) and it["state"] not in it["title"]:
            it["title"] = (it["title"] + " | " + it["state"])[:300]
        body = "\n\n".join(it.pop("_bodies"))
        last = it.pop("_last")
        it["_dash_src"] = last if it["notes"] else body
        it["last_body"] = last[-4000:]
        it["body"] = body[-4000:]
        it["cards"] = sorted(set("TKT-" + n for n in TKT_RE.findall(it["title"] + "\n" + body)), key=lambda s: int(s[4:]))
        sha = SHA_RE.search(body)
        it["sha256"] = sha.group(1) if sha else ""
    return items


DASH_RE = re.compile(r'^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) ET Owner words \(home server dashboard, (APPROVE|HOLD|DISAPPROVE)\): "(.*?)"', re.M)




APPENDED_RE = re.compile(r'^- \((A\d+[a-z]?)\) (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) ET Owner words \(home server dashboard, '
                         r'(APPROVE|HOLD|DISAPPROVE)\): "(.*?)"', re.M)


def d_queue():
    text = read_text(nas("board", "approvals", "QUEUE.md"))
    items = parse_queue(text)
    extra = {}
    for item_id, at, dec, words in APPENDED_RE.findall(text):
        extra.setdefault(item_id, []).append((at, dec, words))
    for it in items:
        hits = DASH_RE.findall(it.pop("_dash_src", it["body"])) + extra.get(it["id"], [])
        hits.sort(key=lambda h: h[0])
        it["dashboard"] = ({"at": hits[-1][0], "decision": hits[-1][1].lower(), "words": hits[-1][2]}
                           if hits else None)
    return items


def parse_register(text):
    rows = []
    for line in text.splitlines():
        if not line.startswith("| R-") and not line.startswith("| D-"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6:
            continue
        rows.append({"id": cells[0], "machine": cells[1], "owner": cells[2], "status": cells[3],
                     "item": cells[4][:300], "card": cells[5][:200], "due": cells[6] if len(cells) > 6 else ""})
    return rows


def d_register():
    return parse_register(read_text(nas("board", "REGISTER.md")))


def plist_schedule(path):
    try:
        with open(path, "rb") as f:
            p = plistlib.load(f)
    except Exception:
        return {}
    sci = p.get("StartCalendarInterval")
    if isinstance(sci, dict):
        sci = [sci]
    return {"calendar": sci or [], "interval": p.get("StartInterval"), "keepalive": bool(p.get("KeepAlive")),
            "watch": bool(p.get("WatchPaths"))}


def next_run(calendar):
    if not calendar:
        return None
    now = datetime.datetime.now()
    best = None
    for entry in calendar:
        if "Hour" not in entry or "Minute" not in entry or len(entry) > 2:
            continue
        cand = now.replace(hour=entry["Hour"], minute=entry["Minute"], second=0, microsecond=0)
        if cand <= now:
            cand += datetime.timedelta(days=1)
        best = cand if best is None or cand < best else best
    return best.isoformat(timespec="minutes") if best else None




BELOW_BAR_EXIT = {
    "com.conuco.local-model-evals": ("1", "ran; some skills did not meet the bar"),
    "com.conuco.beta-night": ("1", "ran; result not PASS, see Training"),
    "com.conuco.beta-day": ("1", "ran; result not PASS, see Training"),


    "com.conuco.guardrail-batch": ("1", "ran; guardrail checks did not all pass, see Guardrails"),
}


KEEPALIVE_SETTLED_S = 300


def proc_uptime_s(pid):
    pass
    rc, out = run(["/bin/ps", "-o", "etime=", "-p", str(pid)], timeout=3)
    text = out.strip() if rc == 0 else ""
    if not re.match(r"^(\d+-)?(\d+:){1,2}\d+$", text):
        return None
    days, _, rest = text.rpartition("-")
    secs = 0
    for part in rest.split(":"):
        secs = secs * 60 + int(part)
    return secs + int(days or 0) * 86400


def job_outcome(label, last_exit, pid=None, keepalive=False, uptime=proc_uptime_s):
    pass


    if keepalive and pid and last_exit not in ("0", None, "-"):
        up = uptime(pid)
        if up is not None and up >= KEEPALIVE_SETTLED_S:
            return "ok", "running; restarted after exit %s" % last_exit
    if last_exit in ("0", None, "-"):
        return "ok", ""
    rule = BELOW_BAR_EXIT.get(label)
    if rule and last_exit == rule[0]:
        return "below_bar", rule[1]
    return "failed", "exit %s" % last_exit


def d_jobs():
    def build():
        if EDITION == "tester" and sys.platform != "darwin":
            return []
        rc, out = run(["launchctl", "list"])
        loaded = {}
        for line in out.splitlines()[1:]:
            parts = line.split("\t")
            if len(parts) == 3 and parts[2].startswith("com.conuco."):
                loaded[parts[2]] = {"pid": None if parts[0] == "-" else parts[0], "last_exit": parts[1]}
        jobs = []
        for path in sorted(glob.glob(os.path.join(CFG["agents"], "com.conuco.*.plist"))):
            label = os.path.basename(path)[:-6]
            sch = plist_schedule(path)
            info = loaded.get(label)
            outcome, note = job_outcome(label, info and info["last_exit"], info and info["pid"], sch.get("keepalive"))
            jobs.append({"label": label, "loaded": info is not None, "held": info is None,
                         "outcome": outcome, "outcome_note": note,
                         "pid": info and info["pid"], "last_exit": info and info["last_exit"],
                         "next_run": next_run(sch.get("calendar")) if info else None,
                         "keepalive": sch.get("keepalive"), "interval": sch.get("interval")})
        return jobs
    return cached("jobs", 15, build)


def ping(host):
    rc, _ = run(["/sbin/ping", "-c", "1", "-t", "1", host], timeout=3)
    return rc == 0







SHARE_LIST_TIMEOUT_S = 3.0

STRIP_RANK = {"green": 0, "grey": 1, "amber": 2, "red": 3}
_SHARE_INFLIGHT = {}
def mount_identity(mount_text, path, server=None):
    pass

    want = os.path.basename(path.rstrip("/"))
    for line in mount_text.splitlines():
        src, sep, rest = line.partition(" on %s (" % path.rstrip("/"))
        if not sep:
            continue
        fstype = rest.split(",", 1)[0].split(")", 1)[0].strip()
        if fstype != "smbfs":
            return "mounted, but as %s, not the SMB share" % (fstype or "an unknown type")
        if src.rsplit("/", 1)[-1] != want:
            return "an SMB share is mounted there, but not %s" % want
        host = src[2:].split("/", 1)[0].rsplit("@", 1)[-1].lower() if src.startswith("//") else ""
        if server is not None and host != server:
            return "the share is mounted from another server (%s)" % (host or "unknown")
        return ""
    return "not a mount point (share not mounted)"


def share_mount_check(path):
    pass
    try:
        if sys.platform == "darwin" or not os.path.exists("/proc/self/mounts"):
            out = subprocess.run(["/sbin/mount"], capture_output=True, text=True, timeout=2).stdout
        else:
            with open("/proc/self/mounts", encoding="utf-8", errors="replace") as f:
                out = linux_mount_text(f.read())
    except (OSError, subprocess.SubprocessError) as error:
        return "mount table not readable (%s)" % type(error).__name__
    return mount_identity(out, path, CFG.get("nas_server") or None)


def linux_mount_text(proc):
    pass
    out = []
    for line in proc.splitlines():
        f = line.split()
        if len(f) < 3:
            continue
        src, where, kind = (x.replace("\\040", " ") for x in f[:3])
        out.append("%s on %s (%s)" % (src, where, "smbfs" if kind in ("cifs", "smb3") else kind))
    return "\n".join(out)


SHARE_IS_MOUNT = share_mount_check
_SHARE_LOCK = threading.Lock()


def shares_known():
    pass
    out, seen = [], set()
    for key in ("nas", "db"):
        p = CFG.get(key) or ""
        if p and p not in seen:
            seen.add(p)
            out.append({"key": key, "name": os.path.basename(p.rstrip("/")) or p, "path": p})
    return out


def _share_list(path, box):
    try:
        why = SHARE_IS_MOUNT(path)
        if why:
            box["err"] = why
            return
        box["entries"] = len(os.listdir(path))
        try:
            du = shutil.disk_usage(path)
            box["free_pct"] = 100.0 * du.free / du.total if du.total else None
        except OSError:
            box["free_pct"] = None
        box["ok"] = True
    except OSError as error:
        box["err"] = "%s%s" % (type(error).__name__, (" errno %s" % error.errno) if error.errno else "")
    except Exception as error:
        box["err"] = type(error).__name__


def share_probe(path, timeout=None):
    pass

    timeout = SHARE_LIST_TIMEOUT_S if timeout is None else timeout
    t0 = time.monotonic()
    out = {"listable": False, "state": "red", "entries": None, "free_pct": None, "ms": None, "checked_at": iso()}
    with _SHARE_LOCK:
        prev = _SHARE_INFLIGHT.get(path)
        if prev is not None and prev[0].is_alive():
            out["detail"] = "not listable: an earlier listing has not returned for %.0f s (hung mount)" % (t0 - prev[1])
            return out
        box = {}
        th = threading.Thread(target=_share_list, args=(path, box), name="share-list", daemon=True)
        _SHARE_INFLIGHT[path] = (th, t0)
        th.start()
    th.join(timeout)
    out["ms"] = int((time.monotonic() - t0) * 1000)
    if th.is_alive():
        out["detail"] = "not listable: no listing within %.0f s (hung or stale mount)" % timeout
        return out
    with _SHARE_LOCK:
        if (_SHARE_INFLIGHT.get(path) or (None,))[0] is th:
            _SHARE_INFLIGHT.pop(path, None)
    if not box.get("ok"):
        out["detail"] = "not listable: " + str(box.get("err") or "no answer")
        return out
    out["listable"], out["entries"], out["free_pct"] = True, box["entries"], box.get("free_pct")
    if SHARE_IS_MOUNT is share_mount_check and not CFG.get("nas_server"):
        out["state"], out["detail"] = "amber", "lists, but the NAS server is not checked (CONUCO_NAS_SERVER not set)"
    elif not box["entries"]:
        out["state"], out["detail"] = "amber", "lists but is empty (not mounted?)"
    elif out["free_pct"] is None:
        out["state"], out["detail"] = "amber", "lists %d entries, no disk figures" % box["entries"]
    else:
        out["state"] = "amber" if out["free_pct"] < 10 else "green"
        out["detail"] = "lists %d entries, %.0f%% free" % (box["entries"], out["free_pct"])
    return out


STATUS_READ_TIMEOUT_S = 8.0
_STATUS_INFLIGHT = []


def bounded_status():
    pass


    with _SHARE_LOCK:
        if _STATUS_INFLIGHT and _STATUS_INFLIGHT[0][0].is_alive():
            return TimeoutError("Status read still stuck after %.0f s" % (time.monotonic() - _STATUS_INFLIGHT[0][1]))
        box = {}

        def work():
            try:
                box["v"] = d_status()
            except Exception as error:
                box["v"] = error
        th = threading.Thread(target=work, name="status-read", daemon=True)
        _STATUS_INFLIGHT[:] = [(th, time.monotonic())]
        th.start()
    th.join(STATUS_READ_TIMEOUT_S)
    if th.is_alive():
        return TimeoutError("no Status reading within %.0f s" % STATUS_READ_TIMEOUT_S)
    return box.get("v", RuntimeError("no Status reading"))


def d_shares():
    pass
    def build():
        known = shares_known()
        res = [None] * len(known)
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, len(known))) as ex:
            futs = [ex.submit(share_probe, s["path"]) for s in known]
            for i, f in enumerate(futs):
                res[i] = f.result()
        rows = [dict(s, **r) for s, r in zip(known, res)]
        return {"at": _now_utc().isoformat(timespec="seconds"), "timeout_s": SHARE_LIST_TIMEOUT_S, "shares": rows}
    return cached("shares", 20, build)


def d_hardware():
    def build():
        t = iso()
        out = {}
        try:
            du = shutil.disk_usage("/")
            free = 100.0 * du.free / du.total
            load = os.getloadavg()[0] / (os.cpu_count() or 1)
            st = "green" if free > 15 and load < 1.5 else ("amber" if free > 7 else "red")
            out["mini"] = {"state": st, "detail": "disk %.0f%% free, load %.2f per core" % (free, load), "checked_at": t}
        except Exception as error:
            out["mini"] = {"state": "grey", "detail": str(error)[:80], "checked_at": t}

        try:
            rows = d_shares()["shares"]
            st = max((r["state"] for r in rows), key=lambda s: STRIP_RANK.get(s, STRIP_RANK["grey"])) if rows else "grey"
            out["nas"] = {"state": st, "detail": ", ".join("%s %s" % (r["name"], r["detail"]) for r in rows) or "no shares configured",
                          "checked_at": t}
        except Exception as error:
            out["nas"] = {"state": "grey", "detail": "share listing failed: " + type(error).__name__, "checked_at": t}
        mb = ping("macbook.conuco.example") or ping("macbook-wifi.conuco.example")
        out["macbook"] = {"state": "green" if mb else "amber",
                          "detail": "reachable" if mb else "no ping reply (asleep or away)", "checked_at": t}
        gw = ping("192.0.2.1")
        try:
            socket.getaddrinfo("gw.conuco.example", 443)
            dns = True
        except OSError:
            dns = False
        out["network"] = {"state": "green" if gw and dns else ("amber" if gw or dns else "red"),
                          "detail": "gateway %s, local DNS %s" % ("up" if gw else "down", "ok" if dns else "fail"),
                          "checked_at": t}
        out["backup"] = d_backup()
        return out
    return cached("hardware", 30, build)


def age_hours(ts):
    return (time.time() - ts) / 3600.0


def d_backup():
    parts = []
    states = []
    rc, outp = run(["git", "-C", CFG["farm"], "for-each-ref", "--sort=-committerdate", "--count=1",
                    "--format=%(committerdate:unix) %(refname:short)", "refs/remotes"])
    if rc == 0 and outp.strip():
        ts = int(outp.split()[0])
        h = age_hours(ts)
        states.append("green" if h <= 13 else "amber" if h <= 36 else "red")
        parts.append("GitHub push %.0fh ago" % h)
    else:
        states.append("grey")
        parts.append("GitHub push unknown")
    probe = nas("board", "export", "cloudsync_probe.txt")
    try:
        h = age_hours(os.stat(probe).st_mtime)
        states.append("green" if h <= 26 else "amber")
        parts.append("Cloud Sync probe %.0fh old" % h)
    except OSError:
        states.append("grey")
        parts.append("Cloud Sync probe missing")
    parts.append("NAS snapshot: no feed yet")

    worst = max(states, key=lambda s: STRIP_RANK[s]) if states else "grey"
    return {"state": worst, "detail": "; ".join(parts), "checked_at": iso()}


def d_release():
    out = {"name": RELEASE_NAME, "dashboard": VERSION}
    for key, ref in (("dev", "origin/dev"), ("preprod", "origin/preprod"), ("prod", "origin/prod")):
        rc, o = run(["git", "-C", CFG["release"], "log", "-1", "--format=%h %cI %s", ref])
        out[key] = o.strip()[:140] if rc == 0 else "unknown"

    for key, prev in (("preprod", "dev"), ("prod", "preprod")):
        rc, o = run(["git", "-C", CFG["release"], "rev-list", "--left-right", "--count", "origin/%s...origin/%s" % (prev, key)])
        try:
            behind, ahead = (int(x) for x in o.split())
            out[key + "_vs_" + prev] = {"ahead": ahead, "behind": behind} if rc == 0 else None
        except ValueError:
            out[key + "_vs_" + prev] = None
    rc, o = run(["git", "-C", CFG["release"], "rev-parse", "--short", "HEAD"])
    out["checkout"] = o.strip() if rc == 0 else "unknown"
    out["installed"] = os.environ.get("CONUCO_DASHBOARD_COMMIT", "dev")
    return out


def fmt_failure(f):
    pass
    if isinstance(f, dict):
        phase = str(f.get("phase") or f.get("step") or "").strip()
        err = " ".join(str(f.get("error") or f.get("message") or "").split())
        return ((phase + ": ") if phase else "") + (err or json.dumps(f, ensure_ascii=False))[:180]
    return " ".join(str(f).split())[:200]


def d_training():
    out = {"plan": None, "latest": None}
    if not LOCAL_MODELS:
        out["off"] = True
        return out
    try:
        out["plan"] = read_json(os.path.join(CFG["beta"], "plan.json"))
    except Exception:
        pass
    runs = sorted(glob.glob(os.path.join(CFG["beta"], "runs", "*")), key=os.path.getmtime)
    if runs:
        latest = runs[-1]
        rep = os.path.join(latest, "REPORT.md")
        text = ""
        if os.path.exists(rep):
            text = read_text(rep, 4000)
        out["latest"] = {"run": os.path.basename(latest), "report": text[:1500],
                         "changed": iso(datetime.datetime.fromtimestamp(os.path.getmtime(latest)).astimezone())}

        try:
            rd = read_json(os.path.join(latest, "report-data.json"))
            out["latest"].update({"result": rd.get("result"), "started": rd.get("started"),
                                  "finished": rd.get("finished"),
                                  "failures": [fmt_failure(f) for f in (rd.get("failures_list") or [])][:5]})
        except Exception:
            pass
    return out


def d_ollama():
    out = {"up": False, "loaded": [], "models": []}
    if not LOCAL_MODELS:
        out["off"] = True
        return out
    try:
        with urllib.request.urlopen(CFG["ollama"] + "/api/ps", timeout=2) as r:
            out["loaded"] = [m.get("name") for m in json.loads(r.read()).get("models", [])]
        with urllib.request.urlopen(CFG["ollama"] + "/api/tags", timeout=2) as r:
            out["models"] = [m.get("name") for m in json.loads(r.read()).get("models", [])][:20]
        out["up"] = True
    except Exception:
        pass
    return out


def launch_probe(url, timeout=2.0):
    pass




    import http.client
    u = urlparse(url)
    host, port = u.hostname, u.port or (443 if u.scheme == "https" else 80)
    try:
        if u.scheme == "https":
            conn = http.client.HTTPSConnection(host, port, timeout=timeout, context=ssl._create_unverified_context())
        else:
            conn = http.client.HTTPConnection(host, port, timeout=timeout)
        try:
            conn.request("HEAD", u.path or "/")
            code = conn.getresponse().status
        finally:
            conn.close()
    except (OSError, http.client.HTTPException):
        return "red", "not reachable"
    if code >= 500:
        return "red", "down (HTTP %d)" % code
    return "green", "reachable"


def d_launcher():
    def build():
        rc, ps = run(["ps", "axo", "command"])
        meta = {}
        try:
            meta = d_board_meta()
        except Exception:
            pass
        oll = d_ollama()
        probes = {k: _HW_POOL.submit(launch_probe, LAUNCH[k][1]) for k in PROBE if k in LAUNCH}
        tiles = []
        for key, (kind, target, label) in LAUNCH.items():
            if not LOCAL_MODELS and key in LOCAL_MODEL_LAUNCH:
                continue
            status, state = "", "grey"
            if key in probes:
                try:
                    state, status = probes[key].result(timeout=3)
                except Exception:
                    state, status = "red", "not reachable"
            if key in APP_PATH and not os.path.isdir(APP_PATH[key]):
                tiles.append({"id": key, "label": label, "kind": kind, "status": "not installed", "state": "grey"})
                continue
            if key in PROC:
                running = PROC[key] in ps
                status, state = ("running" if running else "not running"), ("green" if running else "grey")
            if key == "notion":
                status = "sync %s, %s cards" % (meta.get("exported_at", "?")[11:16], meta.get("card_count", "?"))
                state = "amber" if meta.get("partial") else "green"
            if key == "alpha":
                b = [m for m in oll["loaded"] if m and "beta" not in m.lower()]
                status = ("loaded " + b[0]) if b else ("Ollama up" if oll["up"] else "Ollama down")
                state = "green" if oll["up"] else "red"
            if key == "beta":
                tr = d_training().get("latest") or {}
                status = "last run " + tr.get("run", "none")
                state = "green" if tr else "grey"
            if key == "grok" and state == "green":
                status = "running (bot status from cards)"
            tiles.append({"id": key, "label": label, "kind": kind, "status": status, "state": state})
        return tiles
    return cached("launcher", 20, build)


def d_brief():
    q = [i for i in d_queue() if i["needs_owner"] and not i.get("dashboard")]
    jobs = d_jobs()
    failed = [j["label"] for j in jobs if j["loaded"] and j["outcome"] == "failed"]
    below = [{"label": j["label"], "note": j["outcome_note"]} for j in jobs if j["loaded"] and j["outcome"] == "below_bar"]
    reg = [r for r in d_register() if r["machine"] == "Owner" and not r["status"].upper().startswith("DONE")]
    tr = d_training().get("latest") or {}
    meta = {}
    try:
        meta = d_board_meta()
    except Exception:
        pass
    return {"needs_owner": [{"id": i["id"], "title": i["title"][:140]} for i in q][:8],
            "needs_owner_count": len(q),
            "failed_jobs": failed,
            "below_bar_jobs": below,
            "owner_tasks": [{"id": r["id"], "item": r["item"][:140]} for r in reg][:6],
            "training": {"run": tr.get("run"), "changed": tr.get("changed"), "result": tr.get("result")},
            "board_sync": {"at": meta.get("exported_at"), "partial": meta.get("partial"), "cards": meta.get("card_count")}}


def d_decisions():
    items = []
    for i in d_queue():
        if i["needs_owner"] and not i.get("dashboard"):
            items.append({"text": "%s %s" % (i["id"], i["title"][:120]), "owner": "Owner", "machine": "Owner",
                          "needs_owner": True, "state": "amber", "ref": {"type": "queue", "id": i["id"]}})
    for j in d_jobs():
        if j["pid"]:
            items.append({"text": "%s running (pid %s)" % (j["label"], j["pid"]), "owner": "home server",
                          "machine": "home server", "needs_owner": False, "state": "green", "ref": {"type": "job", "id": j["label"]}})
        elif j["held"]:
            items.append({"text": "%s held (freeze)" % j["label"], "owner": "Conuco maintainers" if EDITION == "owner" else "your orchestrator",
                          "machine": "home server",
                          "needs_owner": False, "state": "grey", "ref": {"type": "job", "id": j["label"]}})
        elif j["next_run"]:
            oc = j["outcome"]
            tail = " (%s)" % j["outcome_note"] if oc != "ok" else ""
            items.append({"text": "%s next %s%s" % (j["label"], j["next_run"][11:], tail),
                          "owner": "home server", "machine": "home server", "needs_owner": False,
                          "state": {"ok": "green", "below_bar": "amber"}.get(oc, "red"), "ref": {"type": "job", "id": j["label"]}})
    for r in d_register():
        st = r["status"].upper()
        if st.startswith("IN PROGRESS") or st.startswith("ACTIVE"):
            items.append({"text": "%s %s" % (r["id"], r["item"][:120]), "owner": r["owner"], "machine": r["machine"],
                          "needs_owner": r["machine"] == "Owner", "state": "amber" if r["machine"] == "Owner" else "green",
                          "ref": {"type": "register", "id": r["id"]}})
    items.sort(key=lambda x: (not x["needs_owner"], {"red": 0, "amber": 1, "green": 2, "grey": 3}[x["state"]]))
    return items[:40]


CARD_ID_RE = re.compile(r"^TKT-\d{1,6}$")


FARM_CARDS_FIXTURE = False


def adopter_cards():
    return EDITION == "tester" and not FARM_CARDS_FIXTURE


def card_detail(card_id):
    pass
    if adopter_cards():
        return _need_adopter().work_card(card_id)
    if not CARD_ID_RE.match(card_id):
        raise ValueError("bad card id")
    d = read_json(nas("board", "export", "cards", card_id + ".json"))
    p = d.get("properties") or {}
    props = {str(k): ("" if v is None else str(v))[:6000] for k, v in p.items()}
    page = str(d.get("page_id") or "")
    return {"id": props.get("ID") or card_id, "props": props, "page_id": page,
            "url": ("https://board.example/" + page.replace("-", "")) if PAGE_ID_RE.match(page) else "",
            "last_edited": str(d.get("last_edited_time") or props.get("Updated") or "")}


def d_status_mini():
    return read_text(nas("board", "deploy", "STATUS-MINI.md"), 20000)


class NotAvailable(Exception):
    pass


def optional_json(path):
    try:
        return read_json(path)
    except FileNotFoundError:
        raise NotAvailable("not available yet")


def d_cards():
    if adopter_cards():
        return _need_adopter().work_cards()
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=30)
    return {"cards": [c["props"] for c in load_cards() if (parse_ts(c["updated"]) or cutoff) >= cutoff]}


def d_roster():
    if adopter_cards():
        return {"bots": []}
    disabled = set()
    try:
        m = read_json(os.path.join(CFG["release"], "release", "manifest.json"))
        wd = m.get("wake_disabled") or {}
        for v in (wd.values() if isinstance(wd, dict) else [wd]):
            if isinstance(v, list):
                disabled.update(str(x).lower() for x in v)
    except Exception:
        pass
    bots = []
    for pod, names in pod_groups():
        for n in names:
            bots.append({"name": n, "pod": pod, "branch": pod, "environment": bot_directory()[n]["env"],
                         "wake_disabled": n.lower() in disabled or n.lower().replace(" ", "-") in disabled})
    return {"bots": bots}


def d_usage():
    return optional_json(os.path.join(CFG["db"], "usage", "rollup.json"))


def _front(text):
    pass
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end < 0:
        return {}
    out = {}
    for line in text[3:end].splitlines():
        k, sep, v = line.partition(":")
        if not sep or not k.strip() or k.startswith(" "):
            continue
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            v = [x.strip() for x in v[1:-1].split(",") if x.strip()]
        out[k.strip()] = v
    return out


LESSON_CARD_RE = re.compile(r"\b(TKT-\d+)\b")


def lessons_from_brain():
    pass

    root = CFG["brain"]
    today = now_et().date()
    week_start = today - datetime.timedelta(days=today.weekday())
    prev_start = week_start - datetime.timedelta(days=7)
    lessons, violations = [], []
    for shelf in BRAIN_SHELVES:
        for path in sorted(glob.glob(os.path.join(root, shelf, "**", "*.md"), recursive=True)):
            try:
                with open(path, encoding="utf-8") as fh:
                    text = fh.read(24000)
            except OSError:
                continue
            fm = _front(text)
            if fm.get("type") != "lesson":
                continue
            end = text.find("\n---", 3)
            body = text[end + 4:].strip() if end > 0 else ""
            occ = fm.get("occurrences") or []
            occ = occ if isinstance(occ, list) else [occ]
            dates = []
            for o in occ:
                try:
                    dates.append((datetime.date.fromisoformat(o[:10]), o))
                except ValueError:
                    pass
            enforced = fm.get("enforced_by") or []
            enforced = enforced if isinstance(enforced, list) else [enforced]
            tags = fm.get("tags") or []
            tags = " ".join(tags if isinstance(tags, list) else [tags]).lower()
            src = str(fm.get("source", ""))
            source = ("Lessons Exchange" if "exchange" in tags or "exchange" in src.lower() else
                      "Training run" if "train" in tags or "train" in src.lower() else
                      "Scout find" if "scout" in tags or "scout" in src.lower() else "Lab incident")
            card = (LESSON_CARD_RE.findall(str(fm.get("enforcement_ref", ""))) or LESSON_CARD_RE.findall(src) or [""])[0]
            rule = enforced[0].split(":", 1)[-1].strip() if enforced else ""
            lid = str(fm.get("id") or os.path.basename(path)[:-3])
            lessons.append({"id": lid, "title": str(fm.get("title", lid))[:200], "source": source,
                            "partner": str(fm.get("partner", "")), "used_count": len(dates),
                            "last_used": max(d for d, _ in dates).isoformat() if dates else "",
                            "became_rule": bool(enforced), "rule_id": rule[:80], "card": card,
                            "kind": str(fm.get("kind", "")), "ladder": fm.get("ladder", ""),
                            "tier": str(fm.get("tier", "")),
                            "stage": str(fm.get("stage", "")), "enforced_at": str(fm.get("enforced_at", "")),
                            "occ": sorted(d.isoformat() for d, _ in dates),

                            "occ_refs": sorted(str(o) for o in occ), "enforced_by": [str(x) for x in enforced],
                            "enforcement_ref": str(fm.get("enforcement_ref", "")), "source_ref": src,
                            "recurrence_of": str(fm.get("recurrence_of", "")), "modified": str(fm.get("modified", "")),
                            "keeper": str(fm.get("keeper", "")), "tags": tags.split() if tags else [],
                            "shelf": shelf, "body": body[:8000]})
            if str(fm.get("kind", "")).lower() == "sustain":
                continue
            wk = [o for d, o in dates if d >= week_start]
            pv = [o for d, o in dates if prev_start <= d < week_start]
            if wk or pv:
                violations.append({"rule_id": rule or lid, "title": str(fm.get("title", lid))[:200],
                                   "week_count": len(wk), "prev_week_count": len(pv),
                                   "cards": sorted(set(c for o in wk + pv for c in LESSON_CARD_RE.findall(o)))})
    if not lessons:
        raise NotAvailable("not available yet")
    return {"week_of": week_start.isoformat(), "source": "Brain lesson notes", "lessons": lessons,
            "violations": violations}


def subscribed():
    pass

    try:
        return bool(read_json(CFG["subscription"]).get("subscriber"))
    except Exception:
        return CFG.get("layout") == "owner"


LESSON_PUBLIC_KEYS = ("id", "title", "source", "partner", "used_count", "last_used", "became_rule", "rule_id",
                      "kind", "stage", "tier", "shelf")


def lock_lessons(doc, sub):
    pass
    out = dict(doc)
    rows = []
    for lesson in doc.get("lessons") or []:
        lesson = dict(lesson)
        lesson["tier"] = "subscriber" if str(lesson.get("tier", "")).lower() in ("subscriber", "subscribers", "paid") else "free"
        if lesson["tier"] == "subscriber" and not sub:
            lesson = {k: lesson[k] for k in LESSON_PUBLIC_KEYS if k in lesson}
            lesson["locked"] = True
        rows.append(lesson)
    out["lessons"] = rows
    out["subscriber"] = sub
    out["locked_count"] = sum(1 for x in rows if x.get("locked"))
    return out


def d_lessons():
    try:
        doc = optional_json(nas("board", "lessons", "lessons.json"))
    except NotAvailable:
        doc = cached("lessons_brain", 300, lessons_from_brain)
    return lock_lessons(doc, subscribed())


IDEA_RE = re.compile(r"^(Scout intake|X intake|Reddit intake|Scout:|Candidate idea)", re.I)
ADOPTED_RE = re.compile(r"^(ADOPT|BUILD: Adopt)", re.I)
HANDLE_RE = re.compile(r"\(([A-Za-z0-9_]{2,30})[ ,)]")


VERDICT_OK = {"PASS"}


def d_adoption():
    pass



    try:
        return optional_json(os.path.join(CFG["db"], "adoption", "radar.json"))
    except NotAvailable:
        pass
    items, adopted = [], []
    for c in load_cards():
        p = c["props"]
        task, cid, st = str(p.get("Task") or ""), str(p.get("ID") or ""), str(p.get("Status") or "")
        at = str(c.get("updated") or p.get("Updated") or "")[:10]
        if ADOPTED_RE.match(task):
            adopted.append({"id": cid, "title": task[:140], "at": at, "status": st, "card": cid, "via": "board"})
            continue
        if not IDEA_RE.match(task) or "TRIAL" in task.upper() or "synthetic" in task.lower():
            continue
        m = HANDLE_RE.search(task)
        src = m.group(1) if m else ("Reddit" if "reddit" in task.lower() else "Scout scan")
        vr = str(p.get("Verification result") or "").upper()
        sights = [{"source": src, "kind": "account" if m else "site", "verified": False, "at": at}]
        if vr in VERDICT_OK:
            sights.append({"source": str(p.get("Verifier family") or p.get("Verifier") or "verifier"), "kind": "partner", "verified": True, "at": at})
        items.append({"id": cid, "title": task[:140], "sightings": sights, "first_seen": at, "last_seen": at, "card": cid,
                      "status": st, "verdict": vr or "UNVERIFIED"})
    try:
        for q in d_queue():
            if re.search(r"adopt", q.get("title", ""), re.I) and not q.get("needs_owner"):
                dm = re.search(r"(20\d\d-\d\d-\d\d) \d\d:\d\d", q.get("title", "") + " " + q.get("body", ""))
                adopted.append({"id": q["id"], "title": q["title"][:140], "at": dm.group(1) if dm else "", "status": "approved", "card": "", "via": "QUEUE"})
    except Exception:
        pass
    adopted.sort(key=lambda a: a["at"], reverse=True)
    return {"items": items, "adopted": adopted, "source": "board export (no Scout radar file yet)"}


def d_suggestions():
    items = []
    for path in sorted(glob.glob(os.path.join(CFG["db"], "suggestions", "S-*.json"))):
        try:
            items.append(read_json(path))
        except Exception:
            continue
    items.sort(key=lambda x: str(x.get("at", "")), reverse=True)
    return {"items": items[:200]}


def d_incidents():
    items = []
    for path in sorted(glob.glob(nas("board", "incidents", "*.md")), key=os.path.getmtime, reverse=True)[:60]:
        try:
            head = read_text(path, 3000)
        except OSError:
            continue
        title = os.path.basename(path)[:-3]
        for line in head.splitlines():
            if line.startswith("# "):
                title = line[2:].strip()
                break
        cards = sorted(set("TKT-" + n for n in TKT_RE.findall(head)))
        items.append({"at": iso(datetime.datetime.fromtimestamp(os.path.getmtime(path)).astimezone()), "title": title[:200],
                      "card": cards[0] if cards else "", "severity": "", "lessons": [], "rules": [], "resolved_at": None})
    return {"items": items}


def d_outsites():
    try:
        return read_json(os.path.join(CFG["release"], "outsites.json"))
    except FileNotFoundError:
        return {"sites": []}









INVEST_SINGLE_COMPANY_DEFAULT = {"AAPL", "TSLA", "NVDA", "MSFT", "AMZN", "GOOGL", "META"}


def invest_config():
    try:
        c = read_json(os.path.join(CFG["investments"], "config.json"))
    except Exception:
        c = {}
    groups = {str(k): [str(x).upper() for x in v] for k, v in (c.get("groups") or {}).items() if isinstance(v, list)}
    return {"groups": groups, "no_quote": {str(x).upper() for x in c.get("no_quote") or []},
            "single_company": {str(x).upper() for x in c.get("single_company") or []} or INVEST_SINGLE_COMPANY_DEFAULT}
WATCHLIST = [("SPX", "^GSPC", "S&P 500"), ("TSLA", "TSLA", "Tesla"), ("NVDA", "NVDA", "Nvidia"), ("AAPL", "AAPL", "Apple"),
             ("SPACEX", None, "SpaceX (news only unless publicly listed)")]
WATCH_SYM_RE = re.compile(r"^[A-Za-z0-9^.=-]{1,16}$")


def watchlist():
    pass

    try:
        w = read_json(os.path.join(CFG["investments"], "config.json")).get("watch")
    except Exception:
        w = None
    if isinstance(w, list):
        out = []
        for x in w[:20]:
            if isinstance(x, list) and len(x) == 3 and WATCH_SYM_RE.match(str(x[0])) and (x[1] is None or WATCH_SYM_RE.match(str(x[1]))):
                out.append((str(x[0]), x[1] and str(x[1]), str(x[2])[:80]))
        return out
    return WATCHLIST[:1] if EDITION == "tester" else WATCHLIST
QUOTE_TTL = 900
QUOTE_MAX_JUMP = 0.25
HOLD_FILE_RE = re.compile(r"^holdings_(\d{4}-\d{2}-\d{2})\.csv$")
VESTED_RE = re.compile(r"vested balance\s+([\d,]+(?:\.\d+)?)\s+of\s+([\d,]+(?:\.\d+)?)", re.I)
_QUOTES = {"at": 0, "data": {}}
_QUOTE_LOCK = threading.Lock()


def _num(v):
    try:
        return float(str(v).replace(",", "").replace("$", "").strip())
    except ValueError:
        return None


def invest_dirs():
    base = CFG["investments"]
    drop = os.path.join(base, "drop")
    try:
        os.makedirs(drop, exist_ok=True)
    except OSError:
        pass
    return base, drop


def read_holdings_csv(path):
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            r = {str(k).strip().lower(): (v or "").strip() for k, v in r.items() if k}
            if not r.get("symbol"):
                continue
            rows.append({"account": r.get("account", ""), "symbol": r["symbol"].upper(), "name": r.get("name", ""),
                         "asset_class": r.get("asset_class", ""), "qty": _num(r.get("qty")), "price": _num(r.get("price")),
                         "market_value": _num(r.get("market_value")), "as_of": r.get("as_of", ""), "note": r.get("note", "")})
    return rows


def fetch_quote(yahoo_symbol):
    pass
    url = "https://query1.finance.yahoo.com/v8/finance/chart/%s?range=1mo&interval=1d" % urllib.request.quote(yahoo_symbol)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Conuco dashboard)"})
    with urllib.request.urlopen(req, timeout=6) as r:
        res = json.loads(r.read())["chart"]["result"][0]
    meta = res.get("meta") or {}
    price = meta.get("regularMarketPrice")
    t = meta.get("regularMarketTime")
    tz = datetime.timezone(datetime.timedelta(seconds=int(meta.get("gmtoffset") or 0)))
    mday = datetime.datetime.fromtimestamp(t, tz).date() if t else None
    stamps = res.get("timestamp") or []
    closes = ((res.get("indicators") or {}).get("quote") or [{}])[0].get("close") or []

    before = [c for ts, c in zip(stamps, closes) if c is not None and mday and datetime.datetime.fromtimestamp(ts, tz).date() < mday]
    prev = before[-1] if before else None
    week = before[-5] if len(before) >= 5 else None
    return {"price": price, "chg_day_pct": (100.0 * (price - prev) / prev) if price and prev else None,
            "chg_week_pct": (100.0 * (price - week) / week) if price and week else None,
            "prev_close": prev, "at": datetime.datetime.fromtimestamp(t).astimezone().isoformat(timespec="minutes") if t else None}


def get_quotes(symbols):
    pass
    want = sorted(set(symbols))
    with _QUOTE_LOCK:
        fresh = time.time() - _QUOTES["at"] < QUOTE_TTL and all(s in _QUOTES["data"] for s in want)
        if fresh or not CFG.get("quotes"):
            return {s: _QUOTES["data"].get(s) for s in want}
    out = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futs = {pool.submit(fetch_quote, s): s for s in want}
        for f in concurrent.futures.as_completed(futs):
            try:
                out[futs[f]] = f.result()
            except Exception as e:
                out[futs[f]] = {"error": type(e).__name__ + ": " + str(e)[:80]}
    with _QUOTE_LOCK:
        _QUOTES["data"].update(out)
        _QUOTES["at"] = time.time()
    return out


def build_portfolio(rows, quotes=None, groups=None, config=None):
    pass
    quotes = quotes or {}
    cfg = config or invest_config()
    groups = cfg["groups"] if groups is None else groups
    no_quote, singles_set = cfg["no_quote"], cfg["single_company"]
    flags = []
    by = {}
    for r in rows:
        b = by.setdefault(r["symbol"], {"symbol": r["symbol"], "name": r["name"], "asset_class": r["asset_class"], "lots": []})
        b["lots"].append(r)
        b["name"] = b["name"] or r["name"]
        b["asset_class"] = b["asset_class"] or r["asset_class"]
    out_rows = []
    for sym, b in by.items():
        lots = b["lots"]
        qty = sum(l["qty"] or 0 for l in lots)
        csv_value = sum((l["market_value"] if l["market_value"] is not None else (l["qty"] or 0) * (l["price"] or 0)) for l in lots)
        prices = sorted(set(round(l["price"], 4) for l in lots if l["price"] is not None))
        conflict = len(prices) > 1
        if conflict:
            flags.append({"symbol": sym, "kind": "two_prices", "text": "%s has %d prices across accounts (%s)" % (
                sym, len(prices), ", ".join("%s %s" % (l["account"], l["price"]) for l in lots))})
        q = quotes.get(sym) or {}
        live = q.get("price")
        source = "csv"
        if live and sym not in no_quote:
            ref = (csv_value / qty) if qty else None
            if ref and abs(live - ref) / ref > QUOTE_MAX_JUMP:
                flags.append({"symbol": sym, "kind": "quote_rejected", "text": "%s live quote %.2f is over 25%% off the CSV price %.2f; kept the CSV price" % (sym, live, ref)})
                live = None
            else:
                source = "live"
                if ref and abs(live - ref) / ref > 0.05:
                    flags.append({"symbol": sym, "kind": "quote_check", "text": "%s live quote %.2f is %.1f%% %s the CSV price %.2f; check the quote before relying on it" % (
                        sym, live, 100.0 * abs(live - ref) / ref, "below" if live < ref else "above", ref)})
        value = qty * live if source == "live" else csv_value
        accounts = []
        for l in lots:
            lv = (l["qty"] or 0) * live if source == "live" else (l["market_value"] if l["market_value"] is not None else (l["qty"] or 0) * (l["price"] or 0))
            accounts.append({"account": l["account"], "qty": l["qty"], "csv_price": l["price"], "csv_value": l["market_value"],
                             "value": round(lv, 2), "as_of": l["as_of"], "note": l["note"]})
        as_of = max([l["as_of"] for l in lots if l["as_of"]] or [""])
        out_rows.append({"symbol": sym, "name": b["name"], "asset_class": b["asset_class"], "qty": round(qty, 6),
                         "price": round(live, 4) if source == "live" else (round(csv_value / qty, 4) if qty else None),
                         "csv_prices": prices, "price_conflict": conflict, "price_source": source,
                         "quote_at": q.get("at") if source == "live" else None, "no_public_quote": sym in no_quote,
                         "value": round(value, 2), "csv_value": round(csv_value, 2), "as_of": as_of,
                         "accounts": sorted(accounts, key=lambda a: -a["value"]),
                         "groups": [g for g, members in groups.items() if sym in members]})
    total = sum(r["value"] for r in out_rows)
    total_csv = sum(r["csv_value"] for r in out_rows)
    out_rows.sort(key=lambda r: -r["value"])
    for i, r in enumerate(out_rows):
        r["rank"] = i + 1
        r["pct"] = round(100.0 * r["value"] / total, 4) if total else 0
    grp = []
    for g, members in groups.items():
        mem = [r for r in out_rows if r["symbol"] in members]
        if mem:
            v = sum(r["value"] for r in mem)
            grp.append({"name": g, "members": [r["symbol"] for r in mem], "value": round(v, 2),
                        "pct": round(100.0 * v / total, 4) if total else 0})
    accts = {}
    for r in rows:
        a = accts.setdefault(r["account"], {"account": r["account"], "value": 0.0, "csv_value": 0.0, "holdings": [], "vested": None, "as_of": ""})
        row = next(x for x in out_rows if x["symbol"] == r["symbol"])
        lot = next(x for x in row["accounts"] if x["account"] == r["account"] and x["qty"] == r["qty"])
        a["value"] += lot["value"]
        a["csv_value"] += lot["csv_value"] or 0
        a["holdings"].append({"symbol": r["symbol"], "name": r["name"], "asset_class": r["asset_class"], "qty": r["qty"],
                              "value": lot["value"], "note": r["note"], "price_source": row["price_source"]})
        a["as_of"] = max(a["as_of"], r["as_of"])
        m = VESTED_RE.search(r["note"] or "")
        if m:
            a["vested"] = {"vested": _num(m.group(1)), "of": _num(m.group(2))}
    accounts = sorted(accts.values(), key=lambda a: -a["value"])
    for a in accounts:
        a["value"] = round(a["value"], 2)
        a["csv_value"] = round(a["csv_value"], 2)
        a["pct"] = round(100.0 * a["value"] / total, 4) if total else 0
        a["holdings"].sort(key=lambda h: -h["value"])
    classes = {}
    for r in out_rows:
        c = classes.setdefault(r["asset_class"] or "Other", {"asset_class": r["asset_class"] or "Other", "value": 0.0, "symbols": []})
        c["value"] += r["value"]
        c["symbols"].append(r["symbol"])
    cls = sorted(classes.values(), key=lambda c: -c["value"])
    for c in cls:
        c["value"] = round(c["value"], 2)
        c["pct"] = round(100.0 * c["value"] / total, 4) if total else 0
    singles = [r for r in out_rows if r["symbol"] in singles_set]
    conc = {"top2_pct": round(sum(r["pct"] for r in out_rows[:2]), 4), "top2": [r["symbol"] for r in out_rows[:2]],
            "largest_company": ({"symbol": singles[0]["symbol"], "name": singles[0]["name"], "pct": singles[0]["pct"]} if singles else None)}
    return {"total": round(total, 2), "total_csv": round(total_csv, 2), "symbols": len(out_rows), "rows": out_rows,
            "groups": grp, "accounts": accounts, "classes": cls, "concentration": conc, "flags": flags}


def invest_history(drop, files):
    pass
    base = os.path.dirname(drop)
    log = os.path.join(base, "snapshots.jsonl")
    seen = {}
    try:
        with open(log, encoding="utf-8") as fh:
            for line in fh:
                try:
                    s = json.loads(line)
                    seen[s["date"]] = s
                except Exception:
                    continue
    except OSError:
        pass
    for date, path in files:
        if date in seen:
            continue
        p = build_portfolio(read_holdings_csv(path), quotes={}, groups={}, config={"groups": {}, "no_quote": set(), "single_company": set()})
        snap = {"date": date, "file": os.path.basename(path), "total": p["total_csv"],
                "by_symbol": {r["symbol"]: r["csv_value"] for r in p["rows"]}, "recorded": iso()}
        try:
            with open(log, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(snap) + "\n")
        except OSError:
            pass
        seen[date] = snap
    return [seen[d] for d in sorted(seen)]


def d_holdings():

    base, drop = invest_dirs()
    files = []
    for path in glob.glob(os.path.join(drop, "*.csv")):
        m = HOLD_FILE_RE.match(os.path.basename(path))
        if m:
            files.append((m.group(1), path))
    files.sort()
    wl = watchlist()
    watch_syms = [w[1] for w in wl if w[1]]
    out = {"drop": drop, "files": [os.path.basename(p) for _, p in files], "as_of": None, "rows": []}
    if files:
        rows = read_holdings_csv(files[-1][1])
        quotable = sorted(set(r["symbol"] for r in rows) - invest_config()["no_quote"])
        q = get_quotes(quotable + watch_syms)
        out.update(build_portfolio(rows, quotes=q))
        out["as_of"] = files[-1][0]
        out["latest_file"] = os.path.basename(files[-1][1])
        out["history"] = invest_history(drop, files)
    else:
        q = get_quotes(watch_syms)
    out["quotes_at"] = datetime.datetime.fromtimestamp(_QUOTES["at"]).astimezone().isoformat(timespec="minutes") if _QUOTES["at"] else None
    out["watch"] = [dict({"symbol": w[0], "name": w[2], "quote": w[1]}, **(q.get(w[1]) or {} if w[1] else {"note": "news only"})) for w in wl]
    return out


def suggest(body):
    raw = str(body.get("raw", "")).strip().replace("\u2014", "-")
    kws = body.get("keywords") or []
    if not raw or len(raw) > 2000:
        raise ValueError("raw text required, at most 2000 characters")
    if not isinstance(kws, list) or len(kws) > 20 or any(not isinstance(k, str) or len(k) > 40 for k in kws):
        raise ValueError("keywords: list of at most 20 short strings")
    folder = os.path.join(CFG["db"], "suggestions")
    with WRITE_LOCK:
        os.makedirs(folder, exist_ok=True)
        nums = [int(m.group(1)) for m in (re.match(r"S-(\d+)\.json$", os.path.basename(f)) for f in glob.glob(os.path.join(folder, "S-*.json"))) if m]
        n = max(nums or [0]) + 1
        rec = {"id": "S-%d" % n, "at": iso(), "raw": raw, "keywords": [k.strip() for k in kws if k.strip()],
               "topic": "", "sources": [], "learn": "", "card": "", "findings": [], "by": "Owner (dashboard)"}
        fd = os.open(os.path.join(folder, "S-%d.json" % n), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            os.write(fd, (json.dumps(rec, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        finally:
            os.close(fd)
    return {"id": rec["id"]}


POD_ORDER = ("Research", "Knowledge", "Governance", "Relay", "Build", "Front")

FALLBACK_PODS = {
    "Router": ("Relay", "Private"), "Trigger": ("Relay", "Shadow"),
    "Scout": ("Research", "Private"), "Researcher": ("Research", "Private"), "Reader": ("Research", "Private"),
    "Analyst": ("Research", "Private"), "Checker": ("Research", "Private"), "Collector": ("Research", "Private"),
    "Explorer": ("Research", "Shadow"), "Surveyor": ("Research", "Shadow"),
    "Librarian": ("Knowledge", "Private"), "Indexer": ("Knowledge", "Private"),
    "Archivist": ("Knowledge", "Shadow"), "Curator": ("Knowledge", "Shadow"),
    "Auditor": ("Governance", "Private"), "Reviewer": ("Governance", "Private"), "Policy": ("Governance", "Private"),
    "Monitor": ("Governance", "Private"), "Observer": ("Governance", "Shadow"),
    "Builder": ("Build", "Private"), "Tester": ("Build", "Private"),
    "Writer": ("Front", "Private"), "Editor": ("Front", "Private"), "Greeter": ("Front", "Private"),
    "Designer": ("Front", "Shadow"),
}


def bot_directory():
    pass

    def build():
        out = {}
        for path in glob.glob(os.path.join(CFG["release"], "profiles", "*-rules3.txt")):
            try:
                head = read_text(path, 2000)
            except OSError:
                continue
            m1 = re.search(r"I am ([^,.]+)", head)
            m2 = re.search(r"POD:\s*([A-Za-z]+)", head)
            m3 = re.search(r"ENVIRONMENT:\s*([A-Za-z]+)", head)
            if not m1:
                continue
            env = (m3.group(1) if m3 else "Private").capitalize()
            pod = m2.group(1).capitalize() if m2 else "None"
            out[m1.group(1).strip()] = {"pod": pod, "env": env}
        if not out:
            for n, (pod, env) in FALLBACK_PODS.items():
                out[n] = {"pod": pod, "env": env}
        return out
    return cached("botdir", 600, build)


def pod_groups():
    groups = {}
    for name, info in bot_directory().items():
        groups.setdefault(info["pod"], []).append(name)
    order = [p for p in POD_ORDER if p in groups] + sorted(p for p in groups if p not in POD_ORDER)
    return [(p, sorted(groups[p], key=str.lower)) for p in order]


def bot_pods():
    return {n.lower(): i["pod"] for n, i in bot_directory().items()}


def d_graph():
    pass
    if adopter_cards():
        return {"nodes": [], "edges": []}
    def build():
        cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=60)
        week = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=7)
        nodes, edges, index = [], [], {}
        for pod, names in pod_groups():
            for n in names:
                index[n.lower()] = len(nodes)
                nodes.append({"k": "bot", "g": pod, "n": n, "w": 1.0, "a": False, "p": pod})
        for c in load_cards():
            ts = parse_ts(c["updated"])
            awake = bool(ts and ts >= cutoff)
            recent = bool(ts and ts >= week)
            i = len(nodes)
            nodes.append({"k": "card", "g": c["lane"] or ("Shadow" if c["environment"] == "Shadow" else "Other"),
                          "n": c["id"], "w": 0.6 if recent else 0.25, "a": awake,
                          "v": c["verification"][:4]})
            for who in (c["producer"], c["next_owner"]):
                j = index.get((who or "").lower())
                if j is not None:
                    edges.append([i, j])
                    if awake:
                        nodes[j]["a"] = True
                    nodes[j]["w"] = min(3.0, nodes[j]["w"] + (0.05 if recent else 0.01))
        return {"nodes": nodes, "edges": edges[:6000]}
    return cached("graph", 120, build)


KNOWLEDGE_TARGET_KB = 2_000_000


def d_knowledge():
    pass
    def build():
        areas = []
        for root, tag in ((nas("sources", "text"), "public"), (nas("sources", "local"), "local")):
            try:
                names = sorted(os.listdir(root))
            except OSError:
                continue
            for name in names:
                path = os.path.join(root, name)
                if name.startswith(".") or not os.path.isdir(path):
                    continue
                docs, size = 0, 0
                for dirpath, _dirs, files in os.walk(path):
                    for f in files:
                        if f.startswith("."):
                            continue
                        try:
                            size += os.stat(os.path.join(dirpath, f)).st_size
                            docs += 1
                        except OSError:
                            pass
                areas.append({"name": name, "docs": docs, "kb": size // 1024, "kind": tag})
        chunks = 0
        try:
            chunks = int(read_json(os.path.join(CFG["beta"], "index", "index-meta.json")).get("n", 0))
        except Exception:
            pass
        total_kb = sum(a["kb"] for a in areas)
        import math
        growth = min(1.0, math.sqrt(total_kb / float(KNOWLEDGE_TARGET_KB))) if total_kb else 0.0
        areas.sort(key=lambda a: a["kb"], reverse=True)
        return {"areas": areas, "total_docs": sum(a["docs"] for a in areas), "total_kb": total_kb,
                "index_chunks": chunks, "growth": round(growth, 3), "target_kb": KNOWLEDGE_TARGET_KB}

    return cached_warm("knowledge", 600, build, stale=3600)


BG_LINK_RE = re.compile(r"\[\[([A-Za-z0-9_.-]{1,120})(?:\|[^\]]*)?\]\]")
BG_NOTE_RE = re.compile(r"\bnote:([A-Za-z0-9_.-]{1,120})")
BG_CARD_RE = re.compile(r"\b(?:card:)?(TKT-\d{1,6})\b")


def d_brain_graph():
    pass



    def build():
        bi = d_brain_index()
        if not bi.get("ok"):
            return {"ok": False, "error": bi.get("error") or "index not readable"}
        nodes, edges, seen, eseen, by_id = [], [], set(), set(), {}
        def node(nid, **kw):
            if nid in seen:
                return
            seen.add(nid)
            d = {"id": nid}
            d.update(kw)
            nodes.append(d)
            by_id[nid] = d
        def edge(a, b, kind):
            if a == b or a not in seen or b not in seen:
                return
            key = (min(a, b), max(a, b), kind)
            if key in eseen:
                return
            eseen.add(key)
            edges.append({"s": a, "t": b, "k": kind})
        div_class = {}
        for c in bi.get("classes", []):
            node("C:" + c["id"], t="class", label=c["name"], cls=c["id"], n=c.get("notes", 0) + c.get("sources", 0))
            for dv in c.get("divisions", []):
                node("D:" + dv["id"], t="division", label=dv["name"], cls=c["id"], n=dv.get("notes", 0) + dv.get("sources", 0))
                edge("C:" + c["id"], "D:" + dv["id"], "filed")
                div_class[dv["id"]] = c["id"]
        items = bi.get("items", [])[:3000]
        notes = []
        for it in items:
            nid = "N:" + it["id"]
            cls = div_class.get(it.get("division"), "")
            node(nid, t=(it.get("kind") or "item"), label=(it.get("title") or it["id"])[:120], note=it["id"], cls=cls,
                 div=it.get("division", ""), topic=(it.get("topic") or "")[:120])
            edge("D:" + it.get("division", ""), nid, "filed")
            if it.get("kind") == "note" and str(it.get("path", "")).endswith(".md"):
                notes.append(it)
        cards = {}
        root = os.path.realpath(CFG["nas"])
        for it in notes[:1500]:
            full = os.path.realpath(os.path.join(root, it["path"]))
            if not full.startswith(root + os.sep):
                continue
            try:
                text = read_text(full, 60000)
            except Exception:
                continue
            nid = "N:" + it["id"]
            mm = re.search(r"^modified:\s*(\d{4}-\d{2}-\d{2})", text, re.M)
            if mm and nid in by_id:
                by_id[nid]["mod"] = mm.group(1)
            refs = set(BG_LINK_RE.findall(text)) | set(BG_NOTE_RE.findall(text))
            for ln in text.splitlines()[:40]:
                if ln.startswith(("recurrence_of:", "supersedes:")):
                    refs |= set(re.findall(r"[A-Za-z0-9_.-]{2,120}", ln.split(":", 1)[1].replace("note:", " ")))
            for r in refs:
                if r != it["id"] and ("N:" + r) in seen:
                    edge(nid, "N:" + r, "link")
            for cid in sorted(set(BG_CARD_RE.findall(text)))[:12]:
                cards.setdefault(cid, set()).add(nid)
        for cid, ns in sorted(cards.items()):
            node("K:" + cid, t="card", label=cid, cls="card")
            for n in ns:
                edge(n, "K:" + cid, "cites")
        counts = {}
        for n in nodes:
            counts[n["t"]] = counts.get(n["t"], 0) + 1
        return {"ok": True, "generation": bi.get("generation"), "published_at": bi.get("published_at"),
                "classes": [{"id": c["id"], "name": c["name"]} for c in bi.get("classes", [])],
                "nodes": nodes, "edges": edges, "counts": counts,
                "links": sum(1 for e in edges if e["k"] == "link"), "cites": sum(1 for e in edges if e["k"] == "cites")}



    return cached_warm("brain_graph", 600, build, stale=3600)


def d_brain_canopy():
    pass


    g = d_brain_graph()
    if not isinstance(g, dict) or not g.get("ok"):
        return {"ok": False, "error": "brain graph not available"}
    nodes, n = [], 0
    for x in g.get("nodes") or []:
        t = x.get("t")
        if t == "class":
            continue
        if t == "division":
            nodes.append({"id": x.get("id"), "t": "division", "label": "", "cls": x.get("cls")})
        elif x.get("cls") and x.get("cls") != "card":
            n += 1
            nodes.append({"id": "i%d" % n, "t": t, "cls": x.get("cls"), "div": x.get("div") or ""})
    return {"ok": True, "generation": g.get("generation"), "classes": [{"id": c.get("id"), "name": ""} for c in g.get("classes") or []],
            "nodes": nodes, "edges": []}


BRAIN_SHELVES = ("system", "vendor", "admin", "garden", "knowledge")
BRAIN_MERGE_TIMES = ((7, 13), (19, 13))


def d_brain():
    pass


    def build():
        root = CFG["brain"]
        shelves = []
        for s in BRAIN_SHELVES:
            n = 0
            for dirpath, _dirs, files in os.walk(os.path.join(root, s)):
                n += sum(1 for f in files if f.endswith(".md") and not f.startswith("."))
            shelves.append({"shelf": s, "notes": n})
        held = sorted(os.path.basename(f)[:-11] for f in glob.glob(os.path.join(root, "_staging", "_rejected", "*.reason.txt")))
        last = None
        logs = sorted(glob.glob(os.path.join(root, "_staging", "_merge-log", "merge-*.json")))
        if logs:
            try:
                d = read_json(logs[-1])
                last = {"run": d.get("run"), "accepted": len(d.get("accepted") or []),
                        "rejected": len(d.get("rejected") or []), "unchanged": d.get("unchanged"),
                        "still_held": len(d.get("still_held") or [])}
            except Exception:
                pass
        now = now_et()
        nxt = None
        for add in (0, 1):
            day = now + datetime.timedelta(days=add)
            for h, mi in BRAIN_MERGE_TIMES:
                c = day.replace(hour=h, minute=mi, second=0, microsecond=0)
                if c > now and nxt is None:
                    nxt = c
        classes = []
        try:
            for line in read_text(os.path.join(root, "CATALOG.md"), 200000).splitlines():
                m = re.match(r"^\|?\s*(\d{3})\s*\|\s*([^|]+?)\s*\|\s*(\d+)\s*\|", line)
                if m:
                    classes.append({"call": m.group(1), "name": m.group(2)[:60], "notes": int(m.group(3))})
        except Exception:
            pass
        return {"shelves": shelves, "total_notes": sum(s["notes"] for s in shelves), "held": held[:20],
                "held_count": len(held), "last_merge": last,
                "next_merge": iso(nxt) if nxt else None, "classes": classes[:20]}
    return cached("brain", 60, build)


def d_console():
    pass
    url = CFG["console"]
    try:
        with urllib.request.urlopen(url + "/api/status", timeout=3) as r:
            st = json.loads(r.read())
        keep = ("model", "ollama", "proxy_port", "version", "up", "loaded", "ollama_version", "worker",
                "loaded_models", "tasks", "last_activity", "error")
        return {"up": True, "url": url, "status": {k: st.get(k) for k in keep if k in st}}
    except Exception as e:
        return {"up": False, "url": url, "error": str(e)[:200]}


def d_brain_rd():
    pass
    return cached("brain_rd", 3600, lambda: read_json(os.path.join(HERE, "data", "brain-rd.json")))


BI_CLASS_RE = re.compile(r"^\|\s*\[(\d{3})\]\([^)]*\)\s*\|\s*([^|]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|")
BI_DIV_RE = re.compile(r"^\|\s*\[(\d{3})\]\([^)]*\)\s*\|\s*([^|]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*([^|]*?)\s*\|")


def _bi_lines(path, limit=200):
    pass
    try:
        out = []
        for ln in read_text(path, 100000).splitlines():
            ln = ln.strip()
            if not ln or ln.startswith("#") or ln.startswith("---"):
                continue
            out.append(re.sub(r"^[-*]\s+", "", ln)[:300])
        return out[:limit]
    except Exception:
        return None


def d_brain_index():
    pass



    def build():
        nas = CFG["nas"]
        try:
            cur = read_json(os.path.join(nas, "index", "current.json"))
            rel = str(cur.get("current") or "")
            if not re.match(r"^index/generations/[0-9A-Za-z]{8,40}$", rel):
                return {"ok": False, "error": "index pointer refused"}
            gen = os.path.join(nas, rel)
        except FileNotFoundError:
            return {"ok": False, "error": "no library index yet"}
        except Exception as e:
            return {"ok": False, "error": "index not reachable (%s)" % type(e).__name__}
        classes = []
        try:
            for ln in read_text(os.path.join(gen, "INDEX.md"), 200000).splitlines():
                m = BI_CLASS_RE.match(ln)
                if not m:
                    continue
                c = {"id": m.group(1), "name": m.group(2)[:80], "notes": int(m.group(4)), "sources": int(m.group(5)), "divisions": []}
                try:
                    for dl in read_text(os.path.join(gen, c["id"], "INDEX.md"), 200000).splitlines():
                        d = BI_DIV_RE.match(dl)
                        if d:
                            c["divisions"].append({"id": d.group(1), "name": d.group(2)[:80], "notes": int(d.group(3)),
                                                   "sources": int(d.group(4)), "scope": d.group(5)[:200]})
                except Exception:
                    pass
                classes.append(c)
        except Exception as e:
            return {"ok": False, "error": "index unreadable: %s" % str(e)[:160]}
        items = []
        try:
            with open(os.path.join(gen, "assignments.csv"), newline="", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    if r.get("outcome") != "ASSIGNED":
                        continue
                    items.append({k: (r.get(k) or "")[:240] for k in ("kind", "id", "title", "path", "division", "topic",
                                                                       "source", "date", "status", "owner")})
                    if len(items) >= 5000:
                        break
        except Exception:
            pass
        cards = {}
        def clip(v, n=600):
            if isinstance(v, str):
                return v[:n]
            if isinstance(v, list):
                return [clip(x, n) for x in v[:20]]
            if isinstance(v, dict):
                return {str(k)[:40]: clip(x, n) for k, x in list(v.items())[:10]}
            return v if isinstance(v, (int, float, bool)) or v is None else str(v)[:n]
        try:
            with os.scandir(os.path.join(nas, "cards")) as it:
                names = [e.name for e in it if e.name.endswith(".json") and not e.name.startswith(".") and e.name != "paths.json"][:5000]
        except Exception:
            names = []
        for name in sorted(names):
            try:
                c = json.loads(read_text(os.path.join(nas, "cards", name), 64000))
                cid = str(c.get("id") or name[:-5])[:120]
                cards[cid] = {k: clip(c.get(k)) for k in ("title", "summary", "keys", "note", "sources", "questions", "status", "updated")}
            except Exception:
                continue
        paths = None
        try:
            paths = read_json(os.path.join(nas, "cards", "paths.json"))
        except Exception:
            pass
        return {"ok": True, "generation": os.path.basename(cur["current"]), "published_at": cur.get("published_at"),
                "version": cur.get("version"), "classes": classes, "items": items, "cards": cards,
                "today": _bi_lines(os.path.join(nas, "today.md"), 20), "gaps": _bi_lines(os.path.join(nas, "gaps.md")),
                "paths": paths if isinstance(paths, list) else None}
    return cached_warm("brain_index", 300, build)


def d_brain_index_summary():
    pass

    bi = d_brain_index()
    if not isinstance(bi, dict) or bi.get("ok") is False:
        return bi
    items = bi.get("items") or []
    return {"ok": True, "generation": bi.get("generation"), "published_at": bi.get("published_at"), "version": bi.get("version"),
            "classes": bi.get("classes") or [], "item_count": len(items), "card_count": len(bi.get("cards") or {}),
            "today": bi.get("today"), "gaps": bi.get("gaps")}







HW_PROTOCOLS = ("vnc", "rdp", "https", "smb", "ssh")
HW_DEFAULT_PORT = {"vnc": 5900, "rdp": 3389, "https": 443, "smb": 445, "ssh": 22}
HW_PATH_PROTOCOLS = ("https", "smb")
HW_ICONS = ("mac-mini", "nas", "server", "desktop", "laptop", "network")
HW_DEVICE_KEYS = {"id", "name", "role", "host", "aliases", "icon", "actions", "health", "notes"}
HW_ACTION_KEYS = {"label", "protocol", "port", "path", "primary", "user", "requires_open_port"}
HW_SENSITIVE_RE = re.compile(r"pass|secret|token|key|credential|cookie", re.I)
HW_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")
HW_HOST_RE = re.compile(r"^(?=.{1,253}$)[A-Za-z0-9][A-Za-z0-9_-]{0,62}(?:\.[A-Za-z0-9_-]{1,63})*$")
HW_IPV6_RE = re.compile(r"^[0-9A-Fa-f:]{2,39}$")
HW_PATH_RE = re.compile(r"^[A-Za-z0-9._~/-]{0,200}$")
HW_USER_RE = re.compile(r"^[a-z_][a-z0-9._-]{0,31}$")
HW_RDP_ROUTE = re.compile(r"^/api/hardware/rdp/([a-z0-9][a-z0-9-]{0,40})/(\d{1,2})\.rdp$")
HW_SELF_MSG = "You're on this machine. Launch from another device to test remote access."
_HW_POOL = concurrent.futures.ThreadPoolExecutor(max_workers=8)


class HardwareSelf(Exception):
    pass


def _hw_port(v):
    return isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= 65535


def _hw_bracket(host):
    return "[%s]" % host if ":" in host else host


def hw_url(protocol, host, port, path="", user=""):
    pass
    h = _hw_bracket(host)
    hp = h if port == HW_DEFAULT_PORT[protocol] else "%s:%d" % (h, port)
    p = path.strip("/")
    if protocol == "vnc":
        return "vnc://" + hp
    if protocol == "https":
        return "https://" + hp + ("/" + p if p else "")
    if protocol == "smb":
        return "smb://" + hp + ("/" + p if p else "")
    if protocol == "ssh":
        return "ssh://" + (user + "@" if user else "") + hp
    if protocol == "rdp":
        return "rdp://full%%20address=s:%s:%d" % (h, port)
    raise ValueError("unknown protocol")


def hw_rdp_file(host, port):
    pass
    return "full address:s:%s:%d\r\n" % (_hw_bracket(host), port)


def _hw_err(i, ident, msg):
    return "device #%d%s: %s" % (i + 1, (" '%s'" % ident) if ident else "", msg)


def _hw_secret_keys(obj):
    return [k for k in obj if HW_SENSITIVE_RE.search(str(k))]


def hw_validate(raw, i):
    pass
    if not isinstance(raw, dict):
        return None, _hw_err(i, "", "entry must be an object")
    ident = raw.get("id")
    label = ident if isinstance(ident, str) and HW_ID_RE.match(ident) else ""

    def bad(msg):
        return None, _hw_err(i, label, msg)
    if _hw_secret_keys(raw):
        return bad("credentials never go in the registry (field '%s')" % _hw_secret_keys(raw)[0])
    extra = sorted(set(raw) - HW_DEVICE_KEYS)
    if extra:
        return bad("unknown field '%s'" % extra[0])
    if not label:
        return bad("id must be a lowercase slug (a-z, 0-9, -), up to 41 characters")
    for k in ("name", "role"):
        v = raw.get(k)
        if not isinstance(v, str) or not v.strip() or len(v) > 80:
            return bad("%s must be text of 1 to 80 characters" % k)
    host = raw.get("host")
    if not isinstance(host, str) or not (HW_HOST_RE.match(host) or (":" in host and HW_IPV6_RE.match(host))):
        return bad("host must be a hostname or IP address")
    aliases = raw.get("aliases", [])
    if not isinstance(aliases, list) or len(aliases) > 5 or not all(isinstance(a, str) and HW_HOST_RE.match(a) for a in aliases):
        return bad("aliases must be a list of up to 5 hostnames")
    if raw.get("icon") not in HW_ICONS:
        return bad("icon must be one of " + ", ".join(HW_ICONS))
    notes = raw.get("notes", "")
    if not isinstance(notes, str) or len(notes) > 600:
        return bad("notes must be text up to 600 characters")
    health = raw.get("health")
    if not isinstance(health, dict) or set(health) - {"port", "timeout_ms"}:
        return bad("health must be an object with port and timeout_ms")
    if not _hw_port(health.get("port")):
        return bad("health.port must be an integer 1 to 65535")
    tmo = health.get("timeout_ms")
    if not (isinstance(tmo, int) and not isinstance(tmo, bool) and 50 <= tmo <= 10000):
        return bad("health.timeout_ms must be an integer 50 to 10000")
    acts = raw.get("actions")
    if not isinstance(acts, list) or not 1 <= len(acts) <= 8:
        return bad("actions must be a list of 1 to 8 actions")
    out = []
    for j, a in enumerate(acts):
        where = "actions[%d]" % j
        if not isinstance(a, dict):
            return bad(where + " must be an object")
        if _hw_secret_keys(a):
            return bad("credentials never go in the registry (%s.%s)" % (where, _hw_secret_keys(a)[0]))
        extra = sorted(set(a) - HW_ACTION_KEYS)
        if extra:
            return bad("%s has unknown field '%s'" % (where, extra[0]))
        lab = a.get("label")
        if not isinstance(lab, str) or not lab.strip() or len(lab) > 40:
            return bad(where + ".label must be text of 1 to 40 characters")
        proto = a.get("protocol")
        if proto not in HW_PROTOCOLS:
            return bad("%s.protocol '%s' is not one of %s" % (where, proto, ", ".join(HW_PROTOCOLS)))
        port = a.get("port", HW_DEFAULT_PORT[proto])
        if not _hw_port(port):
            return bad(where + ".port must be an integer 1 to 65535")
        path = a.get("path", "")
        if not isinstance(path, str) or not HW_PATH_RE.match(path) or ".." in path:
            return bad(where + ".path may hold only letters, digits and . _ ~ / -")
        if path and proto not in HW_PATH_PROTOCOLS:
            return bad(where + ".path is only for https and smb")
        user = a.get("user", "")
        if not isinstance(user, str) or (user and not HW_USER_RE.match(user)):
            return bad(where + ".user must be a plain user name")
        if user and proto != "ssh":
            return bad(where + ".user is only for ssh")
        prim, req = a.get("primary", False), a.get("requires_open_port", False)
        if not isinstance(prim, bool) or not isinstance(req, bool):
            return bad(where + ".primary and .requires_open_port must be true or false")
        out.append({"label": lab.strip(), "protocol": proto, "port": port, "path": path, "user": user,
                    "primary": prim, "requires_open_port": req, "url": hw_url(proto, host, port, path, user)})
    if sum(1 for a in out if a["primary"]) != 1:
        return bad("exactly one action must be primary")
    return {"id": ident, "name": raw["name"].strip(), "role": raw["role"].strip(), "host": host, "aliases": list(aliases),
            "icon": raw["icon"], "actions": out, "health": {"port": health["port"], "timeout_ms": tmo},
            "notes": notes.strip()}, None


def hw_load():
    pass
    def build():
        path = CFG["hardware"]
        if OVERLAY and path.startswith(OVERLAY + os.sep) and not _overlay_exact(path):
            return {"devices": [], "errors": ["registry file refused: it is a link inside the overlay"]}
        try:
            raw = read_json(path)
        except FileNotFoundError:
            return {"devices": [], "errors": ["registry file not found: " + os.path.basename(path)]}
        except (ValueError, OSError) as error:
            return {"devices": [], "errors": ["registry file is not valid JSON: " + str(error)[:160]]}
        items = raw.get("devices") if isinstance(raw, dict) else None
        if not isinstance(items, list):
            return {"devices": [], "errors": ["registry must be an object with a devices list"]}
        devices, errors, seen = [], [], set()
        for i, entry in enumerate(items[:100]):
            dev, err = hw_validate(entry, i)
            if err:
                errors.append(err)
            elif dev["id"] in seen:
                errors.append(_hw_err(i, dev["id"], "duplicate id"))
            else:
                seen.add(dev["id"])
                devices.append(dev)
        return {"devices": devices, "errors": errors}
    return cached("hw_registry", 10, build)


def hw_device(dev_id):
    for dev in hw_load()["devices"]:
        if dev["id"] == dev_id:
            return dev
    raise KeyError(dev_id)


def _hw_strip(name):
    n = str(name or "").strip().lower().rstrip(".")
    return n[:-6] if n.endswith(".local") else n


def hw_own():
    pass
    def build():
        names, ips = set(), {"127.0.0.1", "::1"}
        hn = socket.gethostname()
        names.add(_hw_strip(hn))
        if sys.platform == "darwin":
            for key in ("LocalHostName", "HostName", "ComputerName"):
                rc, out = run(["/usr/sbin/scutil", "--get", key], timeout=3)
                if rc == 0 and out.strip():
                    names.add(_hw_strip(out.strip().replace(" ", "-")))
            rc, out = run(["/sbin/ifconfig"], timeout=3)
        else:
            rc, out = run(["ip", "-o", "addr"], timeout=3)
        if rc == 0:
            for m in re.finditer(r"\binet6?\s+([0-9A-Fa-f:.]+)", out):
                ips.add(m.group(1).split("%")[0])
        try:
            for info in socket.getaddrinfo(hn, None):
                ips.add(info[4][0].split("%")[0])
        except OSError:
            pass
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                s.connect(("192.0.2.1", 9))
                ips.add(s.getsockname()[0])
            finally:
                s.close()
        except OSError:
            pass
        names.discard("")
        return {"names": names, "ips": ips}
    return cached("hw_own", 60, build)


def hw_resolve(host, timeout=2.0):
    pass
    def build():
        def look():
            seen = []
            for fam in (socket.AF_INET, socket.AF_UNSPEC):
                try:
                    for info in socket.getaddrinfo(host, None, fam, socket.SOCK_STREAM):
                        ip = info[4][0].split("%")[0]
                        if ip not in seen:
                            seen.append(ip)
                except OSError:
                    continue
                if seen:
                    break
            return seen
        try:
            return _HW_POOL.submit(look).result(timeout=timeout)
        except Exception:
            return []
    return cached("hw_resolve:" + host, 30, build)


def hw_resolve_dev(dev, timeout=2.0):
    pass
    t0 = time.monotonic()
    for name in [dev["host"]] + list(dev.get("aliases", [])):
        ips = hw_resolve(name, max(0.2, timeout - (time.monotonic() - t0)))
        if ips:
            return name, ips
    return dev["host"], []


def hw_is_self(dev, own=None):
    own = own or hw_own()
    if _hw_strip(dev["host"]) in own["names"] or any(_hw_strip(a) in own["names"] for a in dev.get("aliases", [])):
        return True
    return bool(set(hw_resolve_dev(dev)[1]) & own["ips"])


def hw_viewer_local(client_ip, own=None):
    own = own or hw_own()
    return str(client_ip).split("%")[0] in own["ips"]


def hw_tcp(ip, port, timeout):
    t0 = time.monotonic()
    try:
        with socket.create_connection((ip, port), timeout=max(0.05, timeout)):
            pass
        return True, round((time.monotonic() - t0) * 1000, 1)
    except OSError:
        return False, None


def hw_probe(dev):
    pass
    t0 = time.monotonic()
    budget = dev["health"]["timeout_ms"] / 1000.0
    name, ips = hw_resolve_dev(dev, budget)
    out = {"id": dev["id"], "reachable": False, "latency_ms": None, "checked_at": iso(), "ip": ips[0] if ips else None,
           "open_ports": {}}
    if name != dev["host"]:
        out["resolved_via"] = name
    if not ips:
        out["error"] = "cannot resolve " + " or ".join([dev["host"]] + list(dev.get("aliases", [])))
        return out
    left = budget - (time.monotonic() - t0)
    out["reachable"], out["latency_ms"] = hw_tcp(ips[0], dev["health"]["port"], left)
    for a in dev["actions"]:
        if a["requires_open_port"] and str(a["port"]) not in out["open_ports"]:
            out["open_ports"][str(a["port"])] = hw_tcp(ips[0], a["port"], min(budget, 1.0))[0]
    return out


def hw_status(dev_id=None):
    pass
    devs = [hw_device(dev_id)] if dev_id is not None else hw_load()["devices"]

    def build():
        return list(_HW_POOL.map(hw_probe, devs))
    return cached("hw_status:" + ",".join(d["id"] for d in devs), 5, build)


def hw_registry_view(client_ip):
    reg, own = hw_load(), hw_own()
    local = hw_viewer_local(client_ip, own)
    devices = []
    for dev in reg["devices"]:
        acts = []
        for j, a in enumerate(dev["actions"]):
            a = dict(a)
            if a["protocol"] == "rdp":
                a["rdp_file"] = "/api/hardware/rdp/%s/%d.rdp" % (dev["id"], j)
            acts.append(a)
        devices.append(dict(dev, actions=acts, self=bool(local and hw_is_self(dev, own))))
    return {"devices": devices, "errors": reg["errors"], "viewer_local": local, "self_message": HW_SELF_MSG}


def hw_pick(dev_id, idx):
    dev = hw_device(str(dev_id))
    if not isinstance(idx, int) or isinstance(idx, bool) or not 0 <= idx < len(dev["actions"]):
        raise ValueError("unknown action")
    return dev, dev["actions"][idx]


def hw_launch(body, client_ip):
    try:
        dev, act = hw_pick(body.get("id", ""), body.get("action"))
    except KeyError:
        raise ValueError("device not in the registry")
    own = hw_own()
    local = hw_viewer_local(client_ip, own)
    if local and hw_is_self(dev, own):
        raise HardwareSelf(HW_SELF_MSG)
    if act["protocol"] == "https" and not local:
        return {"opened": dev["id"], "tab": act["url"]}


    rc, _ = run(["/usr/bin/open", act["url"]], timeout=10)
    if rc != 0:
        raise ValueError("open failed rc=%s" % rc)
    return {"opened": dev["id"], "url": act["url"]}




def _http_json(url, timeout=2.0):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with _CONSOLE_OPENER.open(req, timeout=timeout) as r:
        return json.loads(r.read(2_000_000).decode("utf-8"))


def d_metrics():
    pass
    def build():
        out = {"state": "red", "detail": "", "grafana": {"up": False}, "prometheus": {"up": False, "targets": []},
               "local_base": GRAFANA["url"], "lan_port": GRAFANA["lan_port"] if LAN["clients"] else None,
               "dashboard": GRAFANA["uid"], "panels": GRAFANA_PANELS,
               "groups": [{"key": "farm", "title": "Lab numbers", "dashboard": GRAFANA_FARM["uid"], "slug": "farm",
                           "range": GRAFANA_FARM["range"], "panels": GRAFANA_FARM_PANELS,
                           "note": "History starts when your metrics service starts collecting."}]}
        try:
            h = _http_json(GRAFANA["url"] + "/api/health")
            out["grafana"] = {"up": h.get("database") == "ok", "version": str(h.get("version") or "")[:20]}
        except Exception as error:
            out["grafana"]["error"] = type(error).__name__
        try:
            t = _http_json(GRAFANA["prom"] + "/api/v1/targets?state=active")
            targets = (t.get("data") or {}).get("activeTargets") or []
            out["prometheus"] = {"up": True, "targets": [
                {"job": str((x.get("labels") or {}).get("job") or "")[:40], "health": str(x.get("health") or "")[:10]}
                for x in targets[:20]]}
        except Exception as error:
            out["prometheus"]["error"] = type(error).__name__
        g, p = out["grafana"]["up"], out["prometheus"]["up"]
        down = [x["job"] for x in out["prometheus"]["targets"] if x["health"] != "up"]
        if g and p and not down:
            out["state"], out["detail"] = "green", "Grafana and Prometheus up, %d targets" % len(out["prometheus"]["targets"])
        elif g and p:
            out["state"], out["detail"] = "amber", "targets not up: " + ", ".join(down)
        elif g or p:
            out["state"], out["detail"] = "amber", ("Prometheus" if g else "Grafana") + " is not answering"
        else:
            out["detail"] = "metrics stack is not running on this machine"
        return out
    return cached("metrics", 15, build)






OPEN_STATUSES = ("ready", "working", "verifying", "blocked", "awaiting approval")


METRICS_MAX_SERIES = 400
METRICS_MAX_BYTES = 512 * 1024


def _mlabel(value):
    text = re.sub(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]", " ", str(value)[:80])
    return text.replace("\\", "\\\\").replace('"', '\\"')


def _mnum(value):
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    return None if f != f or f in (float("inf"), float("-inf")) else f


class _Metrics:
    def __init__(self):
        self.order, self.rows, self.count = [], {}, 0

    def merge(self, other):
        for name in other.order:
            if name not in self.rows:
                self.order.append(name)
                self.rows[name] = (other.rows[name][0], [])
            self.rows[name][1].extend(other.rows[name][1])

    def add(self, name, value, help_text, labels=None):
        v = _mnum(value)
        if v is None:
            return
        self.count += 1
        if self.count > METRICS_MAX_SERIES:
            raise OverflowError("too many series in one section")
        if name not in self.rows:
            self.order.append(name)
            self.rows[name] = (help_text, [])
        lab = ""
        if labels:
            lab = "{" + ",".join('%s="%s"' % (k, _mlabel(labels[k])) for k in sorted(labels)) + "}"
        self.rows[name][1].append("%s%s %s" % (name, lab, repr(v) if v != int(v) else str(int(v))))

    def text(self):
        out = []
        for name in self.order:
            help_text, lines = self.rows[name]
            out.append("# HELP %s %s" % (name, help_text))
            out.append("# TYPE %s gauge" % name)
            out.extend(lines)
        return "\n".join(out) + "\n"


def _m_usage(m):
    u = d_usage()
    weeks = u.get("weekly") or []
    if weeks:
        last = weeks[-1]
        for svc, val in (last.get("by_service") or {}).items():
            m.add("conuco_usage_week_burn", val, "Burn in the newest week of the usage roll-up, by service", {"service": svc})
        m.add("conuco_usage_local_share", last.get("local_share"), "Share of work done by local models in the newest week (0 to 1)")
    for a in u.get("apps") or []:
        if a.get("plan_pct") is not None:
            m.add("conuco_usage_plan_pct", a.get("plan_pct"), "Percent of the monthly plan used, by app", {"app": a.get("app")})


def _m_cards(m):
    now = datetime.datetime.now(datetime.timezone.utc)
    cutoff = now - datetime.timedelta(days=30)
    tally, open_by, idle = {}, {}, []
    for c in load_cards():
        props = c["props"]
        ts = parse_ts(c["updated"])
        status = str(props.get("Status") or "").lower()
        if status in OPEN_STATUSES:
            open_by[status] = open_by.get(status, 0) + 1
            if ts:
                idle.append((now - ts).total_seconds() / 3600.0)
        res = str(props.get("Verification result") or "").upper()
        bot = str(props.get("Producer") or "").strip()
        if bot and res in ("PASS", "FAIL") and ts and ts >= cutoff:
            t = tally.setdefault(bot, {"PASS": 0, "FAIL": 0})
            t[res] += 1
    for bot, t in sorted(tally.items()):
        m.add("conuco_bot_cards", t["PASS"], "Verified cards in the last 30 days by producer and result", {"bot": bot, "result": "pass"})
        m.add("conuco_bot_cards", t["FAIL"], "Verified cards in the last 30 days by producer and result", {"bot": bot, "result": "fail"})
        m.add("conuco_bot_pass_rate", t["PASS"] / float(t["PASS"] + t["FAIL"]), "Pass share of verified cards in the last 30 days (0 to 1)", {"bot": bot})
    for status in OPEN_STATUSES:
        m.add("conuco_cards_open", open_by.get(status, 0), "Open cards by status", {"status": status})
    idle.sort()
    m.add("conuco_stall_hours_max", idle[-1] if idle else 0, "Longest time since the last update on an open card, hours")
    m.add("conuco_stall_hours_median", idle[len(idle) // 2] if idle else 0, "Median time since the last update on open cards, hours")
    m.add("conuco_cards_stalled", sum(1 for h in idle if h >= 24), "Open cards with no update for 24 hours or more")


def _m_pipes(m):
    counts = {"ok": 0, "below_bar": 0, "failed": 0, "held": 0}
    for j in d_jobs():
        key = "held" if j.get("held") else j.get("outcome") or "ok"
        counts[key] = counts.get(key, 0) + 1
        m.add("conuco_job_ok", 1 if key == "ok" else 0, "1 when a scheduled job is loaded and its last run was ok", {"job": str(j.get("label", "")).replace("com.conuco.", "")})
    for key, n in sorted(counts.items()):
        m.add("conuco_jobs", n, "Scheduled jobs by last outcome", {"outcome": key})
    try:
        last = read_json(os.path.join(CFG["nas"], "board", "export", "last_run.json"))
        ts = parse_ts(last.get("exported_at"))
        if ts:
            m.add("conuco_board_export_age_seconds", (datetime.datetime.now(datetime.timezone.utc) - ts).total_seconds(), "Age of the newest board export")
    except Exception:
        pass
    try:
        h = read_json(os.path.join(CFG["nas"], "db", "health.json"))
        ts = parse_ts(h.get("checked_at"))
        if ts:
            m.add("conuco_pipe_check_age_seconds", (datetime.datetime.now(datetime.timezone.utc) - ts).total_seconds(), "Age of the newest pipe health check")
        for pr in (h.get("probes") or [])[:40]:
            m.add("conuco_pipe_probe_ok", 1 if str(pr.get("state")) == "OK" else 0, "1 when a pipe health probe is OK", {"probe": pr.get("probe")})
    except Exception:
        pass


def _m_brain(m):
    b = d_brain()
    for sh in b.get("shelves") or []:
        m.add("conuco_brain_notes", sh.get("notes"), "Brain notes by shelf", {"shelf": sh.get("shelf")})
    m.add("conuco_brain_notes_total", b.get("total_notes"), "Brain notes on all shelves")
    m.add("conuco_brain_held", b.get("held_count"), "Notes held in staging by the merge")
    try:
        cur = read_json(os.path.join(CFG["nas"], "db", "current.json"))
        m.add("conuco_brain_lint", cur.get("lint_fail"), "Brain lint findings by level", {"level": "fail"})
        m.add("conuco_brain_lint", cur.get("lint_warn"), "Brain lint findings by level", {"level": "warn"})
        m.add("conuco_brain_index_notes", cur.get("note_count"), "Notes in the newest brain database build")
        ts = parse_ts(cur.get("built_at"))
        if ts:
            m.add("conuco_brain_index_age_seconds", (datetime.datetime.now(datetime.timezone.utc) - ts).total_seconds(), "Age of the newest brain database build")
    except Exception:
        pass


METRIC_SECTIONS = (("usage", _m_usage), ("cards", _m_cards), ("pipes", _m_pipes), ("brain", _m_brain), ("areas", lambda m: _m_areas(m)))


def metrics_text():
    def build():
        m = _Metrics()
        m.add("conuco_dashboard_info", 1, "Dashboard server version", {"version": VERSION})
        for name, fn in METRIC_SECTIONS:
            ok, part = 1, _Metrics()
            try:
                fn(part)
                m.merge(part)
            except Exception:
                ok = 0
            m.add("conuco_metrics_section_ok", ok, "1 when a section of this page was built", {"section": name})
        text = m.text()
        if len(text.encode("utf-8")) > METRICS_MAX_BYTES:
            small = _Metrics()
            small.add("conuco_dashboard_info", 1, "Dashboard server version", {"version": VERSION})
            small.add("conuco_metrics_too_large", 1, "1 when the page was over its size limit and was not sent")
            text = small.text()
        return text
    return cached("metrics_text", 30, build)










STATUS_MAX_AGE_S = 900
TREND_WINDOW_S = 86400
TREND_STEP_S = 900
STATUS_COLOURS = ("green", "amber", "red", "neutral")


def _aware(ts):
    if ts is None:
        return None
    return ts if ts.tzinfo else ts.replace(tzinfo=datetime.timezone.utc)


def _tile(tid, group, title, unit, link, golden=None):
    return {"id": tid, "group": group, "title": title, "unit": unit, "link": link, "golden": golden,
            "value": None, "colour": "neutral", "state": "nodata", "data_at": None, "age_s": None,
            "feed": "", "note": "", "trend": None}


def _settle(t, value, colour, data_at, feed, note=""):
    pass
    t["feed"], t["note"] = feed, note
    data_at = _aware(data_at)
    if value is None or data_at is None:
        t["state"], t["value"], t["colour"] = "nodata", None, "neutral"
        if data_at is not None:
            t["data_at"] = data_at.isoformat(timespec="seconds")
        return t
    age = max(0, int((datetime.datetime.now(datetime.timezone.utc) - data_at).total_seconds()))
    t["value"], t["data_at"], t["age_s"] = value, data_at.isoformat(timespec="seconds"), age
    if age > STATUS_MAX_AGE_S:
        t["state"], t["colour"] = "stale", "neutral"
    else:
        t["state"], t["colour"] = "live", colour if colour in STATUS_COLOURS else "neutral"
    return t


def _now_utc():
    return datetime.datetime.now(datetime.timezone.utc)


def _feed_json(path, key):
    d = read_json(path)
    return d, _aware(parse_ts(d.get(key))) if d.get(key) else None


def status_tiles():
    tiles = []

    def guard(t, fn):
        try:
            fn(t)
        except FileNotFoundError:
            _settle(t, None, "neutral", None, t.get("feed") or "", "No data: the feed file is missing")
        except Exception as error:
            _settle(t, None, "neutral", None, t.get("feed") or "", "No data: " + type(error).__name__ + ": " + str(error)[:100])
        if t["id"] == "heartbeat" and t["state"] != "live":
            t["colour"] = "red"
        tiles.append(t)


    def hb(t):
        path = nas("db", "heartbeat.json")
        t["feed"] = path
        d, ts = _feed_json(path, "written_at")
        failed = d.get("failed") or []
        _settle(t, len(failed), "red" if failed else "green", ts, path,
                ("Failed feeds: " + ", ".join(failed)) if failed else "All feeds wrote on their last run")
    guard(_tile("heartbeat", "overview", "Feeds heartbeat", "feeds failing", "#ops"), hb)

    def jobs(t):
        js = d_jobs()
        if not js:
            return _settle(t, None, "neutral", None, "launchctl list", "No data: no com.conuco jobs found (launchctl not answering)")
        failed = [j for j in js if j["loaded"] and j["outcome"] == "failed"]
        below = [j for j in js if j["loaded"] and j["outcome"] == "below_bar"]
        _settle(t, len(failed), "red" if failed else ("amber" if below else "green"), _now_utc(), "launchctl list (request time)",
                ", ".join(j["label"].replace("com.conuco.", "") for j in failed + below) or "%d jobs watched" % len(js))
    guard(_tile("jobs", "overview", "Scheduled jobs", "failed", "#ops", "errors"), jobs)

    def waiting(t):
        b = d_brief()
        n = (b.get("needs_owner_count") or 0) + len(b.get("owner_tasks") or [])
        _settle(t, n, "amber" if n else "green", _now_utc(), "board/approvals/QUEUE.md and REGISTER.md (request time)",
                "approvals and tasks waiting on Owner")
    guard(_tile("waiting", "overview", "Waiting on you", "items", "#ops"), waiting)

    def sync(t):
        path = nas("board", "export", "last_run.json")
        t["feed"] = path
        d, ts = _feed_json(path, "exported_at")
        mins = round((_now_utc() - ts).total_seconds() / 60.0) if ts else None
        _settle(t, mins, "amber" if d.get("partial") else "green", ts, path,
                "%s cards%s" % (d.get("card_count", "?"), ", partial export" if d.get("partial") else ""))
    guard(_tile("sync", "overview", "Board sync", "min since export", "#ops", "traffic"), sync)

    def recovery(t):


        path = CFG["outage_feed"]
        t["feed"] = path
        d, ts = _feed_json(path, "at")
        limit = d.get("stale_after_s")
        if not isinstance(d.get("ok"), bool) or isinstance(limit, bool) or not isinstance(limit, (int, float)) \
                or not math.isfinite(limit) or limit <= 0:
            return _settle(t, None, "neutral", ts, path, "No data: the recovery feed has no ok flag or no stale_after_s")
        if not isinstance(d.get("needs"), dict):
            return _settle(t, None, "neutral", ts, path, "No data: the recovery feed's needs list is missing or malformed")
        if ts is not None and (ts - _now_utc()).total_seconds() > 300:
            return _settle(t, None, "neutral", None, path, "No data: the recovery feed is dated in the future")
        needs = d["needs"]
        open_ = bool(d.get("outage_open") or d.get("recovery_pending"))
        colour = "red" if open_ else ("green" if d["ok"] and not needs else "amber")
        _settle(t, len(needs), colour, ts, path,
                ("outage or recovery open; " if open_ else "") + ("; ".join("%s: %s" % kv for kv in sorted(needs.items()))[:300]
                                                                  or ("recovery job ok" if d["ok"] else "recovery job not ok")))
        if t["state"] == "live" and t["age_s"] is not None and t["age_s"] > limit:
            t["state"], t["colour"] = "stale", "neutral"
    guard(_tile("recovery", "overview", "Outage recovery", "needs", "#status"), recovery)


    def pipes(t):
        path = nas("db", "health.json")
        t["feed"] = path
        d, ts = _feed_json(path, "checked_at")
        if str(d.get("state")).upper() == "ERROR":
            return _settle(t, None, "neutral", ts, path, "Health feed failed: " + str(d.get("error"))[:120])
        probes = d.get("probes") or []
        bad = [p for p in probes if str(p.get("state")) not in ("OK",)]
        hard = [p for p in bad if str(p.get("state")) == "STALE"]
        _settle(t, len(bad), "red" if hard else ("amber" if bad else "green"), ts, path,
                ", ".join("%s %s" % (p.get("probe"), p.get("state")) for p in bad) or "%d probes OK" % len(probes))
    guard(_tile("pipes", "areas", "Pipe health", "probes not OK", "#status"), pipes)

    def stalled(t):
        meta = d_board_meta()
        ts = _aware(parse_ts(meta.get("exported_at")))
        now = _now_utc()
        n = 0
        for c in load_cards():
            if str(c["props"].get("Status") or "").lower() in OPEN_STATUSES:
                u = _aware(parse_ts(c["updated"]))
                if u and (now - u).total_seconds() >= 86400:
                    n += 1
        _settle(t, n, "amber" if n else "green", ts, "board/export/cards (board export time)", "open cards with no update in 24 hours")
    guard(_tile("stalled", "areas", "Stalled cards", "open 24 h+", "#status", "latency"), stalled)

    def lanes(t):
        rows = d_lanes()
        scored = [r["score"] for r in rows if r["score"] is not None]
        meta = d_board_meta()
        ts = _aware(parse_ts(meta.get("exported_at")))
        if not scored:
            return _settle(t, None, "neutral", ts, "board/export/cards", "no verified cards in 7 days")
        low = min(scored)
        _settle(t, low, "green" if low >= 85 else ("amber" if low >= 55 else "red"), ts, "board/export/cards (board export time)",
                "lowest lane PASS share, 7 days: " + ", ".join("%s %s" % (r["lane"], r["score"]) for r in rows if r["score"] is not None))
    guard(_tile("lanes", "areas", "Lane scores", "% lowest lane", "#status"), lanes)

    def score(t):
        path = nas("db", "scorecard.json")
        t["feed"] = path
        d, ts = _feed_json(path, "built_at")
        if str(d.get("state")).upper() == "ERROR":
            return _settle(t, None, "neutral", ts, path, "Scorecard feed failed: " + str(d.get("error"))[:120])
        rows = d.get("rows") or d.get("bots") or []
        wakes = sum(int(r.get("wakes") or 0) for r in rows if isinstance(r, dict))
        done = sum(int(r.get("done") or 0) for r in rows if isinstance(r, dict))
        if not wakes:
            return _settle(t, None, "neutral", ts, path, "No Router wake lines in the last 7 days of the board export")
        pct = round(100.0 * done / wakes)
        _settle(t, pct, "green" if pct >= 85 else ("amber" if pct >= 55 else "red"), ts, path, "%d of %d wakes done, 7 days" % (done, wakes))
    guard(_tile("score", "areas", "Wake scorecard", "% wakes done", "#status"), score)

    def usage(t):
        path = os.path.join(CFG["db"], "usage", "rollup.json")
        t["feed"] = path
        d, ts = _feed_json(path, "written_at")
        if d.get("state") != "ok" or not d.get("weekly"):
            return _settle(t, None, "neutral", ts, path, "Usage feed: " + str(d.get("error") or "no weeks counted")[:120])
        last = d["weekly"][-1]
        _settle(t, last.get("cards"), "neutral", ts, path,
                "cards this week by model family (a count, not tokens): " + ", ".join("%s %s" % kv for kv in sorted((last.get("by_service") or {}).items())))
    guard(_tile("usage", "areas", "Usage", "cards this week", "#status"), usage)

    def brain(t):
        path = nas("db", "current.json")
        t["feed"] = path
        d, ts = _feed_json(path, "built_at")
        if ts is None:
            return _settle(t, None, "neutral", None, path, "no build time in current.json")
        h = round((_now_utc() - ts).total_seconds() / 3600.0, 1)
        lint = int(d.get("lint_fail") or 0)
        colour = "red" if lint or h > 26 else ("amber" if h > 13 else "green")
        _settle(t, h, colour, _now_utc(), path + " (read now)", "last build %s, %s notes, lint fail %d, warn %s; builds run 07:13 and 19:13 ET"
                % (d.get("built_at"), d.get("note_count"), lint, d.get("lint_warn")))
    guard(_tile("brain", "areas", "Brain", "h since build", "#brain"), brain)

    def hardware(t):
        h = d_hardware()
        states = {k: (v or {}).get("state") for k, v in h.items()}
        red = [k for k, s in states.items() if s == "red"]
        amber = [k for k, s in states.items() if s in ("amber", "grey")]
        _settle(t, len(red) + len(amber), "red" if red else ("amber" if amber else "green"), _now_utc(),
                "ping, disk, NAS mounts (request time)", ", ".join("%s %s" % (k, states[k]) for k in red + amber) or "all devices green")
    guard(_tile("hardware", "areas", "Hardware", "not green", "#ops", "saturation"), hardware)

    def training(t):
        tr = d_training().get("latest") or {}
        if not tr.get("run"):
            return _settle(t, None, "neutral", None, "~/conuco/beta/runs", "no Beta run found")
        runs = sorted(glob.glob(os.path.join(CFG["beta"], "runs", "*")), key=os.path.getmtime)
        last = datetime.datetime.fromtimestamp(os.path.getmtime(runs[-1]), datetime.timezone.utc)
        h = round((_now_utc() - last).total_seconds() / 3600.0, 1)
        res = str(tr.get("result") or "")
        ok = bool(re.search(r"pass", res, re.I)) and not re.search(r"partial|fail", res, re.I)
        _settle(t, h, "amber" if h > 26 or not ok else "green", _now_utc(), "~/conuco/beta/runs (read now)",
                "last run %s, result %s" % (tr.get("run"), res or "none"))
    if LOCAL_MODELS:
        guard(_tile("training", "areas", "Training", "h since run", "#status"), training)
    return tiles


def _trends(ids):
    pass
    end = int(time.time())
    q = "/api/v1/query_range?query=conuco_area_value&start=%d&end=%d&step=%d" % (end - TREND_WINDOW_S, end, TREND_STEP_S)
    d = _http_json(GRAFANA["prom"] + q, timeout=2.0)
    out = {}
    for s in ((d.get("data") or {}).get("result") or [])[:40]:
        area = str((s.get("metric") or {}).get("area") or "")
        if area in ids:
            pts = []
            for v in (s.get("values") or [])[-(TREND_WINDOW_S // TREND_STEP_S + 1):]:
                try:
                    pts.append(float(v[1]))
                except (TypeError, ValueError, IndexError):
                    pass
            out[area] = pts
    return out


def d_status():
    def build():
        tiles = status_tiles()
        trend_note = ""
        try:
            tr = _trends({t["id"] for t in tiles})
            for t in tiles:
                t["trend"] = tr.get(t["id"])
        except Exception as error:
            trend_note = "trend lines need Prometheus (" + type(error).__name__ + ")"
        worst = "green"
        for t in tiles:
            c = t["colour"] if t["state"] == "live" else ("red" if t["id"] == "heartbeat" else "amber")
            if c == "red" or (c == "amber" and worst == "green"):
                worst = c
        return {"at": _now_utc().isoformat(timespec="seconds"), "max_age_s": STATUS_MAX_AGE_S, "trend_window_s": TREND_WINDOW_S, "overall": worst,
                "trend_note": trend_note, "tiles": tiles}
    return cached("status", 20, build)


HOME_STRIP_MAX_AGE_S = 120


def strip_state_of(tile):
    pass

    if not isinstance(tile, dict):
        return "grey"
    if tile.get("state") != "live":
        return "red" if tile.get("id") == "heartbeat" else "grey"
    c = tile.get("colour")
    if c in ("red", "amber", "green"):
        return c
    return "green" if c == "neutral" else "grey"


def home_strip(status, shares, now=None):
    pass

    now = now or _now_utc()
    parts = []

    def add(source, state, detail):
        parts.append({"source": source, "state": state if state in STRIP_RANK else "grey", "detail": str(detail)[:200]})

    def fresh(doc):
        at = _aware(parse_ts(doc.get("at"))) if isinstance(doc, dict) and doc.get("at") else None
        return at is not None and -60 <= (now - at).total_seconds() <= HOME_STRIP_MAX_AGE_S

    if isinstance(status, Exception) or not isinstance(status, dict) or not isinstance(status.get("tiles"), list) or not status["tiles"]:
        add("Status", "grey", "Status not readable" + (": " + type(status).__name__ if isinstance(status, Exception) else ""))
    elif not fresh(status):
        add("Status", "grey", "Status reading is old or has no time")
    else:
        ov = status.get("overall")
        if ov in ("red", "amber"):
            add("Status overall", ov, "Status page overall is %s" % ov)
        elif ov != "green":
            add("Status overall", "grey", "Status page overall is missing or not recognised")
        for t in status["tiles"]:
            if not isinstance(t, dict):
                add("Status tile", "grey", "a Status tile is malformed")
                continue
            st = strip_state_of(t)
            label = "Live" if t.get("state") == "live" else ("Stale" if t.get("state") == "stale" else "No data")
            add(t.get("title") or t.get("id"), st, "%s, %s" % (label, t.get("note") or ""))
    if isinstance(shares, Exception) or not isinstance(shares, dict) or not isinstance(shares.get("shares"), list):
        add("NAS shares", "grey", "share listing not readable" + (": " + type(shares).__name__ if isinstance(shares, Exception) else ""))
    elif not fresh(shares):
        add("NAS shares", "grey", "share listing is old or has no time")
    elif not shares["shares"]:
        add("NAS shares", "grey", "no shares configured")
    else:
        for r in shares["shares"]:
            if not isinstance(r, dict):
                add("NAS shares", "grey", "a share row is malformed")
                continue
            add("Share " + str(r.get("name")), r.get("state"), r.get("detail") or "")
    worst = max((p["state"] for p in parts), key=lambda s: STRIP_RANK[s])
    label = {"red": "Needs attention", "amber": "Running with warnings", "grey": "Unknown: a source is stale or unreadable",
             "green": "All systems normal"}[worst]
    problems = [p for p in parts if p["state"] != "green"]
    problems.sort(key=lambda p: -STRIP_RANK[p["state"]])
    return {"at": now.isoformat(timespec="seconds"), "state": worst, "label": label, "problems": problems, "sources": parts}


def d_home_strip():
    def build():
        st = bounded_status()
        try:
            sh = d_shares()
        except Exception as error:
            sh = error
        return home_strip(st, sh)
    return cached("home_strip", 10, build)


def _m_areas(m):
    for t in status_tiles():
        if t["state"] == "live" and isinstance(t["value"], (int, float)):
            m.add("conuco_area_value", t["value"], "The number on each status board tile while it is live", {"area": t["id"]})
        m.add("conuco_area_live", 1 if t["state"] == "live" else 0, "1 when a status board tile has a reading under 15 minutes old", {"area": t["id"]})







def _mtime_iso(path):
    try:
        return datetime.datetime.fromtimestamp(os.path.getmtime(path), datetime.timezone.utc).isoformat(timespec="seconds")
    except OSError:
        return None


def _count_files(root, limit=20000):
    n, newest = 0, 0.0
    for dirpath, _dirs, files in os.walk(root):
        for f in files:
            if f.startswith("."):
                continue
            n += 1
            if n > limit:
                return n, newest
        try:
            newest = max(newest, os.path.getmtime(dirpath))
        except OSError:
            pass
    return n, newest


def _board_layers():
    out = []
    def layer(lid, name, fn):
        try:
            size, unit, at = fn()
            out.append({"id": lid, "name": name, "size": size, "unit": unit, "at": at, "state": "ok" if at else "nodata"})
        except Exception as error:
            out.append({"id": lid, "name": name, "size": None, "unit": "", "at": None, "state": "nodata",
                        "note": type(error).__name__ + ": " + str(error)[:100]})
    def board():
        m = d_board_meta()
        return m.get("card_count"), "cards", m.get("exported_at")
    def brain():
        c = read_json(nas("db", "current.json"))
        return int(c.get("note_count") or 0), "notes", c.get("built_at")
    def sources():
        n, newest = 0, 0.0
        for sub in ("text", "inbox"):
            k, t = _count_files(nas("sources", sub))
            n += k; newest = max(newest, t)
        at = datetime.datetime.fromtimestamp(newest, datetime.timezone.utc).isoformat(timespec="seconds") if newest else None
        return n, "files", at
    def alpha():
        p = os.path.join(CFG["beta"], "index", "index-meta.json")
        return int(read_json(p).get("n", 0)), "chunks", _mtime_iso(p)
    layer("board", "Board export", board)
    layer("brain", "Brain library", brain)
    layer("sources", "Conuco Sources", sources)
    layer("alpha", "Alpha index", alpha)
    out.append({"id": "memory", "name": "Project memory", "size": None, "unit": "", "at": None, "state": "nodata",
                "note": ("Kept by claude.ai; no reading of it exists on this machine" if EDITION == "owner" else
                         "Kept by your orchestrator; no reading of it exists on this machine")})
    return out


def _board_guardrail():
    rdir = os.path.join(os.path.expanduser("~/.conuco/runner"), "results")
    cut = time.time() - 86400
    checked = allowed = blocked = failed = 0
    last = None
    for p in glob.glob(os.path.join(rdir, "*.json")):
        try:
            if os.path.getmtime(p) < cut:
                continue
            d = json.loads(read_text(p, 64000))
        except Exception:
            continue
        checked += 1
        st = str(d.get("status") or "")
        if st == "ok":
            allowed += 1
        elif st == "rejected":
            blocked += 1
            if not last or str(d.get("finished") or "") > last["at"]:
                last = {"at": str(d.get("finished") or "")[:25], "action": str(d.get("action") or "")[:40],
                        "reason": " ".join(str(d.get("note") or d.get("stderr_tail") or "").split())[:200]}
        else:
            failed += 1
    return {"checked": checked, "allowed": allowed, "blocked": blocked, "failed": failed, "last_block": last,
            "window_h": 24, "source": "~/.conuco/runner/results (runner refusals are the guardrail that exists today)",
            "at": _now_utc().isoformat(timespec="seconds")}


def _board_lessons(days=7):
    root = CFG["brain"]
    pats = ["system/c-*.md", "system/s-*.md"]
    rc, out = run(["git", "-C", root, "log", "--since=%d.days" % days, "--name-status", "--format=@@%cI"] + ["--"] + pats, timeout=20)
    if rc != 0:
        raise RuntimeError("git log failed")
    added = deleted = 0
    for line in out.splitlines():
        if line.startswith("A\t"):
            added += 1
        elif line.startswith("D\t"):
            deleted += 1

    rc, diff = run(["git", "-C", root, "log", "--since=%d.days" % days, "--diff-filter=M", "-p", "-U0", "--format=@@%h"] + ["--"] + pats, timeout=20)
    merged = sum(1 for ln in diff.splitlines() if ln.startswith("+occurrences:")) if rc == 0 else None
    rc, last = run(["git", "-C", root, "log", "-1", "--format=%cI"] + ["--"] + pats, timeout=10)
    return {"added": added, "merged": merged, "deleted": deleted, "days": days, "expect_deleted": 0,
            "source": "brain-git history of lesson notes (c- and s- files); merged = commits that add an occurrences line",
            "at": (last.strip() or None) if rc == 0 else None}


def _board_critic(days=7):
    now = _now_utc()
    cut = now - datetime.timedelta(days=days)
    rows = {}
    for c in load_cards():
        p = c["props"]
        res = str(p.get("Verification result") or "").upper()
        if res not in ("PASS", "FAIL"):
            continue
        u = _aware(parse_ts(c["updated"]))
        if not u or u < cut:
            continue
        bot = str(p.get("Producer") or "unknown").strip() or "unknown"
        r = rows.setdefault(bot, {"bot": bot[:40], "wins": 0, "mistakes": 0, "cards": []})
        r["wins" if res == "PASS" else "mistakes"] += 1
        if len(r["cards"]) < 12:
            r["cards"].append(str(p.get("ID") or c["id"]))
    meta = d_board_meta()
    return {"rows": sorted(rows.values(), key=lambda r: (-(r["wins"] + r["mistakes"]), r["bot"]))[:30], "days": days,
            "source": "board export: Verification result by Producer", "at": meta.get("exported_at")}


def d_brain_activity():
    return optional_json(nas("db", "access", "activity.json"))


def d_brain_board():
    def build():
        out = {"at": _now_utc().isoformat(timespec="seconds")}
        for key, fn in (("layers", _board_layers), ("guardrail", _board_guardrail), ("lessons", _board_lessons), ("critic", _board_critic)):
            try:
                out[key] = fn()
            except Exception as error:
                out[key] = {"state": "nodata", "note": type(error).__name__ + ": " + str(error)[:120]}
        try:
            bi = d_brain_index()
            out["today"] = {"lines": bi.get("today"), "at": bi.get("published_at")}
            out["gaps"] = {"lines": bi.get("gaps"), "at": bi.get("published_at")}
        except Exception as error:
            out["today"] = out["gaps"] = {"state": "nodata", "note": type(error).__name__}
        return out



    return cached_warm("brain_board", 300, build)




HAS_INTAKE = os.path.isfile(os.path.join(HERE, "site_intake.py"))


def _site_mod():
    pass
    mod = sys.modules.get("conuco_site_intake")
    if mod is None:
        if not HAS_INTAKE:
            raise LookupError("the Setup form is not part of this package")
        import importlib.util
        spec_ = importlib.util.spec_from_file_location("conuco_site_intake", os.path.join(HERE, "site_intake.py"))
        mod = importlib.util.module_from_spec(spec_)
        spec_.loader.exec_module(mod)
        sys.modules["conuco_site_intake"] = mod
    return mod


def _mod(name, filename):
    pass
    mod = sys.modules.get(name)
    if mod is None:
        import importlib.util
        spec_ = importlib.util.spec_from_file_location(name, os.path.join(HERE, filename))
        mod = importlib.util.module_from_spec(spec_)
        spec_.loader.exec_module(mod)
        sys.modules[name] = mod
    return mod


def _sites():
    return _mod("conuco_sites", "conuco_sites.py")


def _bridge():
    mod = _mod("conuco_ai_bridge", "ai_bridge.py")
    mod.NEUTRAL = EDITION == "tester"
    return mod


def d_intake():
    si = _site_mod()
    detected = cached("intake_detect", 60, si.detect)
    draft, saved_at = si.load_draft(CFG["site_dir"])
    source = "saved" if draft is not None else "detected"
    if draft is None:
        draft = si.site_from_detect(detected)
    errs = si.validate(draft)
    return {"version": si.VERSION, "spec": si.spec(), "draft": draft, "draft_source": source, "saved_at": saved_at,
            "validation": [{"path": p, "error": m} for p, m in errs], "secrets": si.secrets_status(draft),
            "report": si.load_report(CFG["site_dir"]), "detected": detected, "site_dir": "~/.conuco/site"}


def intake_save(body):
    site = body.get("site")
    if not isinstance(site, dict):
        raise ValueError("send the whole form as site")
    _CACHE.pop("intake_detect", None)
    si = _site_mod()
    out = si.save_draft(CFG["site_dir"], site)
    out["secrets"] = si.secrets_status(site)
    return out


def intake_check(body):
    si = _site_mod()
    phase = str(body.get("phase") or "preflight")
    if phase not in si.PHASES:
        raise ValueError("phase must be preflight or post")
    site, _ = si.load_draft(CFG["site_dir"])
    if site is None:
        raise ValueError("save the form first; the check runs against the saved site file")
    report = si.verify(site, phase)
    si.save_report(CFG["site_dir"], report)
    return {"report": report}


def intake_secret(body):
    pass
    si = _site_mod()
    name = str(body.get("name") or "")
    value = body.get("value")
    site, _ = si.load_draft(CFG["site_dir"])
    try:
        return si.set_secret(name, value, site)
    except ValueError:
        raise
    except Exception as error:
        raise ValueError("could not store it (%s)" % type(error).__name__)
    finally:
        value = body["value"] = None


DATA = {
    "brain_board": d_brain_board, "brain_activity": d_brain_activity,
    "status": d_status,
    "metrics": d_metrics,
    "freeze": d_freeze, "board_meta": d_board_meta, "lanes": d_lanes, "tree": d_tree, "queue": d_queue,
    "register": d_register, "jobs": d_jobs, "hardware": d_hardware, "release": d_release,
    "training": d_training, "ollama": d_ollama, "launcher": d_launcher, "brief": d_brief,
    "decisions": d_decisions, "status_mini": d_status_mini, "cards": d_cards, "roster": d_roster,
    "usage": d_usage, "lessons": d_lessons, "lessons_queue": d_lessons_queue, "adoption": d_adoption, "suggestions": d_suggestions,
    "incidents": d_incidents, "outsites": d_outsites, "holdings": d_holdings, "graph": d_graph, "knowledge": d_knowledge, "brain_graph": d_brain_graph, "brain_canopy": d_brain_canopy,
    "brain": d_brain, "brain_rd": d_brain_rd, "brain_index": d_brain_index, "brain_index_summary": d_brain_index_summary, "console": d_console,
    "intake": d_intake,
    "shares": d_shares, "home_strip": d_home_strip,
}






def site_identity():
    pass
    try:
        return _sites().current()
    except Exception as error:
        if os.environ.get("CONUCO_SITE", "prod") != "prod":
            raise
        sys.stderr.write("%s sites.json not usable (%s); serving as prod\n" % (iso(), error))
        return {"id": "prod", "label": "Prod", "role": "prod", "branch": "prod", "port": 8770, "color": "#7FA65A"}


SITE = site_identity()
CFG["port"] = SITE["port"]
BRAND_DEFAULT = {"name": "CONUCO", "sub": "Single pane of glass", "title": "Conuco v1"}


def brand():
    pass
    b = dict(BRAND_DEFAULT)
    try:
        if OVERLAY and CFG["brand"].startswith(OVERLAY + os.sep) and not _overlay_exact(CFG["brand"]):
            raise ValueError("brand file is a link inside the overlay")
        raw = read_json(CFG["brand"])
        for k in ("name", "sub", "title"):
            v = str(raw.get(k) or "").strip()
            if v and len(v) <= 40 and not re.search(r"[<>&\"']", v):
                b[k] = v
    except Exception:
        pass
    return b


def build_commit():
    pass
    c = os.environ.get("CONUCO_DASHBOARD_COMMIT", "")
    if not c:
        try:
            with open(os.path.join(HERE, ".conuco-commit"), encoding="utf-8") as f:
                c = f.read().strip()[:7]
        except OSError:
            c = ""
    return c


def admin_side():
    return SITE["role"] in ("admin", "test")


def need_admin(tester_ok=False):
    pass

    if tester_ok and EDITION == "tester":
        return
    if not admin_side():
        raise NotAvailable("on the admin site only (prod is day-to-day operations)")




TESTER_OWN_WRITES = frozenset(("/api/guardrails/save", "/api/updates/save", "/api/instance/build", "/api/instance/save",
                               "/api/branding/save", "/api/suggest"))


def d_site():
    v = _sites().public_view(SITE, commit=build_commit())
    v["brand"] = brand()
    v["version"] = VERSION
    v["layout"] = CFG["layout"]
    v["local_models"] = LOCAL_MODELS
    if not LOCAL_MODELS:
        v["pages"] = [p for p in v.get("pages", []) if p not in LOCAL_MODEL_PAGES]
    nav, home_cards = layout_scope()
    if EDITION == "tester" and nav is not None:

        v["pages"] = _tester_tabs(nav)
        v["sites"], v["banner"] = [], ""
        v["home_widgets"] = True
    elif nav is not None:
        v["pages"] = [p for p in v.get("pages", []) if p in nav] or ["home"]
    v["home"] = home_cards
    return v


def d_sites():
    need_admin()
    return cached("sites_overview", 15, lambda: _sites().overview(CFG["release"]))


def d_deployments():
    need_admin()
    return _sites().deployments(CFG["sites_base"], CFG["runner"], CFG["release"])


def d_bridge():
    pass
    need_admin()
    b = _bridge()
    if SITE["role"] == "admin":
        return b.bridge_view(CFG["bridge"], "prod", admin=True)
    return b.bridge_view(CFG["bridge"], SITE["id"], admin=True)


def d_handoffs():
    pass
    b = _bridge()
    if SITE["role"] == "admin":
        raise NotAvailable("handoffs run on prod; the admin site governs them (AI Bridge page)")
    cfg = b.load_config(CFG["bridge"])
    return {"site": SITE["id"], "counts": SITE["role"] == "prod", "connections": cfg.get("connections", []),
            "shadow": b.shadow_view(CFG["bridge"], SITE["id"], cfg, admin=False),
            "inbox": "~/conuco/bridge/inbox/%s" % SITE["id"], "upscale": b.upscale_summary(CFG["bridge"]),
            "send": b.send_target(cfg)}


def d_upscale():
    return _bridge().upscale_summary(CFG["bridge"])


def d_onboarding():
    need_admin()
    return _bridge().onboarding(os.path.join(CFG["bridge"], "onboarding.json"))


def d_infra():
    pass
    need_admin()
    doc = read_json(os.path.join(HERE, "data", "infra-status.json"))
    for item in doc.get("items", []):
        ev = item.get("evidence") or []
        item["evidence_present"] = [e for e in ev if os.path.isfile(os.path.join(HERE, e))]
        item["evidence_missing"] = [e for e in ev if not os.path.isfile(os.path.join(HERE, e))]
    return doc


DATA.update({"site": d_site, "sites": d_sites, "deployments": d_deployments, "bridge": d_bridge,
             "handoffs": d_handoffs, "upscale": d_upscale, "onboarding": d_onboarding, "infra": d_infra})
_LOCAL_MODEL_FEEDS = {n: DATA[n] for n in LOCAL_MODEL_DATA if n in DATA}
if not LOCAL_MODELS:
    for _name in LOCAL_MODEL_DATA:
        DATA.pop(_name, None)







def _core():
    return _mod("conuco_core", "conuco_core.py")


def _tester_tabs(nav):
    pass
    known = set(_core().all_tabs(_core().ADOPTER_MENU))
    return [p for p in nav if p in known] or ["home"]


def _site_tabs():
    pass
    nav, _ = layout_scope()
    if EDITION == "tester" and nav is not None:
        return _tester_tabs(nav)
    tabs = _sites().pages(SITE["role"])
    if not LOCAL_MODELS:
        tabs = [t for t in tabs if t not in LOCAL_MODEL_PAGES]
    nav, _ = layout_scope()
    if nav is not None:
        tabs = [t for t in tabs if t in nav] or ["home"]
    return tabs


def d_menu():
    c = _core()
    tabs = _site_tabs()
    roles = {k: {"label": v["label"], "product": v["product"], "scope": v["scope"],
                 "tabs": c.role_tabs(k, tabs)} for k, v in c.ROLES.items()}
    if EDITION == "tester":
        return {"core_version": c.CORE_VERSION, "menu": c.menu_for(tabs, c.ADOPTER_MENU), "old_pages": {},
                "roles": {"sysadmin": dict(roles["sysadmin"], tabs=list(tabs))},
                "note": "One System admin runs this dashboard."}
    return {"core_version": c.CORE_VERSION, "menu": c.menu_for(tabs), "old_pages": c.OLD_PAGES,
            "roles": roles,
            "note": "Role views are a preview on one component set; per-user sign-in arrives with the instance's OIDC broker."}


def d_roles():
    c = _core()
    demo = [{"name": "Soldier %d" % i, "troop": "A" if i < 4 else "B", "squadron": "1", "element": "E",
             "qualified_until": q} for i, q in enumerate(["2027-06-01", "2026-12-20", "2026-10-01", None,
                                                            "2027-02-01", "2026-12-01"])]
    today = datetime.date.today()
    if EDITION == "tester":
        v = c.ROLES["sysadmin"]
        return {"roles": [{"id": "sysadmin", "label": v["label"], "product": c.PRODUCTS[v["product"]],
                           "scope": "this dashboard", "can": v.get("can", []), "cannot": v.get("cannot", []),
                           "tabs": _site_tabs()}]}
    return {"roles": [{"id": k, "label": v["label"], "product": c.PRODUCTS[v["product"]], "scope": v["scope"],
                       "can": v.get("can", []), "cannot": v.get("cannot", []), "tabs": c.role_tabs(k)}
                      for k, v in c.ROLES.items()],
            "command_demo": {"note": "Synthetic records only. Troop shows names; squadron and element show counts only.",
                             "troop": c.command_view(demo, "commander", "troop", "A", today),
                             "squadron": c.command_view(demo, "commander", "squadron", "1", today)}}


def _guard_file():
    if EDITION == "tester":
        return _adopter().path("core", "guardrails.json")
    return os.path.join(CFG["core"], "guardrails.json")


def d_guardrails():
    c = _core()
    saved = c.load_json(_guard_file(), {}) or {}
    if EDITION == "tester":
        ok = isinstance(saved, dict) and isinstance(saved.get("preset"), str) and saved["preset"] in c.PRESETS
        saved = saved if ok else {"preset": "high", "custom": {}}
        if not isinstance(saved.get("custom"), dict):
            saved = dict(saved, custom={})
    g = c.guardrails(saved.get("preset", "medium"), saved.get("custom") or {})
    return {"doc": c.guardrails_doc(), "saved": saved, "effective": g}


def guardrails_save(body):
    need_admin(tester_ok=True)
    c = _core()
    preset = str(body.get("preset") or "medium")
    custom = body.get("custom") if isinstance(body.get("custom"), dict) else {}
    g = c.guardrails(preset, custom)
    if not g["ok"]:
        return {"saved": False, "problems": g["problems"]}
    if EDITION == "tester":
        _adopter().write_guardrails(dict(g, custom=custom), preset)
    else:
        c.save_json(_guard_file(), {"preset": preset, "custom": custom, "saved_at": iso()})
    return {"saved": True, "effective": g}


def _releases():
    try:
        with open(os.path.join(HERE, "CHANGELOG.md")) as f:
            return _core().releases_from_changelog(f.read())
    except OSError:
        return []


def _update_file():
    return os.path.join(CFG["core"], "updates.json")


def d_updates():
    need_admin(tester_ok=True)
    c = _core()
    rels = _releases()
    raw = c.load_json(_update_file(), {}) or {}
    member = bool(raw.get("lessons_member"))
    st = c.update_settings(raw.get("settings") or {}, lessons_member=member)
    now = datetime.datetime.now()
    channels = {k: dict(v, version=c.channel_version(k, rels)) for k, v in c.CHANNELS.items()}
    return {"running": VERSION, "notice": c.notice(rels, VERSION), "channels": channels,
            "settings": st["settings"], "settings_ok": st["ok"], "problems": st["problems"], "lessons_member": member,
            "plan": c.plan_update(VERSION, st["settings"], rels, now), "rollback_to": c.rollback_target(VERSION, rels),
            "rollback": "dashboard/rollback.sh puts back the previous install; an admin runs it, nothing rolls back by itself.",
            "auto_install": False}


def updates_save(body):
    need_admin(tester_ok=True)
    c = _core()
    raw = c.load_json(_update_file(), {}) or {}
    member = bool(raw.get("lessons_member"))
    st = c.update_settings(body.get("settings") if isinstance(body.get("settings"), dict) else {}, lessons_member=member)
    if not st["ok"]:
        return {"saved": False, "problems": st["problems"]}
    raw["settings"] = st["settings"]
    raw["saved_at"] = iso()
    c.save_json(_update_file(), raw)
    return {"saved": True, "settings": st["settings"]}


def d_notes():
    return {"releases": [{"version": r["version"], "date": r["date"], "title": r["title"], "body": r["body"][:6000]}
                         for r in _releases()[:15]], "running": VERSION}


def d_runbook():
    pass
    sites = []
    try:
        sites = [{"id": x["id"], "label": x["label"], "branch": x["branch"], "port": x["port"],
                  "runtime": x.get("host_runtime", "native")} for x in _sites().load()["sites"]]
    except Exception:
        pass
    jobs = []
    try:
        jobs = [{"label": j["label"], "loaded": j["loaded"], "next_run": j.get("next_run"),
                 "interval": j.get("interval"), "keepalive": j.get("keepalive")} for j in d_jobs()]
    except Exception:
        pass
    docs = sorted(os.path.basename(p) for p in glob.glob(os.path.join(HERE, "docs", "*.md")))
    procs = [
        {"title": "Install an update", "steps": ["download the new version into a new folder", "run bash run-tester.sh --check there, then start it; ~/.conuco is kept"]},
        {"title": "Back up", "steps": ["Settings, Backups and updates, Make a backup now (saved to ~/.conuco/backups)"]},
        {"title": "Restore", "steps": ["stop the dashboard", "bash run-tester.sh --restore ~/.conuco/backups/<file>"]},
        {"title": "Pause everything", "steps": ["Turn on the kill switch; the jobs this dashboard manages stop until you turn it off"]},
    ]
    return {"generated_at": iso(), "version": VERSION, "sites": sites, "jobs": jobs, "docs": docs, "procedures": procs}


def _instances_dir():
    return os.path.join(CFG["core"], "instances")


def d_core_intake():
    need_admin(tester_ok=True)
    c = _core()
    saved = []
    for p in sorted(glob.glob(os.path.join(_instances_dir(), "*", "instance.json"))):
        cfg = c.load_json(p, {}) or {}
        saved.append({"slug": os.path.basename(os.path.dirname(p)), "kind": cfg.get("kind"),
                      "product": cfg.get("product"), "created": cfg.get("created"),
                      "deploy_ready": cfg.get("deploy_ready"), "panels": len(c.panels_from(cfg))})
    return {"customer": c.intake_spec("customer"), "friends": c.intake_spec("friends"), "saved": saved,
            "note": ("Saved on this machine only, under ~/.conuco/core/instances; nothing is sent." if EDITION == "tester"
                     else "Synthetic or Owner's own test data only until a customer data decision is made.")}


def instance_build(body):
    need_admin(tester_ok=True)
    c = _core()
    kind = "friends" if body.get("kind") == "friends" else "customer"
    r = c.build_instance(body.get("answers") if isinstance(body.get("answers"), dict) else {}, kind=kind)
    out = {"valid": r["ok"], "problems": r["problems"], "config": r["config"], "panels": []}
    if r["ok"]:
        out["panels"] = c.panels_from(r["config"])
    return out


def instance_save(body):
    r = instance_build(body)
    if not r["valid"]:
        return {"saved": False, "problems": r["problems"]}
    c = _core()
    slug_ = r["config"]["organization"]["slug"]
    path = os.path.join(_instances_dir(), slug_, "instance.json")
    c.save_json(path, r["config"])
    return {"saved": True, "slug": slug_, "panels": r["panels"], "path": "~/.conuco/core/instances/%s/instance.json" % slug_}


def d_branding():
    return {"brand": brand(), "file": "~/.conuco/brand.json", "rules": "Name, line under it and tab title, 40 characters each, no markup."}


def branding_save(body):
    need_admin(tester_ok=True)
    b = {}
    for k in ("name", "sub", "title"):
        v = str(body.get(k) or "").strip()
        if len(v) > 40 or re.search(r"[<>&\"']", v):
            return {"saved": False, "problems": ["%s: 40 characters at most, no markup" % k]}
        if v:
            b[k] = v
    _core().save_json(CFG["brand"], b)
    return {"saved": True, "brand": brand()}


KILL_CLOUD_TASKS = []


def _kill_read():
    pass
    try:
        with open(CFG["kill"], encoding="utf-8") as f:
            d = json.load(f)
    except FileNotFoundError:
        return {"active": False, "resumed": []}
    except (OSError, ValueError):
        return {"active": True, "resumed": [], "note": "KILL.json unreadable; the runner treats it as on"}
    if not isinstance(d, dict):
        return {"active": True, "resumed": [], "note": "KILL.json is not an object; the runner treats it as on"}
    return {"active": d.get("active") is not False, "resumed": [x for x in (d.get("resumed") or []) if isinstance(x, str)],
            "at": d.get("at"), "by": d.get("by")}


def d_killswitch():
    jobs = []
    try:
        jobs = sorted(j["label"] for j in d_jobs())
    except Exception:
        pass
    return {"state": _kill_read(), "freeze": d_freeze(), "jobs": jobs,
            "stops": ["every runner action except ping, read_log and launchd_status (pushes, installs, commits, job starts)",
                      "every home server launchd job the runner manages, at its guard", "the NAS flag board/KILL.json for bots and tasks that read it"],
            "by_hand": {"bots_and_email": "Pause any bots or mail senders you run with their own controls; this switch only reaches jobs on this machine.",
                        "cloud_tasks": KILL_CLOUD_TASKS if EDITION == "owner" else [],
                        "cloud_note": ("Cloud scheduled tasks live in the Claude app (Scheduled); switch them off there."
                                       if EDITION == "owner" else
                                       "Cloud scheduled tasks live in your AI apps; switch them off there.")}}


def killswitch_set(body):
    pass
    need_admin(tester_ok=True)
    st = _kill_read()
    act = str(body.get("act") or "")
    if act == "stop":
        st = {"active": True, "resumed": [], "at": iso(), "by": "dashboard"}
    elif act == "resume":
        name = str(body.get("name") or "")
        if not re.match(r"^(com\.conuco\.[a-z0-9-]{1,40}|[a-z_]{3,30})$", name):
            return {"saved": False, "problems": ["resume takes a job label (com.conuco.x) or a runner action name"]}
        if not st["active"]:
            return {"saved": False, "problems": ["the switch is off; nothing to resume"]}
        st = dict(st, resumed=sorted(set(st.get("resumed", [])) | {name}))
    elif act == "off":
        st = {"active": False, "resumed": [], "at": iso(), "by": "dashboard"}
    else:
        return {"saved": False, "problems": ["act is stop, resume or off"]}
    doc = {"active": st["active"], "resumed": st.get("resumed", []), "at": st.get("at") or iso(), "by": st.get("by") or "dashboard"}
    _core().save_json(CFG["kill"], doc)
    try:
        _core().save_json(nas("board", "KILL.json"), doc)
        nas_ok = True
    except OSError:
        nas_ok = False
    return {"saved": True, "state": doc, "nas_flag": nas_ok}


DATA.update({"menu": d_menu, "roles": d_roles, "guardrails": d_guardrails, "updates": d_updates, "notes": d_notes,
             "runbook": d_runbook, "core_intake": d_core_intake, "branding": d_branding, "killswitch": d_killswitch})







def _adopter():
    return _mod("conuco_adopter", "adopter.py")


def _need_adopter():
    if EDITION != "tester":
        raise NotAvailable("these pages are part of the adopter package")
    return _adopter()


def ad_home():
    a = _need_adopter()
    v = a.home_status()
    v["version"] = VERSION
    return v


def ad_guardrails():
    a = _need_adopter()
    v = d_guardrails()
    v["enforcement"] = a.guardrail_enforcement()
    v["file"] = "~/.conuco/guardrails.json"
    return v


def ad_backups():
    a = _need_adopter()
    v = a.backups()
    v["running"] = VERSION
    v["releases"] = [{"version": r["version"], "date": r["date"], "title": r["title"], "body": r["body"][:4000]}
                     for r in _releases()[:10]]
    v["update"] = "Download the new package, check it (bash run-tester.sh --check), then start it. Your ~/.conuco folder is kept."
    return v


AD_FEEDS = {"ad_home": ad_home, "ad_approvals": lambda: _need_adopter().approvals(),
            "ad_runs": lambda: dict(_need_adopter().runs_view()), "ad_activity": lambda: _need_adopter().activity(),
            "ad_lessons": lambda: _need_adopter().lessons(), "ad_models": lambda: _need_adopter().models(),
            "ad_agents": lambda: _need_adopter().agents_view(), "ad_connectors": lambda: _need_adopter().connectors(),
            "ad_schedules": lambda: _need_adopter().schedules(), "ad_kill": lambda: _need_adopter().kill_state(),
            "ad_backups": ad_backups, "ad_guardrails": ad_guardrails,
            "ad_onboarding": lambda: _need_adopter().onboarding(), "ad_health": lambda: _need_adopter().health(), "ad_help": lambda: _need_adopter().help_doc(HERE),
            "ad_work": lambda: _need_adopter().work_view(), "ad_usage": lambda: _need_adopter().usage(),
            "ad_picks": lambda: _picks_with_ready(), "ad_addons": lambda: _need_adopter().addons(),
            "ad_upscale": lambda: _need_adopter().upscale_view(), "ad_console": lambda: _need_adopter().console_view(),
            "ad_roster": lambda: _need_adopter().roster(),
            "ad_docs": lambda: _need_adopter().docs(HERE), "ad_runbook": lambda: dict(_need_adopter().runbook(HERE), version=VERSION)}
DATA.update(AD_FEEDS)


AD_WRITES = {
    "/api/ad/approve": lambda b, w: _need_adopter().decide(b, w),
    "/api/ad/run": lambda b, w: _need_adopter().run_agent(b.get("agent"), "run now", w),
    "/api/ad/lesson": lambda b, w: _need_adopter().decide_lesson(b, w),
    "/api/ad/model": lambda b, w: _need_adopter().save_model(b, w),
    "/api/ad/model-test": lambda b, w: _need_adopter().test_model(b, w),
    "/api/ad/agent": lambda b, w: _need_adopter().save_agent(b, w),
    "/api/ad/connector": lambda b, w: _need_adopter().save_connector(b, w),
    "/api/ad/connector-test": lambda b, w: _need_adopter().test_connector(b, w),
    "/api/ad/schedule": lambda b, w: _need_adopter().save_schedule(b, w),
    "/api/ad/kill": lambda b, w: _need_adopter().set_kill(bool(b.get("active")), w),
    "/api/ad/backup": lambda b, w: _need_adopter().make_backup(w),
    "/api/ad/onboarding": lambda b, w: _need_adopter().save_onboarding(b, w),
    "/api/ad/work": lambda b, w: _need_adopter().save_work(b, w),
    "/api/ad/doc": lambda b, w: _need_adopter().read_doc(b, HERE),
    "/api/ad/picks": lambda b, w: _need_adopter().save_picks(b, w),
    "/api/ad/addon": lambda b, w: _need_adopter().save_addon(b, w),
    "/api/ad/upscale": lambda b, w: _need_adopter().upscale(b, w),
    "/api/ad/chat": lambda b, w: _need_adopter().chat(b, w),
}


def admin_promote(body):
    card = str(body.get("card") or "")
    return _sites().promote_request(str(body.get("from") or ""), str(body.get("to") or ""), CFG["runner"], card=card)


def intake_discover(body):
    si = _site_mod()
    site, _ = si.load_draft(CFG["site_dir"])
    if site is None:
        raise ValueError("save the form first; discovery reads the boxes in the saved hardware list")
    if not site.get("hardware"):
        raise ValueError("list at least one box under Hardware and roles")
    res = si.discover_site(site)
    out = si.save_draft(CFG["site_dir"], res["site"])
    return {"results": res["results"], "warnings": res["warnings"], "valid": out.get("valid"),
            "saved_at": out.get("saved_at"), "hardware": res["site"].get("hardware", [])}


def bridge_save(body):
    return _bridge().save_config(body.get("config"), CFG["bridge"])


def bridge_task(body):
    if SITE["role"] == "admin":
        raise ValueError("tasks run on prod (or dev and pre-prod for testing), not on the admin site")
    return _bridge().add_task(body.get("task"), SITE["id"], CFG["bridge"])


def bridge_upscale(body):
    if SITE["role"] == "admin":
        raise ValueError("prompts are upscaled where handoffs run: prod, or dev and pre-prod for testing")
    return _bridge().upscale(body.get("prompt"), SITE["id"], CFG["bridge"])


def bridge_upscale_sent(body):
    pass
    if SITE["role"] == "admin":
        raise ValueError("prompts are upscaled where handoffs run: prod, or dev and pre-prod for testing")
    return _bridge().upscale_sent(body, SITE["id"], CFG["bridge"])


def shadow_reveal(body):
    target = str(body.get("site") or "prod") if SITE["role"] == "admin" else SITE["id"]
    if target not in ("prod", "preprod", "dev"):
        raise ValueError("site must be prod, preprod or dev")
    doc = _bridge().reveal(target, str(body.get("period") or ""), CFG["bridge"])
    return {"site": target, "period": doc["period"], "per_model": doc["per_model"], "counts": doc["counts"]}


def shadow_promote(body):
    if SITE["role"] != "admin":
        raise ValueError("promotions on the Taino ladder are decided on the admin site, from prod scores only")
    return _bridge().promote(str(body.get("model") or ""), body.get("words"), CFG["bridge"])


def onboarding_save(body):
    return _bridge().onboarding_save(body, os.path.join(CFG["bridge"], "onboarding.json"))


SITE_WRITES = {"/api/admin/promote": admin_promote, "/api/intake/discover": intake_discover,
               "/api/bridge/save": bridge_save, "/api/bridge/task": bridge_task, "/api/bridge/upscale": bridge_upscale,
               "/api/bridge/upscale-sent": bridge_upscale_sent,
               "/api/shadow/reveal": shadow_reveal, "/api/shadow/promote": shadow_promote,
               "/api/onboarding/save": onboarding_save,

               "/api/guardrails/save": guardrails_save, "/api/updates/save": updates_save,
               "/api/instance/build": instance_build, "/api/instance/save": instance_save,
               "/api/branding/save": branding_save, "/api/killswitch/set": killswitch_set}
BIG_BODY = {"/api/ad/chat", "/api/ad/upscale", "/api/intake/save", "/api/bridge/save", "/api/bridge/task", "/api/bridge/upscale",
            "/api/instance/build", "/api/instance/save"}




def insert_in_section(text, item_id, line):
    lines = text.split("\n")
    starts = [idx for idx, ln in enumerate(lines) if (ITEM_RE.match(ln) or [None, None])[1] == item_id]
    if not starts:
        raise KeyError(item_id)
    start = starts[-1]
    for idx in range(start + 1, len(lines)):
        if lines[idx].startswith("## "):
            end = idx
            while end > start + 1 and not lines[end - 1].strip():
                end -= 1
            lines.insert(end, line)
            return "\n".join(lines)
    while lines and not lines[-1].strip():
        lines.pop()
    lines.append(line)
    return "\n".join(lines) + "\n"


def approve(body):
    item_id = str(body.get("item", "")).strip()
    decision = str(body.get("decision", "")).strip().lower()
    words = str(body.get("words", "")).strip()
    reason = str(body.get("reason", "")).strip()
    if not re.fullmatch(r"A\d+[a-z]?", item_id):
        raise ValueError("bad item id")
    if decision not in ("approve", "hold", "disapprove"):
        raise ValueError("decision must be approve, hold or disapprove")
    if not words or len(words) > 1000 or "\n" in words:
        raise ValueError("words required, one line, at most 1000 characters")
    if decision == "disapprove" and (not reason or len(reason) > 1000 or "\n" in reason):
        raise ValueError("a reason is required to disapprove (one line)")
    words = words.replace("\u2014", "-")
    reason = reason.replace("\u2014", "-")
    t = now_et()
    stamp = t.strftime("%Y-%m-%d %H:%M") + " ET"
    line = '- %s Owner words (home server dashboard, %s): "%s"' % (stamp, decision.upper(), words)
    if reason:
        line += ' Reason: "%s"' % reason
    if decision == "disapprove":
        line += " Item returns to its owner for re-evaluation."
    if decision == "hold":
        line += " Parked, stays visible."
    qpath = nas("board", "approvals", "QUEUE.md")
    with WRITE_LOCK:
        items = {i["id"]: i for i in parse_queue(read_text(qpath))}
        if item_id not in items:
            raise ValueError("item not found in QUEUE.md")
        new = insert_in_section(read_text(qpath), item_id, line)
        tmp = qpath + ".dash-tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(new)
        try:
            os.replace(tmp, qpath)
            mode = "inserted"
        except OSError:
            os.remove(tmp)
            with open(qpath, "a", encoding="utf-8") as f:
                f.write("\n- (%s) " % item_id + line[2:] + "\n")
            mode = "appended"
        journal_id = "none"
        cards = items[item_id]["cards"]
        page_id = ""
        card = ""
        for c in cards:
            try:
                d = read_json(nas("board", "export", "cards", c + ".json"))
            except Exception:
                continue
            if PAGE_ID_RE.match(d.get("page_id", "")):
                page_id, card = d["page_id"], c
                break
        if card:
            rec = {"id": card, "page_id": page_id, "field": "Handoff", "op": "append",
                   "value": "%s Owner (home server dashboard) on QUEUE %s: %s \"%s\"%s" % (
                       stamp, item_id, decision.upper(), words, (' Reason: "%s"' % reason) if reason else ""),
                   "author": "Owner via home server dashboard",
                   "at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
            jpath = nas("journal", "writes.jsonl")
            payload = (json.dumps(rec, ensure_ascii=False) + "\n").encode("utf-8")
            fd = os.open(jpath, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            try:
                os.write(fd, payload)
            finally:
                os.close(fd)
            journal_id = card
    with _CACHE_LOCK:
        _CACHE.clear()
    return {"queue_line": line, "journal": journal_id, "queue": mode}


def launch(body):
    key = str(body.get("app", ""))
    if key not in LAUNCH or (not LOCAL_MODELS and key in LOCAL_MODEL_LAUNCH):
        raise ValueError("unknown app")
    kind, target, _ = LAUNCH[key]
    if key in APP_PATH and not os.path.isdir(APP_PATH[key]):
        raise ValueError("%s is not installed on this Mac" % target)
    cmd = ["/usr/bin/open", "-a", target] if kind == "app" else ["/usr/bin/open", target]
    rc, out = run(cmd, timeout=10)
    if rc != 0:
        raise ValueError("open failed rc=%s" % rc)
    return {"opened": key}




def widgets_dir():
    return os.path.join(HERE, "widgets")


def overlay_widgets_dir():
    return os.path.join(OVERLAY, "widgets") if OVERLAY else ""


def _any_file(*patterns):
    return any(glob.glob(p) for p in patterns)




PICK_READY = {
    "investments": lambda: _any_file(os.path.join(CFG["investments"], "drop", "holdings_*.csv"),
                                     os.path.join(CFG["investments"], "holdings_*.csv")),
    "usage-cost": lambda: os.path.isfile(os.path.join(CFG["db"], "usage", "rollup.json")),
    "brain": lambda: os.path.isdir(CFG["brain"]) or _any_file(os.path.join(CFG["nas"], "library", "*")),
    "lessons-exchange": lambda: os.path.isfile(os.path.join(CFG["nas"], "db", "lessons.json")) or
                                os.path.isfile(os.path.join(CFG["nas"], "board", "lessons", "lessons.json")),
    "radar": lambda: os.path.isfile(os.path.join(CFG["db"], "adoption", "radar.json")) or
                     _any_file(os.path.join(CFG["nas"], "board", "export", "*")),
    "incidents": lambda: os.path.isfile(os.path.join(CFG["nas"], "board", "REGISTER.md")),
    "board": lambda: os.path.isfile(os.path.join(CFG["nas"], "board", "approvals", "QUEUE.md")),
    "jobs": lambda: sys.platform == "darwin",
    "hardware": lambda: os.path.isfile(CFG["hardware"]),
    "bots": lambda: os.path.isdir(CFG["farm"]),
}


def _pick_ready(wid):
    ad = _need_adopter()
    pid = next((p[0] for p in ad.PICKS if wid in p[3]), None)
    try:
        return pid not in PICK_READY or bool(PICK_READY[pid]())
    except Exception:
        return False


def _picks_with_ready():
    pass
    d = _need_adopter().picks()
    for g in d["groups"]:
        for x in g["items"]:
            if g["id"] == "setup" and x["id"] in PICK_READY:
                try:
                    x["ready"] = bool(PICK_READY[x["id"]]())
                except Exception:
                    x["ready"] = False
    return d


def _read_widgets(root, skip, local_filter=True):
    out = []
    for path in sorted(glob.glob(os.path.join(root, "*", "widget.json"))):
        try:
            w = read_json(path)
        except Exception:
            continue
        if not isinstance(w, dict) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,40}", str(w.get("id", ""))):
            continue
        if os.path.basename(os.path.dirname(path)) != w["id"] or w["id"] in skip:
            continue
        feeds = w.get("data", [])
        if not isinstance(feeds, list) or not all(isinstance(n, str) for n in feeds):
            continue
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}\.js", str(w.get("entry", "widget.js"))):
            continue
        if EDITION == "tester":
            w["needs"] = _need_adopter().WIDGET_NEEDS.get(w["id"], "")
            w["data"] = [n for n in feeds if n in DATA]
            w["missing"] = [n for n in feeds if n not in DATA][:20]
            if w["needs"] and not _pick_ready(w["id"]):
                w["missing"], w["data"] = (w["missing"] + w["data"])[:20] or ["its source"], []
            out.append(w)
            continue
        if local_filter and not LOCAL_MODELS and w["id"] in LOCAL_MODEL_WIDGETS:
            continue
        if local_filter and w["id"].startswith("ad-"):
            continue
        w["data"] = [n for n in w.get("data", []) if n in DATA]
        out.append(w)
    return out


def catalog():
    out = _read_widgets(widgets_dir(), ())
    if OVERLAY:
        upstream = {w["id"] for w in _read_widgets(widgets_dir(), ())} | \
            {os.path.basename(p) for p in glob.glob(os.path.join(widgets_dir(), "*"))}
        for w in _read_widgets(overlay_widgets_dir(), upstream):
            w["overlay"] = True
            out.append(w)
    return out


def widget_root(rel):
    pass
    ident = rel.split("/", 1)[0]
    if OVERLAY and not os.path.isdir(os.path.join(widgets_dir(), ident)) and \
            os.path.isdir(os.path.join(overlay_widgets_dir(), ident)) and \
            _overlay_exact(os.path.join(overlay_widgets_dir(), ident)):
        return overlay_widgets_dir()
    return widgets_dir()


def static_root(rel):
    pass
    if OVERLAY and rel in OVERLAY_STATIC and os.path.isfile(os.path.join(OVERLAY, "static", rel)) and \
            _overlay_exact(os.path.join(OVERLAY, "static", rel)):
        return os.path.join(OVERLAY, "static")
    return os.path.join(HERE, "static")


HOME_CARDS = ("machines", "envstat", "brief", "hardware", "apps", "overview", "areas", "links")


def layout_scope():
    pass


    try:
        doc = layout(CFG["layout"])
    except Exception:
        return None, None
    nav, home_cards = doc.get("nav"), doc.get("home")
    if nav is not None and not (isinstance(nav, list) and all(isinstance(x, str) for x in nav)):
        nav = ["home"]
    if home_cards is not None:
        if isinstance(home_cards, list) and all(x in HOME_CARDS for x in home_cards):
            home_cards = [x for x in HOME_CARDS if x in home_cards]
        else:
            home_cards = ["hardware"]
    return nav, home_cards


def layout(name):
    if name == "current":
        name = CFG["layout"]
    if not re.fullmatch(r"[a-z0-9-]{1,40}", name):
        raise ValueError("bad layout name")
    path = os.path.join(HERE, "layouts", name + ".json")
    if OVERLAY and not os.path.isfile(path):
        path = os.path.join(OVERLAY, "layouts", name + ".json")
        if not _overlay_exact(path):
            raise ValueError("layout not found")
    doc = read_json(path)
    if EDITION == "tester" and name == CFG["layout"]:
        doc = _need_adopter().filter_layout(doc)
    return doc




TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8", ".json": "application/json", ".svg": "image/svg+xml",
         ".png": "image/png"}


CSP = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:"





CONSOLE_GET = re.compile(r"^(status|models|skills|convs|convs/\d+|tasks|activity|activity/\d+)$")
CONSOLE_POST = re.compile(r"^(convs|chat|tasks|tasks/\d+/(cancel|rerun))$")
CONSOLE_DELETE = re.compile(r"^(convs|tasks)/\d+$")
CONSOLE_MAX_BODY = 256 * 1024


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_CONSOLE_OPENER = urllib.request.build_opener(_NoRedirect)


def console_request(method, rest, query="", body=None, timeout=15):
    url = CFG["console"] + "/api/" + rest + (("?" + query) if query else "")
    headers = {"Host": urlparse(CFG["console"]).netloc}
    if method != "GET":
        headers["X-Conuco"] = "1"
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    return _CONSOLE_OPENER.open(req, timeout=timeout)







REQUEST_LOG_MAX_BYTES = 1_000_000
REQUEST_LOG_BACKUPS = 3
REQUEST_LOG = None
_REQUEST_LOG_LOCKS = {}



REQUEST_LOG_LOCK_DIR = os.path.expanduser("~/Library/Application Support/conuco-dashboard/locks")


def _private_lock_dir():
    pass

    os.makedirs(REQUEST_LOG_LOCK_DIR, mode=0o700, exist_ok=True)
    st = os.lstat(REQUEST_LOG_LOCK_DIR)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid():
        raise OSError(errno.EPERM, "request log lock folder is not a private folder: %s" % REQUEST_LOG_LOCK_DIR)
    if stat.S_IMODE(st.st_mode) != 0o700:
        os.chmod(REQUEST_LOG_LOCK_DIR, 0o700)


def request_log_lock_path(path):
    pass
    return os.path.join(REQUEST_LOG_LOCK_DIR, hashlib.sha256(os.path.abspath(path).encode("utf-8")).hexdigest()[:16] + ".lock")


class _RequestLogFile(logging.handlers.RotatingFileHandler):
    def _open(self):
        fd = _open_regular(self.baseFilename, os.O_APPEND)
        return os.fdopen(fd, "a", encoding=self.encoding, errors=getattr(self, "errors", None))

    def _same_file(self):
        try:
            fs = os.fstat(self.stream.fileno())
            ps = os.stat(self.baseFilename)
            return (ps.st_dev, ps.st_ino) == (fs.st_dev, fs.st_ino)
        except (OSError, ValueError):
            return False

    def _drop_stream(self):
        try:
            self.stream.close()
        except (OSError, ValueError):
            pass
        self.stream = None

    lock_fd, lock_path = None, None

    def _lock_held(self):
        pass

        if self.lock_fd is None:
            return True
        try:
            a, b = os.stat(self.lock_path), os.fstat(self.lock_fd)
            return (a.st_dev, a.st_ino) == (b.st_dev, b.st_ino)
        except OSError:
            return False

    def emit(self, record):
        if not self._lock_held():
            self.handleError(record)
            return
        self._emit_checked(record)

    def _emit_checked(self, record):
        pass

        if self.stream is not None and not self._same_file():
            self._drop_stream()
        super().emit(record)
        if self.stream is not None and not self._same_file():
            self._drop_stream()
            super().emit(record)

    def handleError(self, record):
        try:
            sys.stderr.write(record.getMessage() + "\n")
        except Exception:
            pass


def _open_regular(path, extra):
    pass

    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK | extra, 0o600)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError(errno.EINVAL, "not a regular file: %s" % path)
        os.fchmod(fd, 0o600)
        fcntl.fcntl(fd, fcntl.F_SETFL, fcntl.fcntl(fd, fcntl.F_GETFL) & ~os.O_NONBLOCK)
    except BaseException:
        os.close(fd)
        raise
    return fd


def request_log_path(site_id=None):
    pass
    if CFG.get("request_log") is not None:
        return CFG["request_log"]
    sid = str(site_id or SITE.get("id") or "prod")
    if sid == "prod":
        name = "dashboard-requests.log"
    else:
        name = "dashboard-%s-%s-requests.log" % (re.sub(r"[^a-z0-9-]", "", sid.lower())[:30],
                                                 hashlib.sha256(sid.encode("utf-8")).hexdigest()[:12])
    return os.path.join(os.path.expanduser("~/Library/Logs/conuco"), name)


def open_request_log(path, max_bytes=None, backups=None):
    pass
    if not path:
        return None
    try:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        key, new_lock = os.path.abspath(path), None
        if key not in _REQUEST_LOG_LOCKS:
            _private_lock_dir()
            lk = _open_regular(request_log_lock_path(key), 0)
            try:
                fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                os.close(lk)
                sys.stderr.write("%s request log %s is in use by another dashboard; request lines go to stderr\n" % (iso(), path))
                return None
            new_lock = lk
        try:
            h = _RequestLogFile(path, maxBytes=REQUEST_LOG_MAX_BYTES if max_bytes is None else max_bytes,
                                backupCount=REQUEST_LOG_BACKUPS if backups is None else backups, encoding="utf-8")
        except BaseException:
            if new_lock is not None:
                os.close(new_lock)
            raise
        if new_lock is not None:
            _REQUEST_LOG_LOCKS[key] = new_lock
        h.lock_fd, h.lock_path = _REQUEST_LOG_LOCKS[key], request_log_lock_path(key)
    except OSError as error:
        sys.stderr.write("%s request log %s not writable (%s); request lines go to stderr\n" % (iso(), path, type(error).__name__))
        return None
    h.setFormatter(logging.Formatter("%(message)s"))
    lg = logging.getLogger("conuco.requests." + os.path.abspath(path))
    for old in list(lg.handlers):
        lg.removeHandler(old)
        old.close()
    lg.addHandler(h)
    lg.setLevel(logging.INFO)
    lg.propagate = False
    return lg


def log_request_line(line):
    lg = REQUEST_LOG
    if lg is None:
        sys.stderr.write(line + "\n")
    else:
        lg.info(line)



_auth = _mod("conuco_auth", "auth.py")
_bugreport = _mod("conuco_bugreport", "bugreport.py")

GATE = (_auth.Gate(_auth.Store(), _auth.Sessions(), lambda ip: local_client(ip), single=(EDITION == "tester"))
        if _auth.enabled(EDITION) else None)
FEED_STATE = {}


def latest_known_version():
    pass
    try:
        with open(os.path.join(CFG["core"], "latest-version.txt"), encoding="utf-8") as f:
            v = f.read().strip()
        return v if re.fullmatch(r"\d{1,4}\.\d{1,4}\.\d{1,4}", v) else None
    except OSError:
        return None


def bug_report(body):
    note = body.get("note") if isinstance(body.get("note"), str) else ""
    log = os.environ.get("CONUCO_ERROR_LOG") or os.path.expanduser("~/Library/Logs/conuco/dashboard.err.log")
    if not os.path.isfile(log):
        log = os.path.expanduser("~/.conuco/logs/dashboard.err.log")
    info = {"version": VERSION, "edition": EDITION, "site": SITE["id"], "commit": build_commit()}
    out = _bugreport.build(info, dict(FEED_STATE), log, note, latest_known_version())
    repo = os.environ.get("CONUCO_BUG_REPO") or BUG_REPO
    if EDITION == "tester" and BUG_REPO_RE.match(repo):
        out["issue_new"] = "https://github.com/%s/issues/new" % repo
    return out




BUG_REPO = ""
BUG_REPO_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9._-]{1,100}$")


class Handler(BaseHTTPRequestHandler):
    server_version = "ConucoDashboard/" + VERSION

    def log_message(self, fmt, *args):
        log_request_line("%s %s" % (iso(), fmt % args))

    def send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        if self.protocol_version == "HTTP/1.1" and self.close_connection:
            self.send_header("Connection", "close")
        self.send_header("Cache-Control", "no-store")
        for k, v in getattr(self, "extra_headers", None) or ():
            self.send_header(k, v)
        self.extra_headers = None
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", self.csp())
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def send_redirect(self, to):
        self.send_response(303)
        self.send_header("Location", to)
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

    def static_dir(self):
        return os.path.join(HERE, "static")

    def auth_gate(self, method, path):
        pass
        return GATE is not None and GATE.handle(self, method, path)

    def host_ok(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        return host in ("127.0.0.1", "localhost")

    def origin_ok(self):
        pass
        origin = self.headers.get("Origin")
        if not origin:
            return True
        u = urlparse(origin)
        try:
            port = u.port or (443 if u.scheme == "https" else 80)
        except ValueError:
            return False
        return u.hostname in ("127.0.0.1", "localhost") and port == self.server.server_address[1]

    def csp(self):
        pass
        return CSP + "; frame-src 'self' " + GRAFANA["url"]

    def file(self, root, rel):
        full = os.path.realpath(os.path.join(root, rel))
        if not full.startswith(os.path.realpath(root) + os.sep) or not os.path.isfile(full):
            return self.send(404, {"ok": False, "error": "not found"})
        ext = os.path.splitext(full)[1]
        if ext not in TYPES:
            return self.send(404, {"ok": False, "error": "not found"})
        with open(full, "rb") as f:
            return self.send(200, f.read(), TYPES[ext])

    def console_relay(self, method):
        pass
        if not LOCAL_MODELS:
            return self.send(404, {"ok": False, "error": "local models are off on this dashboard"})
        if not local_client(self.client_address[0]):
            return self.send(403, {"ok": False, "error": "console relay is local only"})
        u = urlparse(self.path)
        rest = u.path[len("/api/console/"):].rstrip("/")
        allowed = {"GET": CONSOLE_GET, "POST": CONSOLE_POST, "DELETE": CONSOLE_DELETE}[method]
        if not allowed.match(rest):
            return self.send(404, {"ok": False, "error": "not a console route"})
        body = None
        if method == "POST":
            n = int(self.headers.get("Content-Length") or 0)
            if n < 0 or n > CONSOLE_MAX_BODY:
                return self.send(413, {"ok": False, "error": "body too large"})
            body = self.rfile.read(n) if n else b"{}"
        stream = method == "POST" and rest == "chat"
        try:
            resp = console_request(method, rest, u.query if method == "GET" else "", body,
                                   timeout=600 if stream else 15)
        except urllib.error.HTTPError as e:
            data = e.read()[:65536]
            return self.send(e.code, data or b'{"error": "console error"}', "application/json")
        except Exception as e:
            return self.send(502, {"ok": False, "error": "Conuco Console not reachable: " + str(e)[:160]})
        with resp:
            ctype = resp.headers.get("Content-Type") or "application/json"
            if not stream or not ctype.startswith("application/x-ndjson"):
                return self.send(resp.status, resp.read(), ctype)
            self.send_response(resp.status)
            self.send_header("Content-Type", "application/x-ndjson")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", self.csp())
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            try:
                for line in resp:
                    self.wfile.write(line)
                    self.wfile.flush()
            except OSError:
                pass

    def hardware_status(self):
        pass
        q = parse_qs(urlparse(self.path).query, keep_blank_values=True)
        if set(q) - {"id"} or len(q.get("id", [])) > 1:
            return self.send(400, {"ok": False, "name": "hardware_status",
                                   "error": "status checks only devices in the registry; pass ?id=<device id> or nothing"})
        try:
            data = hw_status(q["id"][0] if "id" in q else None)
        except KeyError:
            return self.send(404, {"ok": False, "name": "hardware_status", "error": "device not in the registry"})
        return self.send(200, {"ok": True, "name": "hardware_status", "at": iso(), "data": data})

    def hardware_rdp(self, dev_id, idx):
        pass
        try:
            dev, act = hw_pick(dev_id, idx)
        except (KeyError, ValueError):
            return self.send(404, {"ok": False, "error": "no rdp action there"})
        if act["protocol"] != "rdp":
            return self.send(404, {"ok": False, "error": "no rdp action there"})
        own = hw_own()
        if hw_viewer_local(self.client_address[0], own) and hw_is_self(dev, own):
            return self.send(409, {"ok": False, "self": True, "error": HW_SELF_MSG})
        body = hw_rdp_file(dev["host"], act["port"]).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/x-rdp")
        self.send_header("Content-Disposition", 'attachment; filename="%s.rdp"' % dev["id"])
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", self.csp())
        self.end_headers()
        self.wfile.write(body)

    def do_DELETE(self):
        if not self.host_ok() or self.headers.get("X-Conuco") != "1":
            return self.send(403, {"ok": False, "error": "forbidden"})
        if self.auth_gate("DELETE", urlparse(self.path).path):
            return None
        if not self.origin_ok():
            return self.send(403, {"ok": False, "error": "origin"})
        if urlparse(self.path).path.startswith("/api/console/"):
            return self.console_relay("DELETE")
        return self.send(404, {"ok": False, "error": "not found"})

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/metrics":
            if self.client_address[0] not in ("127.0.0.1", "::1") or \
                    (self.headers.get("Host") or "").split(":")[0].lower() not in METRICS_HOSTS:
                return self.send(403, {"ok": False, "error": "host"})
            return self.send(200, metrics_text(), "text/plain; version=0.0.4; charset=utf-8")
        if not self.host_ok():
            return self.send(403, {"ok": False, "error": "host"})
        if self.auth_gate("GET", path):
            return None
        if path == "/api/auth/accounts":
            return self.send(404, {"ok": False, "error": "sign-in is off on this dashboard"})
        if path.startswith("/api/console/"):
            return self.console_relay("GET")
        if path in ("/", "/index.html"):
            return self.file(os.path.join(HERE, "static"), "index.html")
        if path.startswith("/static/"):
            return self.file(static_root(path[len("/static/"):]), path[len("/static/"):])
        if path.startswith("/widgets/"):
            return self.file(widget_root(path[len("/widgets/"):]), path[len("/widgets/"):])
        if path == "/api/widgets":
            return self.send(200, {"ok": True, "name": "widgets", "at": iso(), "data": catalog()})
        if path.startswith("/api/layout/"):
            try:
                return self.send(200, {"ok": True, "name": "layout", "at": iso(), "data": layout(path[12:])})
            except Exception as error:
                return self.send(404, {"ok": False, "name": "layout", "error": str(error)[:120]})
        if path.startswith("/api/data/"):
            name = path[len("/api/data/"):]
            fn = DATA.get(name)
            if not fn:
                return self.send(404, {"ok": False, "name": name, "error": "unknown data name"})
            try:
                out = fn()
                FEED_STATE[name] = "ok"
                return self.send(200, {"ok": True, "name": name, "at": iso(), "data": out})
            except NotAvailable as error:
                FEED_STATE[name] = "not available"
                return self.send(200, {"ok": False, "name": name, "error": str(error)})
            except Exception as error:
                FEED_STATE[name] = type(error).__name__
                return self.send(200, {"ok": False, "name": name, "error": type(error).__name__ + ": " + str(error)[:160]})
        if path.startswith("/api/card/"):
            try:
                return self.send(200, {"ok": True, "name": "card", "at": iso(), "data": card_detail(path[len("/api/card/"):])})
            except FileNotFoundError:
                return self.send(404, {"ok": False, "error": "card not in the board export"})
            except ValueError as error:
                return self.send(404, {"ok": False, "error": str(error)})
            except Exception as error:
                return self.send(200, {"ok": False, "error": type(error).__name__ + ": " + str(error)[:160]})
        if path == "/api/hardware/registry":
            return self.send(200, {"ok": True, "name": "hardware_registry", "at": iso(),
                                   "data": hw_registry_view(self.client_address[0])})
        if path == "/api/hardware/status":
            return self.hardware_status()
        m = HW_RDP_ROUTE.match(path)
        if m:
            return self.hardware_rdp(m.group(1), int(m.group(2)))
        if path == "/healthz":
            return self.send(200, {"ok": True, "version": VERSION, "release": RELEASE_NAME, "site": SITE["id"],
                                   "edition": EDITION, "sign_in": GATE is not None,
                                   "commit": build_commit(), "container": os.environ.get("CONUCO_CONTAINER") == "1"})
        return self.send(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        if not self.host_ok() or self.headers.get("X-Conuco") != "1":
            return self.send(403, {"ok": False, "error": "forbidden"})
        if not self.origin_ok():
            return self.send(403, {"ok": False, "error": "origin"})
        if self.auth_gate("POST", urlparse(self.path).path):
            return None
        if urlparse(self.path).path.startswith("/api/console/"):
            return self.console_relay("POST")
        path = urlparse(self.path).path
        if not _sites().write_allowed(SITE, path) and not (EDITION == "tester" and (path in TESTER_OWN_WRITES or path in AD_WRITES)):
            return self.send(403, {"ok": False, "error": "prod is day-to-day operations only; this belongs on the admin site"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n < 0 or n > (65536 if path in BIG_BODY else 8192):
                raise ValueError("body too large")
            body = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(body, dict):
                raise ValueError("send a JSON object")
            if path in AD_WRITES:
                who = (getattr(self, "session", None) or {}).get("name") or "local"
                return self.send(200, dict(ok=True, **AD_WRITES[path](body, who)))
            if path == "/api/bugreport/build":
                return self.send(200, {"ok": True, "data": bug_report(body)})
            if path == "/api/approve":
                return self.send(200, dict(ok=True, **approve(body)))
            if path == "/api/suggest":
                return self.send(200, dict(ok=True, **suggest(body)))
            if path == "/api/launch":
                return self.send(200, dict(ok=True, **launch(body)))
            if path in ("/api/intake/save", "/api/intake/check", "/api/intake/keyref"):
                if not local_client(self.client_address[0]):
                    return self.send(403, {"ok": False, "error": "the Setup form writes only on this machine"})
                fn = {"/api/intake/save": intake_save, "/api/intake/check": intake_check,
                      "/api/intake/keyref": intake_secret}[path]
                return self.send(200, dict(ok=True, **fn(body)))
            if path in SITE_WRITES:
                if not LOCAL_MODELS and path in LOCAL_MODEL_WRITES:
                    return self.send(404, {"ok": False, "error": "local models are off on this dashboard"})
                if not local_client(self.client_address[0]):
                    return self.send(403, {"ok": False, "error": "control-plane writes are taken only on this machine"})
                return self.send(200, dict(ok=True, **SITE_WRITES[path](body)))
            if path == "/api/hardware/launch":
                try:
                    return self.send(200, dict(ok=True, **hw_launch(body, self.client_address[0])))
                except HardwareSelf as error:
                    return self.send(409, {"ok": False, "self": True, "error": str(error)})
            return self.send(404, {"ok": False, "error": "not found"})
        except Exception as error:
            return self.send(400, {"ok": False, "error": str(error)[:200]})


class LanHandler(Handler):
    pass
    timeout = 30

    def handle(self):
        try:
            Handler.handle(self)
        except (ssl.SSLError, ConnectionError, socket.timeout):
            pass

    def handle_expect_100(self):

        self.close_connection = True
        self.send(417, {"ok": False, "error": "request form not accepted"})
        return False

    def host_ok(self):
        host = (self.headers.get("Host") or "").strip().lower()
        name = host[1:host.find("]")] if host.startswith("[") and "]" in host else host.rsplit(":", 1)[0]
        return name in LAN["hosts"]

    def csp(self):
        pass
        host = (self.headers.get("Host") or "").strip().lower()
        name = host[:host.find("]") + 1] if host.startswith("[") and "]" in host else host.rsplit(":", 1)[0]
        if not self.host_ok() or not re.match(r"^[a-z0-9.\-\[\]:]+$", name):
            return CSP
        return CSP + "; frame-src 'self' https://%s:%d" % (name, GRAFANA["lan_port"])

    def lan_refuse(self):


        if not lan_client_ok(self.client_address[0], LAN["clients"]):
            self.send(403, {"ok": False, "error": "client not on the allowed LAN"})
            return True
        if not self.host_ok():
            self.send(421, {"ok": False, "error": "host name not served here"})
            return True
        return None

    def lan_route_ok(self, path):
        pass

        if path in ("/", "/index.html", "/healthz", "/api/widgets", "/api/hardware/registry", "/api/hardware/status"):
            return True
        if re.fullmatch(r"/(?:static|widgets)/[A-Za-z0-9_.-]{1,80}(?:/[A-Za-z0-9_.-]{1,80}){0,3}", path) and "/." not in path:
            return True
        if re.fullmatch(r"/api/layout/[a-z0-9-]{1,40}|/api/card/[A-Za-z0-9-]{1,40}", path):
            return True
        if path.startswith("/api/data/"):
            name = path[len("/api/data/"):]
            return name in DATA and name not in LAN_BLOCKED_DATA
        return False

    def do_GET(self):
        if self.lan_refuse() is not None:
            return
        path = urlparse(self.path).path
        if "%" in path or "\\" in path or "//" in path or "/../" in path + "/" or not path.startswith("/"):
            return self.send(404, {"ok": False, "error": "not found"})
        if not self.lan_route_ok(path):
            return self.send(403, {"ok": False, "error": "local only (stays on this machine)"})
        return Handler.do_GET(self)

    def lan_read_only(self):
        self.close_connection = True
        if self.lan_refuse() is None:
            self.send(403, {"ok": False, "error": "read-only from the LAN; use the home server for changes"})

    do_POST = do_DELETE = do_PUT = do_PATCH = do_OPTIONS = do_HEAD = do_TRACE = do_CONNECT = lan_read_only


class GrafanaLan(LanHandler):
    pass



    protocol_version = "HTTP/1.1"

    def setup(self):
        LanHandler.setup(self)
        self.born, self.served = time.monotonic(), 0

    def expiring(self):
        pass
        return self.served >= GRAFANA_CONN_REQUESTS or time.monotonic() - self.born > GRAFANA_CONN_SECONDS

    def relay(self, method):

        self.close_connection = True
        self.served += 1
        self.until = time.monotonic() + GRAFANA_DEADLINE
        if self.lan_refuse() is not None:
            return None
        lengths = self.headers.get_all("Content-Length") or []
        if self.headers.get_all("Transfer-Encoding") or self.headers.get_all("Expect") or len(lengths) > 1 or \
                (lengths and not re.fullmatch(r"[0-9]{1,7}", lengths[0])) or \
                (method == "GET" and lengths and int(lengths[0]) != 0) or (method == "POST" and not lengths):
            return self.send(400, {"ok": False, "error": "request form not accepted"})
        u = urlparse(self.path)
        plain = unquote(unquote(u.path))
        if not u.path.startswith("/") or "\\" in plain or "/../" in plain + "/":
            return self.send(404, {"ok": False, "error": "not found"})
        body = None
        if method == "GET" and not (GRAFANA_GET_OK.fullmatch(u.path) and grafana_get_query_ok(u.path, u.query)):
            return self.send(403, {"ok": False, "error": "not a panel route"})
        if method == "POST":
            if not GRAFANA_POST.match(u.path):
                return self.send(403, {"ok": False, "error": "read-only from the LAN"})
            origins = self.headers.get_all("Origin") or []
            if len(origins) > 1 or (origins and origins[0].lower() not in
                                    ["https://%s:%d" % (h, GRAFANA["lan_port"]) for h in LAN["hosts"]]):
                return self.send(403, {"ok": False, "error": "origin"})
            n = int(lengths[0])
            if n > GRAFANA_MAX_BODY:
                return self.send(413, {"ok": False, "error": "body too large"})
            body = self.rfile.read(n) if n > 0 else b""
            if len(body) != n:
                return self.send(400, {"ok": False, "error": "request form not accepted"})
            ok, why = grafana_query_ok(body)
            if not ok:
                self.close_connection = self.expiring()
                return self.send(403, {"ok": False, "error": "query not accepted: " + why})
        self.close_connection = self.expiring()
        who = self.client_address[0]
        with _GRAFANA_BUSY_LOCK:
            if _GRAFANA_BUSY.get(who, 0) >= GRAFANA_PER_CLIENT:
                who = None
            else:
                _GRAFANA_BUSY[who] = _GRAFANA_BUSY.get(who, 0) + 1
        if who is None or not GRAFANA_SLOTS.acquire(timeout=5):
            if who is not None:
                with _GRAFANA_BUSY_LOCK:
                    _GRAFANA_BUSY[who] -= 1
            self.close_connection = True
            return self.send(503, {"ok": False, "error": "busy"})
        try:
            return self.forward(method, u, body)
        finally:
            GRAFANA_SLOTS.release()
            with _GRAFANA_BUSY_LOCK:
                _GRAFANA_BUSY[who] -= 1
                if _GRAFANA_BUSY[who] <= 0:
                    _GRAFANA_BUSY.pop(who, None)

    def forward(self, method, u, body):
        headers = {k: self.headers[k] for k in GRAFANA_FWD if self.headers.get(k)}
        headers["Host"] = urlparse(GRAFANA["url"]).netloc
        try:
            req = urllib.request.Request(GRAFANA["url"] + u.path + (("?" + u.query) if u.query else ""),
                                         data=body, method=method, headers=headers)
            left = self.until - time.monotonic()
            if left <= 0.5:
                self.close_connection = True
                return self.send(503, {"ok": False, "error": "busy"})
            resp = _CONSOLE_OPENER.open(req, timeout=min(30.0, left))
        except urllib.error.HTTPError as error:
            resp = error
        except Exception as error:
            return self.send(502, {"ok": False, "error": "Grafana not reachable: " + type(error).__name__})
        try:
            spool = tempfile.SpooledTemporaryFile(max_size=1024 * 1024)
            try:
                size = 0
                while True:
                    part = resp.read(65536)
                    if not part:
                        break
                    size += len(part)
                    if size > GRAFANA_MAX_REPLY or time.monotonic() > self.until:
                        self.close_connection = True
                        return self.send(502, {"ok": False, "error": "reply too large" if size > GRAFANA_MAX_REPLY else "reply too slow"})
                    spool.write(part)
                self.send_response(resp.getcode())
                for k in GRAFANA_BACK:
                    if resp.headers.get(k):
                        self.send_header(k, resp.headers[k])
                loc = resp.headers.get("Location") or ""
                if GRAFANA_LOC_OK.fullmatch(loc):
                    self.send_header("Location", loc)
                self.send_header("Content-Length", str(size))
                if self.close_connection:
                    self.send_header("Connection", "close")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Referrer-Policy", "no-referrer")
                self.end_headers()
                spool.seek(0)
                try:
                    while True:
                        part = spool.read(65536)
                        if not part:
                            break
                        left = self.until - time.monotonic()
                        if left <= 0:
                            raise socket.timeout("deadline")
                        self.connection.settimeout(min(30.0, left))
                        self.wfile.write(part)
                    self.wfile.flush()
                    self.connection.settimeout(self.timeout)
                except (socket.timeout, OSError):
                    self.close_connection = True
            finally:
                spool.close()
        finally:
            resp.close()
        return None

    def do_GET(self):
        return self.relay("GET")

    def do_POST(self):
        return self.relay("POST")

    def refuse(self):
        self.close_connection = True
        if self.lan_refuse() is None:
            self.send(403, {"ok": False, "error": "read-only from the LAN"})

    do_DELETE = do_PUT = do_PATCH = do_OPTIONS = do_HEAD = refuse


def start_lan():
    pass
    if SITE["role"] != "prod" or not (LAN["clients"] and LAN["hosts"] and LAN["cert"] and LAN["key"]):
        return None
    for c in LAN["clients"]:
        ipaddress.ip_network(c, strict=False)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(LAN["cert"], LAN["key"])
    srv = ThreadingHTTPServer(("0.0.0.0", LAN["port"]), LanHandler)

    srv.socket = ctx.wrap_socket(srv.socket, server_side=True, do_handshake_on_connect=False)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        gsrv = GrafanaServer(("0.0.0.0", GRAFANA["lan_port"]), GrafanaLan)
        gsrv.socket = ctx.wrap_socket(gsrv.socket, server_side=True, do_handshake_on_connect=False)
        threading.Thread(target=gsrv.serve_forever, daemon=True).start()
        sys.stderr.write("%s Grafana pass-through (read-only) on https://0.0.0.0:%d\n" % (iso(), GRAFANA["lan_port"]))
    except OSError as error:
        sys.stderr.write("%s Grafana pass-through not started: %s\n" % (iso(), error))
    sys.stderr.write("%s LAN view (read-only) on https://0.0.0.0:%d for %s\n" % (iso(), LAN["port"], ",".join(LAN["clients"])))
    return srv




SAMPLE_QUEUE = """# QUEUE

## A1. DONE. Old thing
- Owner words: "ok"

## A2. OPEN. New rule for TKT-12
- SHA-256: %s
- Owner words: (pending)

## A3. APPROVED, MANDATORY. Deploy (card TKT-13)
- Owner words: "Go"
""" % ("ab" * 32)


SAMPLE_QUEUE_NEW = """# QUEUE

## A4 (2026-11-10 10:00 ET; number from queue_alloc) New format ask for TKT-14
- State: WAITING ON OWNER (Option 1 or 2).

## A5 APPROVED 2026-11-11 03:07 ET (opened earlier). New format approved
- State: APPROVED (Option 1).

## A6 (2026-11-10 12:00 ET) Another ask
- State: WAITING ON OWNER (A6-N1).

## A7 (2026-11-10 13:00 ET) Work note
- State: A7-N1 APPLIED. OPEN: feeds heartbeat.

## A4 NOTE (2026-11-10 11:00 ET) Follow-up
- State: WAITING ON OWNER (A4-N1).

## A6 NOTE (2026-11-10 14:00 ET) Closed
- State: A6-N1 CLOSED.
"""


def _free_port():
    with socket.socket() as s_:
        s_.bind(("127.0.0.1", 0))
        return s_.getsockname()[1]
def _self_test_1340(check, tmp):
    pass
    now = _now_utc()
    at = now.isoformat(timespec="seconds")

    def tile(tid, state, colour):
        return {"id": tid, "title": tid, "state": state, "colour": colour, "note": ""}
    green_sh = {"at": at, "shares": [{"name": "SHARE_A", "state": "green", "detail": "lists 3 entries"}]}
    green_st = {"at": at, "overall": "green", "tiles": [tile("pipes", "live", "green"), tile("usage", "live", "neutral")]}
    check("strip: green only when every Status tile is live green and every share lists",
          home_strip(green_st, green_sh, now)["state"] == "green")
    red_st = dict(green_st, overall="red", tiles=[tile("pipes", "live", "red"), tile("usage", "live", "neutral")])
    r = home_strip(red_st, green_sh, now)
    check("strip: red when Status is red, though every share and the hardware look fine",
          r["state"] == "red" and r["problems"][0]["state"] == "red")
    check("strip: red when only the Status overall says red", home_strip(dict(green_st, overall="red"), green_sh, now)["state"] == "red")
    bad_sh = {"at": at, "shares": [{"name": "SHARE_A", "state": "green", "detail": "ok"}, {"name": "SHARE_B", "state": "red", "detail": "not listable"}]}
    check("strip: red when a share does not list", home_strip(green_st, bad_sh, now)["state"] == "red")
    old_at = (now - datetime.timedelta(seconds=HOME_STRIP_MAX_AGE_S + 60)).isoformat(timespec="seconds")
    check("strip: grey when the Status reading is old", home_strip(dict(green_st, at=old_at), green_sh, now)["state"] == "grey")
    check("strip: grey when the Status reading has no time", home_strip({"overall": "green", "tiles": green_st["tiles"]}, green_sh, now)["state"] == "grey")
    check("strip: grey when a Status tile is stale", home_strip(dict(green_st, tiles=[tile("pipes", "stale", "neutral")]), green_sh, now)["state"] == "grey")
    check("strip: grey when a Status tile has no data", home_strip(dict(green_st, tiles=[tile("brain", "nodata", "neutral")]), green_sh, now)["state"] == "grey")
    check("strip: grey when Status raised", home_strip(OSError("x"), green_sh, now)["state"] == "grey")
    check("strip: grey when Status is malformed", home_strip({"at": at, "tiles": "x"}, green_sh, now)["state"] == "grey"
          and home_strip({"at": at, "tiles": []}, green_sh, now)["state"] == "grey" and home_strip(None, green_sh, now)["state"] == "grey")
    check("strip: grey when the share listing is old, missing or raised",
          home_strip(green_st, dict(green_sh, at=old_at), now)["state"] == "grey" and home_strip(green_st, {"at": at, "shares": []}, now)["state"] == "grey"
          and home_strip(green_st, RuntimeError("x"), now)["state"] == "grey")
    check("strip: a stale heartbeat is red, as on the Status page", home_strip(dict(green_st, tiles=[tile("heartbeat", "stale", "red")]), green_sh, now)["state"] == "red")
    check("strip: red outranks unknown, amber outranks unknown, unknown outranks green",
          home_strip(dict(green_st, tiles=[tile("pipes", "live", "red"), tile("brain", "nodata", "neutral")]), green_sh, now)["state"] == "red"
          and home_strip(dict(green_st, tiles=[tile("pipes", "live", "amber"), tile("brain", "stale", "neutral")]), green_sh, now)["state"] == "amber"
          and home_strip(dict(green_st, tiles=[tile("pipes", "live", "green"), tile("brain", "stale", "neutral")]), green_sh, now)["state"] == "grey")
    check("strip: only the explicit neutral colour is green; an unknown or missing colour is grey (r2 F4)",
          strip_state_of(tile("x", "live", "neutral")) == "green" and strip_state_of(tile("x", "live", "weird")) == "grey"
          and strip_state_of(tile("x", "live", None)) == "grey" and strip_state_of(tile("x", "stale", "green")) == "grey")
    check("strip: every Status overall counts; missing or unknown is grey (r2 F3)",
          home_strip(dict(green_st, overall="amber"), green_sh, now)["state"] == "amber"
          and home_strip(dict(green_st, overall="red"), green_sh, now)["state"] == "red"
          and all(home_strip(dict(green_st, overall=v), green_sh, now)["state"] == "grey" for v in (None, "grey", "weird", 3))
          and home_strip(dict(green_st, overall="green"), green_sh, now)["state"] == "green")
    check("strip: a malformed tile or share row is grey, never a crash (r2 F9)",
          home_strip(dict(green_st, tiles=[None]), green_sh, now)["state"] == "grey"
          and home_strip(dict(green_st, tiles=[tile("pipes", "live", "green"), "x"]), green_sh, now)["state"] == "grey"
          and home_strip(green_st, dict(green_sh, shares=[None]), now)["state"] == "grey" and strip_state_of(None) == "grey")
    check("strip: data names served", "home_strip" in DATA and "shares" in DATA)


    sa, sb = os.path.join(tmp, "share-a"), os.path.join(tmp, "share-b")
    os.makedirs(sa)
    os.makedirs(sb)
    with open(os.path.join(sa, "f.txt"), "w") as f:
        f.write("x")
    p = share_probe(sa, 2.0)


    check("shares: a plain local folder with files at the mount point is red, not green (r2 F2)",
          p["state"] == "red" and not p["listable"]
          and ("not a mount point" in p["detail"] or (not os.path.exists("/sbin/mount") and "mount table not readable" in p["detail"])))
    real_mount = SHARE_IS_MOUNT
    globals()["SHARE_IS_MOUNT"] = lambda path: "" if os.path.isdir(path) else "not a mount point"
    mt = ("//svc@host.example/ShareOne on /mnt/ShareOne (smbfs, nodev, nosuid, mounted by u)\n"
          "/dev/disk7s2 on /mnt/ShareTwo (apfs, local, nodev, nosuid, journaled)\n"
          "//svc@host.example/Other on /mnt/Wrong (smbfs, nodev)\n")
    check("shares: only the expected SMB share at the path counts as mounted (r3 F12)",
          mount_identity(mt, "/mnt/ShareOne") == "" and mount_identity(mt, "/mnt/ShareOne/") == ""
          and "apfs" in mount_identity(mt, "/mnt/ShareTwo") and "not Wrong" in mount_identity(mt, "/mnt/Wrong")
          and "not a mount point" in mount_identity(mt, "/mnt/Share") and "not a mount point" in mount_identity(mt, "/mnt/Gone"))
    mt2 = "//u@wrong.example/ShareOne on /mnt/ShareOne (smbfs, nodev)\n"
    check("shares: the share must come from the expected server (r4 F19)",
          mount_identity(mt, "/mnt/ShareOne", "host.example") == "" and "another server (wrong.example)" in
          mount_identity(mt2, "/mnt/ShareOne", "host.example") and mount_identity(mt2, "/mnt/ShareOne") == ""
          and mount_identity("//HOST.EXAMPLE/ShareOne on /mnt/ShareOne (smbfs)", "/mnt/ShareOne", "host.example") == "")
    p = share_probe(sa, 2.0)
    check("shares: a share that lists is green and listable", p["state"] == "green" and p["listable"] and p["entries"] == 1)
    p = share_probe(sb, 2.0)
    check("shares: an empty share (mount point left behind) is amber, not green", p["state"] == "amber" and p["listable"])
    p = share_probe(os.path.join(tmp, "gone"), 2.0)
    check("shares: a missing share is red and not listable", p["state"] == "red" and not p["listable"] and "not listable" in p["detail"])
    gate = threading.Event()
    real = globals()["_share_list"]

    def hang(path, box):
        gate.wait(10)
        real(path, box)
    globals()["_share_list"] = hang
    try:
        t0 = time.monotonic()
        p1 = share_probe(sa, 0.3)
        took = time.monotonic() - t0
        p2 = share_probe(sa, 0.3)
        took2 = time.monotonic() - t0 - took
    finally:
        globals()["_share_list"] = real
        gate.set()
    check("shares: a hung listing is red within the timeout", p1["state"] == "red" and not p1["listable"] and took < 1.5 and "within" in p1["detail"])
    check("shares: a listing still hung is not started twice and answers at once", p2["state"] == "red" and "earlier listing" in p2["detail"] and took2 < 0.2)
    for _ in range(50):
        if not (_SHARE_INFLIGHT.get(sa) or (None,))[0] or not _SHARE_INFLIGHT[sa][0].is_alive():
            break
        time.sleep(0.02)
    check("shares: the share lists again once the hang clears", share_probe(sa, 2.0)["state"] == "green")
    saved = (CFG["nas"], CFG["db"])
    try:
        CFG["nas"], CFG["db"] = sa, os.path.join(tmp, "gone")
        _CACHE.pop("shares", None)
        sh = d_shares()
        check("shares: tile lists every known share with its own state",
              [r["name"] for r in sh["shares"]] == ["share-a", "gone"] and [r["state"] for r in sh["shares"]] == ["green", "red"]
              and sh["timeout_s"] == SHARE_LIST_TIMEOUT_S)
        _CACHE.pop("hardware", None)
        check("shares: the strip's NAS cell is red when a share does not list", d_hardware()["nas"]["state"] == "red")
        _CACHE.pop("status", None)
        _CACHE.pop("home_strip", None)
        hs = d_home_strip()
        check("strip: red end to end when a share does not list", hs["state"] == "red"
              and any(p["source"] == "Share gone" and p["state"] == "red" for p in hs["problems"]))
        CFG["db"] = sa
        _CACHE.pop("shares", None)
        check("shares: a share named twice is probed once", len(d_shares()["shares"]) == 1)
    finally:
        CFG["nas"], CFG["db"] = saved
        globals()["SHARE_IS_MOUNT"] = real_mount
        for k in ("shares", "hardware", "status", "home_strip"):
            _CACHE.pop(k, None)


    sgate = threading.Event()
    real_status = globals()["d_status"]
    saved_to = STATUS_READ_TIMEOUT_S

    def stuck_status():
        sgate.wait(10)
        return real_status()
    globals()["d_status"], globals()["STATUS_READ_TIMEOUT_S"] = stuck_status, 0.3
    try:
        t0 = time.monotonic()
        b1 = bounded_status()
        t1 = time.monotonic()
        b2 = bounded_status()
        t2 = time.monotonic()
        _CACHE.pop("home_strip", None)
        hs1 = home_strip(b2, {"at": at, "shares": [{"name": "a", "state": "green", "detail": ""}]}, now)
    finally:
        globals()["d_status"], globals()["STATUS_READ_TIMEOUT_S"] = real_status, saved_to
        sgate.set()
    check("strip: a hung Status read answers grey within its timeout and is not started twice (r2 F1)",
          isinstance(b1, TimeoutError) and t1 - t0 < 1.5 and isinstance(b2, TimeoutError) and "still stuck" in str(b2)
          and t2 - t1 < 0.2 and hs1["state"] == "grey")
    for _ in range(100):
        if not _STATUS_INFLIGHT or not _STATUS_INFLIGHT[0][0].is_alive():
            break
        time.sleep(0.02)
    _CACHE.pop("status", None)


    saved_feed = CFG["outage_feed"]
    CFG["outage_feed"] = os.path.join(tmp, "outage", "latest.json")
    os.makedirs(os.path.dirname(CFG["outage_feed"]))

    def rec(doc):
        if doc is not None:
            with open(CFG["outage_feed"], "w") as f:
                f.write(doc if isinstance(doc, str) else json.dumps(doc))
        return {t["id"]: t for t in status_tiles()}["recovery"]
    try:
        t = rec(None)
        check("recovery: a missing feed is No data", t["state"] == "nodata" and t["colour"] == "neutral")
        t = rec({"at": at, "stale_after_s": 900, "ok": True, "needs": {}})
        check("recovery: a fresh ok feed is live green", t["state"] == "live" and t["colour"] == "green")
        t = rec({"at": (now - datetime.timedelta(seconds=120)).isoformat(), "stale_after_s": 60, "ok": True, "needs": {}})
        check("recovery: older than its stale_after_s is Stale, not green", t["state"] == "stale" and t["colour"] == "neutral")
        t = rec({"at": at, "ok": True})
        check("recovery: a feed without stale_after_s is No data", t["state"] == "nodata")
        t = rec("{not json")
        check("recovery: a malformed feed is No data", t["state"] == "nodata")
        t = rec({"at": at, "stale_after_s": 900, "ok": False, "outage_open": {"start": 1}, "needs": {"x": "y"}})
        check("recovery: an open outage is red", t["state"] == "live" and t["colour"] == "red" and t["value"] == 1)
        t = rec({"at": at, "stale_after_s": 900, "ok": False, "needs": {"NAS report": "1 not written"}})
        check("recovery: needs without an open outage are amber", t["colour"] == "amber")
        t = rec({"at": (now + datetime.timedelta(hours=2)).isoformat(), "stale_after_s": 900, "ok": True, "needs": {}})
        check("recovery: a feed dated in the future is No data", t["state"] == "nodata")
        bad = [rec({"at": at, "stale_after_s": 900, "ok": True, "needs": v}) for v in (["unresolved failure"], "x", None)]
        bad.append(rec({"at": at, "stale_after_s": 900, "ok": True}))
        bad.append(rec('{"at": "%s", "stale_after_s": Infinity, "ok": true, "needs": {}}' % at))
        check("recovery: a malformed or missing needs list, or an infinite stale limit, is No data (r2 F6)",
              all(b["state"] == "nodata" and b["colour"] == "neutral" for b in bad))
    finally:
        CFG["outage_feed"] = saved_feed
        _CACHE.pop("status", None)


    global REQUEST_LOG, REQUEST_LOG_LOCK_DIR
    saved_lock_dir, REQUEST_LOG_LOCK_DIR = REQUEST_LOG_LOCK_DIR, os.path.join(tmp, "locks")
    logp = os.path.join(tmp, "logs", "req.log")
    lg = open_request_log(logp, max_bytes=400, backups=2)
    lines = ["%s GET /api/data/x%03d HTTP/1.1 200 -" % ("2026-11-17T00:00:00-05:00", i) for i in range(60)]
    saved_log = REQUEST_LOG
    REQUEST_LOG = lg
    try:
        for ln in lines:
            log_request_line(ln)
    finally:
        REQUEST_LOG = saved_log
        for h in list(lg.handlers):
            lg.removeHandler(h)
            h.close()
    files = sorted(n for n in os.listdir(os.path.dirname(logp)) if not n.endswith(".lock"))
    check("rotation: keeps the live file plus the set number of older files", files == ["req.log", "req.log.1", "req.log.2"])
    check("rotation: every file stays under the size limit", all(os.path.getsize(os.path.join(os.path.dirname(logp), n)) <= 400 for n in files))
    kept = []
    for n in ("req.log.2", "req.log.1", "req.log"):
        kept += read_text(os.path.join(os.path.dirname(logp), n)).splitlines()
    check("rotation: lines are whole, in order and the newest are kept", kept == lines[-len(kept):] and len(kept) >= 15 and kept[-1] == lines[-1])
    check("rotation: log files are owner-only", all((os.stat(os.path.join(os.path.dirname(logp), n)).st_mode & 0o777) == 0o600 for n in files))
    blocker = os.path.join(tmp, "logs", "afile")
    with open(blocker, "w") as f:
        f.write("x")
    check("rotation: a log that cannot be opened falls back to stderr", open_request_log(os.path.join(blocker, "req.log")) is None
          and open_request_log("") is None)
    saved_rl = CFG["request_log"]
    try:
        CFG["request_log"] = None
        check("rotation: one file per site", request_log_path("prod").endswith("/dashboard-requests.log")
              and re.search(r"/dashboard-admin-[0-9a-f]{12}-requests\.log$", request_log_path("admin")))
        check("rotation: two site ids never share a log file (r2 F8)", request_log_path("a_b") != request_log_path("ab")
              and request_log_path("AB") != request_log_path("ab") and request_log_path("a_b") != request_log_path("a.b")
              and request_log_path("a_b") != request_log_path(os.path.basename(request_log_path("a_b"))[10:-13]))
        CFG["request_log"] = ""
        check("rotation: CONUCO_REQUEST_LOG empty means stderr", open_request_log(request_log_path()) is None)
    finally:
        CFG["request_log"] = saved_rl
    check("rotation: the self-test writes request lines to stderr, not a log file", REQUEST_LOG is None)


    lp2 = os.path.join(tmp, "logs2", "req.log")
    os.makedirs(os.path.dirname(lp2))
    with open(lp2, "w") as f:
        f.write("old\n")
    os.chmod(lp2, 0o644)
    lg2 = open_request_log(lp2)
    lg2.info("one")
    mode_ok = (os.stat(lp2).st_mode & 0o777) == 0o600
    os.unlink(lp2)
    lg2.info("two")
    reopened = os.path.exists(lp2) and read_text(lp2).splitlines() == ["two"]
    for h in list(lg2.handlers):
        lg2.removeHandler(h)
        h.close()
    check("rotation: an existing log file is made owner-only (r2 F11)", mode_ok)
    check("rotation: a log file removed under the writer is reopened, the line is not lost (r2 F7)", reopened)
    lp3 = os.path.join(tmp, "logs3", "req.log")
    os.makedirs(os.path.dirname(lp3))
    other = os.open(request_log_lock_path(lp3), os.O_WRONLY | os.O_CREAT, 0o600)
    fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
    try:
        check("rotation: a log file another writer holds is refused; lines go to stderr (r2 F8)", open_request_log(lp3) is None)
    finally:
        os.close(other)
    fifo = os.path.join(tmp, "logs3", "pipe.log")
    os.mkfifo(fifo)
    t0 = time.monotonic()
    check("rotation: a FIFO at the log path falls back to stderr at once, never hangs (r3 F15)",
          open_request_log(fifo) is None and time.monotonic() - t0 < 2)
    lp4 = os.path.join(tmp, "logs3", "link.log")
    os.symlink(os.path.join(tmp, "logs3", "target.log"), lp4)
    gone = open_request_log(lp4) is None
    probe = os.open(request_log_lock_path(lp4), os.O_WRONLY)
    try:
        fcntl.flock(probe, fcntl.LOCK_EX | fcntl.LOCK_NB)
        freed = os.path.abspath(lp4) not in _REQUEST_LOG_LOCKS
    except OSError:
        freed = False
    finally:
        os.close(probe)
    check("rotation: a lock taken for a log that failed to open is released (r3 F18)", gone and freed)
    lp5 = os.path.join(tmp, "logs5", "req.log")
    os.makedirs(os.path.dirname(lp5))
    lg5 = open_request_log(lp5)
    lg5.info("first")
    h5 = lg5.handlers[0]
    real_write, fired = h5.stream.write, []

    def write_then_unlink(text):
        n = real_write(text)
        if not fired:
            fired.append(1)
            h5.stream.flush()
            os.unlink(lp5)
        return n
    h5.stream.write = write_then_unlink
    lg5.info("second")
    lg5.info("third")
    lines5 = read_text(lp5).splitlines()
    for h in list(lg5.handlers):
        lg5.removeHandler(h)
        h.close()
    check("rotation: a line written as the file is removed is written again to the new file (r3 F16)", lines5 == ["second", "third"])
    lp6 = os.path.join(tmp, "logs6", "req.log")
    os.makedirs(os.path.dirname(lp6))
    lg6 = open_request_log(lp6)
    lg6.info("before")
    os.unlink(request_log_lock_path(lp6))
    stolen = os.open(request_log_lock_path(lp6), os.O_WRONLY | os.O_CREAT, 0o600)
    fcntl.flock(stolen, fcntl.LOCK_EX | fcntl.LOCK_NB)
    real_err = sys.stderr
    sys.stderr = io.StringIO()
    try:
        lg6.info("after")
        to_err = sys.stderr.getvalue()
    finally:
        sys.stderr = real_err
        os.close(stolen)
        for h in list(lg6.handlers):
            lg6.removeHandler(h)
            h.close()
    check("rotation: a writer whose lock file was replaced sends lines to stderr, not the shared file (r4 F20)",
          read_text(lp6).splitlines() == ["before"] and "after" in to_err)
    check("rotation: writer locks live outside the log folder, one per log path (r5, Dash A)",
          not [n for d in ("logs", "logs2", "logs5", "logs6") for n in os.listdir(os.path.join(tmp, d)) if n.endswith(".lock")]
          and os.path.dirname(request_log_lock_path(lp6)) == REQUEST_LOG_LOCK_DIR
          and request_log_lock_path(lp6) != request_log_lock_path(lp5))
    open_dir = os.path.join(tmp, "locks-open")
    os.makedirs(open_dir)
    os.chmod(open_dir, 0o777)
    elsewhere = os.path.join(tmp, "elsewhere")
    os.makedirs(elsewhere)
    link_dir = os.path.join(tmp, "locks-link")
    os.symlink(elsewhere, link_dir)
    REQUEST_LOG_LOCK_DIR = open_dir
    opened = open_request_log(os.path.join(tmp, "logs7", "req.log"))
    made_private = opened is not None and (os.stat(open_dir).st_mode & 0o777) == 0o700
    if opened is not None:
        for h in list(opened.handlers):
            opened.removeHandler(h)
            h.close()
    REQUEST_LOG_LOCK_DIR = link_dir
    check("rotation: the lock folder is made owner-only, and a linked lock folder is refused to stderr (r5 F22)",
          made_private and open_request_log(os.path.join(tmp, "logs8", "req.log")) is None and not os.listdir(elsewhere))
    REQUEST_LOG_LOCK_DIR = saved_lock_dir


def adopter_http_self_test(check):
    pass
    import http.client
    global EDITION, FARM_CARDS_FIXTURE
    old_home, edition_real, EDITION = os.environ.get("CONUCO_HOME"), EDITION, "tester"
    fixture_real, FARM_CARDS_FIXTURE = FARM_CARDS_FIXTURE, False
    tmp = tempfile.mkdtemp(prefix="conuco-adhttp-")
    os.environ["CONUCO_HOME"] = tmp
    core_real = CFG["core"]
    CFG["core"] = os.path.join(tmp, "core")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def req(method, path, body=None):
        h = {"Host": "127.0.0.1:%d" % port}
        if body is not None:
            h.update({"Content-Type": "application/json", "X-Conuco": "1"})
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
        c.request(method, path, body=None if body is None else json.dumps(body), headers=h)
        r = c.getresponse()
        try:
            return r.status, json.loads(r.read() or b"{}")
        except ValueError:
            return r.status, {}
    try:
        a = _adopter()
        sample = os.path.join(HERE, "examples", "agents", "hello")
        check("adopter: the sample agent ships with the package", os.path.isfile(os.path.join(sample, "agent.json")))
        shutil.copytree(sample, os.path.join(tmp, "agents", "hello"))
        feeds = {n: req("GET", "/api/data/" + n) for n in AD_FEEDS}
        check("adopter: every feed answers", all(st == 200 and j.get("ok") for st, j in feeds.values()))
        st, j = req("POST", "/api/ad/run", {"agent": "hello"})
        check("adopter: Run now refuses an agent that is off", st == 400 and "turned off" in j.get("error", ""))
        st, j = req("POST", "/api/ad/agent", {"id": "hello", "enabled": True, "may": ["write files"]})
        st2, j2 = req("POST", "/api/ad/run", {"agent": "hello"})
        for _ in range(200):
            rr = a.runs("hello")
            if rr and rr[0]["status"] != "running":
                break
            time.sleep(0.05)
        rr = a.runs("hello")
        check("adopter: the sample agent runs and writes an approval, a lesson and activity", st == 200 and st2 == 200
              and rr and rr[0]["status"] == "ok" and a.approvals()["waiting_count"] == 1
              and a.lessons()["counts"]["proposed"] == 1 and any(e["kind"] == "agent" for e in a.activity()["events"]))
        q = a.approvals()["waiting"][0]
        st, j = req("POST", "/api/ad/approve", {"agent": q["agent"], "id": q["id"], "rev": q.get("rev", ""), "decision": "approved"})
        check("adopter: Approve over HTTP records who decided", st == 200 and a.approvals()["decided"][0]["by"] == "local")
        st, j = req("GET", "/api/data/ad_home")
        h = j.get("data") or {}
        check("adopter: Home counts agents, runs, approvals and backups", h.get("agents", {}).get("on") == 1
              and h.get("runs_24h", {}).get("total") == 1 and h.get("approvals", {}).get("waiting") == 0
              and h.get("backup") is None and h.get("version") == VERSION)
        st, j = req("POST", "/api/ad/kill", {"active": True})
        st2, j2 = req("POST", "/api/ad/run", {"agent": "hello"})
        req("POST", "/api/ad/kill", {"active": False})
        check("adopter: the kill switch over HTTP stops new runs", st == 200 and st2 == 400 and "kill switch" in j2.get("error", ""))
        st, j = req("POST", "/api/ad/model", {"id": "cloud", "kind": "openai", "url": "https://api.example.test",
                                              "keyref": "sk-" + secrets.token_hex(10)})
        check("adopter: a pasted key is refused over HTTP", st == 400 and "reference" in j.get("error", ""))
        st, j = req("POST", "/api/guardrails/save", {"preset": "high"})
        g = a.read_json(os.path.join(tmp, "guardrails.json"), {}) or {}
        check("adopter: saved guardrails are written where agents read them", st == 200 and g.get("preset") == "high"
              and g.get("effective", {}).get("local_model_only") is True)
        st, j = req("POST", "/api/ad/backup", {})
        check("adopter: a backup is made from Settings", st == 200 and j.get("saved"))
        st, j = req("GET", "/api/data/menu")
        tabs = [t["id"] for g in j["data"]["menu"] for t in g["tabs"]]
        st, j2 = req("GET", "/api/data/ad_help")
        check("adopter: Help carries the agent contract", st == 200 and "CONUCO_KILL" in j2["data"]["contract"])
        st, j2 = req("POST", "/api/ad/onboarding", {"action": "finish"})
        check("adopter: finishing the setup guide over HTTP", st == 200 and a.onboarding()["done"] is True)
        starter = os.path.isfile(os.path.join(HERE, "layouts", "starter.json"))
        check("adopter: the Prod layout (Home, Workbench, Health, Library) plus Settings, unpicked widgets' tabs hidden",
              not starter or [g["id"] for g in j["data"]["menu"]] == ["home", "workbench", "health", "library", "settings"]
              and {"backlog", "active", "done", "brain", "research", "runbook", "branding", "status", "releases", "farm", "widgets"} <= set(tabs)
              and not {"upscaler", "console", "infra", "sites", "onboarding", "bridge", "accounts", "setup"} & set(tabs))
        st, j2 = req("POST", "/api/ad/picks", {"picks": {"upscaler": True, "infra": True}})
        st3, j3 = req("GET", "/api/data/menu")
        tabs2 = [t["id"] for g in j3["data"]["menu"] for t in g["tabs"]]
        st4, j4 = req("GET", "/api/widgets")
        needs = {w["id"]: w.get("needs") for w in j4["data"]}
        wl = {w["id"]: w for w in j4["data"]}
        st5, j5 = req("POST", "/api/ad/picks", {"picks": {}})
        check("adopter: the setup guide refreshes with the widget list, and an empty save says so in plain words",
              "ad_picks" in (wl.get("ad-welcome") or {}).get("data", []) and st5 == 400
              and "{" not in str(j5.get("error")) and "Reload" in str(j5.get("error")))
        check("adopter: picking widgets adds their tabs; a Lab widget ships and says what it needs",
              st == 200 and not starter or st == 200 and {"upscaler", "infra"} <= set(tabs2) and "console" not in tabs2 and "admin site" in (needs.get("infra-status") or "")
              and "brain-board" in needs and "handoffs" in needs)
        st, j2 = req("POST", "/api/ad/upscale", {"prompt": "plan my week"})
        check("adopter: the upscaler asks for a model before it runs", st == 400 and "Settings, Models" in j2.get("error", ""))
        st, j2 = req("POST", "/api/ad/work", {"title": "Check the backups", "status": "backlog"})
        st3, j3 = req("GET", "/api/data/cards")
        cid = (j3.get("data") or {}).get("cards", [{}])[0].get("ID", "")
        st4, j4 = req("GET", "/api/card/" + cid)
        check("adopter: a work item lands on Backlog as a card and opens", st == 200 and st3 == 200
              and j3["data"]["cards"][0]["Status"] == "Ready" and st4 == 200 and j4["data"]["props"]["Task"] == "Check the backups")
        st, j2 = req("POST", "/api/ad/work", {"id": j2.get("id"), "status": "done"})
        check("adopter: moving a work item to Done", st == 200 and a.work_view()["lanes"]["done"] == 1)
        st, j2 = req("POST", "/api/bugreport/build", {"note": "test"})
        if BUG_REPO or os.environ.get("CONUCO_BUG_REPO"):
            check("adopter: a bug report offers the GitHub New issue form", st == 200
                  and j2["data"].get("issue_new", "").startswith("https://github.com/") and j2["data"]["issue_new"].endswith("/issues/new"))
        else:
            check("adopter: with no bug repo the report offers no issue link", st == 200 and "issue_new" not in j2["data"])
        st, j2 = req("GET", "/api/data/ad_usage")
        check("adopter: Runs and usage counts the runs", st == 200 and j2["data"]["total"]["runs"] >= 1)
        bad = [n for n in ("cards", "ad_docs", "ad_runbook", "ad_work", "ad_usage", "branding")
               if not req("GET", "/api/data/" + n)[1].get("ok")]
        check("adopter: the Prod pages brought back answer without the Lab: %s" % (bad or "all"), not bad)
        st, j2 = req("GET", "/api/data/ad_health")
        check("adopter: Health answers over HTTP with the sample agent and the system checks", st == 200
              and any(i["kind"] == "agent" for i in j2["data"]["items"]) and any(i["id"] == "disk" for i in j2["data"]["items"]))
        st, j2 = req("GET", "/api/data/core_intake")
        check("adopter: the customer intake form opens in the adopter edition", st == 200 and j2.get("ok") and j2["data"]["customer"])

        check("adopter: the intake asks which AI tools the adopter uses, with any other tool by name",
              "ai_other" in json.dumps(j2["data"]))
        bmod = _bridge()
        check("adopter: the AI bridge assumes no AI app (no send target until the adopter picks one)",
              bmod.NEUTRAL is True and bmod.send_target(bmod.default_config()) is None)
        named = []
        start = {w for pk in _adopter().PICKS if pk[4] for w in pk[3]}
        start |= {w for w in os.listdir(os.path.join(HERE, "widgets")) if w.startswith("ad-")}
        for wid in sorted(start):
                for fn in ("widget.js", "widget.json"):
                    fp = os.path.join(HERE, "widgets", wid, fn)

                    txt = re.sub(r'"owner": "[^"]*"', "", open(fp, encoding="utf-8").read()) if os.path.isfile(fp) else ""
                    if re.search(r"\bClaude\b", txt):
                        named.append(wid + "/" + fn)
        check("adopter: no widget an adopter starts with names an orchestrator AI (%s)" % (", ".join(named) or "none"), not named)
        if _edition() == "tester":
            check("adopter: stock quotes stay off unless CONUCO_QUOTES=1", CFG["quotes"] is (os.environ.get("CONUCO_QUOTES") == "1"))
        rb = open(os.path.join(HERE, "widgets", "report-bug", "widget.js"), encoding="utf-8").read()
        check("adopter: Report a bug copies exactly the previewed scrubbed report and the issue link carries no report",
              rb.count("[data-f=note]") == 1 and "writeText(text)" in rb and "&body=" not in rb and "&title=" not in rb)
    finally:
        srv.shutdown()
        EDITION = edition_real
        FARM_CARDS_FIXTURE = fixture_real
        CFG["core"] = core_real
        if old_home is None:
            os.environ.pop("CONUCO_HOME", None)
        else:
            os.environ["CONUCO_HOME"] = old_home
        shutil.rmtree(tmp, ignore_errors=True)


def auth_self_test(check):
    pass
    import http.client
    global GATE
    tmp = tempfile.mkdtemp(prefix="conuco-auth-")
    clock = [1000.0]
    store = _auth.Store(os.path.join(tmp, "acct", "accounts.json"))
    local = {"yes": True}
    GATE = _auth.Gate(store, _auth.Sessions(clock=lambda: clock[0]), lambda ip: local["yes"])
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    pw = {k: "t-" + secrets.token_urlsafe(12) for k in ("boss", "eve", "vic", "ada", "x2", "vic2", "nobody", "wrong")}
    pw["short"] = secrets.token_hex(2)
    pw["named"] = "boss-" + secrets.token_hex(8)

    def req(method, path, body=None, cookie=None, extra=None):
        h = {"Host": "127.0.0.1:%d" % port}
        if body is not None:
            h.update({"Content-Type": "application/json", "X-Conuco": "1"})
        if cookie:
            h["Cookie"] = cookie
        h.update(extra or {})
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
        c.request(method, path, body=None if body is None else json.dumps(body), headers=h)
        r = c.getresponse()
        data = r.read()
        ck = (r.getheader("Set-Cookie") or "").split(";", 1)[0]
        try:
            j = json.loads(data or b"{}")
        except ValueError:
            j = {}
        return r.status, j, ck, r.getheader("Location"), data
    try:
        st, j, _, loc, _ = req("GET", "/")
        check("auth: a page without a session goes to /login", st == 303 and loc == "/login")
        st, j, _, _, _ = req("GET", "/api/data/menu")
        check("auth: data without a session is 401", st == 401 and j.get("login") == "/login")
        st, _, _, _, body = req("GET", "/login")
        check("auth: the sign-in page is open", st == 200 and b"login.js" in body)
        st, j, _, _, _ = req("GET", "/healthz")
        check("auth: /healthz stays open and says sign-in is on", st == 200 and j.get("sign_in") is True)
        st, j, _, _, _ = req("GET", "/api/auth/state")
        check("auth: state says setup is needed on a new box", st == 200 and j.get("setup_needed") is True)
        st, j, _, _, _ = req("POST", "/api/auth/setup", {"name": "boss", "password": pw["short"]})
        check("auth: setup refuses a short password", st == 400 and "12" in j.get("error", ""))
        st, j, _, _, _ = req("POST", "/api/auth/setup", {"name": "boss", "password": pw["named"]})
        check("auth: setup refuses a password holding the name", st == 400)
        local["yes"] = False
        st, j, _, _, _ = req("POST", "/api/auth/setup", {"name": "boss", "password": pw["boss"]})
        check("auth: the first account is set up only on this machine", st == 403 and store.empty())
        local["yes"] = True
        st, j, _, _, _ = req("POST", "/api/auth/setup", {"name": "boss", "password": pw["boss"]},
                             extra={"X-Conuco": ""})
        check("auth: setup needs the X-Conuco header (no cross-site form)", st == 403 and store.empty())
        st, j, ck, _, _ = req("POST", "/api/auth/setup", {"name": "Boss", "password": pw["boss"]})
        check("auth: setup makes the owner and signs in", st == 200 and j.get("role") == "owner" and ck.startswith("conuco_session="))
        raw = open(store.path).read()
        check("auth: the file holds a salted hash, never the password",
              "correct horse" not in raw and "pbkdf2_sha256$" in raw and (os.stat(store.path).st_mode & 0o777) == 0o600
              and (os.stat(os.path.dirname(store.path)).st_mode & 0o777) == 0o700)
        st, j, _, _, _ = req("POST", "/api/auth/setup", {"name": "eve", "password": pw["eve"]})
        check("auth: setup is refused once an account exists", st == 409)
        owner = ck
        st, j, _, _, _ = req("GET", "/api/data/menu", cookie=owner)
        check("auth: a signed-in owner reads data", st == 200 and j.get("ok"))
        st, j, _, _, _ = req("POST", "/api/auth/accounts", {"action": "add", "name": "vic", "password": pw["vic"], "role": "viewer"}, cookie=owner)
        st2, j2, _, _, _ = req("POST", "/api/auth/accounts", {"action": "add", "name": "ada", "password": pw["ada"], "role": "admin"}, cookie=owner)
        check("auth: an owner adds a viewer and an admin", st == 200 and st2 == 200 and len(j2["data"]["accounts"]) == 3)
        st, j, _, _, _ = req("GET", "/api/auth/accounts", cookie=owner)
        check("auth: the accounts list never carries hashes", st == 200 and "hash" not in json.dumps(j))
        st, j, vck, _, _ = req("POST", "/api/auth/login", {"name": "vic", "password": pw["vic"]})
        check("auth: a viewer signs in", st == 200 and j.get("role") == "viewer" and vck)
        st, j, _, _, _ = req("GET", "/api/data/menu", cookie=vck)
        check("auth: a viewer reads", st == 200)
        st, j, _, _, _ = req("POST", "/api/guardrails/save", {"preset": "low"}, cookie=vck)
        check("auth: a viewer's write is refused by the server", st == 403 and "viewer" in j.get("error", ""))
        st, j, _, _, _ = req("POST", "/api/bugreport/build", {"note": "viewer"}, cookie=vck)
        check("auth: a viewer may build a bug report (it saves nothing)", st == 200 and j.get("ok"))
        st, j, _, _, _ = req("GET", "/api/auth/accounts", cookie=vck)
        check("auth: only an owner manages accounts", st == 403)
        st, j, ack, _, _ = req("POST", "/api/auth/login", {"name": "ada", "password": pw["ada"]})
        st, j, _, _, _ = req("POST", "/api/auth/accounts", {"action": "add", "name": "x2", "password": pw["x2"], "role": "owner"}, cookie=ack)
        check("auth: an admin cannot add accounts", st == 403)
        st, j, _, _, _ = req("POST", "/api/auth/accounts", {"action": "remove", "name": "boss"}, cookie=owner)
        check("auth: an owner cannot remove the account in use", st == 400)
        st, j, _, _, _ = req("POST", "/api/auth/accounts", {"action": "password", "name": "vic", "password": pw["vic2"]}, cookie=owner)
        st2, _, _, _, _ = req("GET", "/api/data/menu", cookie=vck)
        check("auth: a password reset signs that account out", st == 200 and st2 == 401)
        fails = [req("POST", "/api/auth/login", {"name": "ada", "password": pw["wrong"] + str(i)})[0] for i in range(5)]
        st, j, _, _, _ = req("POST", "/api/auth/login", {"name": "ada", "password": pw["ada"]})
        check("auth: 5 wrong passwords lock the name for 15 minutes", fails == [401] * 5 and st == 429)
        clock[0] += _auth.LOCK_S + 1
        st, j, _, _, _ = req("POST", "/api/auth/login", {"name": "ada", "password": pw["ada"]})
        check("auth: the lock ends after 15 minutes", st == 200)
        st, j, _, _, _ = req("POST", "/api/auth/login", {"name": "nobody", "password": pw["nobody"]})
        check("auth: an unknown name gets the same answer as a wrong password", st == 401 and j.get("error") == "wrong name or password")
        clock[0] += _auth.SESSION_IDLE_S + 1
        st, j, _, _, _ = req("GET", "/api/data/menu", cookie=owner)
        check("auth: a session idle for 2 hours ends", st == 401)
        st, j, ock, _, _ = req("POST", "/api/auth/login", {"name": "boss", "password": pw["boss"]})
        st, j, _, _, _ = req("POST", "/api/auth/logout", {}, cookie=ock)
        st2, _, _, _, _ = req("GET", "/api/data/menu", cookie=ock)
        check("auth: sign-out ends the session", st == 200 and st2 == 401)
        st, j, _, _, _ = req("GET", "/api/data/menu", cookie="conuco_session=" + "A" * 43)
        check("auth: a made-up session token is refused", st == 401)

        pw["boss2"] = "t-" + secrets.token_urlsafe(12)
        st, j, c1, _, _ = req("POST", "/api/auth/login", {"name": "boss", "password": pw["boss"]})
        st, j, c2, _, _ = req("POST", "/api/auth/login", {"name": "boss", "password": pw["boss"]})
        st, j, _, _, _ = req("POST", "/api/auth/password", {"current": pw["wrong"], "password": pw["boss2"]}, cookie=c1)
        check("auth: a password change needs the current password", st == 400 and "current" in j.get("error", ""))
        st, j, c3, _, _ = req("POST", "/api/auth/password", {"current": pw["boss"], "password": pw["boss2"]}, cookie=c1)
        st2, _, _, _, _ = req("GET", "/api/data/menu", cookie=c2)
        st3, _, _, _, _ = req("GET", "/api/data/menu", cookie=c3)
        st4, _, _, _, _ = req("POST", "/api/auth/login", {"name": "boss", "password": pw["boss2"]})
        check("auth: a password change keeps this session and signs the others out", st == 200 and st2 == 401
              and st3 == 200 and st4 == 200)
        st, j, c4, _, _ = req("POST", "/api/auth/login", {"name": "boss", "password": pw["boss2"]})
        st, j, _, _, _ = req("POST", "/api/auth/signout-all", {}, cookie=c3)
        st2, _, _, _, _ = req("GET", "/api/data/menu", cookie=c3)
        st3, _, _, _, _ = req("GET", "/api/data/menu", cookie=c4)
        check("auth: sign out everywhere ends every session of the account", st == 200 and st2 == 401 and st3 == 401)
        GATE.single = True
        st, j, c5, _, _ = req("POST", "/api/auth/login", {"name": "boss", "password": pw["boss2"]})
        st, j, _, _, _ = req("POST", "/api/auth/accounts", {"action": "add", "name": "zed", "password": pw["x2"], "role": "admin"}, cookie=c5)
        st2, j2, _, _, _ = req("GET", "/api/auth/me", cookie=c5)
        check("auth: the adopter edition keeps one admin account", st == 400 and "one admin" in j.get("error", "")
              and st2 == 200 and j2["data"]["single"] is True and j2["data"]["name"] == "boss")
        GATE.single = False
        check("auth: password hashes verify and reject",
              _auth.verify_password("pw", _auth.hash_password("pw", iterations=1000))
              and not _auth.verify_password("pX", _auth.hash_password("pw", iterations=1000))
              and not _auth.verify_password("pw", "garbage"))
        os.environ["CONUCO_AUTH"] = "0"
        off = _auth.enabled("tester")
        os.environ["CONUCO_AUTH"] = "1"
        on = _auth.enabled("owner")
        os.environ.pop("CONUCO_AUTH")
        check("auth: on for the tester edition, off for the owner's, CONUCO_AUTH decides when set",
              _auth.enabled("tester") and not _auth.enabled("owner") and not off and on)
        link = os.path.join(tmp, "link.json")
        os.symlink(store.path, link)
        try:
            _auth.Store(link).accounts()
            refused = False
        except PermissionError:
            refused = True
        check("auth: an accounts file that is a link is refused", refused)
    finally:
        srv.shutdown()
        GATE = None
        shutil.rmtree(tmp, ignore_errors=True)


def bug_self_test(check):
    pass


    r = random.Random()
    word = "u" + secrets.token_hex(3)
    ip_a = "10.%d.%d.%d" % (r.randrange(1, 255), r.randrange(1, 255), r.randrange(1, 255))
    ip_b = "192.168.%d.%d" % (r.randrange(1, 255), r.randrange(1, 255))
    host = "box-" + secrets.token_hex(2) + ".local"
    tok = "ghp_" + "".join(r.choice("ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(24))
    userinfo = "user:" + secrets.token_hex(4) + "@"
    mac = ":".join("%02x" % r.randrange(256) for _ in range(6))
    pw = secrets.token_hex(6)
    sample = " ".join(["mail a.person@example.org from", ip_a, "and", ip_b, "via 127.0.0.1 at /home/%s/x" % word,
                       "and /Users/%s/y host" % word, host, "token=" + pw[:8], tok,
                       "https://" + userinfo + "git.example.com/r mac", mac, "password: " + pw])
    out = _bugreport.scrub(sample, [word])
    check("bug report: scrub removes mail, private addresses, user folders, hosts, tokens and passwords",
          all(x not in out for x in ("a.person@", ip_a, ip_b, word, host, pw[:8], tok[:8], userinfo, mac, pw))
          and "127.0.0.1" in out)
    check("bug report: version check says behind, current or unknown",
          _bugreport.version_check("1.39.0", "1.40.0")["state"] == "behind"
          and _bugreport.version_check("1.40.0", "1.40.0")["state"] == "current"
          and _bugreport.version_check("1.40.0", None)["state"] == "unknown")
    tmp = tempfile.mkdtemp(prefix="conuco-bug-")
    try:
        log = os.path.join(tmp, "err.log")
        with open(log, "w") as f:
            f.write("ok line\nERROR reading /home/%s/data from %s\n" % (word, ip_a))
        b = _bugreport.build({"version": "1.39.0", "edition": "tester", "site": "prod", "commit": "abc"},
                             {"menu": "ok", "jobs": "OSError"}, log, "it broke at a.person@example.org", "1.40.0")
        txt = _bugreport.as_text(b)
        check("bug report: the bundle carries version, failed feeds and error lines, scrubbed, and is never sent",
              b["version_check"]["state"] == "behind" and b["feeds"]["jobs"] == "OSError" and len(b["log"]) == 1
              and ip_a not in txt and "a.person@" not in txt and "never" in b["sent"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    r = bug_report({"note": "test"})
    check("bug report: the route's builder answers with this dashboard's version", r["dashboard"]["version"] == VERSION)


def self_test():
    import http.client
    global SITE, OVERLAY, LOCAL_MODELS, GATE, EDITION, FARM_CARDS_FIXTURE
    results = []
    FARM_CARDS_FIXTURE = True
    gate_real, GATE = GATE, None
    up_layout = "starter" if EDITION == "tester" else "owner"
    models_real, LOCAL_MODELS = LOCAL_MODELS, True
    feeds_real = dict(DATA)
    DATA.update(_LOCAL_MODEL_FEEDS)
    site_real = SITE
    SITE = _sites().by_id(_sites().load())["dev"]

    def check(name, cond):
        results.append((name, bool(cond)))


    check("jobs: a KeepAlive service up 5 minutes or more after an exit 1 is ok with a note",
          job_outcome("com.conuco.pos-demo", "1", "58469", True, uptime=lambda p: 75000)
          == ("ok", "running; restarted after exit 1"))
    check("jobs: a KeepAlive service up under 5 minutes (may be crash-looping) stays failed",
          job_outcome("com.conuco.pos-demo", "1", "58469", True, uptime=lambda p: 12)[0] == "failed")
    check("jobs: a KeepAlive service whose uptime cannot be read stays failed",
          job_outcome("com.conuco.pos-demo", "1", "58469", True, uptime=lambda p: None)[0] == "failed")
    check("jobs: ps etime parses for this process", proc_uptime_s(os.getpid()) is not None)
    check("jobs: a KeepAlive service with exit 1 and no pid is failed",
          job_outcome("com.conuco.pos-demo", "1", None, True)[0] == "failed")
    check("jobs: a scheduled job with a pid and exit 1 is still failed",
          job_outcome("com.conuco.card-pipeline", "1", "33894", False)[0] == "failed")
    check("jobs: guardrail-batch exit 1 is below the bar, exit 2 is failed",
          job_outcome("com.conuco.guardrail-batch", "1")[0] == "below_bar"
          and job_outcome("com.conuco.guardrail-batch", "2")[0] == "failed")
    check("jobs: exit 0 is ok", job_outcome("com.conuco.card-pipeline", "0") == ("ok", ""))

    tmp = tempfile.mkdtemp(prefix="conuco-dash-")
    try:
        for d in ("board/approvals", "board/export/cards", "board/deploy", "journal"):
            os.makedirs(os.path.join(tmp, d))
        with open(os.path.join(tmp, "board/approvals/QUEUE.md"), "w") as f:
            f.write(SAMPLE_QUEUE)
        with open(os.path.join(tmp, "board/FREEZE.json"), "w") as f:
            json.dump({"active": True, "set_by": "Owner"}, f)
        with open(os.path.join(tmp, "board/REGISTER.md"), "w") as f:
            f.write("| R-1 | Owner | Owner | OPEN | do a thing | TKT-12 | 11-05 |\n| R-2 | home server | Claude | IN PROGRESS | build | TKT-13 | 11-05 |\n")
        with open(os.path.join(tmp, "board/export/last_run.json"), "w") as f:
            json.dump({"card_count": 2, "exported_at": "2026-11-05T00:10:05Z", "partial": False}, f)
        recent = datetime.datetime.now(datetime.timezone.utc).isoformat()
        for cid, lane, ver in (("TKT-12", "System", "PASS"), ("TKT-13", "Garden", "FAIL")):
            with open(os.path.join(tmp, "board/export/cards/%s.json" % cid), "w") as f:
                json.dump({"page_id": "40e6805e-df4e-8134-bce1-c5ef0168741" + cid[-1],
                           "properties": {"ID": cid, "Lane": lane, "Verification result": ver, "Updated": recent,
                                          "Producer": "Scout", "Task": "t"}}, f)
        with open(os.path.join(tmp, "board/deploy/STATUS-MINI.md"), "w") as f:
            f.write("status")
        CFG["nas"] = tmp
        CFG["db"] = tmp
        CFG["agents"] = os.path.join(tmp, "agents")
        os.makedirs(CFG["agents"])
        CFG["site_dir"] = os.path.join(tmp, "site")
        CFG["core"] = os.path.join(tmp, "core")
        CFG["brand"] = os.path.join(tmp, "brand.json")
        CFG["kill"] = os.path.join(tmp, "runner", "KILL.json")
        if HAS_INTAKE:
            si = _site_mod()
            si_real_sys, si_real_check = si.SYS, si.run_check
            si.SYS = si.FakeSystem()
            si.run_check = lambda c: ("pass", "fake")
        _CACHE.clear()
        class _Probe(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_HEAD(self):
                self.send_response(503 if self.path == "/down" else (302 if self.path == "/login" else 200))
                self.end_headers()
        ps = ThreadingHTTPServer(("127.0.0.1", 0), _Probe)
        threading.Thread(target=ps.serve_forever, daemon=True).start()
        pb = "http://127.0.0.1:%d" % ps.server_address[1]
        check("launcher probe: an answer is reachable", launch_probe(pb + "/") == ("green", "reachable"))
        check("launcher probe: a sign-in redirect is reachable", launch_probe(pb + "/login") == ("green", "reachable"))
        check("launcher probe: a 5xx is down", launch_probe(pb + "/down") == ("red", "down (HTTP 503)"))
        ps.shutdown()
        ps.server_close()
        check("launcher probe: a closed port is not reachable", launch_probe(pb + "/")[0] == "red")
        check("launcher: every probed app is a url tile and every app path is an app tile",
              all(LAUNCH[k][0] == "url" for k in PROBE) and all(LAUNCH[k][0] == "app" for k in APP_PATH))
        check("launcher: keycloak and tailscale are listed", "keycloak" in LAUNCH and "tailscale" in LAUNCH)
        nq = parse_queue(SAMPLE_QUEUE_NEW)
        nd = {i["id"]: i for i in nq}
        check("new format: one item per number", [i["id"] for i in nq] == ["A4", "A5", "A6", "A7"])
        check("new format: State line waits on Owner", nd["A4"]["needs_owner"] and nd["A4"]["notes"] == 1)
        check("new format: first title kept, newest ask appended", nd["A4"]["title"] == "New format ask for TKT-14 | WAITING ON OWNER (A4-N1).")
        f1 = parse_queue("## A8 (2026-11-10) Old ask\n- State: CLOSED. Previously WAITING ON OWNER.\n")
        check("review F1: a closed State that mentions waiting does not wait", not f1[0]["needs_owner"])
        f1b = parse_queue("## A8 (2026-11-10) Ask\n- State: A8-N2: WAITING ON OWNER (pick one).\n")
        check("review F1: a note-id prefix before the waiting token still waits", f1b[0]["needs_owner"])
        f2 = parse_queue("## A9 (2026-11-10) Ask\n- State: WAITING ON OWNER (x).\n\n## A9 NOTE (2026-11-11) CLOSED follow-up\ntext\n")
        check("review F2: a NOTE with no State line does not change the answer", f2[0]["needs_owner"])
        f3 = parse_queue("## A10 (2026-11-10) Ask\n- State: WAITING ON OWNER (x).\n\n## A10 NOTE (2026-11-11) More\n- State: WAITING ON OWNER (y).\n"
                         "- 2026-11-11 09:00 ET Owner words (home server dashboard, APPROVE): \"ok\"\n" + "pad " * 1200 + "\n")
        check("review F3: a decision line survives a long newest section", bool(DASH_RE.findall(f3[0]["_dash_src"])))
        check("new format: APPROVED header does not wait", not nd["A5"]["needs_owner"])
        check("new format: a later note closes the ask", not nd["A6"]["needs_owner"])
        check("new format: OPEN state with work left does not wait", not nd["A7"]["needs_owner"])
        ins = insert_in_section(SAMPLE_QUEUE_NEW, "A4", "- X")
        check("new format: decision lands in the newest section", ins.split("## A4 NOTE")[1].split("## A6 NOTE")[0].rstrip().endswith("- X"))
        items = {i["id"]: i for i in d_queue()}
        check("queue parses 3 items", len(items) == 3)
        check("A2 needs Owner", items["A2"]["needs_owner"])
        check("A1 and A3 do not", not items["A1"]["needs_owner"] and not items["A3"]["needs_owner"])
        check("A2 card and sha", items["A2"]["cards"] == ["TKT-12"] and items["A2"]["sha256"] == "ab" * 32)
        check("register rows", len(d_register()) == 2)
        lanes = {r["lane"]: r for r in d_lanes()}
        check("lane System 100", lanes["System"]["score"] == 100 and lanes["Garden"]["score"] == 0)
        check("tree awake Scout", any(b["name"] == "Scout" and b["awake"] for br in d_tree()["branches"] for b in br["bots"]))
        check("freeze active", d_freeze()["active"] is True)
        try:
            approve({"item": "A2", "decision": "disapprove", "words": "No"})
            check("disapprove needs reason", False)
        except ValueError:
            check("disapprove needs reason", True)
        try:
            approve({"item": "A9", "decision": "approve", "words": "Approve A9"})
            check("unknown item refused", False)
        except ValueError:
            check("unknown item refused", True)
        r = approve({"item": "A2", "decision": "approve", "words": "Approve A2"})
        q = read_text(os.path.join(tmp, "board/approvals/QUEUE.md"))
        a2 = q.split("## A2.")[1].split("## A3.")[0]
        check("queue line inside A2", 'Owner words (home server dashboard, APPROVE): "Approve A2"' in a2)
        j = read_text(os.path.join(tmp, "journal/writes.jsonl")).splitlines()
        rec = json.loads(j[0])
        check("journal row shape", rec["id"] == "TKT-12" and rec["field"] == "Handoff" and rec["op"] == "append"
              and all(isinstance(rec[k], str) for k in ("id", "page_id", "field", "op", "value", "author", "at")))
        check("journal newline", read_text(os.path.join(tmp, "journal/writes.jsonl")).endswith("\n"))
        check("A2 decided", d_queue()[1]["dashboard"]["decision"] == "approve")
        check("brief excludes decided", d_brief()["needs_owner_count"] == 0)
        with open(os.path.join(tmp, "board/approvals/QUEUE.md"), "a") as f:
            f.write('\n- (A2) 2099-01-01 00:00 ET Owner words (home server dashboard, HOLD): "Hold A2" Parked, stays visible.\n')
        dq = {i["id"]: i for i in d_queue()}
        check("appended line credited to its item", dq["A2"]["dashboard"]["decision"] == "hold" and dq["A3"]["dashboard"] is None)
        check("no em dash in line", "\u2014" not in r["queue_line"])
        check("cards board names", d_cards()["cards"][0].get("Verification result") in ("PASS", "FAIL"))
        check("roster bots", len(d_roster()["bots"]) >= 20)
        try:
            d_usage()
            check("usage missing is NotAvailable", False)
        except NotAvailable:
            check("usage missing is NotAvailable", True)

        _CACHE.pop("status", None)
        st = {t["id"]: t for t in status_tiles()}
        check("status: missing heartbeat is No data and red", st["heartbeat"]["state"] == "nodata" and st["heartbeat"]["colour"] == "red")
        check("status: missing usage roll-up is No data", st["usage"]["state"] == "nodata" and st["usage"]["value"] is None)
        check("status: no tile is green unless live", all(t["colour"] != "green" or t["state"] == "live" for t in st.values()))
        os.makedirs(os.path.join(tmp, "db"), exist_ok=True)
        old_at = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=16)).isoformat()
        with open(os.path.join(tmp, "db", "health.json"), "w") as f:
            json.dump({"checked_at": old_at, "state": "OK", "probes": [{"probe": "x", "state": "OK"}]}, f)
        with open(os.path.join(tmp, "db", "heartbeat.json"), "w") as f:
            json.dump({"written_at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "failed": []}, f)
        os.makedirs(os.path.join(tmp, "usage"), exist_ok=True)
        with open(os.path.join(tmp, "usage", "rollup.json"), "w") as f:
            json.dump({"written_at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "state": "error", "error": "boom", "weekly": []}, f)
        st = {t["id"]: t for t in status_tiles()}
        check("status: health older than 15 minutes is Stale, not green", st["pipes"]["state"] == "stale" and st["pipes"]["colour"] == "neutral")
        check("status: fresh heartbeat with no failed feeds is live green", st["heartbeat"]["state"] == "live" and st["heartbeat"]["colour"] == "green")
        check("status: usage error record is No data", st["usage"]["state"] == "nodata")
        check("status: every tile carries id, unit, link and a state", all(t["unit"] and t["link"].startswith("#") and t["state"] in ("live", "stale", "nodata") for t in st.values()))
        check("status: live tiles carry their data time and age", all(t["data_at"] and t["age_s"] is not None for t in st.values() if t["state"] == "live"))
        check("status: data name served", "status" in DATA)
        try:
            d_brain_activity(); check("brain activity missing is NotAvailable", False)
        except NotAvailable:
            check("brain activity missing is NotAvailable", True)
        _CACHE.pop("brain_board", None)
        bb = d_brain_board()
        check("brain board answers every block", all(k in bb for k in ("layers", "guardrail", "lessons", "critic", "today", "gaps")))
        check("brain board marks project memory No data", any(l.get("id") == "memory" and l.get("state") == "nodata" for l in bb.get("layers") or []))
        check("brain board layer without a reading is No data", all(l.get("state") == "nodata" or l.get("at") for l in bb.get("layers") or []))
        check("brain data names served", "brain_board" in DATA and "brain_activity" in DATA)

        _CACHE.pop("brain_board", None)
        _orig_layers, _bb_runs = _board_layers, []
        def _slow_layers():
            _bb_runs.append(1)
            time.sleep(0.3)
            return _orig_layers()
        globals()["_board_layers"] = _slow_layers
        try:
            _bb_threads = [threading.Thread(target=d_brain_board) for _ in range(4)]
            for t in _bb_threads:
                t.start()
            for t in _bb_threads:
                t.join(10)
        finally:
            globals()["_board_layers"] = _orig_layers
        check("brain board: four callers at once share one build", len(_bb_runs) == 1)
        check("brain board keeps its answer for 5 minutes", _CACHE.get("brain_board") and time.time() - _CACHE["brain_board"][0] < 300)

        _cw_runs = []
        def _cw_slow():
            _cw_runs.append(1)
            time.sleep(0.5)
            return {"n": len(_cw_runs)}
        _CACHE["cw-test"] = (time.time() - 400, {"n": 0})
        _t0 = time.time()
        _cw_answers = [cached_warm("cw-test", 300, _cw_slow) for _ in range(4)]
        check("warm cache: a stale answer comes back at once", time.time() - _t0 < 0.2 and all(a == {"n": 0} for a in _cw_answers))
        time.sleep(0.8)
        check("warm cache: one background rebuild for four callers", len(_cw_runs) == 1 and _CACHE["cw-test"][1] == {"n": 1})
        check("warm cache: a fresh answer is served without a rebuild", cached_warm("cw-test", 300, _cw_slow) == {"n": 1} and len(_cw_runs) == 1)
        _CACHE["cw-test"] = (time.time() - 4000, {"n": 0})
        _t0 = time.time()
        check("warm cache: an answer past stale is served at once while it is rebuilt (1.40.3)",
              cached_warm("cw-test", 300, _cw_slow) == {"n": 0} and time.time() - _t0 < 0.2)
        time.sleep(0.8)
        check("warm cache: the past-stale rebuild lands", _CACHE["cw-test"][1] == {"n": 2} and not _warm_lock("cw-test").locked())
        _cw_fail_runs = []
        def _cw_fail():
            _cw_fail_runs.append(1)
            raise OSError("share gone")
        _CACHE["cw-test"] = (time.time() - 400, {"n": 7})
        check("warm cache: a failed rebuild keeps the last answer", cached_warm("cw-test", 300, _cw_fail) == {"n": 7})
        time.sleep(0.2)
        check("warm cache: the failed rebuild ran once and the lock is free", len(_cw_fail_runs) == 1 and not _warm_lock("cw-test").locked())

        _stuck = _warm_lock("cw-test")
        _stuck.acquire()
        try:
            _CACHE["cw-test"] = (time.time() - 4000, {"n": 9})
            _t0 = time.time()
            check("warm cache: a stuck build gives the last answer after the wait, however old",
                  cached_warm("cw-test", 300, _cw_slow, wait=0.3) == {"n": 9} and time.time() - _t0 < 2)
            _CACHE.pop("cw-test", None)
            try:
                cached_warm("cw-test", 300, _cw_slow, wait=0.3)
                check("warm cache: a stuck build with no answer is not available, not a hang", False)
            except NotAvailable:
                check("warm cache: a stuck build with no answer is not available, not a hang", True)
        finally:
            _stuck.release()
        _real_thread = threading.Thread
        class _NoThread:
            def __init__(self, *a, **k):
                pass
            def start(self):
                raise RuntimeError("can't start new thread")
        threading.Thread = _NoThread
        try:
            _CACHE["cw-test"] = (time.time() - 400, {"n": 5})
            _cw_nt = cached_warm("cw-test", 300, _cw_slow)
        finally:
            threading.Thread = _real_thread
        check("warm cache: a refresh thread that cannot start frees the lock", _cw_nt == {"n": 5} and not _warm_lock("cw-test").locked())
        _CACHE.pop("cw-test", None)


        _cold_go, _cold_runs = threading.Event(), []
        def _cw_cold():
            _cold_runs.append(1)
            _cold_go.wait(5)
            return {"ok": True, "n": len(_cold_runs)}
        _cold_out = []
        def _cold_call():
            try:
                _cold_out.append(cached_warm("cw-cold", 300, _cw_cold, wait=0.3))
            except NotAvailable:
                _cold_out.append("na")
        _t0 = time.time()
        _cold_th = [threading.Thread(target=_cold_call) for _ in range(4)]
        for t in _cold_th:
            t.start()
        for t in _cold_th:
            t.join(5)
        check("warm cache: cold callers get 'not available' within their budget, not a hang",
              _cold_out == ["na"] * 4 and time.time() - _t0 < 1.5)
        check("warm cache: four cold callers start one build", len(_cold_runs) == 1)
        _cold_go.set()
        time.sleep(0.2)
        check("warm cache: the cold build lands for the next caller", cached_warm("cw-cold", 300, _cw_cold, wait=0.3) == {"ok": True, "n": 1})
        _CACHE["cw-cold"] = (time.time() - 400, {"ok": True, "n": 1})
        cached_warm("cw-cold", 300, lambda: {"ok": False, "error": "share gone"})
        time.sleep(0.2)
        check("warm cache: a failed rebuild ({ok: false}) keeps the last good answer",
              _CACHE["cw-cold"][1] == {"ok": True, "n": 1} and _WARM_ERR.get("cw-cold", (0, {}))[1].get("ok") is False)
        _CACHE.pop("cw-cold", None)
        check("warm cache: a cold failure is returned, not cached",
              cached_warm("cw-cold", 300, lambda: {"ok": False, "error": "share gone"}, wait=1) == {"ok": False, "error": "share gone"}
              and "cw-cold" not in _CACHE)
        _CACHE.pop("cw-cold", None)
        _WARM_ERR.pop("cw-cold", None)
        _WARM_FAIL_AT.pop("cw-cold", None)


        def _cw_raise():
            raise OSError("share gone")
        try:
            cached_warm("cw-cold", 300, _cw_raise, wait=1)
            check("warm cache: a failed cold build answers not available", False)
        except NotAvailable as e:
            check("warm cache: a failed cold build answers not available", "OSError" in str(e) and "cw-cold" not in _CACHE)
        _WARM_ERR.pop("cw-cold", None)
        _WARM_FAIL_AT.pop("cw-cold", None)


        _n2_runs = []
        _CACHE["cw-n2"] = (time.time(), {"n": 1})
        check("warm cache: no rebuild once a fresh answer has landed",
              _warm_refresh("cw-n2", lambda: _n2_runs.append(1) or {"n": 2}, 300) is False and not _n2_runs and not _warm_lock("cw-n2").locked())
        _CACHE.pop("cw-n2", None)
        _n3_runs = []
        def _n3_fail():
            _n3_runs.append(1)
            return {"ok": False, "error": "share gone"}
        _n3_out = [cached_warm("cw-n3", 300, _n3_fail, wait=1) for _ in range(5)]
        check("warm cache: five cold callers after a failure start one build, not five",
              len(_n3_runs) == 1 and all(o == {"ok": False, "error": "share gone"} for o in _n3_out))
        _WARM_ERR.pop("cw-n3", None)
        _WARM_FAIL_AT.pop("cw-n3", None)


        _so_runs = []
        def _so_fail():
            _so_runs.append(1)
            return {"ok": False, "error": "share gone"}
        _CACHE["cw-so"] = (time.time() - 400, {"ok": True, "n": 1})
        _so_out = []
        for _ in range(5):
            _so_out.append(cached_warm("cw-so", 300, _so_fail))
            for _w in range(40):
                if not _warm_lock("cw-so").locked():
                    break
                time.sleep(0.05)
        check("warm cache: an outage with a stale answer rebuilds once per retry window, not per caller",
              len(_so_runs) == 1 and all(o == {"ok": True, "n": 1} for o in _so_out))
        _CACHE.pop("cw-so", None)
        _WARM_ERR.pop("cw-so", None)
        _WARM_FAIL_AT.pop("cw-so", None)
        _dc_runs = []
        with _CACHE_LOCK:
            _WARM_ERR["cw-dc"] = (time.time(), {"ok": False, "error": "share gone"})
            _WARM_FAIL_AT["cw-dc"] = time.monotonic()
        check("warm cache: a delayed cold caller does not start a second build right after a failure",
              _warm_refresh("cw-dc", lambda: _dc_runs.append(1) or {"ok": True}, 300) is False and not _dc_runs
              and not _warm_lock("cw-dc").locked())
        _WARM_ERR.pop("cw-dc", None)
        _WARM_FAIL_AT.pop("cw-dc", None)
        _held = _warm_lock("cw-held")
        _held.acquire()
        try:
            _saved_ww = WARM_WAIT_S
            globals()["WARM_WAIT_S"] = 0.3
            _t0 = time.monotonic()
            try:
                cached_warm("cw-held", 300, _cw_slow, wait=60)
            except NotAvailable:
                pass
            check("warm cache: a request cannot wait longer than WARM_WAIT_S", time.monotonic() - _t0 < 1.5)
            _bg_out = []
            def _bg_call():
                _WARM_TLS.bg = True
                try:
                    _bg_out.append(cached_warm("cw-held", 300, _cw_slow, wait=2))
                except NotAvailable:
                    _bg_out.append("na")
            _bg_t = threading.Thread(target=_bg_call)
            _t0 = time.monotonic()
            _bg_t.start()
            time.sleep(0.8)
            _CACHE["cw-held"] = (time.time(), {"n": 42})
            _bg_t.join(5)
            check("warm cache: a background build waits past the request budget for a feed it needs", _bg_out == [{"n": 42}])
        finally:
            globals()["WARM_WAIT_S"] = _saved_ww
            _held.release()
            _CACHE.pop("cw-held", None)
        _bi_saved = _CACHE.get("brain_index")
        _CACHE["brain_index"] = (time.time(), {"ok": True, "generation": "g1", "published_at": "2026-11-20T00:00:00Z", "classes": [{"id": "000", "divisions": []}],
                                               "items": [{"id": "a"}, {"id": "b"}], "cards": {"a": {}}, "today": ["t"], "gaps": []})
        _bis = d_brain_index_summary()
        check("brain index summary: counts without items or card faces", _bis.get("item_count") == 2 and _bis.get("card_count") == 1
              and "items" not in _bis and "cards" not in _bis and _bis.get("classes") and _bis.get("today") == ["t"])
        _CACHE["brain_index"] = (time.time(), {"ok": False, "error": "index not reachable: x"})
        check("brain index summary passes an error through", d_brain_index_summary().get("ok") is False)
        if _bi_saved:
            _CACHE["brain_index"] = _bi_saved
        else:
            _CACHE.pop("brain_index", None)
        check("brain index summary is served on the LAN view", "brain_index_summary" in DATA and "brain_index_summary" not in LAN_BLOCKED_DATA)
        check("status: trend window is 24 hours", TREND_WINDOW_S == 86400 and TREND_WINDOW_S // TREND_STEP_S == 96)
        _self_test_1340(check, tmp)
        for f in ("db/health.json", "db/heartbeat.json", "usage/rollup.json"):
            os.remove(os.path.join(tmp, f))
        _CACHE.clear()
        brain_tmp = os.path.join(tmp, "brain")
        os.makedirs(os.path.join(brain_tmp, "system"))
        wk = now_et().date().isoformat()
        with open(os.path.join(brain_tmp, "system", "c-1.md"), "w") as f:
            f.write("---\nid: c-1\ntitle: Check the card\ntype: lesson\nkind: correct\nsource: card:TKT-5\n"
                    "occurrences: [2026-10-01 card:TKT-5, %s card:TKT-9]\n---\nbody\n" % wk)
        with open(os.path.join(brain_tmp, "system", "s-1.md"), "w") as f:
            f.write("---\nid: s-1\ntitle: Keep it\ntype: lesson\nkind: sustain\nenforced_by: [rule:STANDARD x]\n"
                    "enforcement_ref: card:TKT-23\n---\n")
        old_brain = CFG["brain"]
        CFG["brain"] = brain_tmp
        try:
            lb = lessons_from_brain()
        finally:
            CFG["brain"] = old_brain
        byid = {l["id"]: l for l in lb["lessons"]}

        os.makedirs(os.path.join(tmp, "db"), exist_ok=True)
        lqp = os.path.join(tmp, "db", "lessons.json")
        nowz = datetime.datetime.now(datetime.timezone.utc)
        with open(lqp, "w") as f:
            json.dump({"schema": "farm-lessons/1", "checked_at": nowz.isoformat(), "pending": 4}, f)
        lq = d_lessons_queue()
        check("lessons queue reads db/lessons.json fresh", lq["pending"] == 4 and lq["stale"] is False)
        with open(lqp, "w") as f:
            json.dump({"schema": "farm-lessons/1", "checked_at": (nowz - datetime.timedelta(hours=13)).isoformat(), "pending": 4}, f)
        check("lessons queue older than 12 h is stale", d_lessons_queue()["stale"] is True)
        with open(lqp, "w") as f:
            json.dump({"schema": "other", "pending": 4}, f)
        try:
            d_lessons_queue(); bad_schema = False
        except NotAvailable:
            bad_schema = True
        check("lessons queue refuses another schema", bad_schema)
        os.remove(lqp)
        try:
            d_lessons_queue(); missing = False
        except NotAvailable:
            missing = True
        check("lessons queue missing file is not available", missing)
        _cc = _mod("conuco_core", "conuco_core.py")
        _cs = _mod("conuco_sites", "conuco_sites.py")
        check("lessons queue tab on the Workbench, shown on prod and test sites", "lessons-queue" in [t["id"] for t in _cc.MENU[1]["tabs"]]
              and _cc.group_of("lessons-queue") is not None and "lessons-queue" in _cs.PAGES["prod"] and "lessons-queue" in _cs.PAGES["test"])

        syn = [{"account": "A", "symbol": "XFUND", "name": "Fund X", "asset_class": "US Stock", "qty": 10.0, "price": 10.0, "market_value": 100.0, "as_of": "2026-01-02", "note": "vested balance 60 of 150"},
               {"account": "B", "symbol": "XFUND", "name": "Fund X", "asset_class": "US Stock", "qty": 5.0, "price": 9.0, "market_value": 45.0, "as_of": "2026-01-02", "note": ""},
               {"account": "B", "symbol": "YCO", "name": "Y Co", "asset_class": "US Stock", "qty": 2.0, "price": 50.0, "market_value": 100.0, "as_of": "2026-01-02", "note": ""},
               {"account": "A", "symbol": "ZTRUST", "name": "Z Trust", "asset_class": "Bonds", "qty": 1.0, "price": 55.0, "market_value": 55.0, "as_of": "2026-01-01", "note": ""}]
        pf = build_portfolio(syn, quotes={"YCO": {"price": 60.0, "at": "t"}, "XFUND": {"price": 99.0}},
                             config={"groups": {"Mix": ["XFUND", "ZTRUST"]}, "no_quote": {"ZTRUST"}, "single_company": {"YCO"}})
        xr = {r["symbol"]: r for r in pf["rows"]}
        check("invest rollup by symbol", pf["symbols"] == 3 and xr["XFUND"]["qty"] == 15.0 and xr["XFUND"]["value"] == 145.0 and len(xr["XFUND"]["accounts"]) == 2)
        check("invest live price applied and wild quote rejected", xr["YCO"]["value"] == 120.0 and xr["XFUND"]["price_source"] == "csv"
              and any(f["kind"] == "quote_rejected" for f in pf["flags"]))
        check("invest two-price flag", xr["XFUND"]["price_conflict"] and any(f["kind"] == "two_prices" for f in pf["flags"]))
        check("invest total, order, group", pf["total"] == 320.0 and pf["rows"][0]["symbol"] == "XFUND" and pf["groups"][0]["value"] == 200.0 and pf["groups"][0]["pct"] == 62.5)
        check("invest vested parsed", next(a for a in pf["accounts"] if a["account"] == "A")["vested"] == {"vested": 60.0, "of": 150.0})
        os.makedirs(os.path.join(tmp, "inv", "drop"))
        with open(os.path.join(tmp, "inv", "drop", "holdings_2026-01-02.csv"), "w") as f:
            f.write("account,symbol,name,asset_class,qty,price,market_value,as_of,note\nA,XFUND,Fund X,US Stock,10,10,100,2026-01-02,\n")
        old_inv, old_q = CFG["investments"], CFG["quotes"]
        CFG["investments"], CFG["quotes"] = os.path.join(tmp, "inv"), False
        try:
            h1 = d_holdings()
            h2 = d_holdings()
        finally:
            CFG["investments"], CFG["quotes"] = old_inv, old_q
        snaps = read_text(os.path.join(tmp, "inv", "snapshots.jsonl")).splitlines()
        check("invest drop read and snapshot appended once", h1["total"] == 100.0 and len(h2["history"]) == 1 and len(snaps) == 1)
        old_console = CFG["console"]
        CFG["console"] = "http://127.0.0.1:9"
        try:
            dc = d_console()
        finally:
            CFG["console"] = old_console
        check("console down reported", dc["up"] is False and dc["url"] == "http://127.0.0.1:9" and dc.get("error"))
        check("lessons from brain notes", len(lb["lessons"]) == 2 and byid["s-1"]["became_rule"]
              and byid["c-1"]["occ"] == ["2026-10-01", wk] and byid["c-1"]["body"] == "body"
              and byid["c-1"]["occ_refs"][0] == "2026-10-01 card:TKT-5"
              and byid["s-1"]["rule_id"] == "STANDARD x" and byid["c-1"]["used_count"] == 2
              and len(lb["violations"]) == 1 and lb["violations"][0]["week_count"] == 1
              and lb["violations"][0]["cards"] == ["TKT-9"])
        sg = suggest({"raw": "Solar panel voltage math", "keywords": ["solar", "voltage"]})
        sg2 = suggest({"raw": "Differential equations", "keywords": []})
        check("suggest ids", sg["id"] == "S-1" and sg2["id"] == "S-2" and len(d_suggestions()["items"]) == 2)
        try:
            suggest({"raw": "", "keywords": []})
            check("empty suggestion refused", False)
        except ValueError:
            check("empty suggestion refused", True)
        check("catalog loads", isinstance(catalog(), list))
        gr = d_graph()
        os.makedirs(os.path.join(tmp, "sources", "text", "networking"))
        with open(os.path.join(tmp, "sources", "text", "networking", "a.md"), "w") as f:
            f.write("x" * 4096)
        kn = d_knowledge()
        check("knowledge areas", kn["areas"][0]["name"] == "networking" and kn["total_kb"] == 4 and 0 < kn["growth"] < 1)
        check("graph nodes and edges", len(gr["nodes"]) >= 22 and any(e for e in gr["edges"]))

        check("knowledge feed uses the warm cache", "knowledge" in _WARM_LOCKS)
        _bg = d_brain_graph()
        check("tree feed uses the warm cache", "brain_graph" in _WARM_LOCKS and isinstance(_bg, dict))
        _wb_src = inspect.getsource(warm_brain)
        check("warm_brain keeps the tree and knowledge feeds warm", "d_brain_graph" in _wb_src and "d_knowledge" in _wb_src)

        srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()

        def req(method, path, body=None, headers=None):
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            c.request(method, path, body=body, headers=headers or {})
            resp = c.getresponse()
            return resp.status, resp.read()

        st, b = req("GET", "/api/data/freeze")
        check("http data", st == 200 and json.loads(b)["ok"])

        Wc = {"Content-Type": "application/json", "X-Conuco": "1"}
        st, b = req("GET", "/api/data/menu")
        jm = json.loads(b)["data"]
        if EDITION == "tester":
            check("adopter menu: Home, Workbench, Health, Library, Settings, each opening on its Summary (1.40.0)",
                  st == 200 and [g["label"] for g in jm["menu"]] == ["Home", "Workbench", "Health", "Library", "Settings"]
                  and [g["tabs"][0]["id"] for g in jm["menu"][1:]] == ["workbench-summary", "health-summary", "library-summary", "settings-summary"])
        else:
            check("core menu: Home, Workbench, Health, Library, Settings; Workbench opens on its Summary (1.36.0)",
                  st == 200 and [g["label"] for g in jm["menu"]] == ["Home", "Workbench", "Health", "Library", "Settings"]
                  and jm["menu"][1]["tabs"][0]["id"] == "workbench-summary" and jm["old_pages"]["ops"] == "approvals")
        st, b = req("GET", "/api/data/roles")
        jr = json.loads(b)["data"]
        if EDITION == "tester":
            check("tester: the admin persona only, with every tab of the site (prod and Settings)",
                  list(jm["roles"]) == ["sysadmin"] and jm["roles"]["sysadmin"]["tabs"] == _site_tabs()
                  and [r["id"] for r in jr["roles"]] == ["sysadmin"] and "command_demo" not in jr)
        else:
            check("core menu: system admin has no release pipeline, owner does",
                  "releases" not in jm["roles"]["sysadmin"]["tabs"] and "releases" in jm["roles"]["owner"]["tabs"])
            check("roles feed: squadron command view is counts only",
                  st == 200 and "soldiers" not in jr["command_demo"]["squadron"] and jr["command_demo"]["troop"]["soldiers"])
        st, b = req("POST", "/api/guardrails/save", json.dumps({"preset": "low", "custom": {"no_logins_to_bots": False}}), Wc)
        jg = json.loads(b)
        check("guardrails save refuses going below the floor", st == 200 and jg["saved"] is False)
        st, b = req("POST", "/api/guardrails/save", json.dumps({"preset": "medium", "custom": {"local_model_only": True}}), Wc)
        gp = _guard_file()
        check("guardrails save tightens and writes an owner-only file",
              st == 200 and json.loads(b)["saved"] and (os.stat(gp).st_mode & 0o777) == 0o600)
        st, b = req("GET", "/api/data/guardrails")
        check("guardrails feed: floor on, saved preset effective",
              st == 200 and json.loads(b)["data"]["effective"]["effective"]["local_model_only"] is True
              and json.loads(b)["data"]["effective"]["effective"]["sanitize_outbound"] is True)
        st, b = req("POST", "/api/updates/save", json.dumps({"settings": {"channel": "current", "auto_install": True}}), Wc)
        check("updates save refuses automatic install", st == 200 and json.loads(b)["saved"] is False)
        st, b = req("POST", "/api/updates/save", json.dumps({"settings": {"channel": "one_behind", "window_start": "01:00", "window_end": "04:00"}}), Wc)
        st2, b2 = req("GET", "/api/data/updates")
        ju = json.loads(b2)["data"]
        check("updates: one-behind channel saved, running version shown, rollback target named, never auto install",
              st == 200 and json.loads(b)["saved"] and ju["settings"]["channel"] == "one_behind" and ju["running"] == VERSION
              and ju["auto_install"] is False and (ju["rollback_to"] or EDITION == "tester") and ju["notice"]["version"] == VERSION)
        ans = {"name": "Test Academy", "fqdn": "academy.example.org", "product": "academy", "modules": ["courses", "labs"],
               "hosts": [{"name": "core1", "role": "admin_console", "target": "linux", "address": "192.0.2.5"}],
               "first_admin": {"name": "Sam", "email": "sam@example.org"}, "roles": ["student"], "guardrail_preset": "high"}
        st, b = req("POST", "/api/instance/build", json.dumps({"answers": ans}), Wc)
        ji = json.loads(b)
        check("customer intake builds an instance config and its admin panels",
              st == 200 and ji["valid"] and ji["config"]["product"] == "academy"
              and any(x["id"] == "module:labs" for x in ji["panels"]) and not any(x["id"] == "module:exams" for x in ji["panels"]))
        st, b = req("POST", "/api/instance/save", json.dumps({"answers": dict(ans, hosts=[{"name": "pc", "role": "admin_console", "target": "windows"}])}), Wc)
        check("customer intake refuses a Windows box", st == 200 and json.loads(b)["saved"] is False)
        st, b = req("POST", "/api/instance/save", json.dumps({"answers": ans}), Wc)
        st2, b2 = req("GET", "/api/data/core_intake")
        check("customer intake saves one instance file, listed with its panel count",
              st == 200 and json.loads(b)["saved"] and json.loads(b2)["data"]["saved"][0]["slug"] == "test-academy")
        st, b = req("POST", "/api/instance/build", json.dumps({"kind": "friends", "answers": {"name": "Partner", "brain": "skip", "guardrail_preset": "medium",
                                                                                             "hosts": [{"name": "m", "role": "admin_console", "target": "macos"}]}}), Wc)
        check("friends intake builds a beta instance seeded with published lessons only",
              st == 200 and json.loads(b)["valid"] and json.loads(b)["config"]["channel"] == "beta")
        st, b = req("GET", "/api/data/notes")
        check("release notes come from the changelog, newest first", st == 200 and json.loads(b)["data"]["releases"][0]["version"] == VERSION)
        st, b = req("GET", "/api/data/runbook")
        check("runbook is built from this install", st == 200 and json.loads(b)["data"]["procedures"] and json.loads(b)["data"]["sites"])
        st, b = req("POST", "/api/killswitch/set", json.dumps({"act": "stop"}), Wc)
        st2, b2 = req("POST", "/api/killswitch/set", json.dumps({"act": "resume", "name": "com.conuco.dashboard"}), Wc)
        st3, b3 = req("GET", "/api/data/killswitch")
        kd = json.loads(b3)["data"]
        check("kill switch: stop writes the runner file, resume adds one job, the feed shows both",
              st == 200 and json.loads(b)["saved"] and st2 == 200 and kd["state"]["active"] is True
              and kd["state"]["resumed"] == ["com.conuco.dashboard"] and os.path.isfile(CFG["kill"]))
        open(CFG["kill"], "w").write("{broken")
        check("kill switch: an unreadable file reads as on (fail closed)", _kill_read()["active"] is True)
        st, b = req("POST", "/api/killswitch/set", json.dumps({"act": "resume", "name": "rm -rf"}), Wc)
        check("kill switch: a resume name that is not a job label or action is refused", st == 200 and json.loads(b)["saved"] is False)
        st, b = req("POST", "/api/killswitch/set", json.dumps({"act": "off"}), Wc)
        check("kill switch: off clears it", st == 200 and _kill_read()["active"] is False)
        st, b = req("POST", "/api/branding/save", json.dumps({"name": "<b>x</b>"}), Wc)
        check("branding refuses markup", st == 200 and json.loads(b)["saved"] is False)
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            core_rc = _core().self_test()
            pkg_rc = _mod("conuco_content_pkg", "content_pkg.py").self_test()
        check("conuco_core self-test", core_rc == 0)
        check("content package checker self-test", pkg_rc == 0)
        st, b = req("GET", "/api/data/nope")
        check("http unknown name 404", st == 404)
        st, b = req("GET", "/api/data/home_strip")
        jd = json.loads(b)
        check("http home strip answers a state and never green with a source missing", st == 200 and jd["ok"]
              and jd["data"]["state"] in STRIP_RANK and (jd["data"]["state"] != "green" or not jd["data"]["problems"]))
        st, b = req("POST", "/api/approve", json.dumps({"item": "A2"}), {"Content-Type": "application/json"})
        check("post without header 403", st == 403)
        st, b = req("GET", "/api/data/freeze", headers={"Host": "evil.example"})
        check("bad host 403", st == 403)

        W = {"Content-Type": "application/json", "X-Conuco": "1"}
        ex = {}
        if HAS_INTAKE:
            st, b = req("GET", "/api/data/intake")
            jd = json.loads(b)
            check("intake data: spec, a draft from the machine, no saved file yet",
                  st == 200 and jd["ok"] and jd["data"]["draft_source"] == "detected"
                  and any(c["id"] == "local_model" and not c["core"] for c in jd["data"]["spec"]["components"]))
            ex = si.example_site()
            st, b = req("POST", "/api/intake/save", json.dumps({"site": ex}), W)
            jd = json.loads(b)
            sp = os.path.join(CFG["site_dir"], "site.json")
            check("intake save writes a private draft", st == 200 and jd["ok"] and jd["valid"]
                  and os.path.isfile(sp) and (os.stat(sp).st_mode & 0o777) == 0o600)
            bad = json.loads(json.dumps(ex))
            bad["components"]["local_model"]["deploy"] = False
            st, b = req("POST", "/api/intake/save", json.dumps({"site": bad}), W)
            jd = json.loads(b)
            check("intake save reports a broken dependency", st == 200 and not jd["valid"]
                  and any("needs Local model" in e["error"] for e in jd["errors"]))
            req("POST", "/api/intake/save", json.dumps({"site": ex}), W)
            st, b = req("POST", "/api/intake/check", json.dumps({"phase": "preflight"}), W)
            jd = json.loads(b)
            check("intake check runs against the saved file, keeps the report, and blocks until the boxes are read",
                  st == 200 and jd["report"]["phase"] == "preflight" and not jd["report"]["ready"]
                  and jd["report"]["blocked"] == ["discovery"]
                  and os.path.isfile(os.path.join(CFG["site_dir"], "report-preflight.json")))
            disc = _mod("conuco_discovery", "discovery.py")

            class _FakeDisc(disc.System):
                def local(self):
                    return 0, "OS=Darwin\nOSVER=macOS 15.6\nCPU=10\nRAMB=68719476736\nDISKKB=976490576\nFREEKB=9\nFQDN=shop.example\n", ""

                def addresses(self, name):
                    return []
            disc_real = disc.SYS
            disc.SYS = _FakeDisc()
            try:
                st, b = req("POST", "/api/intake/discover", json.dumps({}), W)
                jd = json.loads(b)
                st2, b2 = req("POST", "/api/intake/check", json.dumps({"phase": "preflight"}), W)
                jd2 = json.loads(b2)
            finally:
                disc.SYS = disc_real
            check("discovery reads the box and writes it into the saved form; then the check is ready",
                  st == 200 and jd["results"][0]["discovery"] == "pass" and jd2["report"]["ready"])
            probe = "selftest-" + secrets.token_hex(16)
            st, b = req("POST", "/api/intake/keyref", json.dumps({"name": "notion_keyref", "value": probe}),
                        {"Content-Type": "application/json"})
            check("intake secret without the header 403", st == 403)
            st, b = req("POST", "/api/intake/keyref", json.dumps({"name": "notion_keyref", "value": probe}), W)
            st2, b2 = req("GET", "/api/data/intake")
            check("intake secret stored, never echoed, never served back",
                  st == 200 and json.loads(b).get("stored") is True and probe.encode() not in b
                  and probe.encode() not in b2 and not any(probe in open(os.path.join(CFG["site_dir"], f)).read()
                                                                  for f in os.listdir(CFG["site_dir"]) if f.endswith(".json")))
            st, b = req("POST", "/api/intake/keyref", json.dumps({"name": "notion_keyref", "value": "bad\nvalue"}), W)
            check("intake secret refusal does not echo the value", st == 400 and b"bad" not in b.replace(b"badly", b""))

        CFG["runner"] = os.path.join(tmp, "runner")
        for d in ("requests", "results", "processing"):
            os.makedirs(os.path.join(CFG["runner"], d))
        CFG["bridge"] = os.path.join(tmp, "bridge")
        CFG["sites_base"] = os.path.join(tmp, "sitesbase")
        CFG["brand"] = os.path.join(tmp, "brand.json")
        CFG["subscription"] = os.path.join(tmp, "subscription.json")
        st, b = req("GET", "/healthz")
        check("healthz names the site", st == 200 and json.loads(b)["site"] == "dev")
        edition_real, EDITION = EDITION, "owner"
        st, b = req("GET", "/api/data/site")
        EDITION = edition_real
        sv = json.loads(b)["data"]
        check("site data: switcher of four, pages, banner off prod",
              len(sv["sites"]) == 4 and ("setup" in sv["pages"] or EDITION == "tester") and "Dev" in sv["banner"] and sv["brand"]["name"] == "CONUCO")
        with open(CFG["brand"], "w") as f:
            json.dump({"name": "ACME OPS", "sub": "Customer pane <script>"}, f)
        bv = brand()
        check("a customer brand is applied; unsafe text is ignored", bv["name"] == "ACME OPS" and bv["sub"] == BRAND_DEFAULT["sub"])

        ov = os.path.join(tmp, "overlay")
        for d in ("static", "layouts", "widgets/lab-status", "widgets/training"):
            os.makedirs(os.path.join(ov, d))
        for rel, text in (("static/tokens.css", ":root{--accent:#9B7DEB}"), ("static/app.js", "overlay-app"),
                          ("layouts/academy.json", json.dumps({"name": "academy", "view": "external", "pages": {
                              "status": [{"widget": "lab-status", "w": 12}]}})),
                          ("layouts/%s.json" % up_layout, json.dumps({"name": "hijack"})),
                          ("widgets/lab-status/widget.json", json.dumps({
                              "id": "lab-status", "title": "Lab status", "page": "status", "tag": "external",
                              "data": ["hardware", "not-a-feed"], "entry": "widget.js"})),
                          ("widgets/lab-status/widget.js", "/* lab-status */"),
                          ("widgets/training/widget.json", json.dumps({"id": "training", "title": "overlay-training"})),
                          ("widgets/training/widget.js", "overlay-training")):
            with open(os.path.join(ov, rel), "w") as f:
                f.write(text)
        ov_saved = (OVERLAY, LOCAL_MODELS, CFG["layout"])
        OVERLAY, CFG["layout"] = os.path.realpath(ov), "academy"
        LOCAL_MODELS = True
        try:
            cat = {w["id"]: w for w in catalog()}
            check("overlay: a customer widget joins the catalog with known feeds only",
                  cat.get("lab-status", {}).get("overlay") is True and cat["lab-status"]["data"] == ["hardware"])
            check("overlay: an upstream widget id cannot be replaced",
                  "overlay" not in cat["training"] and cat["training"]["title"] != "overlay-training")
            st, b = req("GET", "/widgets/lab-status/widget.js")
            check("overlay: a customer widget is served", st == 200 and b"lab-status" in b)
            st, b = req("GET", "/widgets/training/widget.js")
            check("overlay: the upstream widget file wins", st == 200 and b"overlay-training" not in b)
            st, b = req("GET", "/static/tokens.css")
            check("overlay: the customer theme replaces tokens.css", st == 200 and b"#9B7DEB" in b)
            st, b = req("GET", "/static/app.js")
            check("overlay: app.js cannot be replaced", st == 200 and b"overlay-app" not in b)
            st, b = req("GET", "/api/layout/current")
            check("overlay: the current layout is the customer's", st == 200 and json.loads(b)["data"]["name"] == "academy")
            st, b = req("GET", "/api/layout/" + up_layout)
            check("overlay: an upstream layout wins", st == 200 and json.loads(b)["data"].get("name") != "hijack")
            check("overlay: the site view names the layout", d_site()["layout"] == "academy")
            with open(os.path.join(ov, "layouts", "academy.json"), "w") as f:
                json.dump({"name": "academy", "view": "external", "nav": ["home", "runs", "status", "brain-x"],
                           "home": ["links", "hardware"], "pages": {}}, f)
            edition_real, EDITION = EDITION, "tester"
            sv_one = d_site()
            menu_one = [t["id"] for g in d_menu()["menu"] for t in g["tabs"]]
            EDITION = "owner"
            sv_scope = d_site()
            menu_scope = [t["id"] for g in d_menu()["menu"] for t in g["tabs"]]
            EDITION = edition_real
            check("tester edition: one site, the layout's menu is the whole menu, no switcher",
                  sv_one["pages"] == ["home", "runs", "status"] and "brain-x" not in sv_one["pages"]
                  and sv_one["sites"] == [] and sv_one["banner"] == "" and menu_one == sv_one["pages"])
            check("layout nav and home narrow the site view (order kept, unknown names ignored)",
                  sv_scope["pages"] == [p for p in ("home", "status") if p in sv_scope["pages"]] and
                  "status" in sv_scope["pages"] and "brain" not in sv_scope["pages"] and
                  sv_scope["home"] == ["hardware", "links"] and
                  menu_scope == [p for p in ("home", "status") if p in sv_scope["pages"]])
            with open(os.path.join(ov, "layouts", "academy.json"), "w") as f:
                json.dump({"name": "academy", "nav": "everything", "home": ["all"], "pages": {}}, f)
            sv_bad = d_site()
            check("a malformed nav or home narrows to Home and Hardware, never widens",
                  sv_bad["pages"] == ["home"] and sv_bad["home"] == ["hardware"])
            with open(os.path.join(ov, "layouts", "academy.json"), "w") as f:
                json.dump({"name": "academy", "view": "external", "pages": {
                    "status": [{"widget": "lab-status", "w": 12}]}}, f)
            outside = os.path.join(tmp, "outside")
            os.makedirs(outside)
            with open(os.path.join(outside, "x.json"), "w") as f:
                json.dump({"name": "leaked", "pages": {}}, f)
            os.rename(os.path.join(ov, "layouts"), os.path.join(ov, "layouts-real"))
            os.symlink(outside, os.path.join(ov, "layouts"))
            try:
                layout("x")
                swapped = False
            except Exception:
                swapped = True
            os.unlink(os.path.join(ov, "layouts"))
            os.rename(os.path.join(ov, "layouts-real"), os.path.join(ov, "layouts"))
            check("overlay: a link put in the overlay after start is refused (layouts)", swapped)
            LOCAL_MODELS = False
            ids = {w["id"] for w in catalog()}
            check("local models off: their widgets leave the catalog (in the adopter package they stay, picked or not)",
                  (EDITION == "tester" or not (ids & LOCAL_MODEL_WIDGETS)) and "lab-status" in ids and "usage-cost" in ids)
            check("local models off: Ollama is not called", d_ollama() == {"up": False, "loaded": [], "models": [], "off": True})
            st, b = req("GET", "/api/console/status")
            check("local models off: the console relay is closed", st == 404)
            st, b = req("POST", "/api/bridge/task", json.dumps({"task": {}}), W)
            check("local models off: AI bridge writes are refused", st == 404)
            sv_off = d_site()
            check("local models off: the site view says so and drops their pages",
                  sv_off["local_models"] is False and not (set(sv_off["pages"]) & LOCAL_MODEL_PAGES))
        finally:
            OVERLAY, LOCAL_MODELS, CFG["layout"] = ov_saved
        st, b = req("GET", "/api/layout/current")
        check("no overlay: the current layout is the owner's", st == 200 and json.loads(b)["ok"])


        bad_ov = os.path.join(tmp, "overlay-bad")
        for wid, meta in (("list-meta", "[1]"), ("bad-feeds", json.dumps({"id": "bad-feeds", "data": 5})),
                          ("dict-feeds", json.dumps({"id": "dict-feeds", "data": [{"a": 1}]})),
                          ("bad-entry", json.dumps({"id": "bad-entry", "entry": "../x.js"})),
                          ("good-one", json.dumps({"id": "good-one", "data": ["hardware"]}))):
            os.makedirs(os.path.join(bad_ov, "widgets", wid))
            with open(os.path.join(bad_ov, "widgets", wid, "widget.json"), "w") as f:
                f.write(meta)
        ov_saved = OVERLAY
        OVERLAY = os.path.realpath(bad_ov)
        try:
            ids = {w["id"] for w in catalog()}
            check("overlay: malformed widget.json entries are skipped, the catalog still answers",
                  "good-one" in ids and not ids & {"list-meta", "bad-feeds", "dict-feeds", "bad-entry"})
        finally:
            OVERLAY = ov_saved

        def boot(extra, args=(), probe=None):
            pass
            p_port = _free_port()
            env = dict(os.environ, HOME=os.path.join(tmp, "child-home"), CONUCO_SITE="prod", **extra)
            for k in [k for k in env if k.startswith(("CONUCO_DASHBOARD_LAN", "CONUCO_DASHBOARD_TLS",
                                                       "CONUCO_DASHBOARD_GRAFANA"))]:
                env.pop(k)
            for k in ("CONUCO_OVERLAY", "CONUCO_LAYOUT", "CONUCO_LOCAL_MODELS"):
                if k not in extra:
                    env.pop(k, None)
            env.setdefault("CONUCO_LOCAL_MODELS", "1")
            env.setdefault("CONUCO_AUTH", "0")
            child = subprocess.Popen([sys.executable, "-I", "-B", os.path.join(HERE, "server.py"), "--port", str(p_port)]
                                     + list(args), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            try:
                for _ in range(40):
                    if child.poll() is not None:
                        return child.returncode, child.stdout.read().decode("utf-8", "replace")
                    try:
                        c = http.client.HTTPConnection("127.0.0.1", p_port, timeout=5)
                        c.request("GET", "/healthz", headers={"Host": "127.0.0.1"})
                        if c.getresponse().status == 200:
                            break
                    except OSError:
                        time.sleep(0.25)
                return None, probe(p_port) if probe else None
            finally:
                if child.poll() is None:
                    child.terminate()
                    child.wait(10)

        def call(p_port, method, path, body=None):


            c = http.client.HTTPConnection("127.0.0.1", p_port, timeout=60)
            c.request(method, path, body=body, headers={"Host": "127.0.0.1", "X-Conuco": "1",
                                                        "Content-Type": "application/json"})
            r = c.getresponse()
            return r.status, r.read()

        def off_probe(p_port):
            brief = json.loads(call(p_port, "GET", "/api/data/brief")[1])
            status = json.loads(call(p_port, "GET", "/api/data/status")[1])
            training = json.loads(call(p_port, "GET", "/api/data/training")[1])
            return brief, status, training

        rc, got = boot({"CONUCO_LOCAL_MODELS": "0", "CONUCO_OVERLAY": ov, "CONUCO_LAYOUT": "academy"}, probe=off_probe)
        if rc is None:
            brief, status_doc, training_doc = got
            check("local models off (child): the training feed is not served", training_doc.get("ok") is False)
            check("local models off (child): the brief answers and carries no training run (or has no data here)",
                  not brief.get("ok") or (brief["data"].get("training") or {}).get("run") is None)
            check("local models off (child): no status tile is the training tile",
                  "training" not in json.dumps(status_doc.get("data") or {}).replace("training\\", ""))
        else:
            check("local models off (child) started", False)
        saved_lm = LOCAL_MODELS
        LOCAL_MODELS = False
        try:
            check("local models off: no Beta run is read", d_training() == {"plan": None, "latest": None, "off": True})
            ids = {t.get("id") for t in status_tiles()}
            check("local models off: status_tiles has no training tile", "training" not in ids and len(ids) > 3)
            try:
                launch({"app": "alpha"})
                refused = False
            except ValueError:
                refused = True
            check("local models off: Alpha cannot be launched", refused)
        finally:
            LOCAL_MODELS = saved_lm
        rc, out = boot({"CONUCO_LAYOUT": "no-such-layout"})
        check("a missing layout stops the start", rc == 2 and "no-such-layout" in out)
        rc, out = boot({"CONUCO_LOCAL_MODELS": "false"})
        check("CONUCO_LOCAL_MODELS other than 0 or 1 stops the start", rc not in (None, 0) and "0 or 1" in out)
        link_ov = os.path.join(tmp, "overlay-link")
        os.makedirs(os.path.join(link_ov, "layouts"))
        os.symlink(os.path.join(tmp, "board"), os.path.join(link_ov, "layouts", "x.json"))
        rc, out = boot({"CONUCO_OVERLAY": link_ov})
        check("an overlay holding a symbolic link is refused", rc not in (None, 0) and "symbolic link" in out)
        rc, out = boot({"CONUCO_LOCAL_MODELS": "0"}, args=("--catalog",))
        check("--catalog is refused when local models are off", rc == 2 and "--catalog" in out)
        st, b = req("POST", "/api/admin/promote", json.dumps({"from": "dev", "to": "preprod"}),
                    dict(W, Origin="http://127.0.0.1:%d" % port))
        jd = json.loads(b)
        check("admin promote files one runner request", st == 200 and jd["ok"] and
              os.path.isfile(os.path.join(CFG["runner"], "requests", jd["id"] + ".json")))
        st, b = req("POST", "/api/admin/promote", json.dumps({"from": "dev", "to": "prod"}), W)
        check("promotion that skips pre-prod is refused", st == 400)
        st, b = req("POST", "/api/admin/promote", json.dumps({"from": "preprod", "to": "prod"}),
                    dict(W, Origin="http://127.0.0.1:%d" % (port + 1 if port < 65535 else port - 1)))
        check("a write from another site's origin is refused", st == 403)
        if EDITION == "tester":
            bm = _bridge()
            bm.NEUTRAL = False
            cfgx = bm.default_config()
            bm.NEUTRAL = True
            os.makedirs(CFG["bridge"], exist_ok=True)
            with open(os.path.join(CFG["bridge"], "bridge.json"), "w", encoding="utf-8") as f:
                json.dump(cfgx, f)
        task = {"type": "option", "owner_ai": "Claude", "context": "Which share fix goes first today?",
                "options": ["Remount", "Reboot"], "owner_choice": "A"}
        st, b = req("POST", "/api/bridge/task", json.dumps({"task": task}), W)
        check("a handoff task is recorded on a test site", st == 200 and json.loads(b)["ok"])
        st, b = req("GET", "/api/data/handoffs")
        hv = json.loads(b)["data"]
        check("handoffs show counts, never the owner's choice", hv["shadow"]["periods"][0]["tasks"] == 1 and
              "Remount" not in b.decode())
        st, b = req("GET", "/api/data/bridge")
        check("bridge settings and ladder are served on admin and test sites",
              st == 200 and json.loads(b)["ok"] and "ladder_names" in json.loads(b)["data"])

        _bridge().log_upscale(CFG["bridge"], "dev", "alpha", "fix the share", "Remount the share now.", 0,
                              "u-dev-20261114212100-a1b2c3")
        if EDITION == "owner":
            check("handoffs name the send target: a new chat in the Claude app",
                  hv["send"]["id"] == "claude-chat" and hv["send"]["base"].startswith("claude://claude.ai/new?q="))
            sent = {"id": "u-dev-20261114212100-a1b2c3", "target": "claude-chat", "via": "link", "edited": False, "chars": 22}
        else:
            check("adopter: handoffs offer no send target, even when an old setting names one", hv["send"] is None)
            st, b = req("POST", "/api/bridge/upscale-sent", json.dumps({"id": "u-dev-20261114212100-a1b2c3",
                        "target": "claude-chat", "via": "link", "edited": False, "chars": 22}), W)
            check("adopter: a send to a named provider is refused; only a copy is logged", st == 400)
            sent = {"id": "u-dev-20261114212100-a1b2c3", "target": "none", "via": "copy", "edited": False, "chars": 22}
        st, b = req("POST", "/api/bridge/upscale-sent", json.dumps(sent), W)
        st2, b2 = req("POST", "/api/bridge/upscale-sent", json.dumps(dict(sent, id="u-dev-20261114212100-ffffff")), W)
        st3, b3 = req("GET", "/api/data/upscale")
        uv = json.loads(b3)["data"]
        check("a send (owner) or copy (adopter) is logged by id and counted; an unknown id is refused",
              st == 200 and json.loads(b)["ok"] and st2 == 400 and "Remount" not in b3.decode()
              and (uv["sent"] == 1 if EDITION == "owner" else (uv["copied"] == 1 and uv["sent"] == 0)))
        st, b = req("POST", "/api/intake/discover", json.dumps({}), W)
        check("discovery route answers (needs boxes in the saved form)", st in (200, 400))
        ll = lock_lessons({"lessons": [{"id": "a", "title": "Open", "body": "x"},
                                       {"id": "b", "title": "Paid one", "tier": "subscriber", "body": "secret text"}]}, False)
        check("subscriber-only lessons keep their title, lose their body and show locked",
              ll["locked_count"] == 1 and ll["lessons"][1]["locked"] and "body" not in ll["lessons"][1]
              and ll["lessons"][0]["tier"] == "free" and "body" in ll["lessons"][0])
        check("subscribers see everything", lock_lessons({"lessons": [{"id": "b", "tier": "subscriber", "body": "y"}]}, True)["locked_count"] == 0)
        SITE = _sites().by_id(_sites().load())["prod"]
        st, b = req("POST", "/api/intake/save", json.dumps({"site": ex}), W)
        check("prod refuses control-plane writes (Setup moved to admin)", st == 403 and b"admin site" in b)
        st, b = req("POST", "/api/admin/promote", json.dumps({"from": "dev", "to": "preprod"}), W)
        check("prod refuses promotion", st == 403)
        st, b = req("GET", "/api/data/sites")
        check("prod does not serve the admin site's data", st == 200 and not json.loads(b)["ok"])
        st, b = req("POST", "/api/bridge/task", json.dumps({"task": task}), W)
        check("prod takes handoff tasks", st == 200 and json.loads(b)["ok"])
        SITE = _sites().by_id(_sites().load())["admin"]
        st, b = req("POST", "/api/bridge/task", json.dumps({"task": task}), W)
        check("the admin site does not run handoffs", st == 400)
        st, b = req("POST", "/api/bridge/upscale-sent", json.dumps(sent), W)
        check("the admin site does not log sends", st == 400)
        st, b = req("GET", "/api/data/handoffs")
        check("the admin site points handoffs to prod", not json.loads(b)["ok"])
        SITE = _sites().by_id(_sites().load())["dev"]
        for modname, filename in (("conuco_sites", "conuco_sites.py"), ("conuco_ai_bridge", "ai_bridge.py"),
                                  ("conuco_discovery", "discovery.py")):
            if not os.path.isfile(os.path.join(HERE, filename)):
                continue
            import contextlib
            import io as _io
            buf = _io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = _mod(modname, filename).self_test()
            check("%s self-test (%s)" % (filename, buf.getvalue().strip().splitlines()[-1]), rc == 0)
        st, b = req("GET", "/metrics")
        mt = b.decode("utf-8")
        check("metrics page", st == 200 and 'conuco_dashboard_info{version="%s"} 1' % VERSION in mt
              and 'conuco_metrics_section_ok{section="cards"} 1' in mt and "conuco_cards_open" in mt
              and 'conuco_bot_cards{bot="Scout",result="pass"} 1' in mt and "TKT-" not in mt)
        check("metrics lines well formed", all(re.match(r'^(# (HELP|TYPE) \S+ .+|[a-z_]+(\{[^{}]*\})? -?[0-9.e+-]+)$', ln)
                                               for ln in mt.strip().split("\n")))
        st, b = req("GET", "/metrics", headers={"Host": "host.docker.test:8770"})
        check("metrics container host name served", st == 200)
        st, b = req("GET", "/metrics", headers={"Host": "evil.example"})
        check("metrics bad host 403", st == 403)
        mm = _Metrics(); mm.add("x", 1, "h", {"a": 'q"u\\o\nt\re\x00'}); mm.add("x", "nan", "h"); mm.add("x", None, "h")
        check("metrics label escaping", mm.text().split("\n")[2] == 'x{a="q\\"u\\\\o t e "} 1' and mm.text().count("\n") == 3)
        big = _Metrics()
        try:
            for n in range(METRICS_MAX_SERIES + 1):
                big.add("y", n, "h", {"n": n})
            check("metrics section series cap", False)
        except OverflowError:
            check("metrics section series cap", True)
        st, b = req("GET", "/static/../server.py")
        check("traversal blocked", st == 404)
        st, b = req("GET", "/")
        check("index served", st == 200 and b"Conuco" in b)
        st, b = req("GET", "/api/card/TKT-12")
        cd = json.loads(b)
        check("card detail", st == 200 and cd["ok"] and cd["data"]["id"] == "TKT-12" and "Lane" in cd["data"]["props"])
        st, b = req("GET", "/api/card/..%2Fsecret")
        check("card id validated", st == 404)
        check("decision rows carry refs", all(isinstance(x.get("ref"), dict) for x in d_decisions()))

        seen = []

        class FakeConsole(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _out(self, obj, code=200, ctype="application/json"):
                body = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                seen.append(("GET", self.path, self.headers.get("X-Conuco")))
                self._out({"up": True, "version": "fake"})

            def do_POST(self):
                n = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(n)
                seen.append(("POST", self.path, self.headers.get("X-Conuco"), body))
                if self.path == "/api/chat":
                    return self._out(b'{"t": "conv", "v": 1}\n{"t": "piece", "c": "hi"}\n{"t": "done"}\n',
                                     ctype="application/x-ndjson")
                self._out({"id": 7, "status": "queued"})

        fake = ThreadingHTTPServer(("127.0.0.1", 0), FakeConsole)
        threading.Thread(target=fake.serve_forever, daemon=True).start()
        old_console = CFG["console"]
        CFG["console"] = "http://127.0.0.1:%d" % fake.server_address[1]
        try:
            st, b = req("GET", "/api/console/status")
            check("console relay read", st == 200 and json.loads(b)["version"] == "fake" and seen[-1][2] is None)
            st, b = req("POST", "/api/console/tasks", json.dumps({"prompt": "x"}),
                        {"Content-Type": "application/json", "X-Conuco": "1"})
            check("console relay write carries header", st == 200 and json.loads(b)["id"] == 7
                  and seen[-1][:3] == ("POST", "/api/tasks", "1"))
            st, b = req("POST", "/api/console/tasks", json.dumps({"prompt": "x"}), {"Content-Type": "application/json"})
            check("console write without header 403", st == 403)
            st, b = req("POST", "/api/console/sources/read", json.dumps({}), {"X-Conuco": "1"})
            check("console route not allowed 404", st == 404)
            st, b = req("GET", "/api/console/../../etc/passwd")
            check("console traversal 404", st == 404)
            st, b = req("POST", "/api/console/chat", json.dumps({"message": "hi"}),
                        {"Content-Type": "application/json", "X-Conuco": "1"})
            check("console chat streams", st == 200 and b.count(b"\n") == 3 and b'"piece"' in b)
        finally:
            CFG["console"] = old_console
            fake.shutdown()
        srv.shutdown()
        _CACHE.clear()
        reg = hw_load()
        check("hardware registry seeds 2 devices (tester: none)", [d["id"] for d in reg["devices"]] == ([] if EDITION == "tester" else ["mac-mini-shop", "home-nas"])
              and not reg["errors"])
        check("hardware launch URLs", hw_url("vnc", "h.example", 5900) == "vnc://h.example"
              and hw_url("https", "198.51.100.60", 5001) == "https://198.51.100.60:5001"
              and hw_url("smb", "198.51.100.60", 445, "home") == "smb://198.51.100.60/home"
              and hw_url("ssh", "h.example", 22, "", "u") == "ssh://u@h.example"
              and hw_url("rdp", "w1", 3389) == "rdp://full%20address=s:w1:3389")
        check("hardware malformed entry refused", hw_validate({"id": "x"}, 0)[1] is not None)

        check("lan cidr match", lan_client_ok("198.51.100.20", ["198.51.100.0/24"]) and not lan_client_ok("203.0.113.5", ["198.51.100.0/24"])
              and lan_client_ok("::ffff:198.51.100.9", ["198.51.100.0/24"]) and not lan_client_ok("junk", ["198.51.100.0/24"]))

        gsaved, lsaved = dict(GRAFANA), dict(LAN)

        class _FakeGrafana(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _answer(self):
                if self.path.startswith("/d/conuco-shop/redir"):
                    loc = {"a": "//evil.test/x", "b": "/\\evil.test/x", "c": "/d/conuco-shop/shop"}[self.path[-1]]
                    self.send_response(302); self.send_header("Location", loc); self.send_header("Content-Length", "0"); self.end_headers(); return
                body = json.dumps({"database": "ok", "version": "13.3.0", "method": self.command, "path": self.path,
                                   "host": self.headers.get("Host"), "cookie": self.headers.get("Cookie"),
                                   "data": {"activeTargets": [{"labels": {"job": "node"}, "health": "up"}]}}).encode()
                self.send_response(200); self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

            def do_GET(self):
                self._answer()

            def do_POST(self):
                self.rfile.read(int(self.headers.get("Content-Length") or 0)); self._answer()

        GRAFANA.update({"url": "http://127.0.0.1:9", "prom": "http://127.0.0.1:9"})
        _CACHE_M = d_metrics()
        check("metrics stopped stack is red, not an error", _CACHE_M["state"] == "red" and len(_CACHE_M["panels"]) == 6
              and not _CACHE_M["grafana"]["up"])
        _CACHE.pop("metrics", None)
        fsrv = ThreadingHTTPServer(("127.0.0.1", 0), _FakeGrafana)
        threading.Thread(target=fsrv.serve_forever, daemon=True).start()
        GRAFANA.update({"url": "http://127.0.0.1:%d" % fsrv.server_address[1], "prom": "http://127.0.0.1:%d" % fsrv.server_address[1]})
        LAN.update({"clients": ["127.0.0.0/8"], "hosts": ["mini.test"]})
        psrv = GrafanaServer(("127.0.0.1", 0), GrafanaLan)
        threading.Thread(target=psrv.serve_forever, daemon=True).start()
        try:
            good_expr = sorted(grafana_exprs())[0]

            def qbody(**over):
                item = {"refId": "A", "datasource": {"type": "prometheus", "uid": GRAFANA_DS_UID}, "expr": good_expr,
                        "maxDataPoints": 800, "intervalMs": 15000}
                item.update(over.pop("item", {}))
                doc = {"queries": [item] * over.pop("n", 1), "from": "1794000000000", "to": "1794010800000"}
                doc.update(over)
                return json.dumps(doc).encode()

            def greq(method, path, host="mini.test", body=None, origin="https://mini.test:%d" % GRAFANA["lan_port"]):
                c = http.client.HTTPConnection("127.0.0.1", psrv.server_address[1], timeout=10)
                c.request(method, path, body=(body if body is not None else qbody()) if method == "POST" else None,
                          headers={"Host": host, "Cookie": "grafana_session=x", "Origin": origin, "Content-Type": "application/json"})
                r = c.getresponse(); raw = r.read(); c.close()
                return r.status, raw, r.getheader("Location")
            st, raw, _ = greq("GET", "/d-solo/conuco-shop/shop?orgId=1&panelId=1&kiosk")
            got = json.loads(raw) if st == 200 else {}
            check("grafana lan GET passes through, cookie dropped", st == 200 and got.get("path", "").startswith("/d-solo/conuco-shop/shop?orgId=1")
                  and got.get("cookie") is None and got.get("host", "").startswith("127.0.0.1:"))
            check("grafana lan panel query POST allowed", len(grafana_exprs()) >= 12 and greq("POST", "/api/ds/query")[0] == 200)
            check("grafana lan query outside the panels refused",
                  greq("POST", "/api/ds/query", body=qbody(item={"expr": "up"}))[0] == 403
                  and greq("POST", "/api/ds/query", body=qbody(item={"datasource": {"type": "prometheus", "uid": "other"}}))[0] == 403
                  and greq("POST", "/api/ds/query", body=qbody(item={"datasource": {"type": "__expr__", "uid": GRAFANA_DS_UID}}))[0] == 403
                  and greq("POST", "/api/ds/query", body=qbody(n=9))[0] == 403
                  and greq("POST", "/api/ds/query", body=qbody(item={"maxDataPoints": 500000}))[0] == 403
                  and greq("POST", "/api/ds/query", body=qbody(to="1899999999999"))[0] == 403
                  and greq("POST", "/api/ds/query", body=b"{}")[0] == 403 and greq("POST", "/api/ds/query", body=b"[1")[0] == 403)
            check("grafana lan query from another origin refused", greq("POST", "/api/ds/query", origin="https://evil.test")[0] == 403
                  and greq("POST", "/api/ds/query", origin="http://mini.test:%d" % GRAFANA["lan_port"])[0] == 403
                  and greq("POST", "/api/ds/query", origin="https://mini.test:9999")[0] == 403
                  and greq("POST", "/api/ds/query", origin="null")[0] == 403)
            check("grafana lan query fields are a closed list",
                  greq("POST", "/api/ds/query", body=qbody(item={"datasourceId": 42}))[0] == 403
                  and greq("POST", "/api/ds/query", body=qbody(item={"datasourceId": 1, "range": True, "instant": False, "format": "time_series", "legendFormat": "x", "interval": ""}))[0] == 200
                  and greq("POST", "/api/ds/query", body=qbody(item={"expr": ["up"]}))[0] == 403
                  and greq("POST", "/api/ds/query", body=qbody(item={"instant": True}))[0] == 403
                  and greq("POST", "/api/ds/query", body=qbody(item={"queryType": "sql"}))[0] == 403
                  and greq("POST", "/api/ds/query", body=qbody(item={"exemplar": True}))[0] == 403
                  and greq("POST", "/api/ds/query", body=qbody(item={"somethingNew": 1}))[0] == 403
                  and greq("POST", "/api/ds/query", body=qbody(debug=True))[0] == 403
                  and greq("POST", "/api/ds/query", body=qbody(**{"from": "9" * 400}))[0] == 403
                  and greq("POST", "/api/ds/query", body=qbody(**{"from": 1794000000000}))[0] == 403)
            check("grafana lan annotations only for our dashboards, bounded",
                  greq("GET", "/api/annotations?dashboardUID=conuco-ops&from=1794000000000&to=1794010800000&limit=100")[0] == 200
                  and greq("GET", "/api/annotations")[0] == 403 and greq("GET", "/api/annotations?dashboardUID=other")[0] == 403
                  and greq("GET", "/api/annotations?dashboardUID=conuco-ops&limit=100000")[0] == 403
                  and greq("GET", "/api/annotations?dashboardUID=conuco-ops&tags=x")[0] == 403
                  and greq("GET", "/api/annotations?dashboardUID=conuco-ops&from=1794010800000&to=1794000000000")[0] == 403
                  and greq("GET", "/api/annotations?dashboardUID=conuco-ops&from=1&to=1794000000000")[0] == 403
                  and greq("GET", "/api/annotations?dashboardUID=conuco-ops&type=other")[0] == 403)
            time.sleep(0.3)
            base_open = psrv.open_count("127.0.0.1")
            held = []
            for _ in range(GRAFANA_MAX_CONNS_PER_CLIENT - base_open):
                hc = http.client.HTTPConnection("127.0.0.1", psrv.server_address[1], timeout=10)
                hc.request("GET", "/api/health", headers={"Host": "mini.test"}); hr = hc.getresponse(); hr.read(); held.append(hc)
            ninth = socket.create_connection(("127.0.0.1", psrv.server_address[1]), timeout=5)
            ninth.sendall(b"GET /api/health HTTP/1.1\r\nHost: mini.test\r\n\r\n")
            try:
                ninth_raw = ninth.recv(4096)
            except OSError:
                ninth_raw = b""
            ninth.close()
            other_ok = psrv.verify_request(object(), ("203.0.113.9", 1))
            for hc in held:
                hc.request("GET", "/api/health", headers={"Host": "mini.test"}); hr = hc.getresponse(); hr.read()
            still = hr.status
            for hc in held:
                hc.close()
            time.sleep(0.5)
            check("grafana lan one client holds at most %d connections; the next is closed unanswered; others are admitted" % GRAFANA_MAX_CONNS_PER_CLIENT,
                  ninth_raw == b"" and other_ok and still == 200 and psrv.open_count("127.0.0.1") <= base_open + 1)
            old_req = GRAFANA_CONN_REQUESTS
            globals()["GRAFANA_CONN_REQUESTS"] = 3
            lc = http.client.HTTPConnection("127.0.0.1", psrv.server_address[1], timeout=10)
            seen_close = []
            try:
                for _ in range(3):
                    lc.request("GET", "/api/health", headers={"Host": "mini.test"}); lr = lc.getresponse(); lr.read()
                    seen_close.append((lr.getheader("Connection") or "").lower())
            finally:
                lc.close(); globals()["GRAFANA_CONN_REQUESTS"] = old_req
            check("grafana lan a connection is closed after its request limit", seen_close == ["", "", "close"])
            pp = socket.create_connection(("127.0.0.1", psrv.server_address[1]), timeout=10)
            pp.sendall(b"DELETE /api/x HTTP/1.1\r\nHost: mini.test\r\nContent-Length: 4\r\n\r\nabcd"
                       b"GET /api/health HTTP/1.1\r\nHost: mini.test\r\n\r\n")
            ppraw = b""
            while True:
                part = pp.recv(65536)
                if not part:
                    break
                ppraw += part
            pp.close()
            pq = socket.create_connection(("127.0.0.1", psrv.server_address[1]), timeout=10)
            pq.sendall(b"POST /api/ds/query HTTP/1.1\r\nHost: mini.test\r\nContent-Length: 2\r\nContent-Length: 2\r\n\r\n{}"
                       b"GET /api/health HTTP/1.1\r\nHost: mini.test\r\n\r\n")
            pqraw = b""
            while True:
                part = pq.recv(65536)
                if not part:
                    break
                pqraw += part
            pq.close()
            check("grafana lan a second request sent behind a refusal or bad framing gets no answer",
                  ppraw.count(b"HTTP/1.1 ") == 1 and ppraw.startswith(b"HTTP/1.1 403") and b"database" not in ppraw
                  and pqraw.count(b"HTTP/1.1 ") == 1 and pqraw.startswith(b"HTTP/1.1 400") and b"database" not in pqraw)
            check("grafana lan routes outside the panels refused",
                  greq("GET", "/api/datasources/proxy/uid/conuco-prom/api/v1/query?query=up")[0] == 403
                  and greq("GET", "/api/search")[0] == 403 and greq("GET", "/api/datasources")[0] == 403
                  and greq("GET", "/d/other-board/x")[0] == 403 and greq("GET", "/explore")[0] == 403
                  and greq("GET", "/public/build/app.js")[0] == 200 and greq("GET", "/api/dashboards/uid/conuco-ops")[0] == 200)
            check("grafana lan other POST refused", greq("POST", "/login")[0] == 403 and greq("POST", "/api/dashboards/db")[0] == 403)
            check("grafana lan wrong host 421, DELETE 403", greq("GET", "/", host="other.test")[0] == 421 and greq("DELETE", "/api/x")[0] == 403)
            check("grafana lan encoded traversal 404", greq("GET", "/public/%2e%2e/%2e%2e/etc/passwd")[0] == 404
                  and greq("GET", "/public/%252e%252e/x")[0] == 404)
            check("grafana lan off-site redirect not passed on", greq("GET", "/d/conuco-shop/redira")[0] == 302
                  and greq("GET", "/d/conuco-shop/redira")[2] is None and greq("GET", "/d/conuco-shop/redirb")[2] is None
                  and greq("GET", "/d/conuco-shop/redirc")[2] == "/d/conuco-shop/shop")
            kc = http.client.HTTPConnection("127.0.0.1", psrv.server_address[1], timeout=10)
            codes = []
            for _ in range(3):
                kc.request("GET", "/api/health", headers={"Host": "mini.test"})
                kr = kc.getresponse(); kr.read(); codes.append((kr.status, kr.version))
            kc.close()
            check("grafana lan keep-alive serves three requests on one connection", codes == [(200, 11)] * 3)

            def gclose(method, path, extra):
                c = http.client.HTTPConnection("127.0.0.1", psrv.server_address[1], timeout=10)
                c.putrequest(method, path, skip_host=True); c.putheader("Host", "mini.test")
                for k, v in extra.items():
                    c.putheader(k, v)
                c.endheaders()
                r = c.getresponse(); r.read(); c.close()
                return r.status, (r.getheader("Connection") or "").lower()
            check("grafana lan chunked, Expect and GET-with-body refused and closed",
                  gclose("POST", "/api/ds/query", {"Transfer-Encoding": "chunked"}) == (400, "close")
                  and gclose("POST", "/api/ds/query", {"Expect": "100-continue", "Content-Length": "2"}) == (417, "close")
                  and gclose("GET", "/api/health", {"Content-Length": "5"}) == (400, "close"))
            check("grafana lan Content-Length must be one plain number",
                  gclose("POST", "/api/ds/query", {"Content-Length": "+2"})[0] == 400
                  and gclose("POST", "/api/ds/query", {})[0] == 400
                  and gclose("POST", "/api/ds/query", {"Content-Length": "2", "content-length": "3"}) == (400, "close"))
            ex = socket.create_connection(("127.0.0.1", psrv.server_address[1]), timeout=10)
            ex.sendall(b"POST /api/ds/query HTTP/1.1\r\nHost: mini.test\r\nExpect: 100-continue\r\nContent-Length: 2\r\n\r\n")
            exraw = b""
            while True:
                part = ex.recv(65536)
                if not part:
                    break
                exraw += part
            ex.close()
            hd = socket.create_connection(("127.0.0.1", psrv.server_address[1]), timeout=10)
            hd.sendall(b"HEAD /api/health HTTP/1.1\r\nHost: mini.test\r\n\r\n")
            hdraw = b""
            while True:
                part = hd.recv(65536)
                if not part:
                    break
                hdraw += part
            hd.close()
            check("grafana lan Expect gets no 100 Continue, HEAD refusal has no body",
                  b" 100 " not in exraw and exraw.startswith(b"HTTP/1.1 417") and exraw.count(b"HTTP/1.") == 1
                  and hdraw.startswith(b"HTTP/1.1 403") and hdraw.endswith(b"\r\n\r\n"))
            check("grafana lan refused methods close the connection",
                  gclose("DELETE", "/api/x", {"Content-Length": "9"}) == (403, "close") and gclose("PUT", "/api/x", {}) == (403, "close")
                  and gclose("POST", "/login", {"Content-Length": "9"}) == (403, "close"))
            def wire(port, host="mini.test"):
                sk = socket.create_connection(("127.0.0.1", port), timeout=10)
                sk.sendall(("GET /healthz HTTP/1.0\r\nHost: %s\r\n\r\n" % host).encode())
                raw = b""
                while True:
                    part = sk.recv(65536)
                    if not part:
                        break
                    raw += part
                sk.close()
                return raw
            LAN.update({"clients": ["203.0.113.0/24"]})
            l2 = ThreadingHTTPServer(("127.0.0.1", 0), LanHandler)
            threading.Thread(target=l2.serve_forever, daemon=True).start()
            w1, w2 = wire(l2.server_address[1]), wire(psrv.server_address[1])
            l2.shutdown()
            check("lan refusal is the only answer on the wire (client outside the networks gets no content)",
                  w1.count(b"HTTP/1.") == 1 and w1.startswith(b"HTTP/1.0 403") and b"version" not in w1
                  and w2.count(b"HTTP/1.") == 1 and b" 403 " in w2.split(b"\r\n")[0] and b"database" not in w2)
            check("grafana lan client outside the allowed networks 403", greq("GET", "/")[0] == 403)
        finally:
            psrv.shutdown(); fsrv.shutdown()
            GRAFANA.clear(); GRAFANA.update(gsaved); LAN.clear(); LAN.update(lsaved); _CACHE.pop("metrics", None)
        saved = dict(LAN)
        LAN.update({"clients": ["127.0.0.0/8"], "hosts": ["mini.test"]})
        lsrv = ThreadingHTTPServer(("127.0.0.1", 0), LanHandler)
        threading.Thread(target=lsrv.serve_forever, daemon=True).start()
        try:
            def lreq(method, path, host="mini.test"):
                c = http.client.HTTPConnection("127.0.0.1", lsrv.server_address[1], timeout=10)
                c.request(method, path, body=b"{}" if method == "POST" else None,
                          headers={"Host": host, "X-Conuco": "1", "Content-Type": "application/json"})
                r = c.getresponse(); r.read(); c.close()
                return r.status
            check("lan health served", lreq("GET", "/healthz") == 200)
            check("lan index served", lreq("GET", "/") == 200)
            check("lan other host 421", lreq("GET", "/healthz", host="evil.test") == 421)
            check("lan post refused", lreq("POST", "/api/approve") == 403)
            check("lan delete refused", lreq("DELETE", "/api/console/x") == 403)
            check("lan holdings refused", lreq("GET", "/api/data/holdings") == 403)
            check("lan intake (site map) refused", lreq("GET", "/api/data/intake") == 403)
            check("lan console refused", lreq("GET", "/api/console/status") == 403)
            check("lan metrics refused", lreq("GET", "/metrics") == 403)
            check("lan serves listed routes only", lreq("GET", "/api/data/freeze") == 200 and lreq("GET", "/api/data/%68oldings") == 404
                  and lreq("GET", "/api/hardware/rdp/x/1") == 403 and lreq("GET", "/api/nope") == 403
                  and lreq("GET", "/static//x") == 404 and lreq("GET", "/api/data/nope") == 403)
            check("lan route shapes", lreq("GET", "/api/card/TKT-12/extra") == 403 and lreq("GET", "/api/layout/a/b") == 403
                  and lreq("GET", "/static/.hidden") == 403 and lreq("GET", "/static/app.js") == 200
                  and lreq("GET", "/api/layout/" + up_layout) == 200 and lreq("GET", "/api/card/TKT-12") in (200, 404))
            check("lan refuses every other method", all(lreq(mth, "/healthz") == 403 for mth in ("PUT", "PATCH", "OPTIONS", "HEAD")))

            def lwire(raw):
                sk = socket.create_connection(("127.0.0.1", lsrv.server_address[1]), timeout=10)
                sk.sendall(raw); got = b""
                while True:
                    part = sk.recv(65536)
                    if not part:
                        break
                    got += part
                sk.close()
                return got
            wires = [lwire(b"GET /healthz HTTP/1.0\r\nHost: evil.test\r\n\r\n"),
                     lwire(b"GET /api/data/holdings HTTP/1.0\r\nHost: mini.test\r\n\r\n"),
                     lwire(b"POST /api/approve HTTP/1.0\r\nHost: mini.test\r\nContent-Length: 2\r\n\r\n{}"),
                     lwire(b"PUT /healthz HTTP/1.0\r\nHost: mini.test\r\n\r\n")]
            check("lan refusals are the only answer on the wire (host, blocked route, POST, PUT)",
                  all(w.count(b"HTTP/1.") == 1 and b"version" not in w and b"holdings\"" not in w for w in wires)
                  and [w.split(b" ")[1] for w in wires] == [b"421", b"403", b"403", b"403"])
            LAN["clients"] = ["10.0.0.0/8"]
            check("lan client outside cidr refused", lreq("GET", "/healthz") == 403)
        finally:
            lsrv.shutdown()
            LAN.clear(); LAN.update(saved)
        saved = dict(LAN)
        LAN["clients"] = []
        check("lan off unless fully configured", start_lan() is None)
        LAN.clear(); LAN.update(saved)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        si = sys.modules.get("conuco_site_intake")
        if si is not None and "si_real_sys" in locals():
            si.SYS, si.run_check = si_real_sys, si_real_check
    auth_self_test(check)
    bug_self_test(check)
    _adopter().self_test(check)
    adopter_http_self_test(check)
    GATE = gate_real
    LOCAL_MODELS = models_real
    DATA.clear()
    DATA.update(feeds_real)
    SITE = site_real
    for name, ok in results:
        print(("PASS " if ok else "FAIL ") + name)
    bad = [n for n, ok in results if not ok]
    print("%d/%d passed" % (len(results) - len(bad), len(results)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Conuco v1 dashboard")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--catalog", action="store_true")
    ap.add_argument("--port", type=int, default=CFG["port"])
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.catalog:
        if OVERLAY or not LOCAL_MODELS:
            sys.stderr.write("--catalog rebuilds the upstream catalog: unset CONUCO_OVERLAY and CONUCO_LOCAL_MODELS\n")
            return 2
        with open(os.path.join(widgets_dir(), "CATALOG.json"), "w") as f:
            json.dump(_read_widgets(widgets_dir(), (), local_filter=False), f, indent=2)
        print("catalog written")
        return 0
    try:
        if not isinstance(layout(CFG["layout"]).get("pages"), dict):
            raise ValueError("no pages object")
    except Exception as error:
        sys.stderr.write("layout %s cannot be used: %s\n" % (CFG["layout"], str(error)[:160]))
        return 2
    global REQUEST_LOG
    REQUEST_LOG = open_request_log(request_log_path())
    if REQUEST_LOG is not None:
        sys.stderr.write("%s request log: %s (rotates at %d bytes, %d kept)\n" % (iso(), request_log_path(), REQUEST_LOG_MAX_BYTES, REQUEST_LOG_BACKUPS))
    if EDITION == "tester":
        _adopter().start_scheduler()
    else:
        warm_cards()
        warm_brain()
    start_lan()
    srv = ThreadingHTTPServer((CFG["host"], a.port), Handler)
    sys.stderr.write("%s Conuco dashboard %s, %s site, on http://%s:%d\n" % (iso(), VERSION, SITE["label"], CFG["host"], a.port))
    srv.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
