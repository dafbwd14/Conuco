#!/usr/bin/env python3
pass













import ast
import argparse
import base64
import csv
import concurrent.futures
import datetime
import errno
import fcntl
import hashlib
import http.client
import inspect
import io
import ipaddress
import glob
import gzip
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
import sqlite3
import ssl
import secrets
import stat
import subprocess
import sys
import tempfile
import threading
import time
import types
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlparse, unquote

VERSION = "1.72.1"
RELEASE_NAME = "Conuco v1"
HERE = os.path.dirname(os.path.abspath(__file__))


def conuco_home(part):
    pass
    return os.path.join(os.path.abspath(os.path.expanduser(os.environ.get("CONUCO_HOME") or "~/.conuco")), part)


CFG = {


    "host": os.environ.get("CONUCO_BIND") or "127.0.0.1",
    "port": 8770,
    "nas": "/mnt/BrainDrive",
    "keep": "",
    "db": "/mnt/DataDrive",
    "investments": "/mnt/DataDrive/investments",
    "quotes": True,
    "release": os.path.expanduser("~/conuco-code/release-repo"),
    "farm": os.path.expanduser("~/conuco-code/tools-repo"),
    "beta": os.path.expanduser("~/conuco/beta"),
    "behique_index": os.path.expanduser("~/.alpha/index"),
    "brain": os.path.expanduser("~/brain-git"),
    "console": "http://127.0.0.1:8765",
    "agents": os.path.expanduser("~/Library/LaunchAgents"),
    "ollama": os.environ.get("CONUCO_OLLAMA_URL")
    or "http://127.0.0.1:11434",
    "layout": "owner",
    "hardware": os.path.join(HERE, "data", "hardware.json"),
    "site_dir": conuco_home("site"),

    "runner": os.path.expanduser("~/.conuco/runner"),
    "sites_base": os.path.expanduser("~/Library/Application Support/conuco-dashboard"),
    "bridge": conuco_home("bridge"),

    "apps": os.environ.get("CONUCO_APPS") or os.path.expanduser("~/conuco/apps"),
    "bridge_inbox": os.path.expanduser("~/.conuco/bridge/inbox"),
    "brand": conuco_home("brand.json"),
    "subscription": conuco_home("subscription.json"),

    "core": conuco_home("core"),

    "kill": os.path.expanduser("~/.conuco/runner/KILL.json"),

    "outage_feed": os.path.expanduser("~/conuco/health/outage-recovery/latest.json"),

    "request_log": os.environ.get("CONUCO_REQUEST_LOG"),

    "nas_server": (os.environ.get("CONUCO_NAS_SERVER") or "")
    .strip()
    .lower(),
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


    CFG["nas"] = conuco_home("data/brain")
    CFG["db"] = conuco_home("data/db")
    CFG["runner"] = conuco_home("runner")
    CFG["kill"] = conuco_home("runner/KILL.json")
    CFG["bridge_inbox"] = conuco_home("bridge/inbox")
    CFG["apps"] = os.environ.get("CONUCO_APPS") or conuco_home("apps")
    CFG["investments"] = os.path.join(CFG["db"], "investments")
    CFG["layout"] = "starter"
    CFG["quotes"] = (
        os.environ.get("CONUCO_QUOTES") == "1"
    )
    os.environ.setdefault("CONUCO_LOCAL_MODELS", "0")

if os.environ.get("CONUCO_BRAIN_SHARE"):
    CFG["nas"] = os.path.expanduser(os.environ["CONUCO_BRAIN_SHARE"])
if os.environ.get("CONUCO_DB_SHARE"):
    CFG["db"] = os.path.expanduser(os.environ["CONUCO_DB_SHARE"])
    CFG["investments"] = os.path.join(CFG["db"], "investments")
OVERLAY = _overlay_dir()
OVERLAY_STATIC = frozenset(
    ("tokens.css", "favicon.svg", "logo-mark.svg", "logo-tree.svg", "logo-trunk.svg", "logo-trunk-noring.svg")
)
LOCAL_MODELS = _local_models()
LOCAL_MODEL_DATA = frozenset(("console", "ollama", "training", "bridge", "handoffs", "upscale"))
LOCAL_MODEL_WIDGETS = frozenset(
    ("conuco-console", "ai-bridge", "handoffs", "shadow-scores", "upscale-usage", "training")
)
LOCAL_MODEL_WRITES = frozenset(
    (
        "/api/bridge/save",
        "/api/bridge/task",
        "/api/bridge/upscale",
        "/api/bridge/upscale-sent",
        "/api/shadow/reveal",
        "/api/shadow/promote",
    )
)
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






TAILNET_NETS = (ipaddress.ip_network("100.64.0.0/10"),)
MOBILE_HOME = os.path.expanduser(
    os.environ.get("CONUCO_MOBILE_HOME") or conuco_home("mobile")
)
MOBILE_KEYS = (
    "CONUCO_DASHBOARD_MOBILE_ADDR",
    "CONUCO_DASHBOARD_MOBILE_HOSTS",
    "CONUCO_DASHBOARD_MOBILE_TLS_CERT",
    "CONUCO_DASHBOARD_MOBILE_TLS_KEY",
    "CONUCO_DASHBOARD_MOBILE_CA",
    "CONUCO_DASHBOARD_MOBILE_CLIENTS",
    "CONUCO_DASHBOARD_MOBILE_ENROL",
)


def mobile_env_file(path, environ=None):
    pass



    environ = os.environ if environ is None else environ
    if any(environ.get(k) for k in MOBILE_KEYS):
        return {}, ""
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return {}, ""
    except OSError as error:
        return {}, "phone settings unreadable: %s" % type(error).__name__
    if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o022:
        return {}, "phone settings refused: not a regular file of this user, or writable by others"
    out = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f.read(16384).splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            k, _, v = line.partition("=")
            if k not in MOBILE_KEYS or not re.fullmatch(r"[A-Za-z0-9._:/,@+ -]{0,400}", v):
                return {}, "phone settings refused: line %s is not a phone setting" % re.sub(r"[^A-Za-z0-9_]", "", k)[
                    :40
                ]
            out[k] = v
    return out, ""


_MOBILE_FILE, MOBILE_FILE_PROBLEM = mobile_env_file(os.path.join(MOBILE_HOME, "dashboard-mobile.env"))


def _menv(key, default=""):
    return os.environ.get(key) or _MOBILE_FILE.get(key) or default


MOBILE = {
    "addr": _menv("CONUCO_DASHBOARD_MOBILE_ADDR").strip(),
    "port": 8773,
    "grafana_port": 8779,
    "enrol_port": 8778,
    "enrol": _menv("CONUCO_DASHBOARD_MOBILE_ENROL", "1").strip() == "1",
    "clients": [c.strip() for c in _menv("CONUCO_DASHBOARD_MOBILE_CLIENTS", "100.64.0.0/10").split(",") if c.strip()],
    "hosts": [h.strip().lower() for h in _menv("CONUCO_DASHBOARD_MOBILE_HOSTS").split(",") if h.strip()],
    "cert": _menv("CONUCO_DASHBOARD_MOBILE_TLS_CERT"),
    "key": _menv("CONUCO_DASHBOARD_MOBILE_TLS_KEY"),
    "ca": _menv("CONUCO_DASHBOARD_MOBILE_CA"),
}
MOBILE_STATE = {}
LOCAL_CLIENTS = {"127.0.0.1", "::1"} | {
    a.strip() for a in (os.environ.get("CONUCO_LOCAL_CLIENTS") or "").split(",") if a.strip()
}


def local_client(ip):
    pass
    return ip in LOCAL_CLIENTS


LAN_BLOCKED_DATA = {
    "dispositions",
    "holdings",
    "console",
    "intake",
    "sites",
    "deployments",
    "bridge",
    "handoffs",
    "upscale",
    "onboarding",
    "infra",
    "core_intake",
    "guardrails",
    "updates",
    "update_check",
    "branding",
    "roles",
    "killswitch",
    "mobile",
    "apps",
}






MOBILE_DATA = frozenset(("handoffs",))
MOBILE_WRITES = frozenset(("/api/bridge/upscale", "/api/bridge/upscale-sent"))




GRAFANA = {
    "url": "http://127.0.0.1:3300",
    "prom": "http://127.0.0.1:9390",
    "lan_port": int(os.environ.get("CONUCO_DASHBOARD_GRAFANA_LAN_PORT") or 8772),
    "uid": "conuco-shop",
}

GRAFANA_PANELS = [
    {"id": 1, "title": "CPU busy (container VM)", "w": 6},
    {"id": 2, "title": "Memory used (container VM)", "w": 6},
    {"id": 3, "title": "Disk used (container VM)", "w": 6},
    {"id": 4, "title": "Network (container VM)", "w": 6},
    {"id": 5, "title": "Container CPU", "w": 6},
    {"id": 6, "title": "Container memory", "w": 6},
]

GRAFANA_FARM = {"uid": "conuco-ops", "range": "now-7d"}
GRAFANA_FARM_PANELS = [
    {"id": 1, "title": "Usage: weekly burn by service", "w": 6},
    {"id": 2, "title": "Usage: local share and plan use", "w": 6},
    {"id": 3, "title": "Scores: pass rate by bot (30 days)", "w": 6},
    {"id": 4, "title": "Stall time: open cards", "w": 6},
    {"id": 5, "title": "Pipe health: jobs and probes", "w": 6},
    {"id": 6, "title": "Brain telemetry", "w": 6},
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
    % (GRAFANA_BOARDS, GRAFANA_BOARDS, GRAFANA_BOARDS)
)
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
    if (
        not all(re.fullmatch(r"[0-9]{1,16}", qs[k][0]) for k in ("from", "to", "limit") if k in qs)
        or int(qs.get("limit", ["100"])[0]) > 200
    ):
        return False
    if ("from" in qs) != ("to" in qs) or (
        "from" in qs and not 0 < int(qs["to"][0]) - int(qs["from"][0]) <= GRAFANA_MAX_RANGE_MS
    ):
        return False
    return qs.get("matchAny", ["false"])[0] in ("true", "false") and qs.get("type", ["annotation"])[0] in (
        "annotation",
        "alert",
    )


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


class SiteServer(ThreadingHTTPServer):
    pass


    request_queue_size = 128


class GrafanaServer(ThreadingHTTPServer):
    pass



    daemon_threads = True

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._open, self._open_lock = {}, threading.Lock()

    def verify_request(self, request, client_address):
        who = client_address[0]
        with self._open_lock:
            if (
                len(self._open) >= GRAFANA_MAX_CONNS
                or sum(1 for v in self._open.values() if v == who) >= GRAFANA_MAX_CONNS_PER_CLIENT
            ):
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
        if (
            not isinstance(ds, dict)
            or set(ds) - {"type", "uid"}
            or ds.get("uid") != GRAFANA_DS_UID
            or ds.get("type", "prometheus") != "prometheus"
        ):
            return False, "datasource"
        if "datasourceId" in item and (isinstance(item["datasourceId"], bool) or item["datasourceId"] != GRAFANA_DS_ID):
            return False, "datasource"
        if not isinstance(item.get("expr"), str) or item["expr"] not in allowed:
            return False, "expression is not a panel query"
        pts = item.get("maxDataPoints")
        if pts is not None and (
            not isinstance(pts, int) or isinstance(pts, bool) or not 1 <= pts <= GRAFANA_MAX_POINTS
        ):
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


CARD_FIELDS = (
    "ID",
    "Task",
    "Producer",
    "Verification result",
    "Updated",
    "Status",
    "Lane",
    "Owner",
    "Next owner",
    "Environment",
    "Result",
    "Pod",
)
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
PROC = {
    "claude": "/Applications/Claude.app/",
    "grok": "/Applications/Chat bot app.app/",
    "cursor": "/Applications/Cursor.app/",
    "tailscale": "/Applications/Tailscale.app/",
    "vscodium": "/Applications/VSCodium.app/",
}

APP_PATH = {"tailscale": "/Applications/Tailscale.app", "vscodium": "/Applications/VSCodium.app"}


PROBE = ("keycloak", "mca", "academy", "grafana", "unifi")
WRITE_LOCK = threading.Lock()
_CACHE = {}
_CACHE_LOCK = threading.Lock()
TKT_RE = re.compile(r"\bTKT-(\d+)\b")
SHA_RE = re.compile(r"SHA-256:?\s*`?([0-9a-f]{64})")
ITEM_RE = re.compile(r"^## (A\d+[a-z]?)(\.|(?= )|$)\s*(.*)$")



STATE_RE = re.compile(r"^- State:\s*(.+)$", re.M)
HEAD_STATUS_RE = re.compile(
    r"^(?:\([^)]*\)\s*)?(APPROVED|APPLIED|DONE|CLOSED|FAILED|RECORDED|IN PROGRESS|OPEN|WAITING(?: ON)? OWNER)\b"
)
WAITS_RE = re.compile(r"WAITING(?: ON)? OWNER")


STATE_WAIT_RE = re.compile(r"^(?:A\d+[a-z]?-N\d+[:,]?\s+)?(?:WAITING(?: ON)? OWNER|OPEN)\b")
PAGE_ID_RE = re.compile(r"^[0-9a-f]{8}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{12}$")


def now_et():
    pass
    return datetime.datetime.now().astimezone()


def iso(t=None):
    return (t or now_et()).isoformat(timespec="seconds")


def cached(key, ttl, fn, clock=time.time):
    with _CACHE_LOCK:
        hit = _CACHE.get(key)
        if hit and clock() - hit[0] < ttl:
            return hit[1]
    value = fn()
    with _CACHE_LOCK:
        _CACHE[key] = (clock(), value)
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
    return {
        "id": p.get("ID") or os.path.basename(path)[:-5],
        "page_id": d.get("page_id", ""),
        "task": (p.get("Task") or "")[:160],
        "lane": p.get("Lane") or "",
        "status": p.get("Status") or "",
        "owner": p.get("Owner") or "",
        "next_owner": p.get("Next owner") or "",
        "producer": p.get("Producer") or "",
        "verification": p.get("Verification result") or "",
        "updated": p.get("Updated") or d.get("last_edited_time") or "",
        "environment": p.get("Environment") or "",
        "props": {k: (p.get(k) or "")[-600:] for k in CARD_FIELDS},
    }


def _kept(name, shape):
    pass

    try:
        with open(os.path.join(CFG["keep"], name + ".json"), encoding="utf-8") as f:
            doc = json.load(f)
        return doc["rows"] if CFG["keep"] and doc["shape"] == shape and isinstance(doc["rows"], dict) else {}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def _keep(name, shape, rows):
    pass
    if not CFG["keep"]:
        return
    tmp = os.path.join(CFG["keep"], ".%s.%d.%d" % (name, os.getpid(), threading.get_ident()))
    try:
        os.makedirs(CFG["keep"], mode=0o700, exist_ok=True)
        with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            json.dump({"shape": shape, "rows": rows}, f)
        os.replace(tmp, os.path.join(CFG["keep"], name + ".json"))
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass


KEEP_CHECK_DAYS = 30


def _check_due(key, checked, days=KEEP_CHECK_DAYS):
    pass

    today = int(time.time() // 86400)
    return checked != today and (today + int(hashlib.sha256(key.encode()).hexdigest()[:8], 16)) % days == 0


_CARD_ID_RE = re.compile(r"^TKT-\d{1,9}$")
_CARD_ROWS = {}


def _cards_from_index():
    pass





    shape = "2 " + " ".join(CARD_FIELDS)
    if not _CARD_ROWS:
        _CARD_ROWS.update({k: v for k, v in _kept("cards", shape).items() if isinstance(v, list) and len(v) == 3})
    try:
        doc = read_json(nas("board", "export", "index.json"))
    except (OSError, ValueError):
        return None
    listed = doc.get("cards") if isinstance(doc, dict) and not doc.get("partial") else None
    if not isinstance(listed, list) or not listed:
        return None
    out, seen, changed = [], set(), False
    for entry in listed:
        cid = entry.get("id") if isinstance(entry, dict) else None
        if not isinstance(cid, str) or not _CARD_ID_RE.match(cid) or cid in seen:
            continue
        seen.add(cid)
        stamp = entry.get("last_edited_time") or ""
        hit = _CARD_ROWS.get(cid)
        if not (hit and stamp and hit[0] == stamp) or _check_due(cid, hit[2]):
            path = nas("board", "export", "cards", cid + ".json")
            try:
                card = read_json(path)

                row, day = _card_row(path, card), int(time.time() // 86400)
                hit = _CARD_ROWS[cid] = [card.get("last_edited_time") or "", row, day]
                changed = True
            except Exception:
                pass
        if hit:
            out.append(hit[1])
    for cid in set(_CARD_ROWS) - seen:
        del _CARD_ROWS[cid]
    if changed:
        _keep("cards", shape, _CARD_ROWS)
    return out or None


def _build_cards():
    rows = _cards_from_index()
    if rows is not None:
        return rows
    if os.environ.get("CONUCO_CONTAINER") == "1":
        if _CARD_ROWS:
            return [hit[1] for hit in _CARD_ROWS.values()]
        if os.path.isfile(nas("board", "export", "index.json")):
            raise NotAvailable("the board export's card index cannot be used right now; trying again shortly")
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


def _cards_rebuild_bg():
    pass


    def run():
        try:
            value = _build_cards()
            with _CACHE_LOCK:
                _CACHE["cards"] = (time.monotonic(), value)
        except Exception:
            pass
        finally:
            _CARDS_BUILD.release()

    try:
        threading.Thread(target=run, daemon=True, name="cards-rebuild").start()
        return True
    except Exception:
        return False


def load_cards():





    with _CACHE_LOCK:
        hit = _CACHE.get("cards")
    if hit and time.monotonic() - hit[0] < 120:
        return hit[1]
    if hit:
        if not _CARDS_BUILD.acquire(blocking=False):

            with _CACHE_LOCK:
                latest = _CACHE.get("cards")
            if latest and time.monotonic() - latest[0] < 1800:
                return latest[1]
            raise NotAvailable("no card list under 30 minutes old yet; a rebuild is running, try again shortly")
        if time.monotonic() - hit[0] < 1800 and _cards_rebuild_bg():


            return hit[1]
        try:
            return cached("cards", 120, _build_cards, clock=time.monotonic)
        finally:
            _CARDS_BUILD.release()
    with _CARDS_BUILD:
        return cached("cards", 120, _build_cards, clock=time.monotonic)


def warm_cards(period=90):
    pass

    def loop():
        while True:
            try:
                with _CARDS_BUILD:
                    value = _build_cards()
                    with _CACHE_LOCK:
                        _CACHE["cards"] = (time.monotonic(), value)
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
    if (ttl is not None and hit and time.time() - hit[0] < ttl) or (
        failed_at is not None and time.monotonic() - failed_at < WARM_RETRY_S
    ):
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
        todo = [
            f
            for f in (d_brain_index, d_brain_board, d_brain_graph, d_knowledge, d_suggestions)
            if f.__name__ not in _WARM_STARTED
        ]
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




_TS_FRAC = re.compile(r"(\d\d:\d\d:\d\d)\.(\d+)")


def parse_ts(text):
    s = _TS_FRAC.sub(
        lambda m: m.group(1) + "." + (m.group(2) + "000000")[:6], str(text).replace("Z", "+00:00"), count=1
    )
    try:
        return datetime.datetime.fromisoformat(s)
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
        rows.append(
            {
                "lane": lane,
                "cards_7d": len(cards),
                "pass": ok,
                "fail": bad,
                "pending": pend,
                "score": score,
                "state": state,
                "provisional": True,
            }
        )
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
        branches.append(
            {
                "name": pod,
                "bots": [
                    {
                        "name": b,
                        "awake": b.lower() in awake,
                        "cards": counts.get(b, 0),
                        "env": bot_directory()[b]["env"],
                    }
                    for b in bots
                ],
            }
        )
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
            needs = (
                ("OPEN" in st or "WAITING" in st or pending)
                and not st.startswith(("DONE", "CLOSED"))
                and "APPROVED" not in st
            )
            state = states[-1].strip() if states else status
            if states and state.upper().startswith(("CLOSED", "DONE", "APPLIED", "APPROVED")):
                needs = False
            decided = True
        else:
            title = re.sub(r"^NOTE\s*", "", head).strip() or head
            hm = HEAD_STATUS_RE.match(title)
            title = re.sub(r"^\([^)]*\)\s*", "", title).strip()
            state = states[-1].strip() if states else (hm.group(1) if hm else "")
            status = (
                hm.group(1)
                if hm
                else (WAITS_RE.search(state.upper()) and "WAITING ON OWNER")
                or state.split(".")[0].split("(")[0].strip()[:40]
                or "NOTE"
            )
            su = state.upper()
            needs = bool(STATE_WAIT_RE.match(su))

            decided = bool(states) or (bool(hm) and not note)
        it = by_id.get(s["id"])
        if it is None:
            it = {
                "id": s["id"],
                "status": status,
                "title": title,
                "state": state,
                "needs_owner": needs,
                "notes": 0,
                "_bodies": [body],
                "_last": body,
            }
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
        it["cards"] = sorted(
            set("TKT-" + n for n in TKT_RE.findall(it["title"] + "\n" + body)), key=lambda s: int(s[4:])
        )
        sha = SHA_RE.search(body)
        it["sha256"] = sha.group(1) if sha else ""
    return items


DASH_RE = re.compile(
    r'^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) ET Owner words \(home server dashboard, (APPROVE|HOLD|DISAPPROVE)\): "(.*?)"', re.M
)




APPENDED_RE = re.compile(
    r"^- \((A\d+[a-z]?)\) (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) ET Owner words \(home server dashboard, "
    r'(APPROVE|HOLD|DISAPPROVE)\): "(.*?)"',
    re.M,
)


def d_queue():
    text = read_text(nas("board", "approvals", "QUEUE.md"))
    items = parse_queue(text)
    extra = {}
    for item_id, at, dec, words in APPENDED_RE.findall(text):
        extra.setdefault(item_id, []).append((at, dec, words))
    for it in items:
        hits = DASH_RE.findall(it.pop("_dash_src", it["body"])) + extra.get(it["id"], [])
        hits.sort(key=lambda h: h[0])
        it["dashboard"] = {"at": hits[-1][0], "decision": hits[-1][1].lower(), "words": hits[-1][2]} if hits else None
    return items


def parse_register(text):
    rows = []
    for line in text.splitlines():
        if not line.startswith("| R-") and not line.startswith("| D-"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6:
            continue
        rows.append(
            {
                "id": cells[0],
                "machine": cells[1],
                "owner": cells[2],
                "status": cells[3],
                "item": cells[4][:300],
                "card": cells[5][:200],
                "due": cells[6] if len(cells) > 6 else "",
            }
        )
    return rows




try:
    FRONTDOOR_PORT = int(os.environ.get("CONUCO_FRONTDOOR_PORT") or 0)
except ValueError:
    FRONTDOOR_PORT = 0
if not 0 < FRONTDOOR_PORT < 65536:
    FRONTDOOR_PORT = 0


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
    return {
        "calendar": sci or [],
        "interval": p.get("StartInterval"),
        "keepalive": bool(p.get("KeepAlive")),
        "watch": bool(p.get("WatchPaths")),
    }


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


    "com.conuco.stall-doctor": ("1", "ran; found items that need a person"),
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
            jobs.append(
                {
                    "label": label,
                    "loaded": info is not None,
                    "held": info is None,
                    "outcome": outcome,
                    "outcome_note": note,
                    "pid": info and info["pid"],
                    "last_exit": info and info["last_exit"],
                    "next_run": next_run(sch.get("calendar")) if info else None,
                    "keepalive": sch.get("keepalive"),
                    "interval": sch.get("interval"),
                }
            )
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


SHARE_IS_MOUNT = (
    share_mount_check
)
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
            out["mini"] = {
                "state": st,
                "detail": "disk %.0f%% free, load %.2f per core" % (free, load),
                "checked_at": t,
            }
        except Exception as error:
            out["mini"] = {"state": "grey", "detail": str(error)[:80], "checked_at": t}

        try:
            rows = d_shares()["shares"]
            st = (
                max((r["state"] for r in rows), key=lambda s: STRIP_RANK.get(s, STRIP_RANK["grey"])) if rows else "grey"
            )
            out["nas"] = {
                "state": st,
                "detail": ", ".join("%s %s" % (r["name"], r["detail"]) for r in rows) or "no shares configured",
                "checked_at": t,
            }
        except Exception as error:
            out["nas"] = {"state": "grey", "detail": "share listing failed: " + type(error).__name__, "checked_at": t}
        mb = ping("macbook.conuco.example") or ping("macbook-wifi.conuco.example")
        out["macbook"] = {
            "state": "green" if mb else "amber",
            "detail": "reachable" if mb else "no ping reply (asleep or away)",
            "checked_at": t,
        }
        gw = ping("192.0.2.1")
        try:
            socket.getaddrinfo("gw.conuco.example", 443)
            dns = True
        except OSError:
            dns = False
        out["network"] = {
            "state": "green" if gw and dns else ("amber" if gw or dns else "red"),
            "detail": "gateway %s, local DNS %s" % ("up" if gw else "down", "ok" if dns else "fail"),
            "checked_at": t,
        }
        out["backup"] = d_backup()
        return out

    return cached("hardware", 30, build)


def age_hours(ts):
    return (time.time() - ts) / 3600.0


def d_backup():
    parts = []
    states = []
    rc, outp = run(
        [
            "git",
            "-C",
            CFG["farm"],
            "for-each-ref",
            "--sort=-committerdate",
            "--count=1",
            "--format=%(committerdate:unix) %(refname:short)",
            "refs/remotes",
        ]
    )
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





RELEASE_CACHE_S = 300
_RELEASE_LOCK = threading.Lock()
_RELEASE_CACHE = {"entry": None}


def _release_sig(repo):
    pass

    g = os.path.join(repo, ".git")
    if not os.path.isdir(g):
        return None
    names = ["HEAD", "packed-refs"] + ["refs/remotes/origin/" + b for b in ("dev", "preprod", "prod")]
    try:
        head = open(os.path.join(g, "HEAD"), encoding="utf-8").read().strip()
    except OSError:
        return None
    if head.startswith("ref: "):
        names.append(head[5:])
    sig = [("HEAD-text", head)]
    for n in names:
        try:
            st = os.stat(os.path.join(g, n))
            sig.append((n, st.st_mtime_ns, st.st_ctime_ns, st.st_size))
        except OSError:
            sig.append((n, None, None, None))
    return tuple(sig)


def d_release(runner=None):
    pass
    sig = _release_sig(CFG["release"])
    with _RELEASE_LOCK:
        e = _RELEASE_CACHE["entry"]
        if sig is not None and e is not None and e[0] == sig and time.monotonic() - e[1] < RELEASE_CACHE_S:
            return dict(e[2])
        out = _release_uncached(runner or run)
        _RELEASE_CACHE["entry"] = (sig, time.monotonic(), dict(out)) if sig is not None else None
    return out


def _release_uncached(run):
    out = {"name": RELEASE_NAME, "dashboard": VERSION}
    for key, ref in (("dev", "origin/dev"), ("preprod", "origin/preprod"), ("prod", "origin/prod")):
        rc, o = run(["git", "-C", CFG["release"], "log", "-1", "--format=%h %cI %s", ref])
        out[key] = o.strip()[:140] if rc == 0 else "unknown"

    for key, prev in (("preprod", "dev"), ("prod", "preprod")):
        rc, o = run(
            ["git", "-C", CFG["release"], "rev-list", "--left-right", "--count", "origin/%s...origin/%s" % (prev, key)]
        )
        try:
            behind, ahead = (int(x) for x in o.split())
            out[key + "_vs_" + prev] = {"ahead": ahead, "behind": behind} if rc == 0 else None
        except ValueError:
            out[key + "_vs_" + prev] = None


        trees = [run(["git", "-C", CFG["release"], "rev-parse", "origin/%s:dashboard" % b]) for b in (prev, key)]
        same = all(rc == 0 and re.fullmatch(r"[0-9a-f]{40,64}", o.strip()) for rc, o in trees)
        if isinstance(out[key + "_vs_" + prev], dict):
            out[key + "_vs_" + prev]["same_dashboard"] = same and trees[0][1].strip() == trees[1][1].strip()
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
        out["latest"] = {
            "run": os.path.basename(latest),
            "report": text[:1500],
            "changed": iso(datetime.datetime.fromtimestamp(os.path.getmtime(latest)).astimezone()),
        }

        try:
            rd = read_json(os.path.join(latest, "report-data.json"))
            out["latest"].update(
                {
                    "result": rd.get("result"),
                    "started": rd.get("started"),
                    "finished": rd.get("finished"),
                    "failures": [fmt_failure(f) for f in (rd.get("failures_list") or [])][:5],
                }
            )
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
    out["ollama"] = out["up"]
    try:
        have, now = {str(m).split(":")[0] for m in out["loaded"]}, _now_utc()
        for name, m in sorted(read_json(nas("status", "local-queue-heartbeat.json"))["models"].items()):
            last = _aware(parse_ts(m["last_output_at"])) if isinstance(m, dict) and m.get("last_output_at") else None
            if last and 0 <= (now - last).total_seconds() <= 3600 and name not in have:
                out["loaded"].append(name)
        out["up"] = out["up"] or bool(out["loaded"])
    except Exception:
        pass
    return out


_PROBE_SAID = {}


def _probe_why(url, error):
    pass

    no = getattr(error, "errno", None)
    key = "%s %s" % (type(error).__name__, no)
    if _PROBE_SAID.get(url) != key:
        _PROBE_SAID[url] = key
        try:
            sys.stderr.write(
                "%s launcher probe %s: %s errno %s\n" % (iso(), urlparse(url).hostname, type(error).__name__, no)
            )
        except Exception:
            pass
    if isinstance(error, (socket.timeout, TimeoutError)):
        return ": no answer in time"
    if no == errno.ECONNREFUSED:
        return ": nothing is listening there"
    if no in (errno.EHOSTUNREACH, errno.ENETUNREACH):
        return ": this dashboard has no route to it (on a Mac, check Local Network access for the dashboard)"
    if isinstance(error, socket.gaierror):
        return ": its name was not found"
    return ""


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
    except (OSError, http.client.HTTPException) as error:
        return "red", "not reachable" + _probe_why(url, error)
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


                cli = key == "tailscale" and re.search(r"(?m)^\S*tailscaled(\s|$)", ps or "")
                tiles.append(
                    {
                        "id": key,
                        "label": label,
                        "kind": kind,
                        "status": "running (command-line build, no app to open)" if cli else "not installed",
                        "state": "green" if cli else "grey",
                    }
                )
                continue
            if key in PROC:
                running = PROC[key] in ps
                status, state = ("running" if running else "not running"), ("green" if running else "grey")
            if key == "notion":
                status = "sync %s, %s cards" % (_clock_et(meta.get("exported_at")), meta.get("card_count", "?"))
                state = "amber" if meta.get("partial") else "green"
            if key == "alpha":
                b = [m for m in oll["loaded"] if m and m.lower().startswith("alpha")]

                said = ("loaded " + b[0]) if oll.get("ollama") and b else "answered in the last hour" if b else ""
                status = said or ("Ollama up" if oll.get("ollama") else "no answer in the last hour")
                state = "green" if b or oll.get("ollama") else "red"
            if key == "beta":
                tr = d_training().get("latest") or {}
                status = "last run " + tr.get("run", "none")
                state = "green" if tr else "grey"
            if key == "grok" and state == "green":
                status = "running (bot status from cards)"
            tiles.append({"id": key, "label": label, "kind": kind, "status": status, "state": state})
        return tiles

    return cached("launcher", 20, build)


def plain_feed_error(name, error):
    pass

    try:
        sys.stderr.write("%s feed %s failed: %s: %s\n" % (iso(), name, type(error).__name__, str(error)[:300]))
    except Exception:
        pass
    if isinstance(error, (OSError, http.client.HTTPException)):
        return "The service behind this did not answer just now. It is tried again on the next refresh."
    return "This could not be read just now. It is tried again on the next refresh."




REGISTER_CLOSED = ("DONE", "CLOSED", "CANCELLED", "CANCELED", "WITHDRAWN", "SUPERSEDED", "DROPPED")


def _register_closed(status):
    st = re.sub(r"^(?:\([^)]*\)\s*)+", "", str(status or "").strip()).upper()
    return st.startswith(REGISTER_CLOSED)


CARD_CLOSED_STATUS = ("complete", "completed", "retired", "done", "closed", "cancelled", "canceled", "archived")


def _card_closed(card):
    pass

    return str(card.get("status") or "").strip().lower() in CARD_CLOSED_STATUS


def _tasks_for_owner():
    pass
    return [r for r in d_register() if r["machine"] == "Owner" and not _register_closed(r["status"])]


def _cards_for_owner():
    pass
    try:
        mine = [c for c in load_cards() if "owner" in str(c.get("next_owner") or "").lower() and not _card_closed(c)]
        mine.sort(key=lambda c: str(c.get("updated") or ""), reverse=True)
        return mine
    except Exception:
        return []


def d_brief():
    q = [i for i in d_queue() if i["needs_owner"] and not i.get("dashboard")]
    jobs = d_jobs()
    failed = [j["label"] for j in jobs if j["loaded"] and j["outcome"] == "failed"]
    unreported = []


    try:
        shared = cached("jobs_shared", 60, _failed_shared)
        shared = shared if shared[2] else None
    except Exception:
        shared = None
    if shared:
        known = set(shared[1]) | set(shared[2])
        unreported = [label for label in failed if label.replace("com.conuco.", "") not in known]
        failed = ["com.conuco." + label for label in shared[1]]
    below = [
        {"label": j["label"], "note": j["outcome_note"]}
        for j in jobs
        if j["loaded"] and j["outcome"] == "below_bar" and j["label"] not in failed
    ]


    reg, mine = _tasks_for_owner(), _cards_for_owner()
    tr = d_training().get("latest") or {}
    meta = {}
    try:
        meta = d_board_meta()
    except Exception:
        pass
    return {
        "needs_owner": [{"id": i["id"], "title": i["title"][:140]} for i in q][:8],
        "needs_owner_count": len(q),
        "failed_jobs": failed,
        "failed_from": "status files" if shared else "this machine" if jobs else None,
        "failed_unreported": unreported,
        "below_bar_jobs": below,
        "jobs_total": len(jobs),
        "jobs_held": sum(1 for j in jobs if j.get("held")),
        "owner_tasks": [{"id": r["id"], "item": r["item"][:140]} for r in reg][:6],
        "owner_tasks_count": len(reg),
        "owner_cards": [{"id": c["id"], "task": str(c.get("task") or "")[:140]} for c in mine][:6],
        "owner_cards_count": len(mine),
        "training": {"run": tr.get("run"), "changed": tr.get("changed"), "result": tr.get("result")},
        "board_sync": {"at": meta.get("exported_at"), "partial": meta.get("partial"), "cards": meta.get("card_count")},
    }


def d_decisions():
    items = []
    for i in d_queue():
        if i["needs_owner"] and not i.get("dashboard"):
            items.append(
                {
                    "text": "%s %s" % (i["id"], i["title"][:120]),
                    "owner": "Owner",
                    "machine": "Owner",
                    "needs_owner": True,
                    "state": "amber",
                    "ref": {"type": "queue", "id": i["id"]},
                }
            )
    for j in d_jobs():
        if j["pid"]:
            items.append(
                {
                    "text": "%s running (pid %s)" % (j["label"], j["pid"]),
                    "owner": "home server",
                    "machine": "home server",
                    "needs_owner": False,
                    "state": "green",
                    "ref": {"type": "job", "id": j["label"]},
                }
            )
        elif j["held"]:
            items.append(
                {
                    "text": "%s held (freeze)" % j["label"],
                    "owner": "Conuco maintainers"
                    if EDITION == "owner"
                    else "your orchestrator",
                    "machine": "home server",
                    "needs_owner": False,
                    "state": "grey",
                    "ref": {"type": "job", "id": j["label"]},
                }
            )
        elif j["next_run"]:
            oc = j["outcome"]
            tail = " (%s)" % j["outcome_note"] if oc != "ok" else ""
            items.append(
                {
                    "text": "%s next %s%s" % (j["label"], j["next_run"][11:], tail),
                    "owner": "home server",
                    "machine": "home server",
                    "needs_owner": False,
                    "state": {"ok": "green", "below_bar": "amber"}.get(oc, "red"),
                    "ref": {"type": "job", "id": j["label"]},
                }
            )


    waits = _tasks_for_owner()
    for r in waits:
        items.append(
            {
                "text": "%s %s" % (r["id"], r["item"][:120]),
                "owner": r["owner"],
                "machine": "Owner",
                "needs_owner": True,
                "state": "amber",
                "ref": {"type": "register", "id": r["id"]},
            }
        )
    for c in _cards_for_owner():
        items.append(
            {
                "text": "%s %s" % (c["id"], str(c.get("task") or "")[:120]),
                "owner": "Owner",
                "machine": "Owner",
                "needs_owner": True,
                "state": "amber",
                "ref": {"type": "card", "id": c["id"]},
            }
        )
    listed = {r["id"] for r in waits}
    for r in d_register():
        st = r["status"].upper()
        if r["id"] not in listed and (st.startswith("IN PROGRESS") or st.startswith("ACTIVE")):
            items.append(
                {
                    "text": "%s %s" % (r["id"], r["item"][:120]),
                    "owner": r["owner"],
                    "machine": r["machine"],
                    "needs_owner": r["machine"] == "Owner",
                    "state": "amber" if r["machine"] == "Owner" else "green",
                    "ref": {"type": "register", "id": r["id"]},
                }
            )

    items.sort(key=lambda x: (not x["needs_owner"], {"red": 0, "amber": 1, "green": 2, "grey": 3}[x["state"]]))
    return items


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
    return {
        "id": props.get("ID") or card_id,
        "props": props,
        "page_id": page,
        "url": ("https://board.example/" + page.replace("-", "")) if PAGE_ID_RE.match(page) else "",
        "last_edited": str(d.get("last_edited_time") or props.get("Updated") or ""),
    }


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
        for v in wd.values() if isinstance(wd, dict) else [wd]:
            if isinstance(v, list):
                disabled.update(str(x).lower() for x in v)
    except Exception:
        pass
    bots = []
    for pod, names in pod_groups():
        for n in names:
            bots.append(
                {
                    "name": n,
                    "pod": pod,
                    "branch": pod,
                    "environment": bot_directory()[n]["env"],
                    "wake_disabled": n.lower() in disabled or n.lower().replace(" ", "-") in disabled,
                }
            )
    return {"bots": bots}








DISPO_LABELS = ("False Positive", "Important", "Reviewed", "Save for Later")
DISPO_KINDS = ("finding", "use_case")
DISPO_TUNING_RE = re.compile(r"tuning-(\d{4})-W(\d{2})\.md")
DISPO_MAX = {"report": 16_000_000, "log": 8_000_000, "map": 200_000, "tuning": 200_000}
DISPO_TOP = 5


DISPO_FILES = {
    "report": ("db", ("behavior", "backtests", "LAST.json")),
    "log": ("db", ("behavior", "dispositions.jsonl")),
    "tuning": ("db", ("behavior", "tuning")),
    "map": ("farm", ("tools", "behavior_findings", "disposition-map.json")),
}


def _dispo_dir(base, parts):
    pass

    try:
        fd = os.open(base, os.O_RDONLY | os.O_DIRECTORY)
    except FileNotFoundError:
        return None
    for part in parts:
        try:
            nfd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
        except FileNotFoundError:
            os.close(fd)
            return None
        except OSError as error:
            os.close(fd)
            raise ValueError(
                "%s is a link or not a folder (%s)" % (part, errno.errorcode.get(error.errno, error.errno))
            )
        os.close(fd)
        fd = nfd
    return fd


def _dispo_read_at(dfd, name, cap):
    pass
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=dfd)
    except FileNotFoundError:
        return None
    except OSError as error:
        raise ValueError(
            "%s is a link or cannot be opened (%s)" % (name, errno.errorcode.get(error.errno, error.errno))
        )
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise ValueError("%s is not a regular file" % name)
        if st.st_size > cap:
            raise ValueError("%s is larger than %d bytes" % (name, cap))
        with os.fdopen(fd, "rb") as f:
            fd = None
            data = f.read(cap + 1)
        if len(data) > cap:
            raise ValueError("%s grew past %d bytes while read" % (name, cap))
        return data.decode("utf-8", "replace")
    finally:
        if fd is not None:
            os.close(fd)


def _dispo_read(paths, key, cap):
    root, parts = DISPO_FILES[key]
    dfd = _dispo_dir(paths[root], parts[:-1])
    if dfd is None:
        return None
    try:
        return _dispo_read_at(dfd, parts[-1], cap)
    finally:
        os.close(dfd)


def _dispo_paths():
    return {"db": CFG["db"], "farm": CFG["farm"]}


def _dispo_map(text):
    pass
    if text is None:
        return None, "disposition-map.json not found"
    try:
        m = json.loads(text)
        values = m["map_values"]
        if tuple(m["labels"]) != DISPO_LABELS or not isinstance(values, dict):
            raise ValueError("labels differ from the four")
        for k, v in values.items():
            if not isinstance(v, dict) or "label" not in v:
                raise ValueError("%s has no label key" % str(k)[:40])
            if v["label"] is not None and v["label"] not in DISPO_LABELS:
                raise ValueError("%s maps to a label that is not one of the four" % str(k)[:40])
        return m, ""
    except Exception as error:
        return None, "disposition-map.json refused (%s)" % (str(error)[:80] or type(error).__name__)


def _dispo_log(text):
    pass
    latest, lines, bad = {}, 0, 0
    for line in (text or "").splitlines():
        line = line.strip()
        if not line:
            continue
        lines += 1
        try:
            e = json.loads(line)
        except ValueError:
            bad += 1
            continue
        if (
            not isinstance(e, dict)
            or e.get("label") not in DISPO_LABELS
            or e.get("kind") not in DISPO_KINDS
            or not isinstance(e.get("target"), str)
        ):
            bad += 1
            continue
        latest[(e["kind"], e["target"])] = e
    return latest, lines, bad


def _dispo_tuning(paths):
    root, parts = DISPO_FILES["tuning"]
    dfd = _dispo_dir(paths[root], parts)
    if dfd is None:
        return None
    try:
        names = [n for n in os.listdir(dfd) if DISPO_TUNING_RE.fullmatch(n)]
        if not names:
            return None
        name = max(names, key=lambda n: tuple(int(x) for x in DISPO_TUNING_RE.fullmatch(n).groups()))
        text = _dispo_read_at(dfd, name, DISPO_MAX["tuning"]) or ""
    finally:
        os.close(dfd)
    props = text.split("## Proposals", 1)[1] if "## Proposals" in text else ""
    items = [ln[2:].strip() for ln in props.splitlines() if ln.startswith("- ")]
    items = [x for x in items if x.rstrip(".").lower() != "none this week"]
    return {
        "file": name,
        "week": "%s-W%s" % DISPO_TUNING_RE.fullmatch(name).groups(),
        "proposals": len(items),
        "items": [x[:300] for x in items[:DISPO_TOP]],
        "text": text[:6000],
    }


def _s(v, n=200):
    return v[:n] if isinstance(v, str) else ("" if v is None else str(v)[:n])


def dispositions_summary(paths=None):
    p = paths or _dispo_paths()
    raw = _dispo_read(p, "report", DISPO_MAX["report"])
    if raw is None:
        raise NotAvailable("no behavior backtest yet (DataDrive behavior/backtests/LAST.json)")
    rep = json.loads(raw)
    records = [r for r in rep.get("records") or [] if isinstance(r, dict) and isinstance(r.get("finding_id"), str)]
    use_cases = [u for u in rep.get("use_cases") or [] if isinstance(u, dict) and isinstance(u.get("usecase_id"), str)]
    dmap, map_note = _dispo_map(_dispo_read(p, "map", DISPO_MAX["map"]))
    log_text = _dispo_read(p, "log", DISPO_MAX["log"])
    log, log_lines, log_bad = _dispo_log(log_text)

    disp, old_counts = {}, {}
    for r in records:
        old = (r.get("imported") or {}).get("disposition")
        if old:
            old_counts[_s(old, 60)] = old_counts.get(_s(old, 60), 0) + 1
        spec = (dmap or {}).get("map_values", {}).get(old) if old else None
        if spec and spec.get("label"):
            disp[("finding", r["finding_id"])] = {
                "label": spec["label"],
                "at": r.get("created_at"),
                "from": old,
                "by": "Behavior Log (mapped by disposition-map.json v%s)" % dmap.get("version"),
                "reason": "%s: %s" % (old, spec.get("why") or ""),
            }
    disp.update(log)
    rec = {r["finding_id"]: r for r in records}
    ucs = {u["usecase_id"]: u for u in use_cases}
    disp = {
        k: v for k, v in disp.items() if (k[0] == "finding" and k[1] in rec) or (k[0] == "use_case" and k[1] in ucs)
    }

    def item(key, d):
        kind, tid = key
        src = rec.get(tid) if kind == "finding" else ucs.get(tid)
        ent = src.get("entity") or {}
        beh = (src.get("behavior") or {}) if kind == "finding" else {}
        return {
            "kind": kind,
            "id": _s(tid, 80),
            "label": d["label"],
            "at": _s(d.get("at"), 40),
            "by": _s(d.get("by"), 120),
            "reason": _s(d.get("reason"), 240),
            "from": _s(d.get("from"), 60),
            "member": _s(ent.get("name"), 60),
            "code": _s(beh.get("code") if kind == "finding" else src.get("name"), 60),
            "text": _s(beh.get("text") if kind == "finding" else src.get("condition_text"), 200),
            "severity": _s(src.get("severity"), 20),
        }

    items = sorted((item(k, v) for k, v in disp.items()), key=lambda i: i["at"], reverse=True)
    labels = {}
    for lab in DISPO_LABELS:
        mine = [i for i in items if i["label"] == lab]
        labels[lab] = {
            "count": len(mine),
            "findings": sum(1 for i in mine if i["kind"] == "finding"),
            "use_cases": sum(1 for i in mine if i["kind"] == "use_case"),
            "newest": mine[:DISPO_TOP],
        }
    detectors = {}
    for i in items:
        if i["kind"] != "finding":
            continue
        d = detectors.setdefault(
            i["code"] or "(none)",
            {"code": i["code"] or "(none)", "count": 0, "labels": {lab: 0 for lab in DISPO_LABELS}, "newest": []},
        )
        d["count"] += 1
        d["labels"][i["label"]] += 1
        if len(d["newest"]) < DISPO_TOP:
            d["newest"].append(i)
    labelled = {k[1] for k in disp if k[0] == "finding"}
    waiting = [r for r in records if r["finding_id"] not in labelled]
    attention = [i for i in items if i["label"] in ("Important", "Save for Later")]
    mapping = [
        {"value": _s(k, 60), "label": v.get("label"), "why": _s(v.get("why"), 200), "findings": old_counts.get(k, 0)}
        for k, v in ((dmap or {}).get("map_values") or {}).items()
    ]
    snap = rep.get("snapshot") or {}
    return {
        "backtest": {
            "ran_at": _s(rep.get("ran_at"), 40),
            "window": _s(snap.get("window"), 60),
            "tool": _s(rep.get("tool"), 60),
            "verdict": _s(rep.get("verdict"), 20),
            "rule": _s(rep.get("rule"), 200),
        },
        "total": len(records),
        "use_cases": len(use_cases),
        "labels": labels,
        "waiting": {
            "count": len(waiting),
            "open": sum(1 for r in waiting if (r.get("imported") or {}).get("disposition") == "Open"),
            "no_value": sum(1 for r in waiting if not (r.get("imported") or {}).get("disposition")),
        },
        "attention": {"count": len(attention), "newest": attention[:DISPO_TOP]},
        "detectors": sorted(detectors.values(), key=lambda d: (-d["count"], d["code"]))[:40],
        "detector_count": len(detectors),
        "log": {
            "exists": log_text is not None,
            "lines": log_lines,
            "refused": log_bad,
            "targets": sum(1 for k in log if k in disp),
            "unknown": sum(1 for k in log if k not in disp),
        },
        "map": {"ok": dmap is not None, "note": map_note, "version": (dmap or {}).get("version"), "values": mapping},
        "tuning": _dispo_tuning(p),
        "rule": "Read only. Labels are set on this machine (dispositions.py set); a label never changes a weight, threshold or catalog.",
    }


def d_dispositions():
    return cached("dispositions", 60, dispositions_summary)


def _feeds_module():
    import importlib.util

    spec = importlib.util.spec_from_file_location("conuco_feeds", os.path.join(HERE, "feeds", "feeds.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def d_usage():
    pass

    roll = optional_json(os.path.join(CFG["db"], "usage", "rollup.json"))
    if isinstance(roll, dict) and roll.get("state") != "error":
        try:
            f = cached("feeds_mod", 3600, _feeds_module)
            c = dict(f.cfg(), nas=CFG["nas"])
            roll = dict(
                roll,
                local=cached("usage_local", 120, lambda: f.local_models(c)),
                local_basis="Last 24 hours of the llm_queue call log and the local queue heartbeat, read live (every 2 minutes). "
                "Tokens/s is tokens out per second of run time.",
            )
        except Exception as error:
            roll = dict(roll, local_error=type(error).__name__)
    return roll





REVIEW_BUDGET_TOOL = os.environ.get(
    "CONUCO_REVIEW_BUDGET", os.path.expanduser("~/conuco-code/tools-repo/tools/review_budget/review_budget.py")
)


def _review_budget_read(tool=None):
    tool = tool or REVIEW_BUDGET_TOOL
    if not os.path.isfile(tool):
        return {
            "state": "not_installed",
            "note": "review_budget is not on this machine yet (it arrives with the Lab prod bundle).",
        }
    try:
        p = subprocess.run([sys.executable, "-I", tool, "status", "--json"], capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"state": "error", "error": type(error).__name__}
    if p.returncode != 0:
        return {"state": "error", "error": (p.stderr or "exit %d" % p.returncode).strip()[-200:]}
    try:
        d = json.loads(p.stdout)
    except ValueError:
        return {"state": "error", "error": "status output is not JSON"}
    if not isinstance(d, dict) or not isinstance(d.get("reviewers"), list):
        return {"state": "error", "error": "status output has no reviewers"}
    d["state"] = "ok"
    return d


def d_review_budget():

    return cached_warm("review_budget", 60, _review_budget_read)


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
            body = text[end + 4 :].strip() if end > 0 else ""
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
            source = (
                "Lessons Exchange"
                if "exchange" in tags or "exchange" in src.lower()
                else "Training run"
                if "train" in tags or "train" in src.lower()
                else "Scout find"
                if "scout" in tags or "scout" in src.lower()
                else "Lab incident"
            )
            card = (LESSON_CARD_RE.findall(str(fm.get("enforcement_ref", ""))) or LESSON_CARD_RE.findall(src) or [""])[
                0
            ]
            rule = enforced[0].split(":", 1)[-1].strip() if enforced else ""
            lid = str(fm.get("id") or os.path.basename(path)[:-3])
            lessons.append(
                {
                    "id": lid,
                    "title": str(fm.get("title", lid))[:200],
                    "source": source,
                    "partner": str(fm.get("partner", "")),
                    "used_count": len(dates),
                    "last_used": max(d for d, _ in dates).isoformat() if dates else "",
                    "became_rule": bool(enforced),
                    "rule_id": rule[:80],
                    "card": card,
                    "kind": str(fm.get("kind", "")),
                    "ladder": fm.get("ladder", ""),
                    "tier": str(fm.get("tier", "")),
                    "stage": str(fm.get("stage", "")),
                    "enforced_at": str(fm.get("enforced_at", "")),
                    "occ": sorted(d.isoformat() for d, _ in dates),

                    "occ_refs": sorted(str(o) for o in occ),
                    "enforced_by": [str(x) for x in enforced],
                    "enforcement_ref": str(fm.get("enforcement_ref", "")),
                    "source_ref": src,
                    "recurrence_of": str(fm.get("recurrence_of", "")),
                    "modified": str(fm.get("modified", "")),
                    "keeper": str(fm.get("keeper", "")),
                    "tags": tags.split() if tags else [],
                    "shelf": shelf,
                    "body": body[:8000],
                }
            )
            if str(fm.get("kind", "")).lower() == "sustain":
                continue
            wk = [o for d, o in dates if d >= week_start]
            pv = [o for d, o in dates if prev_start <= d < week_start]
            if wk or pv:
                violations.append(
                    {
                        "rule_id": rule or lid,
                        "title": str(fm.get("title", lid))[:200],
                        "week_count": len(wk),
                        "prev_week_count": len(pv),
                        "cards": sorted(set(c for o in wk + pv for c in LESSON_CARD_RE.findall(o))),
                    }
                )
    if not lessons:
        raise NotAvailable("not available yet")
    return {
        "week_of": week_start.isoformat(),
        "source": "Brain lesson notes",
        "lessons": lessons,
        "violations": violations,
    }


def subscribed():
    pass

    try:
        return bool(read_json(CFG["subscription"]).get("subscriber"))
    except Exception:
        return CFG.get("layout") == "owner"


LESSON_PUBLIC_KEYS = (
    "id",
    "title",
    "source",
    "partner",
    "used_count",
    "last_used",
    "became_rule",
    "rule_id",
    "kind",
    "stage",
    "tier",
    "shelf",
)


def lock_lessons(doc, sub):
    pass
    out = dict(doc)
    rows = []
    for lesson in doc.get("lessons") or []:
        lesson = dict(lesson)
        lesson["tier"] = (
            "subscriber" if str(lesson.get("tier", "")).lower() in ("subscriber", "subscribers", "paid") else "free"
        )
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
            sights.append(
                {
                    "source": str(p.get("Verifier family") or p.get("Verifier") or "verifier"),
                    "kind": "partner",
                    "verified": True,
                    "at": at,
                }
            )
        items.append(
            {
                "id": cid,
                "title": task[:140],
                "sightings": sights,
                "first_seen": at,
                "last_seen": at,
                "card": cid,
                "status": st,
                "verdict": vr or "UNVERIFIED",
            }
        )
    try:
        for q in d_queue():
            if re.search(r"adopt", q.get("title", ""), re.I) and not q.get("needs_owner"):
                dm = re.search(r"(20\d\d-\d\d-\d\d) \d\d:\d\d", q.get("title", "") + " " + q.get("body", ""))
                adopted.append(
                    {
                        "id": q["id"],
                        "title": q["title"][:140],
                        "at": dm.group(1) if dm else "",
                        "status": "approved",
                        "card": "",
                        "via": "QUEUE",
                    }
                )
    except Exception:
        pass
    adopted.sort(key=lambda a: a["at"], reverse=True)
    return {"items": items, "adopted": adopted, "source": "board export (no Scout radar file yet)"}







WARM_FEED_TTL = 60


def d_suggestions():
    out = cached_warm("suggestions", WARM_FEED_TTL, _suggestions_build, stale=3600)
    if out.get("gen") != _sug_gen():
        out = _suggestions_build()
        with _CACHE_LOCK:
            if out.get("gen") == _SUG_GEN[0]:
                _CACHE["suggestions"] = (time.time(), out)
    return out


def d_holdings():
    return cached_warm("holdings", WARM_FEED_TTL, _holdings_build, stale=3600)


_SUG_GEN = [0]


def _sug_gen():
    with _CACHE_LOCK:
        return _SUG_GEN[0]


def _suggestions_build():


    for _ in range(3):
        gen = _sug_gen()
        out = _suggestions_read()
        if _sug_gen() == gen:
            break
    out["gen"] = gen
    return out


def _suggestions_read():
    items = []
    for path in sorted(glob.glob(os.path.join(CFG["db"], "suggestions", "S-*.json"))):
        try:
            items.append(read_json(path))
        except Exception:
            continue
    items.sort(key=lambda x: str(x.get("at", "")), reverse=True)
    return {"items": items[:200]}


def d_incidents():




    with _CACHE_LOCK:
        hit = _CACHE.get("incidents")
    if hit and time.time() - hit[0] > INCIDENTS_STALE_S:
        with _warm_lock("incidents"):
            with _CACHE_LOCK:
                hit = _CACHE.get("incidents")
            if hit and time.time() - hit[0] <= INCIDENTS_STALE_S:
                return hit[1]
            return _warm_store("incidents", _incidents_build)
    return cached_warm("incidents", WARM_FEED_TTL, _incidents_build)


INCIDENTS_STALE_S = 3600


def _incidents_build():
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
        items.append(
            {
                "at": iso(datetime.datetime.fromtimestamp(os.path.getmtime(path)).astimezone()),
                "title": title[:200],
                "card": cards[0] if cards else "",
                "severity": "",
                "lessons": [],
                "rules": [],
                "resolved_at": None,
            }
        )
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
    return {
        "groups": groups,
        "no_quote": {str(x).upper() for x in c.get("no_quote") or []},
        "single_company": {str(x).upper() for x in c.get("single_company") or []} or INVEST_SINGLE_COMPANY_DEFAULT,
    }


WATCHLIST = [
    ("SPX", "^GSPC", "S&P 500"),
    ("TSLA", "TSLA", "Tesla"),
    ("NVDA", "NVDA", "Nvidia"),
    ("AAPL", "AAPL", "Apple"),
    ("SPACEX", None, "SpaceX (news only unless publicly listed)"),
]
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
            if (
                isinstance(x, list)
                and len(x) == 3
                and WATCH_SYM_RE.match(str(x[0]))
                and (x[1] is None or WATCH_SYM_RE.match(str(x[1])))
            ):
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
            rows.append(
                {
                    "account": r.get("account", ""),
                    "symbol": r["symbol"].upper(),
                    "name": r.get("name", ""),
                    "asset_class": r.get("asset_class", ""),
                    "qty": _num(r.get("qty")),
                    "price": _num(r.get("price")),
                    "market_value": _num(r.get("market_value")),
                    "as_of": r.get("as_of", ""),
                    "note": r.get("note", ""),
                }
            )
    return rows


def fetch_quote(yahoo_symbol):
    pass
    url = "https://query1.finance.yahoo.com/v8/finance/chart/%s?range=1mo&interval=1d" % urllib.request.quote(
        yahoo_symbol
    )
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

    before = [
        c
        for ts, c in zip(stamps, closes)
        if c is not None and mday and datetime.datetime.fromtimestamp(ts, tz).date() < mday
    ]
    prev = before[-1] if before else None
    week = before[-5] if len(before) >= 5 else None
    return {
        "price": price,
        "chg_day_pct": (100.0 * (price - prev) / prev) if price and prev else None,
        "chg_week_pct": (100.0 * (price - week) / week) if price and week else None,
        "prev_close": prev,
        "at": datetime.datetime.fromtimestamp(t).astimezone().isoformat(timespec="minutes") if t else None,
    }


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
        b = by.setdefault(
            r["symbol"], {"symbol": r["symbol"], "name": r["name"], "asset_class": r["asset_class"], "lots": []}
        )
        b["lots"].append(r)
        b["name"] = b["name"] or r["name"]
        b["asset_class"] = b["asset_class"] or r["asset_class"]
    out_rows = []
    for sym, b in by.items():
        lots = b["lots"]
        qty = sum(l["qty"] or 0 for l in lots)
        csv_value = sum(
            (l["market_value"] if l["market_value"] is not None else (l["qty"] or 0) * (l["price"] or 0)) for l in lots
        )
        prices = sorted(set(round(l["price"], 4) for l in lots if l["price"] is not None))
        conflict = len(prices) > 1
        if conflict:
            flags.append(
                {
                    "symbol": sym,
                    "kind": "two_prices",
                    "text": "%s has %d prices across accounts (%s)"
                    % (sym, len(prices), ", ".join("%s %s" % (l["account"], l["price"]) for l in lots)),
                }
            )
        q = quotes.get(sym) or {}
        live = q.get("price")
        source = "csv"
        if live and sym not in no_quote:
            ref = (csv_value / qty) if qty else None
            if ref and abs(live - ref) / ref > QUOTE_MAX_JUMP:
                flags.append(
                    {
                        "symbol": sym,
                        "kind": "quote_rejected",
                        "text": "%s live quote %.2f is over 25%% off the CSV price %.2f; kept the CSV price"
                        % (sym, live, ref),
                    }
                )
                live = None
            else:
                source = "live"
                if ref and abs(live - ref) / ref > 0.05:
                    flags.append(
                        {
                            "symbol": sym,
                            "kind": "quote_check",
                            "text": "%s live quote %.2f is %.1f%% %s the CSV price %.2f; check the quote before relying on it"
                            % (sym, live, 100.0 * abs(live - ref) / ref, "below" if live < ref else "above", ref),
                        }
                    )
        value = qty * live if source == "live" else csv_value
        accounts = []
        for l in lots:
            lv = (
                (l["qty"] or 0) * live
                if source == "live"
                else (l["market_value"] if l["market_value"] is not None else (l["qty"] or 0) * (l["price"] or 0))
            )
            accounts.append(
                {
                    "account": l["account"],
                    "qty": l["qty"],
                    "csv_price": l["price"],
                    "csv_value": l["market_value"],
                    "value": round(lv, 2),
                    "as_of": l["as_of"],
                    "note": l["note"],
                }
            )
        as_of = max([l["as_of"] for l in lots if l["as_of"]] or [""])
        out_rows.append(
            {
                "symbol": sym,
                "name": b["name"],
                "asset_class": b["asset_class"],
                "qty": round(qty, 6),
                "price": round(live, 4) if source == "live" else (round(csv_value / qty, 4) if qty else None),
                "csv_prices": prices,
                "price_conflict": conflict,
                "price_source": source,
                "quote_at": q.get("at") if source == "live" else None,
                "no_public_quote": sym in no_quote,
                "value": round(value, 2),
                "csv_value": round(csv_value, 2),
                "as_of": as_of,
                "accounts": sorted(accounts, key=lambda a: -a["value"]),
                "groups": [g for g, members in groups.items() if sym in members],
            }
        )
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
            grp.append(
                {
                    "name": g,
                    "members": [r["symbol"] for r in mem],
                    "value": round(v, 2),
                    "pct": round(100.0 * v / total, 4) if total else 0,
                }
            )
    accts = {}
    for r in rows:
        a = accts.setdefault(
            r["account"],
            {"account": r["account"], "value": 0.0, "csv_value": 0.0, "holdings": [], "vested": None, "as_of": ""},
        )
        row = next(x for x in out_rows if x["symbol"] == r["symbol"])
        lot = next(x for x in row["accounts"] if x["account"] == r["account"] and x["qty"] == r["qty"])
        a["value"] += lot["value"]
        a["csv_value"] += lot["csv_value"] or 0
        a["holdings"].append(
            {
                "symbol": r["symbol"],
                "name": r["name"],
                "asset_class": r["asset_class"],
                "qty": r["qty"],
                "value": lot["value"],
                "note": r["note"],
                "price_source": row["price_source"],
            }
        )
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
        c = classes.setdefault(
            r["asset_class"] or "Other", {"asset_class": r["asset_class"] or "Other", "value": 0.0, "symbols": []}
        )
        c["value"] += r["value"]
        c["symbols"].append(r["symbol"])
    cls = sorted(classes.values(), key=lambda c: -c["value"])
    for c in cls:
        c["value"] = round(c["value"], 2)
        c["pct"] = round(100.0 * c["value"] / total, 4) if total else 0
    singles = [r for r in out_rows if r["symbol"] in singles_set]
    conc = {
        "top2_pct": round(sum(r["pct"] for r in out_rows[:2]), 4),
        "top2": [r["symbol"] for r in out_rows[:2]],
        "largest_company": (
            {"symbol": singles[0]["symbol"], "name": singles[0]["name"], "pct": singles[0]["pct"]} if singles else None
        ),
    }
    return {
        "total": round(total, 2),
        "total_csv": round(total_csv, 2),
        "symbols": len(out_rows),
        "rows": out_rows,
        "groups": grp,
        "accounts": accounts,
        "classes": cls,
        "concentration": conc,
        "flags": flags,
    }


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
        p = build_portfolio(
            read_holdings_csv(path),
            quotes={},
            groups={},
            config={"groups": {}, "no_quote": set(), "single_company": set()},
        )
        snap = {
            "date": date,
            "file": os.path.basename(path),
            "total": p["total_csv"],
            "by_symbol": {r["symbol"]: r["csv_value"] for r in p["rows"]},
            "recorded": iso(),
        }
        try:
            with open(log, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(snap) + "\n")
        except OSError:
            pass
        seen[date] = snap
    return [seen[d] for d in sorted(seen)]


def _holdings_build():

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
    out["quotes_at"] = (
        datetime.datetime.fromtimestamp(_QUOTES["at"]).astimezone().isoformat(timespec="minutes")
        if _QUOTES["at"]
        else None
    )
    out["watch"] = [
        dict({"symbol": w[0], "name": w[2], "quote": w[1]}, **(q.get(w[1]) or {} if w[1] else {"note": "news only"}))
        for w in wl
    ]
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
        nums = [
            int(m.group(1))
            for m in (
                re.match(r"S-(\d+)\.json$", os.path.basename(f)) for f in glob.glob(os.path.join(folder, "S-*.json"))
            )
            if m
        ]
        n = max(nums or [0]) + 1
        rec = {
            "id": "S-%d" % n,
            "at": iso(),
            "raw": raw,
            "keywords": [k.strip() for k in kws if k.strip()],
            "topic": "",
            "sources": [],
            "learn": "",
            "card": "",
            "findings": [],
            "by": "Owner (dashboard)",
        }
        fd = os.open(os.path.join(folder, "S-%d.json" % n), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            os.write(fd, (json.dumps(rec, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        finally:
            os.close(fd)
    with _CACHE_LOCK:
        _SUG_GEN[0] += 1
        _CACHE.pop("suggestions", None)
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
            nodes.append(
                {
                    "k": "card",
                    "g": c["lane"] or ("Shadow" if c["environment"] == "Shadow" else "Other"),
                    "n": c["id"],
                    "w": 0.6 if recent else 0.25,
                    "a": awake,
                    "v": c["verification"][:4],
                }
            )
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

    def walk():


        areas, sizes, fresh = [], _kept("source-sizes", "2"), {}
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
                        full = os.path.join(dirpath, f)
                        key = os.path.relpath(full, nas("sources"))
                        hit = sizes.get(key)
                        if not (isinstance(hit, list) and len(hit) == 2 and isinstance(hit[0], int)):
                            hit = None
                        try:
                            if hit is None or _check_due(key, hit[1]):
                                hit = [os.stat(full).st_size, int(time.time() // 86400)]
                        except OSError:
                            pass
                        if hit:
                            fresh[key] = hit
                            size += hit[0]
                            docs += 1
                areas.append({"name": name, "docs": docs, "kb": size // 1024, "kind": tag})
        if fresh != sizes:
            _keep("source-sizes", "2", fresh)
        return areas

    def build():


        areas, today = None, int(time.time() // 86400)
        if os.environ.get("CONUCO_CONTAINER") == "1":
            kept = _kept("source-areas", "1")
            day = kept.get("day") if isinstance(kept.get("day"), int) else 0
            if isinstance(kept.get("areas"), list) and kept["areas"] and 0 <= today - day < 7:
                areas = kept["areas"]
        if areas is None:
            areas = walk()
            if areas:
                _keep("source-areas", "1", {"areas": areas, "day": today})
        chunks = 0
        try:
            chunks = behique_index_state()[0]
        except Exception:
            pass
        total_kb = sum(a["kb"] for a in areas)
        import math

        growth = min(1.0, math.sqrt(total_kb / float(KNOWLEDGE_TARGET_KB))) if total_kb else 0.0
        areas.sort(key=lambda a: a["kb"], reverse=True)
        return {
            "areas": areas,
            "total_docs": sum(a["docs"] for a in areas),
            "total_kb": total_kb,
            "index_chunks": chunks,
            "growth": round(growth, 3),
            "target_kb": KNOWLEDGE_TARGET_KB,
        }


    return cached_warm("knowledge", 600, build, stale=3600)


BG_LINK_RE = re.compile(r"\[\[([A-Za-z0-9_.-]{1,120})(?:\|[^\]]*)?\]\]")
BG_NOTE_RE = re.compile(r"\bnote:([A-Za-z0-9_.-]{1,120})")
BG_CARD_RE = re.compile(r"\b(?:card:)?(TKT-\d{1,6})\b")


BRAIN_GRAPH_ITEMS = 8000
CARD_SUMMARY_MAX = 200000


def brain_graph_sample(items, div_class, cap):
    pass

    groups, order = {}, []
    for it in items:
        k = div_class.get(it.get("division"), "")
        if k not in groups:
            groups[k] = []
            order.append(k)
        groups[k].append(it)
    if len(items) <= cap:
        return list(items)
    take = {k: 0 for k in order}
    left = cap
    while left > 0:
        open_ = [k for k in order if take[k] < len(groups[k])]
        if not open_:
            break
        share = max(1, left // len(open_))
        for k in open_:
            n = min(share, len(groups[k]) - take[k], left)
            take[k] += n
            left -= n
            if left <= 0:
                break
    out = []
    for k in order:
        out.extend(_spread_by_kind(groups[k], take[k]))
    return out


def _spread_by_kind(items, n):
    pass

    if n >= len(items):
        return list(items)
    kinds, order = {}, []
    for it in items:
        k = it.get("kind") or ""
        if k not in kinds:
            kinds[k] = []
            order.append(k)
        kinds[k].append(it)
    out, i = [], 0
    while len(out) < n:
        took = False
        for k in order:
            if i < len(kinds[k]) and len(out) < n:
                out.append(kinds[k][i])
                took = True
        if not took:
            break
        i += 1
    return out


def brain_card_counts():
    pass


    path = os.path.join(CFG["nas"], "status", "cards-summary.json")
    try:
        if os.path.getsize(path) > CARD_SUMMARY_MAX:
            return {}
        raw = json.loads(read_text(path, CARD_SUMMARY_MAX))
    except Exception:
        return {}
    out = {}
    cls = raw.get("classes") if isinstance(raw, dict) else None
    if not isinstance(cls, dict):
        return {}
    for k, v in list(cls.items())[:40]:
        if not (isinstance(k, str) and re.fullmatch(r"\d{3}", k) and isinstance(v, dict)):
            continue
        row = {}
        for f in ("draft", "parked", "other"):
            n = v.get(f)
            if isinstance(n, int) and not isinstance(n, bool) and 0 <= n < 10**8:
                row[f] = n
        if row:
            out[k] = row
    return out


NOTE_DIVISION_MAX = 4_000_000


def brain_note_divisions():
    pass



    path = os.path.join(CFG["nas"], "status", "note-division.json")
    try:
        if os.path.getsize(path) > NOTE_DIVISION_MAX:
            return {}
        raw = json.loads(read_text(path, NOTE_DIVISION_MAX))
    except Exception:
        return {}
    notes = raw.get("notes") if isinstance(raw, dict) else None
    if not isinstance(notes, dict):
        return {}
    out = {}
    for k, v in notes.items():
        if len(out) >= 20000:
            break
        if not (isinstance(k, str) and 0 < len(k) <= 240 and isinstance(v, dict)):
            continue
        dv, cl, asg = v.get("division"), v.get("class"), v.get("assigned")
        if all(isinstance(x, str) and re.fullmatch(r"\d{3}", x) for x in (dv, cl, asg)) and dv != asg:
            out[k] = (dv, cl, asg)
    return out


def brain_apply_note_divisions(items, div_class, moves):
    pass

    out, delta = [], {}
    for it in items:
        mv = moves.get(it.get("id")) if it.get("kind") == "note" else None
        if mv and it.get("division") == mv[2] and mv[1] in set(div_class.values()):
            for key, d in (
                ("D:" + mv[2], -1),
                ("C:" + div_class.get(mv[2], ""), -1),
                ("D:" + mv[0], 1),
                ("C:" + mv[1], 1),
            ):
                delta[key] = delta.get(key, 0) + d
            it = dict(it, division=mv[0])
            div_class.setdefault(mv[0], mv[1])
        out.append(it)
    return out, delta







LIB_LIST_KINDS = ("notes", "sources", "cards")
LIB_LIST_FILE_MAX = 24_000_000
LIB_LIST_ROWS_MAX = 60000
LIB_LIST_PAGE_MAX = 200
LIB_LIST_FIELDS = (
    "id",
    "title",
    "class",
    "division",
    "kind",
    "status",
    "source_id",
    "use",
    "private_topic",
    "area",
    "in_index",
    "state",
)
_LIB_LIST_KEPT = {}
_LIB_LIST_LOCK = threading.Lock()


def _lib_list_rows(path):
    pass
    try:
        st = os.stat(path)
    except OSError:
        return None
    if st.st_size > LIB_LIST_FILE_MAX:
        return None
    key = (st.st_size, int(st.st_mtime))
    with _LIB_LIST_LOCK:
        got = _LIB_LIST_KEPT.get(path)
        if got and got[0] == key:
            return got[1]
    rows = []
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                if len(rows) >= LIB_LIST_ROWS_MAX:
                    break
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if isinstance(r, dict) and isinstance(r.get("id"), str):
                    row = {}
                    for k in LIB_LIST_FIELDS:
                        v = r.get(k)
                        if isinstance(v, bool):
                            row[k] = v
                        elif isinstance(v, (str, int)):
                            row[k] = str(v)[:240]
                    rows.append(row)
    except OSError:
        return None
    with _LIB_LIST_LOCK:
        if len(_LIB_LIST_KEPT) >= 3 and path not in _LIB_LIST_KEPT:
            _LIB_LIST_KEPT.pop(next(iter(_LIB_LIST_KEPT)))
        _LIB_LIST_KEPT[path] = (key, rows)
    return rows


LIB_LIST_ALL_MAX = 120000
_LIB_LIST_ALL = {}


def _lib_list_all_cards(base):
    pass


    try:
        names = sorted(n for n in os.listdir(base) if re.fullmatch(r"cards-\d{3}\.jsonl", n))
    except OSError:
        return None
    key = []
    for n in names:
        try:
            st = os.stat(os.path.join(base, n))
        except OSError:
            continue
        key.append((n, st.st_size, int(st.st_mtime)))
    if not key:
        return None
    key = tuple(key)
    with _LIB_LIST_LOCK:
        got = _LIB_LIST_ALL.get("cards")
        if got and got[0] == key:
            return got[1]
    rows = []
    for n, _size, _mt in key:
        part = _lib_list_rows(os.path.join(base, n))
        if part:
            rows.extend(part[: max(0, LIB_LIST_ALL_MAX - len(rows))])
    with _LIB_LIST_LOCK:
        _LIB_LIST_ALL["cards"] = (key, rows)
    return rows


def library_list(kind, cls="", offset=0, limit=100, q=""):
    pass

    if kind not in LIB_LIST_KINDS:
        raise ValueError("kind is one of: " + ", ".join(LIB_LIST_KINDS))
    cls = str(cls or "")
    if cls and not re.fullmatch(r"\d{3}", cls):
        raise ValueError("class is three digits")
    q = str(q or "").strip().lower()[:80]
    offset = max(0, int(offset))
    limit = max(1, min(LIB_LIST_PAGE_MAX, int(limit)))
    note = ""
    if kind == "notes":
        bi = d_brain_index()
        if not bi.get("ok"):
            raise NotAvailable(bi.get("error") or "index not readable")
        div_class = {dv["id"]: c["id"] for c in bi.get("classes", []) for dv in c.get("divisions", [])}
        items, _ = brain_apply_note_divisions(bi.get("items", []), div_class, brain_note_divisions())
        rows = [
            {
                "id": it.get("id", ""),
                "title": it.get("title", ""),
                "class": div_class.get(it.get("division"), ""),
                "division": it.get("division", ""),
                "kind": it.get("kind", ""),
                "status": it.get("status", ""),
            }
            for it in items
            if it.get("kind") == "note"
        ]
    else:
        base = os.path.join(CFG["nas"], "status", "library-list")
        if kind == "cards" and cls:
            rows = _lib_list_rows(os.path.join(base, "cards-%s.jsonl" % cls))
        elif kind == "cards":
            rows = _lib_list_all_cards(base)
        else:
            rows = _lib_list_rows(os.path.join(base, "sources.jsonl"))
        if rows is None:
            rows, note = [], "The list file for this is not on the Brain share yet."
    if cls and kind != "cards":
        rows = [r for r in rows if r.get("class") == cls]
    if q:
        rows = [r for r in rows if q in str(r.get("id", "")).lower() or q in str(r.get("title", "")).lower()]
    return {
        "kind": kind,
        "class": cls,
        "total": len(rows),
        "offset": offset,
        "rows": rows[offset : offset + limit],
        "note": note,
    }


def _note_links(text):
    pass
    mm = re.search(r"^modified:\s*(\d{4}-\d{2}-\d{2})", text, re.M)
    refs = set(BG_LINK_RE.findall(text)) | set(BG_NOTE_RE.findall(text))
    for ln in text.splitlines()[:40]:
        if ln.startswith(("recurrence_of:", "supersedes:")):
            refs |= set(re.findall(r"[A-Za-z0-9_.-]{2,120}", ln.split(":", 1)[1].replace("note:", " ")))
    return [mm.group(1) if mm else "", sorted(refs), sorted(set(BG_CARD_RE.findall(text)))[:12]]


def _notes_links(notes):
    pass



    def read(root, path):
        if os.path.isabs(path) or ".." in path.split("/") or "\0" in path:
            return None
        full = os.path.realpath(os.path.join(root, path))
        if not full.startswith(root + os.sep):
            return None
        try:
            return _note_links(read_text(full, 60000))
        except Exception:
            return None

    local = os.path.realpath(CFG["brain"]) if os.path.isdir(CFG["brain"]) else None
    share = os.path.realpath(CFG["nas"])
    known, fresh, out, today = _kept("note-links", "1"), {}, [], int(time.time() // 86400)
    for it in notes:
        path = it["path"]
        links = read(local, path) if local else None
        if links is None:
            stamp = "|".join(str(it.get(k) or "") for k in ("id", "title", "date", "status", "division"))
            hit = known.get(path)
            if not (isinstance(hit, list) and len(hit) == 3 and isinstance(hit[2], list) and len(hit[2]) == 3):
                hit = None
            if hit is None or hit[0] != stamp or _check_due(path, hit[1], 7):
                got = read(share, path)
                if got is not None:
                    hit = [stamp, today, got]
            if hit is None:
                continue
            fresh[path], links = hit, hit[2]
        out.append((it, links))
    if fresh != known:
        _keep("note-links", "1", fresh)
    return out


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
        card_counts = brain_card_counts()
        for c in bi.get("classes", []):
            ck = card_counts.get(c["id"]) or {}
            node(
                "C:" + c["id"],
                t="class",
                label=c["name"],
                cls=c["id"],
                n=c.get("notes", 0) + c.get("sources", 0),
                notes=c.get("notes", 0),
                sources=c.get("sources", 0),
                **({"cards": ck} if ck else {}),
            )
            for dv in c.get("divisions", []):
                node(
                    "D:" + dv["id"],
                    t="division",
                    label=dv["name"],
                    cls=c["id"],
                    n=dv.get("notes", 0) + dv.get("sources", 0),
                    notes=dv.get("notes", 0),
                    sources=dv.get("sources", 0),
                )
                edge("C:" + c["id"], "D:" + dv["id"], "filed")
                div_class[dv["id"]] = c["id"]



        all_items, moved = brain_apply_note_divisions(bi.get("items", []), div_class, brain_note_divisions())
        for key, d in moved.items():
            nd = by_id.get(key)
            if nd:
                nd["notes"] = max(0, nd.get("notes", 0) + d)
                nd["n"] = nd["notes"] + nd.get("sources", 0)
        items = brain_graph_sample(all_items, div_class, BRAIN_GRAPH_ITEMS)
        notes = []
        for it in items:
            nid = "N:" + it["id"]
            if nid in seen:
                nid = "N:%s:%s" % (it.get("kind") or "item", it["id"])
            cls = div_class.get(it.get("division"), "")
            node(
                nid,
                t=(it.get("kind") or "item"),
                label=(it.get("title") or it["id"])[:120],
                note=it["id"],
                cls=cls,
                div=it.get("division", ""),
                topic=(it.get("topic") or "")[:120],
            )
            edge("D:" + it.get("division", ""), nid, "filed")
            if it.get("kind") == "note" and str(it.get("path", "")).endswith(".md"):
                notes.append(it)
        cards = {}
        for it, (mod, refs, cited) in _notes_links(notes[:1500]):
            nid = "N:" + it["id"]
            if mod and nid in by_id:
                by_id[nid]["mod"] = mod
            for r in refs:
                if r != it["id"] and ("N:" + r) in seen:
                    edge(nid, "N:" + r, "link")
            for cid in cited:
                cards.setdefault(cid, set()).add(nid)
        for cid, ns in sorted(cards.items()):
            node("K:" + cid, t="card", label=cid, cls="card")
            for n in ns:
                edge(n, "K:" + cid, "cites")
        counts = {}
        for n in nodes:
            counts[n["t"]] = counts.get(n["t"], 0) + 1
        return {
            "ok": True,
            "generation": bi.get("generation"),
            "published_at": bi.get("published_at"),
            "classes": [{"id": c["id"], "name": c["name"]} for c in bi.get("classes", [])],
            "nodes": nodes,
            "edges": edges,
            "counts": counts,
            "links": sum(1 for e in edges if e["k"] == "link"),
            "cites": sum(1 for e in edges if e["k"] == "cites"),
        }




    return cached_warm("brain_graph", 600, build, stale=3600)


def d_brain_canopy():
    pass


    g = d_brain_graph()
    if not isinstance(g, dict) or not g.get("ok"):
        return {"ok": False, "error": "brain graph not available"}
    nodes, n = [], 0


    raw = list(g.get("nodes") or [])
    raw.sort(key=lambda x: (x.get("t") not in ("class", "division"), not x.get("mod"), str(x.get("mod") or "")))
    for x in raw:
        t = x.get("t")
        if t == "class":
            continue
        if t == "division":
            nodes.append({"id": x.get("id"), "t": "division", "label": "", "cls": x.get("cls")})
        elif x.get("cls") and x.get("cls") != "card":
            n += 1
            nodes.append({"id": "i%d" % n, "t": t, "cls": x.get("cls"), "div": x.get("div") or ""})
    return {
        "ok": True,
        "generation": g.get("generation"),
        "classes": [{"id": c.get("id"), "name": ""} for c in g.get("classes") or []],
        "nodes": nodes,
        "edges": [],
    }


BRAIN_SHELVES = ("system", "vendor", "admin", "garden", "knowledge")
BRAIN_MERGE_TIMES = ((7, 13), (10, 13), (13, 13), (16, 13), (19, 13))


def brain_next_merge(status, now):
    pass



    from zoneinfo import ZoneInfo

    eastern = ZoneInfo("America/New_York")
    status = status if isinstance(status, dict) else {}
    for key, back in (("next_slot_at", 0), ("next_due_at", 2)):
        try:
            at = _aware(parse_ts(status.get(key)))
            at = at and at - datetime.timedelta(hours=back)
        except Exception:
            at = None
        if at and now < at <= now + datetime.timedelta(days=1):
            return at.astimezone(eastern)
    now = now.astimezone(eastern)
    slots = [
        (now + datetime.timedelta(days=add)).replace(hour=h, minute=m, second=0, microsecond=0)
        for add in (0, 1)
        for h, m in BRAIN_MERGE_TIMES
    ]
    return next(c for c in slots if c > now)


def brain_last_merge(folder):
    pass

    try:
        names = sorted(n for n in os.listdir(folder) if re.fullmatch(r"\d{8}T\d{6}Z-[0-9a-f]{4,16}-merge\.json", n))
    except OSError:
        return None
    for name in reversed(names[-3:]):
        try:
            d = read_json(os.path.join(folder, name))
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        out = {"merged": 0, "rejected": 0, "unchanged": 0}
        for c in d.get("candidates") or []:
            k = c.get("outcome") if isinstance(c, dict) else None
            if k in out:
                out[k] += 1
        at = parse_ts(d.get("started_utc")) if d.get("started_utc") else None
        return {
            "run": str(d.get("run_id") or name[:16])[:60],
            "at": iso(at) if at else None,
            "accepted": out["merged"],
            "rejected": out["rejected"],
            "unchanged": out["unchanged"],
            "still_held": 0,
            "exit": d.get("exit_code") if isinstance(d.get("exit_code"), int) else None,
        }
    return None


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
        held = sorted(
            os.path.basename(f)[:-11] for f in glob.glob(os.path.join(root, "_staging", "_rejected", "*.reason.txt"))
        )
        last = None
        logs = sorted(glob.glob(os.path.join(root, "_staging", "_merge-log", "merge-*.json")))
        if logs:
            try:
                d = read_json(logs[-1])
                last = {
                    "run": d.get("run"),
                    "accepted": len(d.get("accepted") or []),
                    "rejected": len(d.get("rejected") or []),
                    "unchanged": d.get("unchanged"),
                    "still_held": len(d.get("still_held") or []),
                }
            except Exception:
                pass


        rec = brain_last_merge(nas("receipts"))
        if rec:
            last = rec
        now = now_et()
        try:
            merge_status = read_json(nas("status", "brain-merge.json"))
        except Exception:
            merge_status = None
        nxt = brain_next_merge(merge_status, now)
        classes = []
        try:
            for line in read_text(os.path.join(root, "CATALOG.md"), 200000).splitlines():
                m = re.match(r"^\|?\s*(\d{3})\s*\|\s*([^|]+?)\s*\|\s*(\d+)\s*\|", line)
                if m:
                    classes.append({"call": m.group(1), "name": m.group(2)[:60], "notes": int(m.group(3))})
        except Exception:
            pass
        return {
            "shelves": shelves,
            "total_notes": sum(s["notes"] for s in shelves),
            "held": held[:20],
            "held_count": len(held),
            "last_merge": last,
            "next_merge": iso(nxt),
            "classes": classes[:20],
        }

    return cached("brain", 60, build)


def d_console():
    pass
    url = CFG["console"]
    try:
        with urllib.request.urlopen(url + "/api/status", timeout=3) as r:
            st = json.loads(r.read())
        keep = (
            "model",
            "ollama",
            "proxy_port",
            "version",
            "up",
            "loaded",
            "ollama_version",
            "worker",
            "loaded_models",
            "tasks",
            "last_activity",
            "error",
        )
        return {"up": True, "url": url, "status": {k: st.get(k) for k in keep if k in st}}
    except Exception as e:

        plain_feed_error("console", e)
        return {"up": False, "url": url, "error": "it did not answer on this machine"}


def d_brain_rd():
    pass
    return cached("brain_rd", 3600, lambda: read_json(os.path.join(HERE, "data", "brain-rd.json")))







TODAY_WINDOW_H = 24
_TD_JOB = re.compile(
    r"^Job (?:com\.conuco\.)?([\w.-]+) (FAILED|PARKED) at (\S+) \(exit (-?\d+) after (\S+) attempts?\):\s*(.*)$"
)
_TD_MERGE = re.compile(r"^Brain merge (FAILED|PARKED) at (\S+) \(exit (-?\d+)[^)]*\):\s*(.*)$")
_TD_PIPE = re.compile(
    r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}) ET card pipeline ([\d.]+): (\d+) card drafts \((\d+) parked; (\d+) of (\d+) points passed[^;]*; (\d+) failed, (\d+) unreadable"
)
_TD_HELD = re.compile(r"^Inbox gate held (\d+) folder\(s\)[^0-9]*(\d{4}-\d{2}-\d{2} \d{2}:\d{2}) ET")
_TD_ET = re.compile(r"(\d{4}-\d{2}-\d{2}) (\d{2}):(\d{2}) ET")
_TD_ISO = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})")


def _td_et(date, hh, mm):
    from zoneinfo import ZoneInfo

    d = datetime.datetime.strptime("%s %s:%s" % (date, hh, mm), "%Y-%m-%d %H:%M")
    return d.replace(tzinfo=ZoneInfo("America/New_York"))


def _td_when(ln):
    pass
    m = _TD_ISO.search(ln)
    if m:
        t = parse_ts(m.group(0))
        if t:
            return _aware(t)
    m = _TD_ET.search(ln)
    if m:
        return _td_et(m.group(1), m.group(2), m.group(3))
    return None


def _td_reason(state, code, why):
    pass
    w = (why or "").strip()
    if "wall-clock cap" in w:
        return "ran out of time and was stopped"
    if "not mounted" in w.lower():
        return "the Brain share was not mounted"
    if re.match(r"^exit -?\d+; see the job's own log", w) or not w:
        return "stopped with an error (exit %s)" % code
    w = re.split(r"(?::\s*/|\s+Owner \w+, fix by|\s+\[event )", w)[0].strip().rstrip(".:")
    w = re.sub(r"/\S+", "a file", w)
    return (w[:110] + "…") if len(w) > 110 else (w or "stopped with an error (exit %s)" % code)


def _td_scrub(text):
    pass
    t = re.sub(r"\s*\[event [^\]]*\]?", "", text or "")
    t = _TD_ISO.sub("", t)
    t = re.sub(r"(?<![\w/])(?:~/|/)[\w.@~-]+(?:/[\w.@~-]+)*/?", "a file", t)
    t = re.sub(r"\bcom\.conuco\.([\w-]+)", lambda m: m.group(1).replace("-", " "), t)
    t = re.sub(r"^\d{1,2}:\d{2} ET\s*", "", t.strip())
    t = re.sub(r"\s{2,}", " ", t).strip()
    return (t[:157] + "…") if len(t) > 160 else t


def _td_name(job):
    return job.replace("-", " ").replace("_", " ").strip().capitalize()


def today_digest(text, now=None, window_h=TODAY_WINDOW_H):
    pass

    now = _aware(now) if now else datetime.datetime.now(datetime.timezone.utc)
    since = now - datetime.timedelta(hours=window_h)
    jobs, runs, held, alerts, other = {}, [], [], [], []
    trend = []
    for raw in (text or "").splitlines():
        ln = re.sub(r"^[-*]\s+", "", raw.strip())
        if not _bi_shown(ln):
            continue
        when = _td_when(ln)
        m = _TD_PIPE.match(ln)
        if m:
            run_ = {
                "at": _td_et(*re.match(r"(\S+) (\d\d):(\d\d)", m.group(1)).groups()).isoformat(timespec="minutes"),
                "version": m.group(2),
                "drafts": int(m.group(3)),
                "parked": int(m.group(4)),
                "passed": int(m.group(5)),
                "points": int(m.group(6)),
                "failed": int(m.group(7)),
                "unreadable": int(m.group(8)),
            }
            trend.append(run_)
            if when and when >= since:
                runs.append(run_)
            continue
        if not when or when < since or when > now + datetime.timedelta(hours=1):
            continue
        m = _TD_JOB.match(ln)
        mm = None if m else _TD_MERGE.match(ln)
        if m or mm:
            if m:
                job, state, code, why, owner = m.group(1), m.group(2), m.group(4), m.group(6), None
                o = re.search(r"Owner (\w+), fix by", why)
                owner = o.group(1) if o else None
            else:
                job, state, code, why, owner = "brain-merge", mm.group(1), mm.group(3), mm.group(4), None
            j = jobs.setdefault(
                job,
                {
                    "job": job,
                    "name": "Brain merge" if job == "brain-merge" else _td_name(job),
                    "failed": 0,
                    "parked": 0,
                    "owner": owner,
                    "events": [],
                },
            )
            j["failed" if state == "FAILED" else "parked"] += 1
            j["events"].append(
                {"at": when.isoformat(timespec="seconds"), "state": state, "reason": _td_reason(state, code, why)}
            )
            continue
        m = _TD_HELD.match(ln)
        if m:
            held.append({"at": when.isoformat(timespec="minutes"), "folders": int(m.group(1))})
            continue
        if "ALERT" in ln:
            alerts.append({"at": when.isoformat(timespec="minutes"), "text": _td_scrub(ln)})
            continue
        other.append({"at": when.isoformat(timespec="minutes"), "text": _td_scrub(ln)})
    out_jobs = []
    for j in jobs.values():
        j["events"].sort(key=lambda e: e["at"], reverse=True)
        j["count"] = j["failed"] + j["parked"]
        j["last_at"] = j["events"][0]["at"]
        j["reason"] = j["events"][0]["reason"]
        j["state"] = "FAILED" if j["failed"] else "PARKED"
        j["events"] = j["events"][:12]
        out_jobs.append(j)
    out_jobs.sort(key=lambda j: j["last_at"], reverse=True)
    tot = {k: sum(r[k] for r in runs) for k in ("drafts", "parked", "passed", "points", "failed", "unreadable")}
    return {
        "ok": True,
        "window_h": window_h,
        "since": since.isoformat(timespec="minutes"),
        "now": now.isoformat(timespec="minutes"),
        "jobs": out_jobs,
        "job_events": sum(j["count"] for j in out_jobs),
        "pipeline": dict(tot, runs=len(runs), last=(trend[-1] if trend else None), trend=trend[-8:]),
        "held": {"count": sum(h["folders"] for h in held), "events": held[-5:]},
        "alerts": alerts[-5:],
        "other": other[-5:],
    }


def d_brain_today():
    pass

    def build():
        try:
            text, at = _bi_read(nas("today.md"), 400000, True)
        except FileNotFoundError:
            return {"ok": False, "state": "nodata", "note": "The daily read has not been written yet."}
        out = today_digest(text)
        out["written_at"] = at
        gaps, gaps_at = _bi_lines(nas("gaps.md"), with_time=True)
        out["gaps"] = {"count": len(gaps) if gaps is not None else None, "lines": (gaps or [])[:50], "at": gaps_at}
        return out

    return cached_warm("brain_today", 300, build)




RR_THEMES = [
    (
        "security",
        "Security and standards",
        ["standards", "vendor", "threat-intel", "certifications", "splunk-soar", "web-release-standards"],
    ),
    ("ai", "AI and models", ["ai", "defense-ai", "tooling", "knowledge-organization"]),
    (
        "infra",
        "Infrastructure and ops",
        [
            "networking",
            "cloud-containers",
            "data-databases",
            "macos-admin",
            "linux",
            "home-lab",
            "observability",
            "radio-comms",
        ],
    ),
    (
        "software",
        "Software and web",
        ["tech-development", "web-development", "python", "java", "programming-languages"],
    ),
    ("service", "Public service", ["public-service", "benefits"]),
    (
        "business",
        "Business and money",
        [
            "finance",
            "financial-planning",
            "business-development",
            "business-operations",
            "funding",
            "ecommerce",
            "marketing-content",
            "quant-analysis",
            "home-loans",
            "project-management",
        ],
    ),
    (
        "learning",
        "Learning and reference",
        [
            "mit-open-learning",
            "university-open-courses",
            "open-access-books",
            "general-reference",
            "history-computing",
            "mathematics",
            "physics",
            "writing",
            "it-learning",
            "uk-ireland-open-resources",
            "aeronautics",
            "space-exploration",
            "electrical-engineering",
        ],
    ),
    (
        "home",
        "Home and life",
        [
            "gardening",
            "homesteading",
            "carpentry",
            "baking",
            "car-maintenance",
            "outdoors",
            "travel",
            "emergency-preparedness",
            "solar-energy",
            "local-law",
            "kids-stories",
            "tcg",
            "streaming",
        ],
    ),
]
RR_NEW_DAYS = 14
RR_AREA_NAMES = {
    "ai": "AI",
    "tcg": "TCG",
    "benefits": "Benefits",
    "splunk-soar": "Splunk SOAR",
    "defense-ai": "Defense AI",
    "mit-open-learning": "MIT open learning",
    "it-learning": "IT learning",
    "uk-ireland-open-resources": "UK and Ireland open resources",
    "macos-admin": "macOS admin",
}


def _rr_name(area):
    return RR_AREA_NAMES.get(area) or area.replace("-", " ").capitalize()


def research_roots_model(manifests, ledger, packs, brief=None, head=None, now=None):
    pass
    now = _aware(now) if now else datetime.datetime.now(datetime.timezone.utc)
    cut = (now - datetime.timedelta(days=RR_NEW_DAYS)).date().isoformat()
    theme_of = {}
    for tid, _, areas in RR_THEMES:
        for a in areas:
            theme_of.setdefault(a, tid)
    areas, tot = [], {"sources": 0, "shelf": 0, "held": 0, "waiting": 0, "errors": 0}
    newest = ""
    for area in sorted(manifests):
        entries = [e for e in (manifests[area] or []) if isinstance(e, dict) and e.get("id")]
        if not entries:
            continue
        a = {
            "id": area,
            "name": _rr_name(area),
            "theme": theme_of.get(area, "other"),
            "sources": len(entries),
            "shelf": 0,
            "held": 0,
            "waiting": 0,
            "errors": 0,
            "first": "",
            "last": "",
            "publishers": {},
            "items": [],
        }
        for e in entries:
            led = ledger.get(e["id"]) or {}
            vs = [v for v in (led.get("versions") or []) if isinstance(v, dict)]
            dates = sorted(str(v.get("fetched_at") or "")[:10] for v in vs if v.get("fetched_at"))
            flag = str(e.get("license_flag") or "NONE")
            if vs:
                st = "shelf"
            elif flag not in ("NONE", "") and ("Owner" in flag or "link-only" in flag or "HOLD" in flag):
                st = "held"
            else:
                st = "waiting"
            a[st] += 1
            if led.get("last_error"):
                a["errors"] += 1
            if dates:
                a["first"] = min(a["first"] or dates[0], dates[0])
                a["last"] = max(a["last"], dates[-1])
            pub = str(e.get("publisher") or "").strip()
            if pub:
                a["publishers"][pub] = a["publishers"].get(pub, 0) + 1
            a["items"].append([str(e.get("title") or e["id"])[:140], st, dates[0] if dates else "", pub[:60]])
        a["new"] = bool(a["first"] and a["first"] >= cut)
        a["publishers"] = [p for p, _ in sorted(a["publishers"].items(), key=lambda kv: (-kv[1], kv[0]))[:3]]
        a["items"] = sorted(a["items"], key=lambda it: it[2] or "0", reverse=True)[:60]
        for k in tot:
            tot[k] += a[k]
        newest = max(newest, a["last"])
        areas.append(a)
    pk = []
    for name in sorted(packs):
        text = packs[name] or ""
        first = (text.strip().splitlines() or [name])[0].lstrip("# ").strip()
        title = re.split(r"\s+research pack\b|\s+\(", first, flags=re.I)[0]
        m = re.search(r"Built (\d{4}-\d{2}-\d{2})", text)
        built = m.group(1) if m else ""
        pk.append({"id": name, "name": title[:90] or name, "built": built, "new": bool(built and built >= cut)})
        newest = max(newest, built)
    themes = []
    for tid, tname, _ in RR_THEMES + [("other", "Other", [])]:
        mine = [a for a in areas if a["theme"] == tid]
        if mine:
            themes.append(
                {
                    "id": tid,
                    "name": tname,
                    "areas": [a["id"] for a in sorted(mine, key=lambda a: -a["sources"])],
                    "sources": sum(a["sources"] for a in mine),
                    "new": sum(1 for a in mine if a["new"]),
                }
            )
    out = {
        "ok": True,
        "as_of": newest,
        "head": head,
        "new_days": RR_NEW_DAYS,
        "totals": dict(tot, areas=len(areas), packs=len(pk)),
        "themes": themes,
        "areas": areas,
        "packs": pk,
        "new_areas": [a["id"] for a in areas if a["new"]],
    }
    if isinstance(brief, dict) and isinstance(brief.get("graph"), dict):
        g = brief["graph"]
        cnt = {}
        for n in g.get("nodes") or []:
            if isinstance(n, list) and len(n) > 1 and n[1] != "pattern":
                cnt[n[1]] = cnt.get(n[1], 0) + 1
        out["brief"] = {
            "as_of": brief.get("as_of"),
            "updated": brief.get("updated"),
            "groups": g.get("groups") or {},
            "counts": cnt,
            "patterns": [
                n[0] for n in (g.get("nodes") or []) if isinstance(n, list) and len(n) > 1 and n[1] == "pattern"
            ],
        }
    return out


def _rr_batch(git_dir, specs, timeout=30):
    pass
    try:
        p = subprocess.run(
            ["git", "--git-dir", git_dir, "cat-file", "--batch"],
            input="".join(x + "\n" for x in specs).encode(),
            capture_output=True,
            timeout=timeout,
        )
        return p.returncode, p.stdout
    except Exception:
        return 99, b""


def _rr_parse_batch(buf, names):
    pass

    files, i = {}, 0
    for n in names:
        nl = buf.find(b"\n", i)
        if nl < 0:
            raise NotAvailable("the Sources mirror could not be read")
        head = buf[i:nl].split()
        i = nl + 1
        if len(head) == 2 and head[1] == b"missing":
            continue
        if len(head) < 3 or head[1] != b"blob" or not head[2].isdigit():
            raise NotAvailable("the Sources mirror could not be read")
        size = int(head[2])
        if i + size > len(buf):
            raise NotAvailable("the Sources mirror could not be read")
        files[n] = buf[i : i + size].decode("utf-8", "replace")
        i += size + 1
    return files


def _rr_read_mirror(git_dir, runner=None, batch=None):
    pass
    rc, names = (runner or run)(
        ["git", "--git-dir", git_dir, "ls-tree", "-r", "--name-only", "HEAD", "--", "manifest", "ledger", "packs"],
        timeout=20,
    )
    if rc != 0:
        raise NotAvailable("the Sources mirror could not be read")
    want = [
        n
        for n in names.splitlines()
        if (n.startswith(("manifest/", "ledger/")) and n.endswith(".json"))
        or (n.startswith("packs/") and n.endswith("/PACK.md"))
    ]
    rc, out = (batch or _rr_batch)(git_dir, ["HEAD:" + n for n in want])
    if rc != 0:
        raise NotAvailable("the Sources mirror could not be read")
    files = _rr_parse_batch(out, want)
    rc, h = (runner or run)(["git", "--git-dir", git_dir, "log", "-1", "--format=%h %cI"], timeout=10)
    return files, (h.strip() if rc == 0 else None)


def _rr_split(files):
    manifests, ledger, packs = {}, {}, {}
    for n, text in files.items():
        try:
            if n.startswith("manifest/"):
                doc = json.loads(text)
                if isinstance(doc, list):
                    manifests[n[9:-5]] = doc
            elif n.startswith("ledger/"):
                ledger[n[7:-5]] = json.loads(text)
            else:
                packs[n.split("/")[1]] = text
        except ValueError:
            continue
    return manifests, ledger, packs


def d_research_roots():
    pass

    def build():
        git_dir = nas("git-mirror", "conuco-sources.git")
        if not os.path.isdir(git_dir):
            return {"ok": False, "state": "nodata", "note": "The sources record is not on the NAS yet."}
        files, head = _rr_read_mirror(git_dir)
        manifests, ledger, packs = _rr_split(files)
        try:
            brief = d_brain_rd()
        except Exception:
            brief = None
        return research_roots_model(manifests, ledger, packs, brief, head)

    return cached_warm("research_roots", 1800, build, stale=7200)


BI_CLASS_RE = re.compile(r"^\|\s*\[(\d{3})\]\([^)]*\)\s*\|\s*([^|]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|")
BI_DIV_RE = re.compile(r"^\|\s*\[(\d{3})\]\([^)]*\)\s*\|\s*([^|]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*([^|]*?)\s*\|")


def _bi_lines(path, limit=200, newest=False, with_time=False):
    pass




    try:
        text, written_at = _bi_read(path, 100000, newest)
        out = []
        for ln in text.splitlines():
            ln = ln.strip()
            if not _bi_shown(ln):
                continue
            out.append(re.sub(r"^[-*]\s+", "", ln)[:300])
        got = list(reversed(out[-limit:])) if newest else out[:limit]
        return (got, written_at) if with_time else got
    except Exception:
        return (None, None) if with_time else None


def _bi_shown(ln):
    pass

    return bool(ln) and not ln.startswith("#") and not ln.startswith("---") and "\ufffd" not in ln


def _bi_read(path, max_bytes, tail):
    pass




    with open(path, "rb") as f:
        st = os.fstat(f.fileno())
        size = st.st_size
        if not tail:
            text = f.read(min(size, max_bytes)).decode("utf-8", errors="replace")
        else:
            for window in (max_bytes, 10 * max_bytes):
                start = max(0, size - window - 1)
                f.seek(start)
                data = f.read(size - start)
                if start > 0:
                    data = data.partition(b"\n")[2]
                text = data.decode("utf-8", errors="replace")
                if start == 0 or any(_bi_shown(ln.strip()) for ln in text.splitlines()):
                    break
    written_at = datetime.datetime.fromtimestamp(st.st_mtime, datetime.timezone.utc).isoformat(timespec="seconds")
    return text, written_at


def _face_clip(v, n=600):
    if isinstance(v, str):
        return v[:n]
    if isinstance(v, list):
        return [_face_clip(x, n) for x in v[:20]]
    if isinstance(v, dict):
        return {str(k)[:40]: _face_clip(x, n) for k, x in list(v.items())[:10]}
    return v if isinstance(v, (int, float, bool)) or v is None else str(v)[:n]


CARD_FACE_KEYS = ("title", "summary", "keys", "note", "sources", "questions", "status", "updated")


def _card_faces(folder, wanted):
    pass




    try:
        with os.scandir(folder) as it:
            names = {e.name for e in it}
    except OSError:
        names = None
    shape = "1 " + " ".join(CARD_FACE_KEYS)
    known = _kept("card-faces", shape)
    out, today = {}, int(time.time() // 86400)
    for cid in sorted(wanted):
        if not cid or cid[0] == "." or "\0" in cid or os.path.basename(cid) != cid:
            continue
        if names is not None and cid + ".json" not in names:
            continue
        hit = known.get(cid)
        if not (isinstance(hit, list) and len(hit) == 2 and isinstance(hit[0], dict)):
            hit = None
        if names is not None and (hit is None or _check_due(cid, hit[1], 7)):
            try:
                card = json.loads(read_text(os.path.join(folder, cid + ".json"), 64000))
                hit = [{k: _face_clip(card.get(k)) for k in CARD_FACE_KEYS}, today]
            except Exception:
                pass
        if hit:
            out[cid] = hit
    if out != known:
        _keep("card-faces", shape, out)
    paths = None
    if names and "paths.json" in names:
        try:
            paths = read_json(os.path.join(folder, "paths.json"))
        except Exception:
            pass
    return {cid: hit[0] for cid, hit in out.items()}, paths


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
                c = {
                    "id": m.group(1),
                    "name": m.group(2)[:80],
                    "notes": int(m.group(4)),
                    "sources": int(m.group(5)),
                    "divisions": [],
                }
                try:
                    for dl in read_text(os.path.join(gen, c["id"], "INDEX.md"), 200000).splitlines():
                        d = BI_DIV_RE.match(dl)
                        if d:
                            c["divisions"].append(
                                {
                                    "id": d.group(1),
                                    "name": d.group(2)[:80],
                                    "notes": int(d.group(3)),
                                    "sources": int(d.group(4)),
                                    "scope": d.group(5)[:200],
                                }
                            )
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
                    items.append(
                        {
                            k: (r.get(k) or "")[:240]
                            for k in (
                                "kind",
                                "id",
                                "title",
                                "path",
                                "division",
                                "topic",
                                "source",
                                "date",
                                "status",
                                "owner",
                            )
                        }
                    )
                    if len(items) >= 20000:
                        break
        except Exception:
            pass
        cards, paths = _card_faces(os.path.join(nas, "cards"), {it["id"] for it in items})
        today, today_at = _bi_lines(os.path.join(nas, "today.md"), 20, newest=True, with_time=True)
        gaps, gaps_at = _bi_lines(os.path.join(nas, "gaps.md"), with_time=True)
        return {
            "ok": True,
            "generation": os.path.basename(cur["current"]),
            "published_at": cur.get("published_at"),
            "version": cur.get("version"),
            "classes": classes,
            "items": items,
            "cards": cards,
            "today": today,
            "gaps": gaps,
            "today_at": today_at,
            "gaps_at": gaps_at,
            "paths": paths if isinstance(paths, list) else None,
        }

    return cached_warm("brain_index", 300, build)






REUSE_JSON_FEEDS = frozenset({"brain_index"})
_JSON_REUSE = {}


def data_reply_bytes(name, out):
    pass
    hit = _JSON_REUSE.get(name)
    if hit is not None and hit[0] is out:
        data = hit[1]
    else:
        data = json.dumps(out, ensure_ascii=False).encode("utf-8")
        _JSON_REUSE[name] = (out, data)
    head = json.dumps({"ok": True, "name": name, "at": iso()}, ensure_ascii=False)[:-1]
    return (head + ', "data": ').encode("utf-8") + data + b"}"


def without_faces(bi):
    pass

    return dict(bi, cards={}) if isinstance(bi, dict) and bi.get("cards") else bi


def d_brain_index_summary():
    pass

    bi = d_brain_index()
    if not isinstance(bi, dict) or bi.get("ok") is False:
        return bi
    items = bi.get("items") or []
    return {
        "ok": True,
        "generation": bi.get("generation"),
        "published_at": bi.get("published_at"),
        "version": bi.get("version"),
        "classes": bi.get("classes") or [],
        "item_count": len(items),
        "card_count": len(bi.get("cards") or {}),
        "today": bi.get("today"),
        "gaps": bi.get("gaps"),
    }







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



_HW_DNS_POOL = concurrent.futures.ThreadPoolExecutor(max_workers=8, thread_name_prefix="hw-dns")
HW_RESOLVE_TTL_S = 30


_HW_DNS_INFLIGHT = {}
_HW_DNS_LOCK = threading.RLock()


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
    if (
        not isinstance(aliases, list)
        or len(aliases) > 5
        or not all(isinstance(a, str) and HW_HOST_RE.match(a) for a in aliases)
    ):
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
        out.append(
            {
                "label": lab.strip(),
                "protocol": proto,
                "port": port,
                "path": path,
                "user": user,
                "primary": prim,
                "requires_open_port": req,
                "url": hw_url(proto, host, port, path, user),
            }
        )
    if sum(1 for a in out if a["primary"]) != 1:
        return bad("exactly one action must be primary")
    return {
        "id": ident,
        "name": raw["name"].strip(),
        "role": raw["role"].strip(),
        "host": host,
        "aliases": list(aliases),
        "icon": raw["icon"],
        "actions": out,
        "health": {"port": health["port"], "timeout_ms": tmo},
        "notes": notes.strip(),
    }, None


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
            for info in _HW_DNS_POOL.submit(socket.getaddrinfo, hn, None).result(timeout=2.0):
                ips.add(info[4][0].split("%")[0])
        except Exception:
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


def hw_literal(host):
    pass
    try:
        return str(ipaddress.ip_address(str(host).strip("[]").split("%")[0]))
    except ValueError:
        return None


def _hw_dns_done(host, fut):
    with _HW_DNS_LOCK:
        if _HW_DNS_INFLIGHT.get(host) is fut:
            del _HW_DNS_INFLIGHT[host]


def hw_resolve(host, timeout=2.0):
    pass


    lit = hw_literal(host)
    if lit:
        return [lit]
    key = "hw_resolve:" + host
    with _CACHE_LOCK:
        hit = _CACHE.get(key)
        if hit and time.time() - hit[0] < HW_RESOLVE_TTL_S:
            return hit[1]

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

    with _HW_DNS_LOCK:
        fut = _HW_DNS_INFLIGHT.get(host)
        if fut is None:
            fut = _HW_DNS_INFLIGHT[host] = _HW_DNS_POOL.submit(look)

            fut.add_done_callback(lambda f, host=host: _hw_dns_done(host, f))
    try:
        ips = fut.result(timeout=timeout)
    except Exception:
        ips = []
    if ips:
        with _CACHE_LOCK:
            _CACHE[key] = (time.time(), ips)
    return ips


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
    out = {
        "id": dev["id"],
        "reachable": False,
        "latency_ms": None,
        "checked_at": iso(),
        "ip": ips[0] if ips else None,
        "open_ports": {},
    }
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


def hw_probe_all(devs):
    pass
    return list(_HW_POOL.map(hw_probe, devs))


def hw_status(dev_id=None):
    pass
    devs = [hw_device(dev_id)] if dev_id is not None else hw_load()["devices"]

    def build():
        rows = hw_probe_all(devs)


        icons = {d["id"]: d.get("icon") for d in devs}
        for r in rows:
            if not r["reachable"] and r["ip"] and icons.get(r["id"]) == "nas":
                try:
                    shares = d_shares()["shares"]
                    r["shares_ok"] = bool(shares) and all(s["state"] == "green" for s in shares)
                except Exception:
                    r["shares_ok"] = False
        return rows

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
        out = {
            "state": "red",
            "detail": "",
            "grafana": {"up": False},
            "prometheus": {"up": False, "targets": []},
            "local_base": GRAFANA["url"],
            "lan_port": GRAFANA["lan_port"] if LAN["clients"] else None,
            "dashboard": GRAFANA["uid"],
            "panels": GRAFANA_PANELS,
            "groups": [
                {
                    "key": "farm",
                    "title": "Lab numbers",
                    "dashboard": GRAFANA_FARM["uid"],
                    "slug": "farm",
                    "range": GRAFANA_FARM["range"],
                    "panels": GRAFANA_FARM_PANELS,
                    "note": "History starts when your metrics service starts collecting.",
                }
            ],
        }
        try:
            h = _http_json(GRAFANA["url"] + "/api/health")
            out["grafana"] = {"up": h.get("database") == "ok", "version": str(h.get("version") or "")[:20]}
        except Exception as error:
            out["grafana"]["error"] = type(error).__name__
        try:
            t = _http_json(GRAFANA["prom"] + "/api/v1/targets?state=active")
            targets = (t.get("data") or {}).get("activeTargets") or []
            out["prometheus"] = {
                "up": True,
                "targets": [
                    {
                        "job": str((x.get("labels") or {}).get("job") or "")[:40],
                        "health": str(x.get("health") or "")[:10],
                    }
                    for x in targets[:20]
                ],
            }
        except Exception as error:
            out["prometheus"]["error"] = type(error).__name__
        g, p = out["grafana"]["up"], out["prometheus"]["up"]
        down = [x["job"] for x in out["prometheus"]["targets"] if x["health"] != "up"]
        if g and p and not down:
            out["state"], out["detail"] = (
                "green",
                "Grafana and Prometheus up, %d targets" % len(out["prometheus"]["targets"]),
            )
        elif g and p:
            out["state"], out["detail"] = "amber", "targets not up: " + ", ".join(down)
        elif g or p:
            out["state"], out["detail"] = "amber", ("Prometheus" if g else "Grafana") + " is not answering"
        else:
            out["detail"] = "metrics stack is not running on this machine"
        return out

    return cached("metrics", 15, build)






CONTAINER_CPU_WARN = 0.5
CONTAINER_MEM_WARN = 0.25
CONTAINER_RANGE_S, CONTAINER_STEP_S = 3 * 3600, 300


def _prom_vec(result):
    pass
    out = {}
    for r in result or []:
        try:
            name = str((r.get("metric") or {}).get("name") or "")[:80]
            v = r.get("value") or (r.get("values") or [[0, None]])[-1]
            if name:
                out[name] = float(v[1])
        except (TypeError, ValueError, IndexError, AttributeError):
            continue
    return out


def containers_summary(cpu, mem, mem_total, cpu_hist=None, mem_hist=None, top=3, series=5):
    pass

    names = sorted(set(cpu) | set(mem), key=lambda n: (-(cpu.get(n) or 0), -(mem.get(n) or 0), n))
    rows = [
        {
            "name": n,
            "cpu": round(cpu.get(n) or 0, 4),
            "mem_bytes": int(mem.get(n) or 0),
            "mem_share": round((mem.get(n) or 0) / mem_total, 4) if mem_total else None,
        }
        for n in names
    ]
    for r in rows:
        r["over"] = bool(r["cpu"] >= CONTAINER_CPU_WARN or (r["mem_share"] or 0) >= CONTAINER_MEM_WARN)
    shown = [r["name"] for r in rows[:top]] + [r["name"] for r in rows[top:] if r["over"]]

    def hist(h, key):
        if not h:
            return []
        keep = [r["name"] for r in sorted(rows, key=lambda r: -r[key])[:series]]
        ts = sorted({t for pts in h.values() for t, _ in pts})
        out = []
        for n in keep + ["other"]:
            src = [h.get(n) or []] if n != "other" else [v for k, v in h.items() if k not in keep]
            byt = {}
            for pts in src:
                for t, v in pts:
                    byt[t] = byt.get(t, 0.0) + v
            if n != "other" or byt:
                out.append({"name": n, "points": [[t, round(byt.get(t, 0.0), 4)] for t in ts]})
        return out

    return {
        "rows": rows,
        "shown": shown,
        "over": [r["name"] for r in rows if r["over"]],
        "cpu_hist": hist(cpu_hist, "cpu"),
        "mem_hist": hist(mem_hist, "mem_bytes"),
        "thresholds": {"cpu_cores": CONTAINER_CPU_WARN, "mem_share": CONTAINER_MEM_WARN},
    }


def d_containers():
    def build():
        prom = GRAFANA["prom"]
        q = lambda e: _http_json(prom + "/api/v1/query?query=" + quote(e))
        end = int(time.time())
        qr = lambda e: _http_json(
            prom
            + "/api/v1/query_range?query="
            + quote(e)
            + "&start=%d&end=%d&step=%d" % (end - CONTAINER_RANGE_S, end, CONTAINER_STEP_S)
        )
        cpu_e = 'sum by (name) (rate(container_cpu_usage_seconds_total{name!=""}[5m]))'
        mem_e = 'sum by (name) (container_memory_working_set_bytes{name!=""})'
        try:
            cpu = _prom_vec((q(cpu_e).get("data") or {}).get("result"))
            mem = _prom_vec((q(mem_e).get("data") or {}).get("result"))
            vals = []
            for r in (q("machine_memory_bytes").get("data") or {}).get("result") or []:
                try:
                    vals.append(float((r.get("value") or [0, None])[1]))
                except (TypeError, ValueError, IndexError, AttributeError):
                    continue
            tot = max(vals) if vals else None
        except Exception:
            return {
                "state": "grey",
                "detail": "The metrics service is not answering, so container figures are not shown.",
                "rows": [],
                "shown": [],
                "over": [],
                "at": iso(),
            }

        def hist(e):
            try:
                res = (qr(e).get("data") or {}).get("result") or []
            except Exception:
                return {}
            return {
                str((r.get("metric") or {}).get("name") or "")[:80]: [
                    [int(float(t)), float(v)] for t, v in r.get("values") or []
                ]
                for r in res
                if (r.get("metric") or {}).get("name")
            }

        out = containers_summary(cpu, mem, tot, hist(cpu_e))
        out.update(
            {
                "state": "amber" if out["over"] else "green",
                "at": iso(),
                "mem_total_bytes": int(tot or 0),
                "detail": "%d containers, %d over a threshold" % (len(out["rows"]), len(out["over"])),
                "note": "Container VM (Colima) on this machine, from cAdvisor through Prometheus. CPU in cores, 5-minute average.",
            }
        )
        return out

    return cached("containers", 30, build)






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
            m.add(
                "conuco_usage_week_burn",
                val,
                "Burn in the newest week of the usage roll-up, by service",
                {"service": svc},
            )
        m.add(
            "conuco_usage_local_share",
            last.get("local_share"),
            "Share of work done by local models in the newest week (0 to 1)",
        )
    for a in u.get("apps") or []:
        if a.get("plan_pct") is not None:
            m.add(
                "conuco_usage_plan_pct",
                a.get("plan_pct"),
                "Percent of the monthly plan used, by app",
                {"app": a.get("app")},
            )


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
        m.add(
            "conuco_bot_cards",
            t["PASS"],
            "Verified cards in the last 30 days by producer and result",
            {"bot": bot, "result": "pass"},
        )
        m.add(
            "conuco_bot_cards",
            t["FAIL"],
            "Verified cards in the last 30 days by producer and result",
            {"bot": bot, "result": "fail"},
        )
        m.add(
            "conuco_bot_pass_rate",
            t["PASS"] / float(t["PASS"] + t["FAIL"]),
            "Pass share of verified cards in the last 30 days (0 to 1)",
            {"bot": bot},
        )
    for status in OPEN_STATUSES:
        m.add("conuco_cards_open", open_by.get(status, 0), "Open cards by status", {"status": status})
    idle.sort()
    m.add(
        "conuco_stall_hours_max", idle[-1] if idle else 0, "Longest time since the last update on an open card, hours"
    )
    m.add(
        "conuco_stall_hours_median",
        idle[len(idle) // 2] if idle else 0,
        "Median time since the last update on open cards, hours",
    )
    m.add("conuco_cards_stalled", sum(1 for h in idle if h >= 24), "Open cards with no update for 24 hours or more")


def _m_pipes(m):
    counts = {"ok": 0, "below_bar": 0, "failed": 0, "held": 0}
    for j in d_jobs():
        key = "held" if j.get("held") else j.get("outcome") or "ok"
        counts[key] = counts.get(key, 0) + 1
        m.add(
            "conuco_job_ok",
            1 if key == "ok" else 0,
            "1 when a scheduled job is loaded and its last run was ok",
            {"job": str(j.get("label", "")).replace("com.conuco.", "")},
        )
    for key, n in sorted(counts.items()):
        m.add("conuco_jobs", n, "Scheduled jobs by last outcome", {"outcome": key})
    try:
        last = read_json(os.path.join(CFG["nas"], "board", "export", "last_run.json"))
        ts = parse_ts(last.get("exported_at"))
        if ts:
            m.add(
                "conuco_board_export_age_seconds",
                (datetime.datetime.now(datetime.timezone.utc) - ts).total_seconds(),
                "Age of the newest board export",
            )
    except Exception:
        pass
    try:
        h = read_json(os.path.join(CFG["nas"], "db", "health.json"))
        ts = parse_ts(h.get("checked_at"))
        if ts:
            m.add(
                "conuco_pipe_check_age_seconds",
                (datetime.datetime.now(datetime.timezone.utc) - ts).total_seconds(),
                "Age of the newest pipe health check",
            )
        for pr in (h.get("probes") or [])[:40]:
            m.add(
                "conuco_pipe_probe_ok",
                1 if str(pr.get("state")) == "OK" else 0,
                "1 when a pipe health probe is OK",
                {"probe": pr.get("probe")},
            )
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
            m.add(
                "conuco_brain_index_age_seconds",
                (datetime.datetime.now(datetime.timezone.utc) - ts).total_seconds(),
                "Age of the newest brain database build",
            )
    except Exception:
        pass


METRIC_SECTIONS = (
    ("usage", _m_usage),
    ("cards", _m_cards),
    ("pipes", _m_pipes),
    ("brain", _m_brain),
    ("areas", lambda m: _m_areas(m)),
)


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
TREND_WINDOW_S = (
    86400
)
TREND_STEP_S = 900
STATUS_COLOURS = ("green", "amber", "red", "neutral")


def _aware(ts):
    if ts is None:
        return None
    return ts if ts.tzinfo else ts.replace(tzinfo=datetime.timezone.utc)


def _clock_et(text, now=None):
    pass

    from zoneinfo import ZoneInfo

    ts = _aware(parse_ts(text)) if text else None
    if not ts:
        return "at an unknown time"
    zone = ZoneInfo(SCORE_DAY_TZ)
    ts, now = ts.astimezone(zone), (now or datetime.datetime.now(datetime.timezone.utc)).astimezone(zone)
    day = "" if ts.date() == now.date() else "%s %d, " % (ts.strftime("%b"), ts.day)
    return day + ts.strftime("%I:%M %p ET").lstrip("0")


def _tile(tid, group, title, unit, link, golden=None):
    return {
        "id": tid,
        "group": group,
        "title": title,
        "unit": unit,
        "link": link,
        "golden": golden,
        "value": None,
        "colour": "neutral",
        "state": "nodata",
        "data_at": None,
        "age_s": None,
        "feed": "",
        "note": "",
        "trend": None,
    }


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


RED_IF_OLD = ("heartbeat", "localq")


def local_queue_settle(t, d, ts, path, now=None):
    pass






    now = _aware(now or _now_utc())
    t["max_age_s"] = STATUS_MAX_AGE_S
    models = d.get("models") if isinstance(d, dict) else None
    if not isinstance(models, dict) or not models:
        return _settle(t, None, "neutral", ts, path, "No data: the heartbeat has no models block")

    def whole(x):
        return isinstance(x, int) and not isinstance(x, bool) and x >= 0

    failed, parts = 0, []
    for name in sorted(models):
        m = models[name]
        if not (isinstance(m, dict) and whole(m.get("failed_60m")) and whole(m.get("done_60m"))):
            return _settle(t, None, "neutral", ts, path, "No data: %s has no valid done/failed counts" % str(name)[:40])
        failed += m["failed_60m"]
        parts.append(
            "%s %d done / %d failed (idle %s min)" % (name, m["done_60m"], m["failed_60m"], m.get("idle_min", "?"))
        )
    alert = d.get("alert") or d.get("model_alert") or d.get("recovery_request")
    colour = "red" if alert else ("amber" if failed else "green")
    note = ("alert: %s; " % str(alert)[:120] if alert else "") + "; ".join(parts)
    ts = _aware(ts)
    limit = STATUS_MAX_AGE_S
    due = _aware(parse_ts(d.get("next_due_at"))) if d.get("next_due_at") else None
    if ts is not None and due is not None:
        limit = max(0.0, min((due - ts).total_seconds() + 900, 2 * 3600.0))
    t["max_age_s"] = limit
    _settle(t, failed, colour, ts, path, note[:300])
    if ts is not None:
        t["expires_at"] = (ts + datetime.timedelta(seconds=limit)).isoformat(timespec="milliseconds")
    if ts is not None and t["value"] is not None:
        age = max(0.0, (now - ts).total_seconds())
        t["age_s"] = int(age)
        t["state"], t["colour"] = ("live", colour) if age <= limit else ("stale", "neutral")
    return t





SCORE_DAY_TZ = "America/New_York"


def _et_day(ts):
    from zoneinfo import ZoneInfo

    return _aware(ts).astimezone(ZoneInfo(SCORE_DAY_TZ)).date()


def score_closed(index_doc, day):
    pass

    if not isinstance(index_doc, dict) or not isinstance(index_doc.get("cards"), list):
        return None
    ids = []
    for row in index_doc["cards"]:
        if not isinstance(row, dict) or str(row.get("status", "")).lower() not in ("complete", "retired"):
            continue
        ts = parse_ts(row.get("last_edited_time")) if row.get("last_edited_time") else None
        if ts is not None and _et_day(ts) == day:
            ids.append(str(row.get("id", "?")))
    return len(ids), ids


def score_filed(receipts, day):
    pass

    n = 0
    for started, doc in receipts:
        if started is None or _et_day(started) != day or not isinstance(doc, dict):
            continue
        for c in doc.get("candidates") or []:
            if (
                isinstance(c, dict)
                and c.get("outcome") == "merged"
                and str(c.get("path", "")).startswith("_staging/vendor/")
            ):
                n += 1
    return n


def score_idle(hb_doc):
    pass

    models = hb_doc.get("models") if isinstance(hb_doc, dict) else None
    if not isinstance(models, dict) or not models:
        return None
    total, parts = 0, []
    for name in sorted(models):
        v = (models[name] or {}).get("idle_min") if isinstance(models[name], dict) else None
        if not isinstance(v, int) or isinstance(v, bool) or v < 0:
            return None
        total += v
        parts.append("%s idle %.1f h" % (name, v / 60.0))
    return round(total / 60.0, 1), parts


def score_failed(job_docs, merge_doc):
    pass

    bad = []
    for doc in job_docs:
        if isinstance(doc, dict) and doc.get("state") not in (None, "OK"):
            bad.append(str(doc.get("label", "?")).replace("com.conuco.", ""))
    if isinstance(merge_doc, dict) and merge_doc.get("state") not in (None, "OK"):
        bad.append("brain-merge")
    return len(bad), bad


def _failed_shared():
    pass
    folder, docs = nas("status", "jobs"), []
    if os.path.isdir(folder):
        for name in sorted(os.listdir(folder)):
            if name.endswith(".json") and name.startswith("com.conuco."):
                docs.append(read_json(os.path.join(folder, name)))
    merge = nas("status", "brain-merge.json")
    n, labels = score_failed(docs, read_json(merge) if os.path.isfile(merge) else None)
    return n, labels, sorted({str(d.get("label", "?")).replace("com.conuco.", "") for d in docs if isinstance(d, dict)})


def score_tiles(add, now=None):
    now = _aware(now or _now_utc())
    day = _et_day(now)

    def closed(t):
        path = nas("board", "export", "index.json")
        t["feed"] = path
        d, ts = _feed_json(path, "generation_at")
        r = score_closed(d, day)
        if r is None:
            return _settle(t, None, "neutral", ts, path, "No data: the board export index is not readable")
        _settle(t, r[0], "green", ts, path, ", ".join(r[1][:20]) or "none yet today")

    add(_tile("score-closed", "overview", "Cards closed today", "cards", "#done"), closed)

    def filed(t):
        folder = nas("receipts")
        t["feed"] = folder
        stamp = now.strftime("%Y%m%d")
        prev = (now - datetime.timedelta(days=1)).strftime("%Y%m%d")
        rows = []
        for name in sorted(os.listdir(folder)):
            if (name.startswith(stamp) or name.startswith(prev)) and name.endswith("-merge.json"):
                doc = read_json(os.path.join(folder, name))
                started = parse_ts(doc.get("started_utc")) if isinstance(doc, dict) and doc.get("started_utc") else None
                rows.append((started, doc))
        _settle(t, score_filed(rows, day), "green", now, folder, "%d merge runs read" % len(rows))

    add(_tile("score-filed", "overview", "Knowledge cards filed today", "cards", "#brain"), filed)

    def idle(t):
        path = nas("status", "local-queue-heartbeat.json")
        t["feed"] = path
        d, ts = _feed_json(path, "at")
        r = score_idle(d)
        if r is None:
            return _settle(t, None, "neutral", ts, path, "No data: the heartbeat has no valid idle minutes")
        t["max_age_s"] = 2 * 3600
        _settle(t, r[0], "amber" if r[0] >= 2 else "green", ts, path, "; ".join(r[1]))
        if ts is not None and t["value"] is not None:
            age = max(0.0, (now - _aware(ts)).total_seconds())
            colour = "amber" if r[0] >= 2 else "green"
            t["state"], t["colour"] = ("live", colour) if age <= 2 * 3600 else ("stale", "neutral")
            t["expires_at"] = (_aware(ts) + datetime.timedelta(seconds=2 * 3600)).isoformat(timespec="milliseconds")

    add(_tile("score-idle", "overview", "Idle model hours", "hours now", "#status"), idle)

    def failed(t):
        folder = t["feed"] = nas("status", "jobs")
        n, labels, read = _failed_shared()
        _settle(
            t,
            n,
            "red" if n else "green",
            now,
            folder,
            ", ".join(labels) or "%d guarded jobs reporting, none failed" % len(read),
        )

    add(_tile("score-failed", "overview", "Failed jobs", "jobs", "#jobs", "errors"), failed)


def status_tiles():
    tiles = []

    def guard(t, fn):
        try:
            fn(t)
        except FileNotFoundError:
            _settle(t, None, "neutral", None, t.get("feed") or "", "No data: the feed file is missing")
        except Exception as error:
            _settle(
                t,
                None,
                "neutral",
                None,
                t.get("feed") or "",
                "No data: " + plain_feed_error("score tile", error),
            )
        if t["id"] in RED_IF_OLD and t["state"] != "live":
            t["colour"] = "red"
        tiles.append(t)


    def hb(t):
        path = nas("db", "heartbeat.json")
        t["feed"] = path
        d, ts = _feed_json(path, "written_at")
        failed = d.get("failed") or []
        _settle(
            t,
            len(failed),
            "red" if failed else "green",
            ts,
            path,
            ("Failed feeds: " + ", ".join(failed)) if failed else "All feeds wrote on their last run",
        )

    guard(_tile("heartbeat", "overview", "Feeds heartbeat", "feeds failing", "#status"), hb)

    def jobs(t):
        js = d_jobs()
        if not js:
            return _settle(
                t,
                None,
                "neutral",
                None,
                "launchctl list",
                "No data: no com.conuco jobs found (launchctl not answering)",
            )
        failed = [j for j in js if j["loaded"] and j["outcome"] == "failed"]
        below = [j for j in js if j["loaded"] and j["outcome"] == "below_bar"]
        _settle(
            t,
            len(failed),
            "red" if failed else ("amber" if below else "green"),
            _now_utc(),
            "launchctl list (request time)",
            ", ".join(j["label"].replace("com.conuco.", "") for j in failed + below) or "%d jobs watched" % len(js),
        )

    guard(_tile("jobs", "overview", "Scheduled jobs", "failed", "#jobs", "errors"), jobs)

    def waiting(t):
        b = d_brief()
        n = (
            (b.get("needs_owner_count") or 0)
            + int(b.get("owner_tasks_count") or len(b.get("owner_tasks") or []))
            + int(b.get("owner_cards_count") or 0)
        )
        _settle(
            t,
            n,
            "amber" if n else "green",
            _now_utc(),
            "board/approvals/QUEUE.md and REGISTER.md (request time)",
            "approvals and tasks waiting on Owner",
        )

    guard(_tile("waiting", "overview", "Waiting on you", "items", "#approvals"), waiting)

    def sync(t):
        path = nas("board", "export", "last_run.json")
        t["feed"] = path
        d, ts = _feed_json(path, "exported_at")
        mins = round((_now_utc() - ts).total_seconds() / 60.0) if ts else None
        _settle(
            t,
            mins,
            "amber" if d.get("partial") else "green",
            ts,
            path,
            "%s cards%s" % (d.get("card_count", "?"), ", partial export" if d.get("partial") else ""),
        )

    guard(_tile("sync", "overview", "Board sync", "min since export", "#status", "traffic"), sync)

    def recovery(t):


        path = CFG["outage_feed"]
        t["feed"] = path
        d, ts = _feed_json(path, "at")
        limit = d.get("stale_after_s")
        if (
            not isinstance(d.get("ok"), bool)
            or isinstance(limit, bool)
            or not isinstance(limit, (int, float))
            or not math.isfinite(limit)
            or limit <= 0
        ):
            return _settle(
                t, None, "neutral", ts, path, "No data: the recovery feed has no ok flag or no stale_after_s"
            )
        if not isinstance(d.get("needs"), dict):
            return _settle(
                t, None, "neutral", ts, path, "No data: the recovery feed's needs list is missing or malformed"
            )
        if ts is not None and (ts - _now_utc()).total_seconds() > 300:
            return _settle(t, None, "neutral", None, path, "No data: the recovery feed is dated in the future")
        needs = d["needs"]
        open_ = bool(d.get("outage_open") or d.get("recovery_pending"))
        colour = "red" if open_ else ("green" if d["ok"] and not needs else "amber")
        _settle(
            t,
            len(needs),
            colour,
            ts,
            path,
            ("outage or recovery open; " if open_ else "")
            + (
                "; ".join("%s: %s" % kv for kv in sorted(needs.items()))[:300]
                or ("recovery job ok" if d["ok"] else "recovery job not ok")
            ),
        )
        if t["state"] == "live" and t["age_s"] is not None and t["age_s"] > limit:
            t["state"], t["colour"] = "stale", "neutral"

    guard(_tile("recovery", "overview", "Outage recovery", "needs", "#status"), recovery)

    def local_queue(t):
        path = nas("status", "local-queue-heartbeat.json")
        t["feed"] = path
        d, ts = _feed_json(path, "at")
        local_queue_settle(t, d, ts, path)

    if LOCAL_MODELS:
        guard(_tile("localq", "areas", "Local model queue", "failed calls 60 min", "#status"), local_queue)

    score_tiles(guard)


    def pipes(t):
        path = nas("db", "health.json")
        t["feed"] = path
        d, ts = _feed_json(path, "checked_at")
        if str(d.get("state")).upper() == "ERROR":
            return _settle(t, None, "neutral", ts, path, "Health feed failed: " + str(d.get("error"))[:120])
        probes = d.get("probes") or []
        bad = [p for p in probes if str(p.get("state")) not in ("OK",)]
        hard = [p for p in bad if str(p.get("state")) == "STALE"]
        _settle(
            t,
            len(bad),
            "red" if hard else ("amber" if bad else "green"),
            ts,
            path,
            ", ".join("%s %s" % (p.get("probe"), p.get("state")) for p in bad) or "%d probes OK" % len(probes),
        )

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
        _settle(
            t,
            n,
            "amber" if n else "green",
            ts,
            "board/export/cards (board export time)",
            "open cards with no update in 24 hours",
        )

    guard(_tile("stalled", "areas", "Stalled cards", "open 24 h+", "#status", "latency"), stalled)

    def lanes(t):
        rows = d_lanes()
        scored = [r["score"] for r in rows if r["score"] is not None]
        meta = d_board_meta()
        ts = _aware(parse_ts(meta.get("exported_at")))
        if not scored:
            return _settle(t, None, "neutral", ts, "board/export/cards", "no verified cards in 7 days")
        low = min(scored)
        _settle(
            t,
            low,
            "green" if low >= 85 else ("amber" if low >= 55 else "red"),
            ts,
            "board/export/cards (board export time)",
            "lowest lane PASS share, 7 days: "
            + ", ".join("%s %s" % (r["lane"], r["score"]) for r in rows if r["score"] is not None),
        )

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
        _settle(
            t,
            pct,
            "green" if pct >= 85 else ("amber" if pct >= 55 else "red"),
            ts,
            path,
            "%d of %d wakes done, 7 days" % (done, wakes),
        )

    guard(_tile("score", "areas", "Wake scorecard", "% wakes done", "#status"), score)

    def usage(t):
        path = os.path.join(CFG["db"], "usage", "rollup.json")
        t["feed"] = path
        d, ts = _feed_json(path, "written_at")
        if d.get("state") != "ok" or not d.get("weekly"):
            return _settle(
                t, None, "neutral", ts, path, "Usage feed: " + str(d.get("error") or "no weeks counted")[:120]
            )
        last = d["weekly"][-1]
        _settle(
            t,
            last.get("cards"),
            "neutral",
            ts,
            path,
            "cards this week by model family (a count, not tokens): "
            + ", ".join("%s %s" % kv for kv in sorted((last.get("by_service") or {}).items())),
        )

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
        _settle(
            t,
            h,
            colour,
            _now_utc(),
            path + " (read now)",
            "last build %s, %s notes, lint fail %d, warn %s; builds run 07:13 and 19:13 ET"
            % (d.get("built_at"), d.get("note_count"), lint, d.get("lint_warn")),
        )

    guard(_tile("brain", "areas", "Brain", "h since build", "#brain"), brain)

    def hardware(t):
        h = d_hardware()
        states = {k: (v or {}).get("state") for k, v in h.items()}
        red = [k for k, s in states.items() if s == "red"]
        amber = [k for k, s in states.items() if s in ("amber", "grey")]
        _settle(
            t,
            len(red) + len(amber),
            "red" if red else ("amber" if amber else "green"),
            _now_utc(),
            "ping, disk, NAS mounts (request time)",
            ", ".join("%s %s" % (k, states[k]) for k in red + amber) or "all devices green",
        )

    guard(_tile("hardware", "areas", "Hardware", "not green", "#status", "saturation"), hardware)

    def training(t):
        tr = d_training().get("latest") or {}
        if not tr.get("run"):
            return _settle(t, None, "neutral", None, "~/conuco/beta/runs", "no Beta run found")
        runs = sorted(glob.glob(os.path.join(CFG["beta"], "runs", "*")), key=os.path.getmtime)
        last = datetime.datetime.fromtimestamp(os.path.getmtime(runs[-1]), datetime.timezone.utc)
        h = round((_now_utc() - last).total_seconds() / 3600.0, 1)
        res = str(tr.get("result") or "")
        ok = bool(re.search(r"pass", res, re.I)) and not re.search(r"partial|fail", res, re.I)
        _settle(
            t,
            h,
            "amber" if h > 26 or not ok else "green",
            _now_utc(),
            "~/conuco/beta/runs (read now)",
            "last run %s, result %s" % (tr.get("run"), res or "none"),
        )

    if LOCAL_MODELS:
        guard(_tile("training", "areas", "Training", "h since run", "#status"), training)
    return tiles


def _trends(ids):
    pass
    end = int(time.time())
    q = "/api/v1/query_range?query=conuco_area_value&start=%d&end=%d&step=%d" % (
        end - TREND_WINDOW_S,
        end,
        TREND_STEP_S,
    )
    d = _http_json(GRAFANA["prom"] + q, timeout=2.0)
    out = {}
    for s in ((d.get("data") or {}).get("result") or [])[:40]:
        area = str((s.get("metric") or {}).get("area") or "")
        if area in ids:
            pts = []
            for v in (s.get("values") or [])[-(TREND_WINDOW_S // TREND_STEP_S + 1) :]:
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
            trend_note = "trend lines need Prometheus, which did not answer"
            print("status trends: " + type(error).__name__, file=sys.stderr)
        worst = "green"
        for t in tiles:
            c = t["colour"] if t["state"] == "live" else ("red" if t["id"] in RED_IF_OLD else "amber")
            if c == "red" or (c == "amber" and worst == "green"):
                worst = c
        return {
            "at": _now_utc().isoformat(timespec="seconds"),
            "max_age_s": STATUS_MAX_AGE_S,
            "trend_window_s": TREND_WINDOW_S,
            "overall": worst,
            "trend_note": trend_note,
            "tiles": tiles,
        }

    return cached("status", 20, build)


HOME_STRIP_MAX_AGE_S = 120


def strip_state_of(tile):
    pass

    if not isinstance(tile, dict):
        return "grey"
    if tile.get("state") != "live":
        return "red" if tile.get("id") in RED_IF_OLD else "grey"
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

    if (
        isinstance(status, Exception)
        or not isinstance(status, dict)
        or not isinstance(status.get("tiles"), list)
        or not status["tiles"]
    ):
        add(
            "Status",
            "grey",
            "Status not readable" + (": " + type(status).__name__ if isinstance(status, Exception) else ""),
        )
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
        add(
            "NAS shares",
            "grey",
            "share listing not readable" + (": " + type(shares).__name__ if isinstance(shares, Exception) else ""),
        )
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
    label = {
        "red": "Needs attention",
        "amber": "Running with warnings",
        "grey": "Unknown: a source is stale or unreadable",
        "green": "All systems normal",
    }[worst]
    problems = [p for p in parts if p["state"] != "green"]
    problems.sort(key=lambda p: -STRIP_RANK[p["state"]])
    return {
        "at": now.isoformat(timespec="seconds"),
        "state": worst,
        "label": label,
        "problems": problems,
        "sources": parts,
    }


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
            m.add(
                "conuco_area_value",
                t["value"],
                "The number on each status board tile while it is live",
                {"area": t["id"]},
            )
        m.add(
            "conuco_area_live",
            1 if t["state"] == "live" else 0,
            "1 when a status board tile has a reading under 15 minutes old",
            {"area": t["id"]},
        )







def _mtime_iso(path):
    try:
        return datetime.datetime.fromtimestamp(os.path.getmtime(path), datetime.timezone.utc).isoformat(
            timespec="seconds"
        )
    except OSError:
        return None


def behique_index_state(path=None):
    pass

    path = path or os.path.join(CFG["behique_index"], "index.sqlite")
    if not os.path.isfile(path):
        raise NotAvailable("Alpha's search index is not on this site")
    db = sqlite3.connect("file:" + quote(path) + "?mode=ro", uri=True, timeout=2)
    try:
        n = db.execute("SELECT COALESCE(SUM(chunks), 0) FROM files").fetchone()[0]
        row = db.execute("SELECT v FROM meta WHERE k='built_at'").fetchone()
        return int(n), (
            re.sub(r"([+-]\d\d)(\d\d)$", r"\1:\2", row[0]) if row and row[0] else None
        )
    finally:
        db.close()


def _board_layers():
    out = []

    def layer(lid, name, fn):
        try:
            size, unit, at = fn()
            out.append(
                {"id": lid, "name": name, "size": size, "unit": unit, "at": at, "state": "ok" if at else "nodata"}
            )
        except Exception as error:
            out.append(
                {
                    "id": lid,
                    "name": name,
                    "size": None,
                    "unit": "",
                    "at": None,
                    "state": "nodata",
                    "note": str(error) if isinstance(error, NotAvailable) else plain_feed_error("status tile", error),
                }
            )

    def board():
        m = d_board_meta()
        return m.get("card_count"), "cards", m.get("exported_at")

    def brain():
        c = read_json(nas("db", "current.json"))
        return int(c.get("note_count") or 0), "notes", c.get("built_at")

    def sources():

        path = nas("status", "library-list", "sources.jsonl")
        rows = _lib_list_rows(path)
        if rows is None:
            raise NotAvailable("the list of sources is not on the Brain share")
        n, newest = len(rows), os.path.getmtime(path)
        at = (
            datetime.datetime.fromtimestamp(newest, datetime.timezone.utc).isoformat(timespec="seconds")
            if newest
            else None
        )
        return n, "sources", at

    def alpha():
        n, at = behique_index_state()
        return n, "chunks", at

    layer("board", "Board export", board)
    layer("brain", "Brain library", brain)
    layer("sources", "Conuco Sources", sources)
    layer("alpha", "Alpha index", alpha)
    out.append(
        {
            "id": "memory",
            "name": "Project memory",
            "size": None,
            "unit": "",
            "at": None,
            "state": "nodata",
            "note": (
                "Kept by claude.ai; no reading of it exists on this machine"
                if EDITION == "owner"
                else "Kept by your orchestrator; no reading of it exists on this machine"
            ),
        }
    )
    return out


def _board_guardrail():
    rdir = os.path.join(CFG["runner"], "results")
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
                last = {
                    "at": str(d.get("finished") or "")[:25],
                    "action": str(d.get("action") or "")[:40],
                    "reason": " ".join(str(d.get("note") or d.get("stderr_tail") or "").split())[:200],
                }
        else:
            failed += 1
    return {
        "checked": checked,
        "allowed": allowed,
        "blocked": blocked,
        "failed": failed,
        "last_block": last,
        "window_h": 24,
        "source": "~/.conuco/runner/results (runner refusals are the guardrail that exists today)",
        "at": _now_utc().isoformat(timespec="seconds"),
    }


def _board_lessons(days=7):
    root = CFG["brain"]
    pats = ["system/c-*.md", "system/s-*.md"]
    rc, out = run(
        ["git", "-C", root, "log", "--since=%d.days" % days, "--name-status", "--format=@@%cI"] + ["--"] + pats,
        timeout=20,
    )
    if rc != 0:
        raise RuntimeError("git log failed")
    added = deleted = 0
    for line in out.splitlines():
        if line.startswith("A\t"):
            added += 1
        elif line.startswith("D\t"):
            deleted += 1

    rc, diff = run(
        ["git", "-C", root, "log", "--since=%d.days" % days, "--diff-filter=M", "-p", "-U0", "--format=@@%h"]
        + ["--"]
        + pats,
        timeout=20,
    )
    merged = sum(1 for ln in diff.splitlines() if ln.startswith("+occurrences:")) if rc == 0 else None
    rc, last = run(["git", "-C", root, "log", "-1", "--format=%cI"] + ["--"] + pats, timeout=10)
    return {
        "added": added,
        "merged": merged,
        "deleted": deleted,
        "days": days,
        "expect_deleted": 0,
        "source": "brain-git history of lesson notes (c- and s- files); merged = commits that add an occurrences line",
        "at": (last.strip() or None) if rc == 0 else None,
    }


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
    return {
        "rows": sorted(rows.values(), key=lambda r: (-(r["wins"] + r["mistakes"]), r["bot"]))[:30],
        "days": days,
        "source": "board export: Verification result by Producer",
        "at": meta.get("exported_at"),
    }


def d_brain_activity():
    return optional_json(nas("db", "access", "activity.json"))


def d_brain_board():
    def build():
        out = {"at": _now_utc().isoformat(timespec="seconds")}
        for key, fn in (
            ("layers", _board_layers),
            ("guardrail", _board_guardrail),
            ("lessons", _board_lessons),
            ("critic", _board_critic),
        ):
            try:
                out[key] = fn()
            except Exception as error:
                out[key] = {"state": "nodata", "note": plain_feed_error(key, error)}
        try:
            bi = d_brain_index()

            out["today"] = {"lines": bi.get("today"), "at": bi.get("today_at"), "index_at": bi.get("published_at")}
            out["gaps"] = {"lines": bi.get("gaps"), "at": bi.get("gaps_at"), "index_at": bi.get("published_at")}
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
    return {
        "version": si.VERSION,
        "spec": si.spec(),
        "draft": draft,
        "draft_source": source,
        "saved_at": saved_at,
        "validation": [{"path": p, "error": m} for p, m in errs],
        "secrets": si.secrets_status(draft),
        "report": si.load_report(CFG["site_dir"]),
        "detected": detected,
        "site_dir": "~/.conuco/site",
    }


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
    "brain_board": d_brain_board,
    "brain_activity": d_brain_activity,
    "status": d_status,
    "metrics": d_metrics,
    "containers": d_containers,
    "freeze": d_freeze,
    "board_meta": d_board_meta,
    "lanes": d_lanes,
    "tree": d_tree,
    "queue": d_queue,
    "register": d_register,
    "jobs": d_jobs,
    "hardware": d_hardware,
    "release": d_release,
    "training": d_training,
    "ollama": d_ollama,
    "launcher": d_launcher,
    "brief": d_brief,
    "decisions": d_decisions,
    "status_mini": d_status_mini,
    "cards": d_cards,
    "roster": d_roster,
    "dispositions": d_dispositions,
    "usage": d_usage,
    "review_budget": d_review_budget,
    "lessons": d_lessons,
    "lessons_queue": d_lessons_queue,
    "adoption": d_adoption,
    "suggestions": d_suggestions,
    "incidents": d_incidents,
    "outsites": d_outsites,
    "holdings": d_holdings,
    "graph": d_graph,
    "knowledge": d_knowledge,
    "brain_graph": d_brain_graph,
    "brain_canopy": d_brain_canopy,
    "brain": d_brain,
    "brain_rd": d_brain_rd,
    "brain_today": d_brain_today,
    "research_roots": d_research_roots,
    "brain_index": d_brain_index,
    "brain_index_summary": d_brain_index_summary,
    "console": d_console,
    "intake": d_intake,
    "shares": d_shares,
    "home_strip": d_home_strip,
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




TESTER_OWN_WRITES = frozenset(
    (
        "/api/guardrails/save",
        "/api/updates/save",
        "/api/instance/build",
        "/api/instance/save",
        "/api/branding/save",
        "/api/suggest",
    )
)


def d_site():
    v = _sites().public_view(SITE, commit=build_commit())
    v["brand"] = brand()
    v["version"] = VERSION



    v["light_tree"] = not overlay_has_logo() and EDITION != "tester" and v["brand"].get("name") == "CONUCO"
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
    shell = layout_shell()
    v["hide"] = shell["hide"]
    if "sites" in shell["hide"]:
        v["sites"] = []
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
    return {
        "site": SITE["id"],
        "counts": SITE["role"] == "prod",
        "connections": cfg.get("connections", []),
        "shadow": b.shadow_view(CFG["bridge"], SITE["id"], cfg, admin=False),
        "inbox": os.path.join(CFG["bridge_inbox"], SITE["id"]).replace(os.path.expanduser("~") + os.sep, "~/", 1),
        "upscale": b.upscale_summary(CFG["bridge"]),
        "send": b.send_target(cfg),
        "model_check": b.model_check(cfg, CFG["bridge"]),
    }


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


DATA.update(
    {
        "site": d_site,
        "sites": d_sites,
        "deployments": d_deployments,
        "bridge": d_bridge,
        "handoffs": d_handoffs,
        "upscale": d_upscale,
        "onboarding": d_onboarding,
        "infra": d_infra,
    }
)






def _apps():
    return _mod("apps", "apps.py")


def _owner_waiting():
    pass
    if EDITION == "tester":
        return None

    def build():
        return sum(1 for it in d_queue() if it.get("needs_owner") and not it.get("dashboard"))

    try:
        return cached_warm("status_owner_waiting", 120, build, wait=0)
    except Exception:
        return None


def status_contract():
    waiting = _owner_waiting()
    doc = _apps().status_doc(dict(FEED_STATE), waiting or 0)
    doc["counts"]["owner_queue_read"] = 0 if waiting is None else 1
    return doc


def d_apps():
    need_admin(tester_ok=True)
    return cached("apps_scan", 30, lambda: _apps().scan(CFG["apps"], EDITION))


DATA["apps"] = d_apps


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
    roles = {
        k: {"label": v["label"], "product": v["product"], "scope": v["scope"], "tabs": c.role_tabs(k, tabs)}
        for k, v in c.ROLES.items()
    }
    shell = layout_shell()

    def named(menu):
        for g in menu:
            g["label"] = shell["labels"].get(g["id"], g["label"])
            for t in g["tabs"]:
                t["label"] = shell["labels"].get(t["id"], t["label"])
        return menu

    if EDITION == "tester":
        return {
            "core_version": c.CORE_VERSION,
            "menu": named(c.menu_for(tabs, c.ADOPTER_MENU)),
            "old_pages": {},
            "roles": {"sysadmin": dict(roles["sysadmin"], tabs=list(tabs))},
            "note": "One System admin runs this dashboard.",
        }


    if shell["product"]:
        keep = c.roles_for_product(shell["product"])
        roles = {k: v for k, v in roles.items() if k in keep}
    if "roles" in shell["hide"]:
        roles = {"owner": roles["owner"]}
    return {
        "core_version": c.CORE_VERSION,
        "menu": named(c.menu_for(tabs)),
        "old_pages": c.OLD_PAGES,
        "roles": roles,
        "note": "Role views are a preview on one component set; per-user sign-in arrives with the instance's OIDC broker.",
    }


def d_roles():
    c = _core()
    demo = [
        {
            "name": "Soldier %d" % i,
            "troop": "A" if i < 4 else "B",
            "squadron": "1",
            "element": "E",
            "qualified_until": q,
        }
        for i, q in enumerate(["2027-06-01", "2026-12-20", "2026-10-01", None, "2027-02-01", "2026-12-01"])
    ]
    today = datetime.date.today()
    if EDITION == "tester":
        v = c.ROLES["sysadmin"]
        return {
            "roles": [
                {
                    "id": "sysadmin",
                    "label": v["label"],
                    "product": c.PRODUCTS[v["product"]],
                    "scope": "this dashboard",
                    "can": v.get("can", []),
                    "cannot": v.get("cannot", []),
                    "tabs": _site_tabs(),
                }
            ]
        }
    return {
        "roles": [
            {
                "id": k,
                "label": v["label"],
                "product": c.PRODUCTS[v["product"]],
                "scope": v["scope"],
                "can": v.get("can", []),
                "cannot": v.get("cannot", []),
                "tabs": c.role_tabs(k),
            }
            for k, v in c.ROLES.items()
        ],
        "command_demo": {
            "note": "Synthetic records only. Troop shows names; squadron and element show counts only.",
            "troop": c.command_view(demo, "commander", "troop", "A", today),
            "squadron": c.command_view(demo, "commander", "squadron", "1", today),
        },
    }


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
    return {
        "running": VERSION,
        "notice": c.notice(rels, VERSION),
        "channels": channels,
        "settings": st["settings"],
        "settings_ok": st["ok"],
        "problems": st["problems"],
        "lessons_member": member,
        "plan": c.plan_update(VERSION, st["settings"], rels, now),
        "rollback_to": c.rollback_target(VERSION, rels),
        "rollback": "Stop the dashboard and start the folder of the version you had before; nothing rolls back by itself."
        if EDITION == "tester"
        else "dashboard/rollback.sh puts back the previous install; an admin runs it, nothing rolls back by itself.",
        "auto_install": False,
        "latest": latest_state(st["settings"]),
    }






LATEST_URL = os.environ.get(
    "CONUCO_LATEST_URL", "https://raw.githubusercontent.com/dafbwd14/Conuco/main/releases/latest.json"
)
LATEST_EVERY_S = 24 * 3600
LATEST_RETRY_S = 3600
_LATEST_LOCK = threading.Lock()
_LATEST_BUSY = [False]
_LATEST_ALLOW_FILE = [False]


def _latest_file():
    return os.path.join(CFG["core"], "update-latest.json")


def fetch_latest():
    pass
    c = _core()
    rec = {"checked_at": iso(), "ok": False, "latest": None}
    try:
        if not (LATEST_URL.startswith("https://") or (_LATEST_ALLOW_FILE[0] and LATEST_URL.startswith("file://"))):
            raise ValueError("bad url")
        rq = urllib.request.Request(LATEST_URL, headers={"User-Agent": "conuco-dashboard"})
        with urllib.request.urlopen(rq, timeout=8) as r:
            raw = r.read(4097)
        if len(raw) > 4096:
            raise ValueError("too big")
        rec["latest"] = c.latest_from_doc(json.loads(raw.decode("utf-8")))
        rec["ok"] = rec["latest"] is not None
    except Exception:
        pass
    try:
        old = c.load_json(_latest_file(), {}) or {}
        if not rec["ok"] and old.get("latest"):
            rec["latest"] = old["latest"]
        c.save_json(_latest_file(), rec)
    except Exception:
        pass
    return rec


def _latest_bg():
    try:
        fetch_latest()
    finally:
        _LATEST_BUSY[0] = False


def latest_state(settings):
    pass
    if not LATEST_URL or not settings.get("notify_new", True):
        return {"state": "off", "latest": None, "newer": False, "checked_at": None}
    c = _core()
    rec = c.load_json(_latest_file(), {}) or {}
    age = None
    t = parse_ts(rec.get("checked_at"))
    if t:
        age = (datetime.datetime.now(datetime.timezone.utc) - t).total_seconds()
    due = age is None or age > (LATEST_EVERY_S if rec.get("ok") else LATEST_RETRY_S) or age < -300
    if due:
        with _LATEST_LOCK:
            if not _LATEST_BUSY[0]:
                _LATEST_BUSY[0] = True
                threading.Thread(target=_latest_bg, name="latest-check", daemon=True).start()
    latest = c.latest_from_doc(rec.get("latest")) if rec.get("latest") else None
    state = "ok" if latest else ("checking" if age is None else "unreachable")
    return {
        "state": state,
        "latest": latest,
        "newer": bool(latest) and c.version_newer(latest["version"], VERSION),
        "checked_at": rec.get("checked_at"),
    }


def d_update_check():
    need_admin(tester_ok=True)
    c = _core()
    raw = c.load_json(_update_file(), {}) or {}
    st = c.update_settings(raw.get("settings") or {}, lessons_member=bool(raw.get("lessons_member")))
    return dict(latest_state(st["settings"]), running=VERSION)


def updates_save(body):
    need_admin(tester_ok=True)
    c = _core()
    raw = c.load_json(_update_file(), {}) or {}
    member = bool(raw.get("lessons_member"))
    st = c.update_settings(
        body.get("settings") if isinstance(body.get("settings"), dict) else {}, lessons_member=member
    )
    if not st["ok"]:
        return {"saved": False, "problems": st["problems"]}
    raw["settings"] = st["settings"]
    raw["saved_at"] = iso()
    c.save_json(_update_file(), raw)
    return {"saved": True, "settings": st["settings"]}


def d_notes():
    return {
        "releases": [
            {"version": r["version"], "date": r["date"], "title": r["title"], "body": r["body"][:6000]}
            for r in _releases()[:15]
        ],
        "running": VERSION,
    }


def d_runbook():
    pass
    sites = []
    try:
        sites = [
            {
                "id": x["id"],
                "label": x["label"],
                "branch": x["branch"],
                "port": x["port"],
                "runtime": x.get("host_runtime", "native"),
            }
            for x in _sites().load()["sites"]
        ]
    except Exception:
        pass
    jobs = []
    try:
        jobs = [
            {
                "label": j["label"],
                "loaded": j["loaded"],
                "next_run": j.get("next_run"),
                "interval": j.get("interval"),
                "keepalive": j.get("keepalive"),
            }
            for j in d_jobs()
        ]
    except Exception:
        pass
    docs = sorted(os.path.basename(p) for p in glob.glob(os.path.join(HERE, "docs", "*.md")))
    if EDITION == "tester":
        procs = [
            {
                "title": "Install an update",
                "steps": [
                    "download the new version into a new folder",
                    "run bash run-tester.sh --check there, then start it; ~/.conuco is kept",
                ],
            },
            {
                "title": "Back up",
                "steps": ["Settings, Backups and updates, Make a backup now (saved to ~/.conuco/backups)"],
            },
            {
                "title": "Restore",
                "steps": ["stop the dashboard", "bash run-tester.sh --restore ~/.conuco/backups/<file>"],
            },
            {
                "title": "Pause everything",
                "steps": ["Turn on the kill switch; the jobs this dashboard manages stop until you turn it off"],
            },
        ]
        return {
            "generated_at": iso(),
            "version": VERSION,
            "sites": sites,
            "jobs": jobs,
            "docs": docs,
            "procedures": procs,
        }
    procs = []
    return {"generated_at": iso(), "version": VERSION, "sites": sites, "jobs": jobs, "docs": docs, "procedures": procs}


def _instances_dir():
    return os.path.join(CFG["core"], "instances")


def d_core_intake():
    need_admin(tester_ok=True)
    c = _core()
    saved = []
    for p in sorted(glob.glob(os.path.join(_instances_dir(), "*", "instance.json"))):
        cfg = c.load_json(p, {}) or {}
        saved.append(
            {
                "slug": os.path.basename(os.path.dirname(p)),
                "kind": cfg.get("kind"),
                "product": cfg.get("product"),
                "created": cfg.get("created"),
                "deploy_ready": cfg.get("deploy_ready"),
                "panels": len(c.panels_from(cfg)),
            }
        )
    return {
        "customer": c.intake_spec("customer"),
        "friends": c.intake_spec("friends"),
        "saved": saved,
        "note": (
            "Saved on this machine only, under ~/.conuco/core/instances; nothing is sent."
            if EDITION == "tester"
            else "Synthetic or Owner's own test data only until a customer data decision is made."
        ),
    }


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
    return {
        "saved": True,
        "slug": slug_,
        "panels": r["panels"],
        "path": "~/.conuco/core/instances/%s/instance.json" % slug_,
    }


def d_branding():
    return {
        "brand": brand(),
        "file": "~/.conuco/brand.json",
        "rules": "Name, line under it and tab title, 40 characters each, no markup.",
    }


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
    return {
        "active": d.get("active") is not False,
        "resumed": [x for x in (d.get("resumed") or []) if isinstance(x, str)],
        "at": d.get("at"),
        "by": d.get("by"),
    }


def d_killswitch():
    jobs = []
    try:
        jobs = sorted(j["label"] for j in d_jobs())
    except Exception:
        pass
    return {
        "state": _kill_read(),
        "freeze": d_freeze(),
        "jobs": jobs,
        "stops": [
            "every runner action except ping, read_log and launchd_status (pushes, installs, commits, job starts)",
            "every home server launchd job the runner manages, at its guard",
            "the NAS flag board/KILL.json for bots and tasks that read it",
        ],
        "by_hand": {
            "bots_and_email": "Pause any bots or mail senders you run with their own controls; this switch only reaches jobs on this machine."
            if EDITION == "tester"
            else "",
            "cloud_tasks": KILL_CLOUD_TASKS if EDITION == "owner" else [],
            "cloud_note": (
                "Cloud scheduled tasks live in the Claude app (Scheduled); switch them off there."
                if EDITION == "owner"
                else "Cloud scheduled tasks live in your AI apps; switch them off there."
            ),
        },
    }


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
    doc = {
        "active": st["active"],
        "resumed": st.get("resumed", []),
        "at": st.get("at") or iso(),
        "by": st.get("by") or "dashboard",
    }
    _core().save_json(CFG["kill"], doc)
    try:
        _core().save_json(nas("board", "KILL.json"), doc)
        nas_ok = True
    except OSError:
        nas_ok = False
    return {"saved": True, "state": doc, "nas_flag": nas_ok}


DATA.update(
    {
        "menu": d_menu,
        "roles": d_roles,
        "guardrails": d_guardrails,
        "updates": d_updates,
        "update_check": d_update_check,
        "notes": d_notes,
        "runbook": d_runbook,
        "core_intake": d_core_intake,
        "branding": d_branding,
        "killswitch": d_killswitch,
    }
)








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
    v["releases"] = [
        {"version": r["version"], "date": r["date"], "title": r["title"], "body": r["body"][:4000]}
        for r in _releases()[:10]
    ]
    v["update"] = (
        "Download the new package, check it (bash run-tester.sh --check), then start it. Your ~/.conuco folder is kept."
    )
    return v


AD_FEEDS = {
    "ad_home": ad_home,
    "ad_approvals": lambda: _need_adopter().approvals(),
    "ad_runs": lambda: dict(_need_adopter().runs_view()),
    "ad_activity": lambda: _need_adopter().activity(),
    "ad_lessons": lambda: _need_adopter().lessons(),
    "ad_models": lambda: _need_adopter().models(),
    "ad_agents": lambda: _need_adopter().agents_view(),
    "ad_connectors": lambda: _need_adopter().connectors(),
    "ad_schedules": lambda: _need_adopter().schedules(),
    "ad_kill": lambda: _need_adopter().kill_state(),
    "ad_backups": ad_backups,
    "ad_guardrails": ad_guardrails,
    "ad_onboarding": lambda: _need_adopter().onboarding(),
    "ad_health": lambda: _need_adopter().health(),
    "ad_help": lambda: _need_adopter().help_doc(HERE),
    "ad_work": lambda: _need_adopter().work_view(),
    "ad_usage": lambda: _need_adopter().usage(),
    "ad_picks": lambda: _picks_with_ready(),
    "ad_addons": lambda: _need_adopter().addons(),
    "ad_upscale": lambda: _need_adopter().upscale_view(),
    "ad_console": lambda: _need_adopter().console_view(),
    "ad_roster": lambda: _need_adopter().roster(),
    "ad_docs": lambda: _need_adopter().docs(HERE),
    "ad_runbook": lambda: dict(_need_adopter().runbook(HERE), version=VERSION),
}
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
    return _sites().promote_request(
        str(body.get("from") or ""), str(body.get("to") or ""), CFG["runner"], card=card, health_fn=_sites().health
    )


def intake_discover(body):
    si = _site_mod()
    site, _ = si.load_draft(CFG["site_dir"])
    if site is None:
        raise ValueError("save the form first; discovery reads the boxes in the saved hardware list")
    if not site.get("hardware"):
        raise ValueError("list at least one box under Hardware and roles")
    res = si.discover_site(site)
    out = si.save_draft(CFG["site_dir"], res["site"])
    return {
        "results": res["results"],
        "warnings": res["warnings"],
        "valid": out.get("valid"),
        "saved_at": out.get("saved_at"),
        "hardware": res["site"].get("hardware", []),
    }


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


SITE_WRITES = {
    "/api/admin/promote": admin_promote,
    "/api/intake/discover": intake_discover,
    "/api/bridge/save": bridge_save,
    "/api/bridge/task": bridge_task,
    "/api/bridge/upscale": bridge_upscale,
    "/api/bridge/upscale-sent": bridge_upscale_sent,
    "/api/shadow/reveal": shadow_reveal,
    "/api/shadow/promote": shadow_promote,
    "/api/onboarding/save": onboarding_save,

    "/api/guardrails/save": guardrails_save,
    "/api/updates/save": updates_save,
    "/api/instance/build": instance_build,
    "/api/instance/save": instance_save,
    "/api/branding/save": branding_save,
    "/api/killswitch/set": killswitch_set,
}
BIG_BODY = {
    "/api/ad/chat",
    "/api/ad/upscale",
    "/api/intake/save",
    "/api/bridge/save",
    "/api/bridge/task",
    "/api/bridge/upscale",
    "/api/instance/build",
    "/api/instance/save",
}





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
        journal_id, journal_note = "none", ""
        try:
            journal_flush_pending(nas("journal", "writes.jsonl"))
        except OSError as error:
            journal_note = "Board journal problem: %s" % str(error)[:200]
        cards = items[item_id]["cards"]
        page_id = ""
        card = ""
        for c in cards:
            try:
                d = read_json(nas("board", "export", "cards", c + ".json"))
            except Exception:
                continue
            pid = d.get("page_id") if isinstance(d, dict) else None
            if isinstance(pid, str) and PAGE_ID_RE.match(pid):
                page_id, card = d["page_id"], c
                break
        if card:
            rec = {
                "id": card,
                "page_id": page_id,
                "field": "Handoff",
                "op": "append",
                "value": '%s Owner (home server dashboard) on QUEUE %s: %s "%s"%s'
                % (stamp, item_id, decision.upper(), words, (' Reason: "%s"' % reason) if reason else ""),
                "author": "Owner via home server dashboard",
                "at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                "nonce": hashlib.sha256(os.urandom(16)).hexdigest()[:32],
            }
            jpath = nas("journal", "writes.jsonl")
            payload = (json.dumps(rec, ensure_ascii=False) + "\n").encode("utf-8")
            try:
                written = journal_append_locked(jpath, payload)
            except OSError as error:
                written = False
                journal_note = "Board journal problem: %s" % str(error)[:200]
            if written:
                journal_id = card
            else:
                try:
                    journal_keep_pending(payload, jpath)
                    journal_id = "pending"
                except OSError as error:
                    journal_id = "failed"
                    journal_note = "The board line could not be written or kept (%s); add it to the card by hand." % (
                        type(error).__name__
                    )
    with _CACHE_LOCK:
        _CACHE.clear()
    note = journal_note
    if journal_id == "pending":
        note = (
            "The decision is saved. The board line is kept and will be written on the next decision. " + note
        ).strip()
    return {"queue_line": line, "journal": journal_id, "queue": mode, "note": note}




JOURNAL_LOCK = (
    conuco_home("locks/journal-append.lock")
    if EDITION == "tester"
    else os.path.expanduser("~/Library/Application Support/conuco/journal-append.lock")
)


class JournalTorn(OSError):
    pass


def _take_journal_lock(lock_path, wait_s):
    pass

    os.makedirs(os.path.dirname(lock_path), mode=0o700, exist_ok=True)
    lfd = os.open(lock_path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    end = time.monotonic() + wait_s
    try:
        while True:
            try:
                fcntl.flock(lfd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return lfd
            except BlockingIOError:
                left = end - time.monotonic()
                if left > 0:
                    time.sleep(min(0.05, left))
                if time.monotonic() >= end:
                    os.close(lfd)
                    return None
    except BaseException:
        try:
            os.close(lfd)
        except OSError:
            pass
        raise


def _append_whole(jpath, payload):
    pass

    fd = os.open(jpath, os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        start = os.fstat(fd).st_size
        if start and os.pread(fd, 1, start - 1) != b"\n":
            raise OSError(errno.EIO, "journal ends mid-line; nothing appended (board_sync must heal it first)")
        try:
            view = memoryview(payload)
            while view:
                n = os.write(fd, view)
                if n <= 0:
                    raise OSError(errno.EIO, "journal write made no progress")
                view = view[n:]
            os.fsync(fd)
        except BaseException as error:
            try:
                os.ftruncate(fd, start)
                os.fsync(fd)
            except OSError as cut:
                raise JournalTorn(
                    errno.EIO,
                    "journal write failed and the cut-back failed too (%s); the journal may end "
                    "mid-line and every writer will refuse it until it is healed" % type(cut).__name__,
                ) from error
            raise
    finally:
        os.close(fd)


def journal_pending_dir(lock_path=None, jpath=None):
    pass

    base = os.path.join(os.path.dirname(lock_path or JOURNAL_LOCK), "journal-pending")
    if jpath is None:
        return base
    return os.path.join(base, hashlib.sha256(os.path.realpath(jpath).encode("utf-8")).hexdigest()[:16])


def journal_append_locked(jpath, payload, lock_path=None, wait_s=10.0):
    pass

    lock_path = lock_path or JOURNAL_LOCK
    lfd = _take_journal_lock(lock_path, wait_s)
    if lfd is None:
        return False
    try:
        _append_whole(jpath, payload)
        return True
    finally:
        os.close(lfd)


def _fsync_dir(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def journal_keep_pending(payload, jpath, lock_path=None):
    pass

    d = journal_pending_dir(lock_path, jpath)
    if not os.path.isdir(d):
        os.makedirs(d, mode=0o700, exist_ok=True)
        _fsync_dir(os.path.dirname(d))
        _fsync_dir(os.path.dirname(os.path.dirname(d)))
    name = hashlib.sha256(payload).hexdigest() + ".jsonl"
    fd, tmp = tempfile.mkstemp(prefix="." + name + ".", suffix=".tmp", dir=d)
    try:
        try:
            view = memoryview(payload)
            while view:
                n = os.write(fd, view)
                if n <= 0:
                    raise OSError(errno.EIO, "pending write made no progress")
                view = view[n:]
            os.fsync(fd)
        finally:
            os.close(fd)
        os.replace(tmp, os.path.join(d, name))
        _fsync_dir(d)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def journal_flush_pending(jpath, lock_path=None, wait_s=10.0):
    pass

    lock_path = lock_path or JOURNAL_LOCK
    d = journal_pending_dir(lock_path, jpath)
    try:
        names = sorted(n for n in os.listdir(d) if n.endswith(".jsonl") and not n.startswith("."))
    except FileNotFoundError:
        return 0
    if not names:
        return 0
    lfd = _take_journal_lock(lock_path, wait_s)
    if lfd is None:
        return len(names)
    left = 0
    try:
        try:
            with open(jpath, "rb") as f:
                body = f.read()
            have = set(body[: body.rfind(b"\n") + 1].splitlines())
        except FileNotFoundError:
            have = set()
        for n in names:
            p = os.path.join(d, n)
            try:
                with open(p, "rb") as f:
                    line = f.read()
                if not (
                    line.endswith(b"\n") and line.count(b"\n") == 1 and n == hashlib.sha256(line).hexdigest() + ".jsonl"
                ):
                    left += 1
                    continue
                if line.rstrip(b"\n") not in have:
                    _append_whole(jpath, line)
                    have.add(line.rstrip(b"\n"))


                jfd = os.open(jpath, os.O_RDONLY | os.O_NOFOLLOW)
                try:
                    os.fsync(jfd)
                finally:
                    os.close(jfd)
                _fsync_dir(os.path.dirname(jpath))
                os.unlink(p)
            except JournalTorn:
                raise
            except OSError:
                left += 1
    finally:
        os.close(lfd)
    return left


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
    "investments": lambda: _any_file(
        os.path.join(CFG["investments"], "drop", "holdings_*.csv"), os.path.join(CFG["investments"], "holdings_*.csv")
    ),
    "usage-cost": lambda: os.path.isfile(os.path.join(CFG["db"], "usage", "rollup.json")),
    "brain": lambda: os.path.isdir(CFG["brain"]) or _any_file(os.path.join(CFG["nas"], "library", "*")),
    "lessons-exchange": lambda: (
        os.path.isfile(os.path.join(CFG["nas"], "db", "lessons.json"))
        or os.path.isfile(os.path.join(CFG["nas"], "board", "lessons", "lessons.json"))
    ),
    "radar": lambda: (
        os.path.isfile(os.path.join(CFG["db"], "adoption", "radar.json"))
        or _any_file(os.path.join(CFG["nas"], "board", "export", "*"))
    ),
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
        upstream = {w["id"] for w in _read_widgets(widgets_dir(), ())} | {
            os.path.basename(p) for p in glob.glob(os.path.join(widgets_dir(), "*"))
        }
        for w in _read_widgets(overlay_widgets_dir(), upstream):
            w["overlay"] = True
            out.append(w)
    return out


def widget_root(rel):
    pass
    ident = rel.split("/", 1)[0]
    if (
        OVERLAY
        and not os.path.isdir(os.path.join(widgets_dir(), ident))
        and os.path.isdir(os.path.join(overlay_widgets_dir(), ident))
        and _overlay_exact(os.path.join(overlay_widgets_dir(), ident))
    ):
        return overlay_widgets_dir()
    return widgets_dir()


def overlay_has_logo():
    pass
    return bool(OVERLAY) and any(
        os.path.isfile(os.path.join(OVERLAY, "static", n)) and _overlay_exact(os.path.join(OVERLAY, "static", n))
        for n in OVERLAY_STATIC
        if n != "tokens.css"
    )


def static_root(rel):
    pass
    if (
        OVERLAY
        and rel in OVERLAY_STATIC
        and os.path.isfile(os.path.join(OVERLAY, "static", rel))
        and _overlay_exact(os.path.join(OVERLAY, "static", rel))
    ):
        return os.path.join(OVERLAY, "static")
    return os.path.join(HERE, "static")


HOME_CARDS = (
    "machines",
    "envstat",
    "brief",
    "hardware",
    "apps",
    "overview",
    "areas",
    "links",
)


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








LAYOUT_HIDE = ("sites", "tree", "roles")
LAYOUT_LABEL_MAX = 40


def layout_shell():
    pass

    out = {"hide": [], "labels": {}, "product": None}
    try:
        doc = layout(CFG["layout"])
    except Exception:
        return out
    hide = doc.get("hide")
    if hide is not None:
        ok = isinstance(hide, list) and all(isinstance(x, str) and x in LAYOUT_HIDE for x in hide)
        out["hide"] = [x for x in LAYOUT_HIDE if x in hide] if ok else list(LAYOUT_HIDE)
    product = doc.get("product")
    if product is not None:
        if isinstance(product, str) and product in _core().PRODUCTS:
            out["product"] = product
        elif "roles" not in out["hide"]:
            out["hide"].append("roles")
    labels = doc.get("labels")
    if isinstance(labels, dict):
        for k, v in labels.items():
            if not (isinstance(k, str) and re.fullmatch(r"[a-z0-9-]{1,40}", k) and isinstance(v, str)):
                continue
            v = " ".join(v.split())
            if v and len(v) <= LAYOUT_LABEL_MAX and v.isprintable():
                out["labels"][k] = v
    return out





OVERLAY_FEED_MAX = 1_000_000
OVERLAY_FEED_NAME = re.compile(r"[a-z][a-z_]{0,30}")


def overlay_feed_names():
    if not OVERLAY:
        return []
    out = []
    for path in sorted(glob.glob(os.path.join(OVERLAY, "feeds", "*.json"))):
        name = os.path.basename(path)[: -len(".json")]
        if OVERLAY_FEED_NAME.fullmatch(name) and _overlay_exact(path) and os.path.isfile(path):
            out.append(name)
    return out[:50]


def d_overlay_feed(name):
    path = os.path.join(OVERLAY or "", "feeds", name + ".json")
    if not (OVERLAY and OVERLAY_FEED_NAME.fullmatch(name) and _overlay_exact(path) and os.path.isfile(path)):
        raise NotAvailable("the customer feed %s has no file" % name)
    st = os.stat(path)
    if st.st_size > OVERLAY_FEED_MAX:
        raise NotAvailable("the customer feed %s is over %d bytes" % (name, OVERLAY_FEED_MAX))
    try:
        doc = read_json(path)
    except ValueError:
        raise NotAvailable("the customer feed %s is not JSON (it may be mid-write)" % name) from None
    return {
        "feed": name,
        "written_at": datetime.datetime.fromtimestamp(st.st_mtime, datetime.timezone.utc).isoformat(timespec="seconds"),
        "age_s": max(0, int(time.time() - st.st_mtime)),
        "data": doc,
    }


def overlay_feeds_register():
    pass
    added = []
    for name in overlay_feed_names():
        key = "x_" + name
        if key not in DATA:
            DATA[key] = lambda name=name: d_overlay_feed(name)
            added.append(key)
    return added


overlay_feeds_register()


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


def home_without_blocked(doc, route_ok=None):
    pass



    pages = doc.get("pages") if isinstance(doc, dict) else None
    slots = pages.get("home") if isinstance(pages, dict) else None
    if not isinstance(slots, list) or not any(isinstance(s, dict) and s.get("with") for s in slots):
        return doc
    feeds = {w["id"]: w.get("data") or [] for w in catalog()}

    def readable(slot):
        if not isinstance(slot, dict) or not slot.get("with"):
            return True

        names = [n for n in feeds.get(slot.get("widget"), []) if n != "orchestration"]
        return any(route_ok is None or route_ok("/api/data/" + n) for n in names)

    return dict(doc, pages=dict(pages, home=[s for s in slots if readable(s)]))




TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".webp": "image/webp",
    ".webmanifest": "application/manifest+json",
}


CSP = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:"






CONSOLE_GET = re.compile(
    r"^(status|models|skills|convs|convs/\d+|tasks|activity|activity/\d+|logo/[A-Za-z0-9._-]{1,60})$"
)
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



REQUEST_LOG_LOCK_DIR = (
    conuco_home("locks")
    if EDITION == "tester"
    else os.path.expanduser("~/Library/Application Support/conuco-dashboard/locks")
)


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
    return os.path.join(
        REQUEST_LOG_LOCK_DIR, hashlib.sha256(os.path.abspath(path).encode("utf-8")).hexdigest()[:16] + ".lock"
    )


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
        name = "dashboard-%s-%s-requests.log" % (
            re.sub(r"[^a-z0-9-]", "", sid.lower())[:30],
            hashlib.sha256(sid.encode("utf-8")).hexdigest()[:12],
        )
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
                sys.stderr.write(
                    "%s request log %s is in use by another dashboard; request lines go to stderr\n" % (iso(), path)
                )
                return None
            new_lock = lk
        try:
            h = _RequestLogFile(
                path,
                maxBytes=REQUEST_LOG_MAX_BYTES if max_bytes is None else max_bytes,
                backupCount=REQUEST_LOG_BACKUPS if backups is None else backups,
                encoding="utf-8",
            )
        except BaseException:
            if new_lock is not None:
                os.close(new_lock)
            raise
        if new_lock is not None:
            _REQUEST_LOG_LOCKS[key] = new_lock
        h.lock_fd, h.lock_path = _REQUEST_LOG_LOCKS[key], request_log_lock_path(key)
    except OSError as error:
        sys.stderr.write(
            "%s request log %s not writable (%s); request lines go to stderr\n" % (iso(), path, type(error).__name__)
        )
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

GATE = (
    _auth.Gate(_auth.Store(), _auth.Sessions(), lambda ip: local_client(ip), single=(EDITION == "tester"))
    if _auth.enabled(EDITION)
    else None
)





MOBILE_GATE = _auth.Gate(
    _auth.Store(os.path.join(MOBILE_HOME, "accounts.json")), _auth.Sessions(), lambda ip: False, secure=True
)

_MOBILE_FULL = {"key": None, "full": False, "lock": threading.Lock()}


def mobile_full():
    pass



    path = MOBILE_GATE.store.path
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError:
        key, full = None, False
    else:
        try:
            st = os.fstat(fd)
            key = (st.st_dev, st.st_ino, st.st_mtime_ns, st.st_ctime_ns, st.st_size, st.st_mode, st.st_uid)
            if (
                not stat.S_ISREG(st.st_mode)
                or st.st_uid != os.getuid()
                or st.st_mode & 0o077
                or st.st_size > 1024 * 1024
            ):
                full = False
            elif key == _MOBILE_FULL["key"]:
                return _MOBILE_FULL["full"]
            else:
                with os.fdopen(os.dup(fd), "r", encoding="utf-8") as f:
                    data = json.load(f)
                full = isinstance(data, dict) and isinstance(data.get("accounts"), dict) and bool(data["accounts"])
        except Exception:
            key, full = None, False
        finally:
            os.close(fd)
    with _MOBILE_FULL["lock"]:
        prev = _MOBILE_FULL["key"]
        if key is None or prev is None or key[:2] != prev[:2]:
            MOBILE_GATE.sessions = _auth.Sessions()
        _MOBILE_FULL["key"], _MOBILE_FULL["full"] = key, full
    return full


MOBILE_OPEN = frozenset(
    (
        "/manifest.webmanifest",
        "/sw.js",
        "/static/icon-192.png",
        "/static/icon-512.png",
        "/static/icon-maskable-512.png",
        "/static/apple-touch-icon.png",
        "/static/app.css",
        "/static/design.css",
    )
)
FEED_STATE = {}


def latest_known_version():
    pass
    try:
        with open(os.path.join(CFG["core"], "latest-version.txt"), encoding="utf-8") as f:
            v = f.read().strip()
        return v if re.fullmatch(r"\d{1,4}\.\d{1,4}\.\d{1,4}", v) else None
    except OSError:
        return None


BUG_KNOWN_SITES = ("admin", "dev", "preprod", "prod")


def bug_report(body):
    note = body.get("note") if isinstance(body.get("note"), str) else ""
    log = os.environ.get("CONUCO_ERROR_LOG") or os.path.expanduser("~/Library/Logs/conuco/dashboard.err.log")
    if not os.path.isfile(log):
        log = conuco_home("logs/dashboard.err.log")
    info = {"version": VERSION, "edition": EDITION, "site": SITE["id"], "commit": build_commit()}

    out = _bugreport.build(
        info, dict(FEED_STATE), log, note, latest_known_version(), known_feeds=tuple(DATA), known_sites=BUG_KNOWN_SITES
    )
    repo = os.environ.get("CONUCO_BUG_REPO") or BUG_REPO
    if EDITION == "tester" and BUG_REPO_RE.match(repo):
        out["issue_new"] = "https://github.com/%s/issues/new" % repo
    return out




BUG_REPO = ""
BUG_REPO_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9._-]{1,100}$")


PACK_TYPES = (".js", ".css", ".html", ".svg", ".json", ".webmanifest")
_STATIC_COPIES = {}
STATIC_KEEP = 24 * 1024 * 1024


def static_copy(full, ext):
    pass
    st = os.stat(full)
    key = (st.st_mtime_ns, st.st_size, st.st_ino)
    hit = _STATIC_COPIES.get(full)
    if hit and hit[0] == key:
        return hit[1:]
    with open(full, "rb") as f:
        body = f.read()
    packed = gzip.compress(body, 6, mtime=0) if ext in PACK_TYPES and len(body) > 1024 else None
    out = (
        body,
        'W/"%s"' % hashlib.sha256(body).hexdigest()[:32],
        packed if packed and len(packed) < len(body) else None,
    )
    if len(body) == st.st_size:
        if sum(len(x[1]) for x in list(_STATIC_COPIES.values())) + len(body) > STATIC_KEEP:
            _STATIC_COPIES.clear()
        if len(body) <= STATIC_KEEP:
            _STATIC_COPIES[full] = (key,) + out
    return out


def takes_gzip(header):
    pass
    for part in str(header or "").lower().split(","):
        name, _, rest = part.strip().partition(";")
        if name.strip() == "gzip":
            return not re.fullmatch(r"\s*q\s*=\s*0(\.0*)?\s*", rest)
    return False


class Handler(BaseHTTPRequestHandler):
    server_version = "ConucoDashboard/" + VERSION

    def log_message(self, fmt, *args):
        log_request_line("%s %s" % (iso(), fmt % args))

    def send(self, code, body, ctype="application/json", cache="no-store"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        if code != 304:
            self.send_header("Content-Length", str(len(body)))
        if self.protocol_version == "HTTP/1.1" and self.close_connection:
            self.send_header("Connection", "close")
        self.send_header("Cache-Control", cache)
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

    REMOTE_WRITES = frozenset()

    def local_ok(self):
        pass

        return local_client(self.client_address[0])

    def origin_ok(self):
        pass
        origin = self.headers.get("Origin")
        if not origin:
            return True
        try:
            u = urlparse(origin)
            port = u.port or (443 if u.scheme == "https" else 80)
        except ValueError:
            return False




        if u.hostname not in ("127.0.0.1", "localhost"):
            return False
        if port == self.server.server_address[1]:
            return True
        authority = "%s:%d" % (u.hostname, FRONTDOOR_PORT)
        return (
            bool(FRONTDOOR_PORT)
            and port == FRONTDOOR_PORT
            and type(self) is Handler
            and self.client_address[0] in ("127.0.0.1", "::1")
            and origin == "http://" + authority
            and self.headers.get_all("Host") == [authority]
        )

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
        body, tag, packed = static_copy(full, ext)

        self.extra_headers = list(getattr(self, "extra_headers", None) or ()) + [
            ("ETag", tag),
            ("Vary", "Accept-Encoding"),
        ]
        seen = [x.strip() for x in (self.headers.get("If-None-Match") or "").split(",")]
        if tag in seen or tag[2:] in seen:
            return self.send(304, b"", TYPES[ext], cache="private, no-cache")
        if packed and takes_gzip(self.headers.get("Accept-Encoding")):
            self.extra_headers.append(("Content-Encoding", "gzip"))
            body = packed
        return self.send(200, body, TYPES[ext], cache="private, no-cache")

    def console_relay(self, method):
        pass
        if not LOCAL_MODELS:
            return self.send(404, {"ok": False, "error": "local models are off on this dashboard"})
        if not self.local_ok():
            return self.send(403, {"ok": False, "error": "console relay is local only"})
        u = urlparse(self.path)
        rest = u.path[len("/api/console/") :].rstrip("/")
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
            resp = console_request(
                method, rest, u.query if method == "GET" else "", body, timeout=600 if stream else 15
            )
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
            return self.send(
                400,
                {
                    "ok": False,
                    "name": "hardware_status",
                    "error": "status checks only devices in the registry; pass ?id=<device id> or nothing",
                },
            )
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
            if (
                self.client_address[0] not in ("127.0.0.1", "::1")
                or (self.headers.get("Host") or "").split(":")[0].lower() not in METRICS_HOSTS
            ):
                return self.send(403, {"ok": False, "error": "host"})
            return self.send(200, metrics_text(), "text/plain; version=0.0.4; charset=utf-8")
        if not self.host_ok():
            return self.send(403, {"ok": False, "error": "host"})
        if (
            path == "/api/frontdoor/allow"
            and FRONTDOOR_PORT
            and type(self) is Handler
            and self.client_address[0] in ("127.0.0.1", "::1")
        ):


            target = (parse_qs(urlparse(self.path).query).get("path") or [""])[0]
            if not re.fullmatch(r"/api/data/[a-z_]{1,40}", target):
                return self.send(400, {"ok": False, "error": "path"})
            if self.auth_gate("GET", target):
                return None
            self.send_response(204)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return None
        if self.auth_gate("GET", path):
            return None
        if path == "/api/auth/accounts":
            return self.send(404, {"ok": False, "error": "sign-in is off on this dashboard"})
        if path.startswith("/api/console/"):
            return self.console_relay("GET")
        if path in ("/", "/index.html"):
            return self.file(os.path.join(HERE, "static"), "index.html")
        if path == "/manifest.webmanifest":
            return self.file(
                static_root("manifest.webmanifest"), "manifest.webmanifest"
            )
        if path == "/sw.js":
            return self.file(os.path.join(HERE, "static"), "sw.js")
        if path.startswith("/static/"):
            return self.file(static_root(path[len("/static/") :]), path[len("/static/") :])
        if path.startswith("/widgets/"):
            return self.file(widget_root(path[len("/widgets/") :]), path[len("/widgets/") :])
        if path == "/api/widgets":
            return self.send(200, {"ok": True, "name": "widgets", "at": iso(), "data": catalog()})
        if path.startswith("/api/layout/"):
            try:
                lan = isinstance(self, LanHandler)
                doc = home_without_blocked(layout(path[12:]), self.lan_route_ok if lan else None)
                return self.send(200, {"ok": True, "name": "layout", "at": iso(), "data": doc})
            except Exception as error:
                return self.send(404, {"ok": False, "name": "layout", "error": str(error)[:120]})
        if path.startswith("/api/data/"):
            name = path[len("/api/data/") :]
            fn = DATA.get(name)
            if not fn:
                return self.send(404, {"ok": False, "name": name, "error": "unknown data name"})
            try:
                out = fn()
                FEED_STATE[name] = "ok"
                if name == "brain_index" and not self.local_ok():
                    out = without_faces(out)
                elif name in REUSE_JSON_FEEDS:
                    return self.send(200, data_reply_bytes(name, out))
                return self.send(200, {"ok": True, "name": name, "at": iso(), "data": out})
            except NotAvailable as error:
                FEED_STATE[name] = "not available"
                return self.send(200, {"ok": False, "name": name, "error": str(error)})
            except Exception as error:
                FEED_STATE[name] = type(error).__name__
                return self.send(200, {"ok": False, "name": name, "error": plain_feed_error(name, error)})
        if path == "/api/library/list":
            try:
                qs = parse_qs(urlparse(self.path).query, max_num_fields=8)
                one = lambda k, d="": (qs.get(k) or [d])[0]
                out = library_list(
                    one("kind"), one("class"), int(one("offset", "0")), int(one("limit", "100")), one("q")
                )
                return self.send(200, {"ok": True, "name": "library_list", "at": iso(), "data": out})
            except NotAvailable as error:
                return self.send(200, {"ok": False, "error": str(error)})
            except (ValueError, OverflowError) as error:
                return self.send(400, {"ok": False, "error": str(error)[:160]})
        if path.startswith("/api/card/"):
            try:
                return self.send(
                    200, {"ok": True, "name": "card", "at": iso(), "data": card_detail(path[len("/api/card/") :])}
                )
            except FileNotFoundError:
                return self.send(404, {"ok": False, "error": "card not in the board export"})
            except ValueError as error:
                return self.send(404, {"ok": False, "error": str(error)})
            except Exception as error:
                return self.send(200, {"ok": False, "error": type(error).__name__ + ": " + str(error)[:160]})
        if path == "/api/hardware/registry":
            return self.send(
                200,
                {
                    "ok": True,
                    "name": "hardware_registry",
                    "at": iso(),
                    "data": hw_registry_view(self.client_address[0]),
                },
            )
        if path == "/api/hardware/status":
            return self.hardware_status()
        m = HW_RDP_ROUTE.match(path)
        if m:
            return self.hardware_rdp(m.group(1), int(m.group(2)))
        if path == "/conuco/status.json":
            if not local_client(self.client_address[0]):
                return self.send(403, {"ok": False, "error": "status is served on this machine only"})
            return self.send(200, status_contract())
        if path == "/healthz":
            return self.send(
                200,
                {
                    "ok": True,
                    "version": VERSION,
                    "release": RELEASE_NAME,
                    "site": SITE["id"],
                    "edition": EDITION,
                    "sign_in": GATE is not None,
                    "commit": build_commit(),
                    "container": os.environ.get("CONUCO_CONTAINER") == "1",
                },
            )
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
        if not _sites().write_allowed(SITE, path) and not (
            EDITION == "tester" and (path in TESTER_OWN_WRITES or path in AD_WRITES)
        ):
            return self.send(
                403, {"ok": False, "error": "prod is day-to-day operations only; this belongs on the admin site"}
            )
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
                if not self.local_ok():
                    return self.send(403, {"ok": False, "error": "the Setup form writes only on this machine"})
                fn = {
                    "/api/intake/save": intake_save,
                    "/api/intake/check": intake_check,
                    "/api/intake/keyref": intake_secret,
                }[path]
                return self.send(200, dict(ok=True, **fn(body)))
            if path in SITE_WRITES:
                if not LOCAL_MODELS and path in LOCAL_MODEL_WRITES:
                    return self.send(404, {"ok": False, "error": "local models are off on this dashboard"})
                if not self.local_ok() and path not in self.REMOTE_WRITES:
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
    VIEW = LAN
    WHERE = "LAN"

    def gport(self):
        pass
        return GRAFANA["lan_port"]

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
        name = host[1 : host.find("]")] if host.startswith("[") and "]" in host else host.rsplit(":", 1)[0]
        return name in self.VIEW["hosts"]

    def csp(self):
        pass
        host = (self.headers.get("Host") or "").strip().lower()
        name = host[: host.find("]") + 1] if host.startswith("[") and "]" in host else host.rsplit(":", 1)[0]
        if not self.host_ok() or not re.match(r"^[a-z0-9.\-\[\]:]+$", name):
            return CSP
        return CSP + "; frame-src 'self' https://%s:%d" % (name, self.gport())

    def lan_refuse(self):


        if not lan_client_ok(self.client_address[0], self.VIEW["clients"]):
            self.send(403, {"ok": False, "error": "client not on the allowed " + self.WHERE})
            return True
        if not self.host_ok():
            self.send(421, {"ok": False, "error": "host name not served here"})
            return True
        return None

    def lan_route_ok(self, path):
        pass

        if path in (
            "/",
            "/index.html",
            "/healthz",
            "/api/widgets",
            "/api/hardware/registry",
            "/api/hardware/status",
            "/manifest.webmanifest",
            "/sw.js",
        ):
            return True
        if (
            re.fullmatch(r"/(?:static|widgets)/[A-Za-z0-9_.-]{1,80}(?:/[A-Za-z0-9_.-]{1,80}){0,3}", path)
            and "/." not in path
        ):
            return True
        if re.fullmatch(r"/api/layout/[a-z0-9-]{1,40}|/api/card/[A-Za-z0-9-]{1,40}", path):
            return True
        if path.startswith("/api/data/"):
            name = path[len("/api/data/") :]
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
        if (
            self.headers.get_all("Transfer-Encoding")
            or self.headers.get_all("Expect")
            or len(lengths) > 1
            or (lengths and not re.fullmatch(r"[0-9]{1,7}", lengths[0]))
            or (method == "GET" and lengths and int(lengths[0]) != 0)
            or (method == "POST" and not lengths)
        ):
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
            if len(origins) > 1 or (
                origins and origins[0].lower() not in ["https://%s:%d" % (h, self.gport()) for h in self.VIEW["hosts"]]
            ):
                return self.send(
                    403, {"ok": False, "error": "origin"}
                )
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
            req = urllib.request.Request(
                GRAFANA["url"] + u.path + (("?" + u.query) if u.query else ""),
                data=body,
                method=method,
                headers=headers,
            )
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
                        return self.send(
                            502,
                            {"ok": False, "error": "reply too large" if size > GRAFANA_MAX_REPLY else "reply too slow"},
                        )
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
    srv = SiteServer(("0.0.0.0", LAN["port"]), LanHandler)

    srv.socket = ctx.wrap_socket(srv.socket, server_side=True, do_handshake_on_connect=False)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        gsrv = GrafanaServer(("0.0.0.0", GRAFANA["lan_port"]), GrafanaLan)
        gsrv.socket = ctx.wrap_socket(gsrv.socket, server_side=True, do_handshake_on_connect=False)
        threading.Thread(target=gsrv.serve_forever, daemon=True).start()
        sys.stderr.write("%s Grafana pass-through (read-only) on https://0.0.0.0:%d\n" % (iso(), GRAFANA["lan_port"]))
    except OSError as error:
        sys.stderr.write("%s Grafana pass-through not started: %s\n" % (iso(), error))
    sys.stderr.write(
        "%s LAN view (read-only) on https://0.0.0.0:%d for %s\n" % (iso(), LAN["port"], ",".join(LAN["clients"]))
    )
    return srv





class MobileHandler(LanHandler):
    pass


    VIEW = MOBILE
    WHERE = "private network"
    REMOTE_WRITES = MOBILE_WRITES

    def gport(self):
        return MOBILE["grafana_port"]

    def full(self):
        pass

        if getattr(self, "_full", None) is None:
            self._full = mobile_full()
        return self._full

    def auth_gate(self, method, path):
        if not self.full():
            return Handler.auth_gate(self, method, path)
        if method == "GET" and path in MOBILE_OPEN:
            return False
        return MOBILE_GATE.handle(self, method, path)

    def local_ok(self):
        return self.full() and bool(getattr(self, "session", None))

    def lan_route_ok(self, path):
        if self.full():
            return True
        if path.startswith("/api/data/") and path[len("/api/data/") :] in MOBILE_DATA:
            return path[len("/api/data/") :] in DATA
        return LanHandler.lan_route_ok(self, path)

    def origin_ok(self):
        pass
        origins = self.headers.get_all("Origin") or []
        return len(origins) == 1 and origins[0].lower() in [
            "https://%s:%d" % (h, MOBILE["port"]) for h in self.VIEW["hosts"]
        ]

    def do_POST(self):
        self.close_connection = True
        self.session, self._full = None, None
        if self.lan_refuse() is not None:
            return None
        if self.headers.get_all("Transfer-Encoding") or (
            not self.full() and urlparse(self.path).path not in MOBILE_WRITES
        ):
            return self.send(403, {"ok": False, "error": "read-only from the phone; use the home server for changes"})
        return Handler.do_POST(self)

    def do_DELETE(self):
        self.close_connection = True
        self.session, self._full = None, None
        if self.lan_refuse() is not None:
            return None
        if not self.full():
            return self.send(403, {"ok": False, "error": "read-only from the phone; use the home server for changes"})
        return Handler.do_DELETE(self)

    def do_GET(self):
        self.session, self._full = None, None
        return LanHandler.do_GET(self)


class GrafanaMobile(GrafanaLan):
    pass

    VIEW = MOBILE
    WHERE = "private network"

    def gport(self):
        return MOBILE["grafana_port"]


def _ca_pem(path):
    pass
    try:
        with open(path, "r", encoding="ascii") as f:
            text = f.read(65536)
    except (OSError, ValueError):
        return ""
    m = re.search(r"-----BEGIN CERTIFICATE-----\s+([A-Za-z0-9+/=\s]+?)-----END CERTIFICATE-----", text)
    return "-----BEGIN CERTIFICATE-----\n%s\n-----END CERTIFICATE-----\n" % "\n".join(m.group(1).split()) if m else ""


def ca_fingerprint(pem):
    pass
    try:
        der = ssl.PEM_cert_to_DER_cert(pem)
    except Exception:
        return ""
    h = hashlib.sha256(der).hexdigest().upper()
    return " ".join(h[i : i + 2] for i in range(0, len(h), 2))


def mobileconfig(pem, name):
    pass

    der = ssl.PEM_cert_to_DER_cert(pem)
    fp = hashlib.sha256(der).hexdigest()
    import uuid

    ident = "local.conuco.mobile-ca." + fp[:16]
    payload = {
        "PayloadType": "com.apple.security.root",
        "PayloadVersion": 1,
        "PayloadContent": der,
        "PayloadIdentifier": ident + ".root",
        "PayloadUUID": str(uuid.uuid5(uuid.NAMESPACE_URL, ident + "/root")).upper(),
        "PayloadDisplayName": "Conuco private CA (%s)" % name[:60],
        "PayloadCertificateFileName": "conuco-ca.cer",
    }
    doc = {
        "PayloadType": "Configuration",
        "PayloadVersion": 1,
        "PayloadIdentifier": ident,
        "PayloadUUID": str(uuid.uuid5(uuid.NAMESPACE_URL, ident)).upper(),
        "PayloadRemovalDisallowed": False,
        "PayloadDisplayName": "Conuco dashboard certificate",
        "PayloadDescription": "Lets this device trust the Conuco dashboard at %s. Only for that private network."
        % name[:60],
        "PayloadContent": [payload],
    }
    return plistlib.dumps(doc, fmt=plistlib.FMT_XML)


def enrol_page(pem, name):
    esc = lambda x: str(x).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    fp = ca_fingerprint(pem) if pem else ""
    app = "https://%s:%d/" % (name, MOBILE["port"])
    body = (
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>Conuco: set up this phone</title><style>body{margin:0;background:#0E101F;color:#EFE6CF;font:16px/1.5 -apple-system,"
        "system-ui,sans-serif;padding:20px;max-width:640px}h1{font-size:22px;margin:0 0 6px}h2{font-size:17px;margin:22px 0 6px;color:#D4A24C}"
        "a.b{display:block;text-align:center;background:#1C2238;border:1px solid #7FA65A;color:#EFE6CF;text-decoration:none;border-radius:12px;"
        "padding:12px;margin:10px 0;font-weight:600}code{font:13px ui-monospace,monospace;word-break:break-all;color:#9AA0B8}ol{padding-left:22px}"
        "li{margin:4px 0}.m{color:#9AA0B8;font-size:14px}</style></head><body>"
        '<h1>Set up this phone for Conuco</h1><p class="m">This page is only reachable over your Conuco private network. '
        "It gives this phone the network's own certificate so the dashboard opens as a trusted app.</p>"
    )
    if not pem:
        return (
            body
            + "<p><b>The certificate is not set up on this Conuco yet.</b> Run the phone access step on this machine.</p></body></html>"
        )
    body += (
        '<p class="m">Certificate fingerprint (SHA-256). It must match the one the installer printed on this machine:</p>'
        "<p><code>%s</code></p>" % esc(fp)
    )
    body += (
        '<h2>iPhone or iPad (Safari)</h2><a class="b" href="/conuco-ca.mobileconfig">1. Download the profile</a><ol>'
        "<li>Tap Allow, then Close.</li><li>Open Settings, tap <b>Profile Downloaded</b>, tap Install and enter your passcode.</li>"
        "<li>Settings &gt; General &gt; About &gt; <b>Certificate Trust Settings</b>: turn on full trust for "
        "<b>Conuco private CA</b>.</li></ol>"
        '<h2>Android (Chrome)</h2><a class="b" href="/conuco-ca.crt">1. Download the certificate</a><ol>'
        "<li>Settings &gt; Security and privacy &gt; More security settings &gt; Encryption and credentials &gt; "
        "<b>Install a certificate</b> &gt; <b>CA certificate</b> &gt; Install anyway.</li>"
        "<li>Pick <b>conuco-ca.crt</b> from Downloads. (Menu names differ a little between phone makers.)</li></ol>"
        '<h2>2. Open the dashboard and add it to the home screen</h2><a class="b" href="%s">Open Conuco</a><ol>'
        "<li>iPhone or iPad: tap Share, then <b>Add to Home Screen</b>, then Add.</li>"
        "<li>Android: tap the menu (three dots), then <b>Install app</b> or <b>Add to Home screen</b>.</li></ol>"
        '<p class="m">Address: <code>%s</code>. Lost the phone? Remove it from your Headscale (headscale nodes delete); '
        "the app keeps no dashboard data on the phone.</p></body></html>" % (esc(app), esc(app))
    )
    return body


class EnrolHandler(Handler):
    pass




    timeout = 15

    def handle(self):
        try:
            Handler.handle(self)
        except (ConnectionError, socket.timeout):
            pass

    def csp(self):
        return CSP

    def refuse(self):
        if not lan_client_ok(self.client_address[0], MOBILE["clients"]):
            self.send(403, {"ok": False, "error": "client not on the allowed private network"})
            return True
        host = (self.headers.get("Host") or "").strip().lower()
        name = host[1 : host.find("]")] if host.startswith("[") and "]" in host else host.rsplit(":", 1)[0]
        if name not in MOBILE["hosts"]:
            self.send(421, {"ok": False, "error": "host name not served here"})
            return True
        return None

    def do_GET(self):
        if self.refuse():
            return None
        path = urlparse(self.path).path
        pem = _ca_pem(MOBILE["ca"])
        name = MOBILE["hosts"][0]
        if path in ("/", "/index.html"):
            return self.send(200, enrol_page(pem, name), "text/html; charset=utf-8")
        if path == "/conuco-ca.crt" and pem:
            self.extra_headers = [("Content-Disposition", 'attachment; filename="conuco-ca.crt"')]
            return self.send(200, pem, "application/x-x509-ca-cert")
        if path == "/conuco-ca.mobileconfig" and pem:
            self.extra_headers = [("Content-Disposition", 'attachment; filename="conuco-ca.mobileconfig"')]
            return self.send(200, mobileconfig(pem, name), "application/x-apple-aspen-config")
        return self.send(404, {"ok": False, "error": "not found"})

    def refuse_write(self):
        self.close_connection = True
        if not self.refuse():
            self.send(405, {"ok": False, "error": "this page only hands out the certificate"})

    do_POST = do_DELETE = do_PUT = do_PATCH = do_OPTIONS = do_HEAD = do_TRACE = do_CONNECT = refuse_write


def mobile_problem(cfg=None):
    pass

    cfg = MOBILE if cfg is None else cfg
    if not (cfg["addr"] and cfg["hosts"] and cfg["cert"] and cfg["key"]):
        return "not configured"
    try:
        addr = ipaddress.ip_address(cfg["addr"])
    except ValueError:
        return "bind address is not an IP address"
    if not any(addr in net for net in TAILNET_NETS):
        return "bind address %s is not a tailnet address" % addr
    for c in cfg["clients"]:
        try:
            net = ipaddress.ip_network(c, strict=False)
        except ValueError:
            return "client range %s is not valid" % c[:40]
        if not any(net.version == t.version and net.subnet_of(t) for t in TAILNET_NETS):
            return "client range %s is outside the tailnet" % net
    if not cfg["clients"]:
        return "no client range"
    if len({cfg["port"], cfg["grafana_port"], cfg["enrol_port"]}) != 3:
        return "the three phone ports must differ"
    return ""


def _mobile_bind(label, factory):
    pass


    def run():
        delay = 30
        while True:
            try:
                srv = factory()
            except OSError as error:
                MOBILE_STATE[label] = "waiting: %s" % (error.strerror or type(error).__name__)
                time.sleep(delay)
                continue
            MOBILE_STATE[label] = "listening"
            sys.stderr.write("%s phone %s on %s\n" % (iso(), label, MOBILE["addr"]))
            srv.serve_forever()
            return

    threading.Thread(target=run, daemon=True, name="mobile-" + label).start()


_MOBILE_STARTED = []


def start_mobile():
    pass
    if _MOBILE_STARTED:
        return True
    MOBILE_STATE.clear()
    if MOBILE_FILE_PROBLEM:
        sys.stderr.write("%s phone view not started: %s\n" % (iso(), MOBILE_FILE_PROBLEM))
    why = mobile_problem()
    if SITE["role"] != "prod" or why:
        if why and why != "not configured":
            sys.stderr.write("%s phone view not started: %s\n" % (iso(), why))
        MOBILE_STATE["dashboard"] = "off" if why == "not configured" or SITE["role"] != "prod" else "refused: " + why
        return False
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(MOBILE["cert"], MOBILE["key"])
    a = MOBILE["addr"]

    def tls(server):
        server.socket = ctx.wrap_socket(server.socket, server_side=True, do_handshake_on_connect=False)
        return server

    _MOBILE_STARTED.append(True)
    _mobile_bind("dashboard", lambda: tls(SiteServer((a, MOBILE["port"]), MobileHandler)))
    _mobile_bind("grafana", lambda: tls(GrafanaServer((a, MOBILE["grafana_port"]), GrafanaMobile)))
    if MOBILE["enrol"] and MOBILE["ca"]:
        _mobile_bind("enrolment", lambda: SiteServer((a, MOBILE["enrol_port"]), EnrolHandler))
    else:
        MOBILE_STATE["enrolment"] = "off"
    return True


def _cert_days_left(path):
    try:
        info = ssl._ssl._test_decode_cert(path)
        end = datetime.datetime.strptime(info["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=datetime.timezone.utc)
        return int((end - datetime.datetime.now(datetime.timezone.utc)).total_seconds() // 86400)
    except Exception:
        return None


def d_mobile():
    pass



    def build():
        st = read_json(os.path.join(MOBILE_HOME, "state.json")) or {}
        if not isinstance(st, dict):
            st = {}
        on = bool(st.get("on"))
        out = {
            "on": on,
            "state": "grey",
            "detail": "Off. Turn it on with the phone access step on this machine.",
            "addr": st.get("addr"),
            "names": st.get("names") or [],
            "port": st.get("port") or 8773,
            "enrol_port": st.get("enrol_port") or 8778,
            "ca_fingerprint": st.get("ca_fingerprint") or "",
            "cert_days_left": None,
            "ca_days_left": None,
            "smoke": st.get("smoke") or {},
            "applied_at": st.get("applied_at"),
            "turn_on": "bash dashboard/mobile/phone-setup.sh plan, then apply, then Install-Dashboard",
            "turn_off": "bash dashboard/mobile/phone-setup.sh undo, then Install-Dashboard",
            "live": None,
        }
        if not on:
            return out
        ca = os.path.join(MOBILE_HOME, "ca", "root.crt")
        leaf = os.path.join(MOBILE_HOME, "tls", "dashboard.crt")
        out["cert_days_left"], out["ca_days_left"] = _cert_days_left(leaf), _cert_days_left(ca)
        name = (out["names"] or [out["addr"]])[0]
        out["dashboard_url"] = "https://%s:%s/" % (name, out["port"])
        out["enrol_url"] = "http://%s:%s/" % (name, out["enrol_port"])
        live = {"ok": False, "detail": ""}
        try:
            ctx = ssl.create_default_context(cafile=ca)
            with socket.create_connection((str(out["addr"]), int(out["port"])), timeout=4) as raw:
                with ctx.wrap_socket(raw, server_hostname=name) as tls:
                    tls.sendall(("GET /healthz HTTP/1.0\r\nHost: %s\r\n\r\n" % name).encode("ascii"))
                    got = b""
                    while len(got) < 8192:
                        part = tls.recv(4096)
                        if not part:
                            break
                        got += part
            first = got.split(b"\r\n", 1)[0].decode("latin-1")
            live = {
                "ok": first.split(" ")[1:2] == ["200"] and b'"ok": true' in got,
                "detail": first[:60] or "no answer",
            }
        except Exception as error:
            live = {"ok": False, "detail": plain_feed_error("live check", error)}
        out["live"] = live
        days = out["cert_days_left"]
        smoke_ok = out["smoke"].get("passed") == out["smoke"].get("total") and out["smoke"].get("total")
        if not live["ok"]:
            out["state"], out["detail"] = (
                "red",
                "On, but the phone view does not answer over the tailnet: " + live["detail"],
            )
        elif days is not None and days < 30:
            out["state"], out["detail"] = (
                "amber",
                "Certificate ends in %d days: run phone-setup.sh apply to renew." % days,
            )
        elif not smoke_ok:
            out["state"], out["detail"] = "amber", "Answers over the tailnet; the last smoke test did not pass in full."
        else:
            out["state"], out["detail"] = "green", "On. Phones on your private network can open it."
        return out

    return cached("mobile", 60, build)


DATA["mobile"] = d_mobile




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
    green_st = {
        "at": at,
        "overall": "green",
        "tiles": [tile("pipes", "live", "green"), tile("usage", "live", "neutral")],
    }
    check(
        "strip: green only when every Status tile is live green and every share lists",
        home_strip(green_st, green_sh, now)["state"] == "green",
    )
    red_st = dict(green_st, overall="red", tiles=[tile("pipes", "live", "red"), tile("usage", "live", "neutral")])
    r = home_strip(red_st, green_sh, now)
    check(
        "strip: red when Status is red, though every share and the hardware look fine",
        r["state"] == "red" and r["problems"][0]["state"] == "red",
    )
    check(
        "strip: red when only the Status overall says red",
        home_strip(dict(green_st, overall="red"), green_sh, now)["state"] == "red",
    )
    bad_sh = {
        "at": at,
        "shares": [
            {"name": "SHARE_A", "state": "green", "detail": "ok"},
            {"name": "SHARE_B", "state": "red", "detail": "not listable"},
        ],
    }
    check("strip: red when a share does not list", home_strip(green_st, bad_sh, now)["state"] == "red")
    old_at = (now - datetime.timedelta(seconds=HOME_STRIP_MAX_AGE_S + 60)).isoformat(timespec="seconds")
    check(
        "strip: grey when the Status reading is old",
        home_strip(dict(green_st, at=old_at), green_sh, now)["state"] == "grey",
    )
    check(
        "strip: grey when the Status reading has no time",
        home_strip({"overall": "green", "tiles": green_st["tiles"]}, green_sh, now)["state"] == "grey",
    )
    check(
        "strip: grey when a Status tile is stale",
        home_strip(dict(green_st, tiles=[tile("pipes", "stale", "neutral")]), green_sh, now)["state"] == "grey",
    )
    check(
        "strip: grey when a Status tile has no data",
        home_strip(dict(green_st, tiles=[tile("brain", "nodata", "neutral")]), green_sh, now)["state"] == "grey",
    )
    check("strip: grey when Status raised", home_strip(OSError("x"), green_sh, now)["state"] == "grey")
    check(
        "strip: grey when Status is malformed",
        home_strip({"at": at, "tiles": "x"}, green_sh, now)["state"] == "grey"
        and home_strip({"at": at, "tiles": []}, green_sh, now)["state"] == "grey"
        and home_strip(None, green_sh, now)["state"] == "grey",
    )
    check(
        "strip: grey when the share listing is old, missing or raised",
        home_strip(green_st, dict(green_sh, at=old_at), now)["state"] == "grey"
        and home_strip(green_st, {"at": at, "shares": []}, now)["state"] == "grey"
        and home_strip(green_st, RuntimeError("x"), now)["state"] == "grey",
    )
    check(
        "strip: a stale heartbeat is red, as on the Status page",
        home_strip(dict(green_st, tiles=[tile("heartbeat", "stale", "red")]), green_sh, now)["state"] == "red",
    )
    check(
        "strip: red outranks unknown, amber outranks unknown, unknown outranks green",
        home_strip(
            dict(green_st, tiles=[tile("pipes", "live", "red"), tile("brain", "nodata", "neutral")]), green_sh, now
        )["state"]
        == "red"
        and home_strip(
            dict(green_st, tiles=[tile("pipes", "live", "amber"), tile("brain", "stale", "neutral")]), green_sh, now
        )["state"]
        == "amber"
        and home_strip(
            dict(green_st, tiles=[tile("pipes", "live", "green"), tile("brain", "stale", "neutral")]), green_sh, now
        )["state"]
        == "grey",
    )
    check(
        "strip: only the explicit neutral colour is green; an unknown or missing colour is grey (r2 F4)",
        strip_state_of(tile("x", "live", "neutral")) == "green"
        and strip_state_of(tile("x", "live", "weird")) == "grey"
        and strip_state_of(tile("x", "live", None)) == "grey"
        and strip_state_of(tile("x", "stale", "green")) == "grey",
    )
    check(
        "strip: every Status overall counts; missing or unknown is grey (r2 F3)",
        home_strip(dict(green_st, overall="amber"), green_sh, now)["state"] == "amber"
        and home_strip(dict(green_st, overall="red"), green_sh, now)["state"] == "red"
        and all(
            home_strip(dict(green_st, overall=v), green_sh, now)["state"] == "grey" for v in (None, "grey", "weird", 3)
        )
        and home_strip(dict(green_st, overall="green"), green_sh, now)["state"] == "green",
    )
    check(
        "strip: a malformed tile or share row is grey, never a crash (r2 F9)",
        home_strip(dict(green_st, tiles=[None]), green_sh, now)["state"] == "grey"
        and home_strip(dict(green_st, tiles=[tile("pipes", "live", "green"), "x"]), green_sh, now)["state"] == "grey"
        and home_strip(green_st, dict(green_sh, shares=[None]), now)["state"] == "grey"
        and strip_state_of(None) == "grey",
    )
    check("strip: data names served", "home_strip" in DATA and "shares" in DATA)


    sa, sb = os.path.join(tmp, "share-a"), os.path.join(tmp, "share-b")
    os.makedirs(sa)
    os.makedirs(sb)
    with open(os.path.join(sa, "f.txt"), "w") as f:
        f.write("x")
    p = share_probe(sa, 2.0)


    check(
        "shares: a plain local folder with files at the mount point is red, not green (r2 F2)",
        p["state"] == "red"
        and not p["listable"]
        and (
            "not a mount point" in p["detail"]
            or (not os.path.exists("/sbin/mount") and "mount table not readable" in p["detail"])
        ),
    )
    real_mount = SHARE_IS_MOUNT
    globals()["SHARE_IS_MOUNT"] = lambda path: (
        "" if os.path.isdir(path) else "not a mount point"
    )
    mt = (
        "//svc@host.example/ShareOne on /mnt/ShareOne (smbfs, nodev, nosuid, mounted by u)\n"
        "/dev/disk7s2 on /mnt/ShareTwo (apfs, local, nodev, nosuid, journaled)\n"
        "//svc@host.example/Other on /mnt/Wrong (smbfs, nodev)\n"
    )
    check(
        "shares: only the expected SMB share at the path counts as mounted (r3 F12)",
        mount_identity(mt, "/mnt/ShareOne") == ""
        and mount_identity(mt, "/mnt/ShareOne/") == ""
        and "apfs" in mount_identity(mt, "/mnt/ShareTwo")
        and "not Wrong" in mount_identity(mt, "/mnt/Wrong")
        and "not a mount point" in mount_identity(mt, "/mnt/Share")
        and "not a mount point" in mount_identity(mt, "/mnt/Gone"),
    )
    mt2 = "//u@wrong.example/ShareOne on /mnt/ShareOne (smbfs, nodev)\n"
    check(
        "shares: the share must come from the expected server (r4 F19)",
        mount_identity(mt, "/mnt/ShareOne", "host.example") == ""
        and "another server (wrong.example)" in mount_identity(mt2, "/mnt/ShareOne", "host.example")
        and mount_identity(mt2, "/mnt/ShareOne") == ""
        and mount_identity("//HOST.EXAMPLE/ShareOne on /mnt/ShareOne (smbfs)", "/mnt/ShareOne", "host.example")
        == "",
    )
    p = share_probe(sa, 2.0)
    check(
        "shares: a share that lists is green and listable",
        p["state"] == "green" and p["listable"] and p["entries"] == 1,
    )
    p = share_probe(sb, 2.0)
    check(
        "shares: an empty share (mount point left behind) is amber, not green", p["state"] == "amber" and p["listable"]
    )
    p = share_probe(os.path.join(tmp, "gone"), 2.0)
    check(
        "shares: a missing share is red and not listable",
        p["state"] == "red" and not p["listable"] and "not listable" in p["detail"],
    )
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
    check(
        "shares: a hung listing is red within the timeout",
        p1["state"] == "red" and not p1["listable"] and took < 1.5 and "within" in p1["detail"],
    )
    check(
        "shares: a listing still hung is not started twice and answers at once",
        p2["state"] == "red" and "earlier listing" in p2["detail"] and took2 < 0.2,
    )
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
        check(
            "shares: tile lists every known share with its own state",
            [r["name"] for r in sh["shares"]] == ["share-a", "gone"]
            and [r["state"] for r in sh["shares"]] == ["green", "red"]
            and sh["timeout_s"] == SHARE_LIST_TIMEOUT_S,
        )
        _CACHE.pop("hardware", None)
        check("shares: the strip's NAS cell is red when a share does not list", d_hardware()["nas"]["state"] == "red")
        _CACHE.pop("status", None)
        _CACHE.pop("home_strip", None)
        hs = d_home_strip()
        check(
            "strip: red end to end when a share does not list",
            hs["state"] == "red" and any(p["source"] == "Share gone" and p["state"] == "red" for p in hs["problems"]),
        )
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
    check(
        "strip: a hung Status read answers grey within its timeout and is not started twice (r2 F1)",
        isinstance(b1, TimeoutError)
        and t1 - t0 < 1.5
        and isinstance(b2, TimeoutError)
        and "still stuck" in str(b2)
        and t2 - t1 < 0.2
        and hs1["state"] == "grey",
    )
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
        t = rec(
            {"at": (now - datetime.timedelta(seconds=120)).isoformat(), "stale_after_s": 60, "ok": True, "needs": {}}
        )
        check(
            "recovery: older than its stale_after_s is Stale, not green",
            t["state"] == "stale" and t["colour"] == "neutral",
        )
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
        bad = [
            rec({"at": at, "stale_after_s": 900, "ok": True, "needs": v}) for v in (["unresolved failure"], "x", None)
        ]
        bad.append(rec({"at": at, "stale_after_s": 900, "ok": True}))
        bad.append(rec('{"at": "%s", "stale_after_s": Infinity, "ok": true, "needs": {}}' % at))
        check(
            "recovery: a malformed or missing needs list, or an infinite stale limit, is No data (r2 F6)",
            all(b["state"] == "nodata" and b["colour"] == "neutral" for b in bad),
        )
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
    check(
        "rotation: keeps the live file plus the set number of older files",
        files == ["req.log", "req.log.1", "req.log.2"],
    )
    check(
        "rotation: every file stays under the size limit",
        all(os.path.getsize(os.path.join(os.path.dirname(logp), n)) <= 400 for n in files),
    )
    kept = []
    for n in ("req.log.2", "req.log.1", "req.log"):
        kept += read_text(os.path.join(os.path.dirname(logp), n)).splitlines()
    check(
        "rotation: lines are whole, in order and the newest are kept",
        kept == lines[-len(kept) :] and len(kept) >= 15 and kept[-1] == lines[-1],
    )
    check(
        "rotation: log files are owner-only",
        all((os.stat(os.path.join(os.path.dirname(logp), n)).st_mode & 0o777) == 0o600 for n in files),
    )
    blocker = os.path.join(tmp, "logs", "afile")
    with open(blocker, "w") as f:
        f.write("x")
    check(
        "rotation: a log that cannot be opened falls back to stderr",
        open_request_log(os.path.join(blocker, "req.log")) is None and open_request_log("") is None,
    )
    saved_rl = CFG["request_log"]
    try:
        CFG["request_log"] = None
        check(
            "rotation: one file per site",
            request_log_path("prod").endswith("/dashboard-requests.log")
            and re.search(r"/dashboard-admin-[0-9a-f]{12}-requests\.log$", request_log_path("admin")),
        )
        check(
            "rotation: two site ids never share a log file (r2 F8)",
            request_log_path("a_b") != request_log_path("ab")
            and request_log_path("AB") != request_log_path("ab")
            and request_log_path("a_b") != request_log_path("a.b")
            and request_log_path("a_b") != request_log_path(os.path.basename(request_log_path("a_b"))[10:-13]),
        )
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
        check(
            "rotation: a log file another writer holds is refused; lines go to stderr (r2 F8)",
            open_request_log(lp3) is None,
        )
    finally:
        os.close(other)
    fifo = os.path.join(tmp, "logs3", "pipe.log")
    os.mkfifo(fifo)
    t0 = time.monotonic()
    check(
        "rotation: a FIFO at the log path falls back to stderr at once, never hangs (r3 F15)",
        open_request_log(fifo) is None and time.monotonic() - t0 < 2,
    )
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
    check(
        "rotation: a line written as the file is removed is written again to the new file (r3 F16)",
        lines5 == ["second", "third"],
    )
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
    check(
        "rotation: a writer whose lock file was replaced sends lines to stderr, not the shared file (r4 F20)",
        read_text(lp6).splitlines() == ["before"] and "after" in to_err,
    )
    check(
        "rotation: writer locks live outside the log folder, one per log path (r5, Dash A)",
        not [
            n
            for d in ("logs", "logs2", "logs5", "logs6")
            for n in os.listdir(os.path.join(tmp, d))
            if n.endswith(".lock")
        ]
        and os.path.dirname(request_log_lock_path(lp6)) == REQUEST_LOG_LOCK_DIR
        and request_log_lock_path(lp6) != request_log_lock_path(lp5),
    )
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
    check(
        "rotation: the lock folder is made owner-only, and a linked lock folder is refused to stderr (r5 F22)",
        made_private and open_request_log(os.path.join(tmp, "logs8", "req.log")) is None and not os.listdir(elsewhere),
    )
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
        check(
            "adopter: the sample agent runs and writes an approval, a lesson and activity",
            st == 200
            and st2 == 200
            and rr
            and rr[0]["status"] == "ok"
            and a.approvals()["waiting_count"] == 1
            and a.lessons()["counts"]["proposed"] == 1
            and any(e["kind"] == "agent" for e in a.activity()["events"]),
        )
        q = a.approvals()["waiting"][0]
        st, j = req(
            "POST",
            "/api/ad/approve",
            {"agent": q["agent"], "id": q["id"], "rev": q.get("rev", ""), "decision": "approved"},
        )
        check(
            "adopter: Approve over HTTP records who decided", st == 200 and a.approvals()["decided"][0]["by"] == "local"
        )
        st, j = req("GET", "/api/data/ad_home")
        h = j.get("data") or {}
        check(
            "adopter: Home counts agents, runs, approvals and backups",
            h.get("agents", {}).get("on") == 1
            and h.get("runs_24h", {}).get("total") == 1
            and h.get("approvals", {}).get("waiting") == 0
            and h.get("backup") is None
            and h.get("version") == VERSION,
        )
        st, j = req("POST", "/api/ad/kill", {"active": True})
        st2, j2 = req("POST", "/api/ad/run", {"agent": "hello"})
        req("POST", "/api/ad/kill", {"active": False})
        check(
            "adopter: the kill switch over HTTP stops new runs",
            st == 200 and st2 == 400 and "kill switch" in j2.get("error", ""),
        )
        st, j = req(
            "POST",
            "/api/ad/model",
            {
                "id": "cloud",
                "kind": "openai",
                "url": "https://api.example.test",
                "keyref": "sk-" + secrets.token_hex(10),
            },
        )
        check("adopter: a pasted key is refused over HTTP", st == 400 and "reference" in j.get("error", ""))
        st, j = req("POST", "/api/guardrails/save", {"preset": "high"})
        g = a.read_json(os.path.join(tmp, "guardrails.json"), {}) or {}
        check(
            "adopter: saved guardrails are written where agents read them",
            st == 200 and g.get("preset") == "high" and g.get("effective", {}).get("local_model_only") is True,
        )
        st, j = req("POST", "/api/ad/backup", {})
        check("adopter: a backup is made from Settings", st == 200 and j.get("saved"))
        st, j = req("GET", "/api/data/menu")
        tabs = [t["id"] for g in j["data"]["menu"] for t in g["tabs"]]
        st, j2 = req("GET", "/api/data/ad_help")
        check("adopter: Help carries the agent contract", st == 200 and "CONUCO_KILL" in j2["data"]["contract"])
        st, j2 = req("POST", "/api/ad/onboarding", {"action": "finish"})
        check("adopter: finishing the setup guide over HTTP", st == 200 and a.onboarding()["done"] is True)
        starter = os.path.isfile(
            os.path.join(HERE, "layouts", "starter.json")
        )
        check(
            "adopter: the Prod layout (Home, Workbench, Health, Library) plus Settings, unpicked widgets' tabs hidden",
            not starter
            or [g["id"] for g in j["data"]["menu"]] == ["home", "workbench", "health", "library", "settings"]
            and {
                "backlog",
                "active",
                "done",
                "brain",
                "research",
                "runbook",
                "branding",
                "status",
                "releases",
                "farm",
                "widgets",
            }
            <= set(tabs)
            and not {"upscaler", "console", "infra", "sites", "onboarding", "bridge", "accounts", "setup"} & set(tabs),
        )
        st, j2 = req("POST", "/api/ad/picks", {"picks": {"upscaler": True, "infra": True}})
        st3, j3 = req("GET", "/api/data/menu")
        tabs2 = [t["id"] for g in j3["data"]["menu"] for t in g["tabs"]]
        st4, j4 = req("GET", "/api/widgets")
        needs = {w["id"]: w.get("needs") for w in j4["data"]}
        wl = {w["id"]: w for w in j4["data"]}
        st5, j5 = req("POST", "/api/ad/picks", {"picks": {}})
        check(
            "adopter: the setup guide refreshes with the widget list, and an empty save says so in plain words",
            "ad_picks" in (wl.get("ad-welcome") or {}).get("data", [])
            and st5 == 400
            and "{" not in str(j5.get("error"))
            and "Reload" in str(j5.get("error")),
        )
        check(
            "adopter: picking widgets adds their tabs; a Lab widget ships and says what it needs",
            st == 200
            and not starter
            or st == 200
            and {"upscaler", "infra"} <= set(tabs2)
            and "console" not in tabs2
            and "admin site" in (needs.get("infra-status") or "")
            and "brain-board" in needs
            and "handoffs" in needs,
        )
        st, j2 = req("POST", "/api/ad/upscale", {"prompt": "plan my week"})
        check(
            "adopter: the upscaler asks for a model before it runs",
            st == 400 and "Settings, Models" in j2.get("error", ""),
        )
        st, j2 = req("POST", "/api/ad/work", {"title": "Check the backups", "status": "backlog"})
        st3, j3 = req("GET", "/api/data/cards")
        cid = (j3.get("data") or {}).get("cards", [{}])[0].get("ID", "")
        st4, j4 = req("GET", "/api/card/" + cid)
        check(
            "adopter: a work item lands on Backlog as a card and opens",
            st == 200
            and st3 == 200
            and j3["data"]["cards"][0]["Status"] == "Ready"
            and st4 == 200
            and j4["data"]["props"]["Task"] == "Check the backups",
        )
        st, j2 = req("POST", "/api/ad/work", {"id": j2.get("id"), "status": "done"})
        check("adopter: moving a work item to Done", st == 200 and a.work_view()["lanes"]["done"] == 1)
        st, j2 = req("POST", "/api/bugreport/build", {"note": "test"})
        if BUG_REPO or os.environ.get("CONUCO_BUG_REPO"):
            check(
                "adopter: a bug report offers the GitHub New issue form",
                st == 200
                and j2["data"].get("issue_new", "").startswith("https://github.com/")
                and j2["data"]["issue_new"].endswith("/issues/new"),
            )
        else:
            check(
                "adopter: with no bug repo the report offers no issue link", st == 200 and "issue_new" not in j2["data"]
            )
        st, j2 = req("GET", "/api/data/ad_usage")
        check("adopter: Runs and usage counts the runs", st == 200 and j2["data"]["total"]["runs"] >= 1)
        bad = [
            n
            for n in ("cards", "ad_docs", "ad_runbook", "ad_work", "ad_usage", "branding")
            if not req("GET", "/api/data/" + n)[1].get("ok")
        ]
        check("adopter: the Prod pages brought back answer without the Lab: %s" % (bad or "all"), not bad)
        st, j2 = req("GET", "/api/data/ad_health")
        check(
            "adopter: Health answers over HTTP with the sample agent and the system checks",
            st == 200
            and any(i["kind"] == "agent" for i in j2["data"]["items"])
            and any(i["id"] == "disk" for i in j2["data"]["items"]),
        )
        st, j2 = req("GET", "/api/data/core_intake")
        check(
            "adopter: the customer intake form opens in the adopter edition",
            st == 200 and j2.get("ok") and j2["data"]["customer"],
        )

        check(
            "adopter: the intake asks which AI tools the adopter uses, with any other tool by name",
            "ai_other" in json.dumps(j2["data"]),
        )
        bmod = _bridge()
        check(
            "adopter: the AI bridge assumes no AI app (no send target until the adopter picks one)",
            bmod.NEUTRAL is True and bmod.send_target(bmod.default_config()) is None,
        )
        named = []
        start = {w for pk in _adopter().PICKS if pk[4] for w in pk[3]}
        start |= {w for w in os.listdir(os.path.join(HERE, "widgets")) if w.startswith("ad-")}
        for wid in sorted(start):
            for fn in ("widget.js", "widget.json"):
                fp = os.path.join(HERE, "widgets", wid, fn)

                txt = re.sub(r'"owner": "[^"]*"', "", open(fp, encoding="utf-8").read()) if os.path.isfile(fp) else ""
                if re.search(r"\bClaude\b", txt):
                    named.append(wid + "/" + fn)
        check(
            "adopter: no widget an adopter starts with names an orchestrator AI (%s)" % (", ".join(named) or "none"),
            not named,
        )
        if _edition() == "tester":
            check(
                "adopter: stock quotes stay off unless CONUCO_QUOTES=1",
                CFG["quotes"] is (os.environ.get("CONUCO_QUOTES") == "1"),
            )
        rb = open(os.path.join(HERE, "widgets", "report-bug", "widget.js"), encoding="utf-8").read()
        check(
            "adopter: Report a bug copies exactly the previewed scrubbed report and the issue link carries no report",
            rb.count("[data-f=note]") == 1 and "writeText(text)" in rb and "&body=" not in rb and "&title=" not in rb,
        )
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

    global GATE, LOCAL_CLIENTS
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

        st, j, _, _, _ = req("GET", "/conuco/status.json")
        check(
            "status.json: open on loopback with sign-in on, v1 shape",
            st == 200
            and _apps().valid_status(j) == []
            and set(j) == {"v", "at", "state", "counts", "waiting_on_owner", "last_error"},
        )
        lc_real, LOCAL_CLIENTS = LOCAL_CLIENTS, set()
        try:
            st, j, _, _, _ = req("GET", "/conuco/status.json")
            check("status.json: refused to a client that is not on this machine", st == 403 and "state" not in j)
        finally:
            LOCAL_CLIENTS = lc_real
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
        st, j, _, _, _ = req(
            "POST", "/api/auth/setup", {"name": "boss", "password": pw["boss"]}, extra={"X-Conuco": ""}
        )
        check("auth: setup needs the X-Conuco header (no cross-site form)", st == 403 and store.empty())
        st, j, ck, _, _ = req("POST", "/api/auth/setup", {"name": "Boss", "password": pw["boss"]})
        check(
            "auth: setup makes the owner and signs in",
            st == 200 and j.get("role") == "owner" and ck.startswith("conuco_session="),
        )

        global FRONTDOOR_PORT
        fd_real = FRONTDOOR_PORT
        FRONTDOOR_PORT = 1
        try:
            st, _, _, _, _ = req("GET", "/api/frontdoor/allow?path=/api/data/menu")
            check("auth: the front door allow check refuses a request with no session", st == 401)
            st, _, _, _, _ = req("GET", "/api/frontdoor/allow?path=/api/data/menu", cookie=ck.split(";")[0])
            check("auth: the front door allow check says yes for a signed-in session", st == 204)
        finally:
            FRONTDOOR_PORT = fd_real
        raw = open(store.path).read()
        check(
            "auth: the file holds a salted hash, never the password",
            "correct horse" not in raw
            and "pbkdf2_sha256$" in raw
            and (os.stat(store.path).st_mode & 0o777) == 0o600
            and (os.stat(os.path.dirname(store.path)).st_mode & 0o777) == 0o700,
        )
        st, j, _, _, _ = req("POST", "/api/auth/setup", {"name": "eve", "password": pw["eve"]})
        check("auth: setup is refused once an account exists", st == 409)
        owner = ck
        st, j, _, _, _ = req("GET", "/api/data/menu", cookie=owner)
        check("auth: a signed-in owner reads data", st == 200 and j.get("ok"))
        st, j, _, _, _ = req(
            "POST",
            "/api/auth/accounts",
            {"action": "add", "name": "vic", "password": pw["vic"], "role": "viewer"},
            cookie=owner,
        )
        st2, j2, _, _, _ = req(
            "POST",
            "/api/auth/accounts",
            {"action": "add", "name": "ada", "password": pw["ada"], "role": "admin"},
            cookie=owner,
        )
        check(
            "auth: an owner adds a viewer and an admin", st == 200 and st2 == 200 and len(j2["data"]["accounts"]) == 3
        )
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
        st, j, _, _, _ = req(
            "POST",
            "/api/auth/accounts",
            {"action": "add", "name": "x2", "password": pw["x2"], "role": "owner"},
            cookie=ack,
        )
        check("auth: an admin cannot add accounts", st == 403)
        st, j, _, _, _ = req("POST", "/api/auth/accounts", {"action": "remove", "name": "boss"}, cookie=owner)
        check("auth: an owner cannot remove the account in use", st == 400)
        st, j, _, _, _ = req(
            "POST", "/api/auth/accounts", {"action": "password", "name": "vic", "password": pw["vic2"]}, cookie=owner
        )
        st2, _, _, _, _ = req("GET", "/api/data/menu", cookie=vck)
        check("auth: a password reset signs that account out", st == 200 and st2 == 401)
        fails = [req("POST", "/api/auth/login", {"name": "ada", "password": pw["wrong"] + str(i)})[0] for i in range(5)]
        st, j, _, _, _ = req("POST", "/api/auth/login", {"name": "ada", "password": pw["ada"]})
        check("auth: 5 wrong passwords lock the name for 15 minutes", fails == [401] * 5 and st == 429)
        clock[0] += _auth.LOCK_S + 1
        st, j, _, _, _ = req("POST", "/api/auth/login", {"name": "ada", "password": pw["ada"]})
        check("auth: the lock ends after 15 minutes", st == 200)
        st, j, _, _, _ = req("POST", "/api/auth/login", {"name": "nobody", "password": pw["nobody"]})
        check(
            "auth: an unknown name gets the same answer as a wrong password",
            st == 401 and j.get("error") == "wrong name or password",
        )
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
        check(
            "auth: a password change keeps this session and signs the others out",
            st == 200 and st2 == 401 and st3 == 200 and st4 == 200,
        )
        st, j, c4, _, _ = req("POST", "/api/auth/login", {"name": "boss", "password": pw["boss2"]})
        st, j, _, _, _ = req("POST", "/api/auth/signout-all", {}, cookie=c3)
        st2, _, _, _, _ = req("GET", "/api/data/menu", cookie=c3)
        st3, _, _, _, _ = req("GET", "/api/data/menu", cookie=c4)
        check("auth: sign out everywhere ends every session of the account", st == 200 and st2 == 401 and st3 == 401)
        GATE.single = True
        st, j, c5, _, _ = req("POST", "/api/auth/login", {"name": "boss", "password": pw["boss2"]})
        st, j, _, _, _ = req(
            "POST",
            "/api/auth/accounts",
            {"action": "add", "name": "zed", "password": pw["x2"], "role": "admin"},
            cookie=c5,
        )
        st2, j2, _, _, _ = req("GET", "/api/auth/me", cookie=c5)
        check(
            "auth: the adopter edition keeps one admin account",
            st == 400
            and "one admin" in j.get("error", "")
            and st2 == 200
            and j2["data"]["single"] is True
            and j2["data"]["name"] == "boss",
        )
        GATE.single = False
        check(
            "auth: password hashes verify and reject",
            _auth.verify_password("pw", _auth.hash_password("pw", iterations=1000))
            and not _auth.verify_password("pX", _auth.hash_password("pw", iterations=1000))
            and not _auth.verify_password("pw", "garbage"),
        )
        os.environ["CONUCO_AUTH"] = "0"
        off = _auth.enabled("tester")
        os.environ["CONUCO_AUTH"] = "1"
        on = _auth.enabled("owner")
        os.environ.pop("CONUCO_AUTH")
        check(
            "auth: on for the tester edition, off for the owner's, CONUCO_AUTH decides when set",
            _auth.enabled("tester") and not _auth.enabled("owner") and not off and on,
        )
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
    sample = " ".join(
        [
            "mail a.person@example.org from",
            ip_a,
            "and",
            ip_b,
            "via 127.0.0.1 at /home/%s/x" % word,
            "and /Users/%s/y host" % word,
            host,
            "token=" + pw[:8],
            tok,
            "https://" + userinfo + "git.example.com/r mac",
            mac,
            "password: " + pw,
        ]
    )
    out = _bugreport.scrub(sample, [word])
    check(
        "bug report: scrub removes mail, private addresses, user folders, hosts, tokens and passwords",
        all(x not in out for x in ("a.person@", ip_a, ip_b, word, host, pw[:8], tok[:8], userinfo, mac, pw))
        and "127.0.0.1" in out,
    )
    check(
        "bug report: version check says behind, current or unknown",
        _bugreport.version_check("1.39.0", "1.40.0")["state"] == "behind"
        and _bugreport.version_check("1.40.0", "1.40.0")["state"] == "current"
        and _bugreport.version_check("1.40.0", None)["state"] == "unknown",
    )
    tmp = tempfile.mkdtemp(prefix="conuco-bug-")
    try:
        log = os.path.join(tmp, "err.log")
        with open(log, "w") as f:
            f.write("ok line\nERROR reading /home/%s/data from %s\n" % (word, ip_a))
        b = _bugreport.build(
            {"version": "1.39.0", "edition": "tester", "site": "prod", "commit": "abc"},
            {"menu": "ok", "jobs": "OSError"},
            log,
            "it broke at a.person@example.org",
            "1.40.0",
            known_feeds=("menu", "jobs"),
            known_sites=BUG_KNOWN_SITES,
        )
        txt = _bugreport.as_text(b)
        check(
            "bug report: the bundle carries version, failed feeds and error lines, scrubbed, and is never sent",
            b["version_check"]["state"] == "behind"
            and b["feeds"]["jobs"] == "OSError"
            and len(b["log"]) == 1
            and b["dashboard"]["site"] == "prod"
            and "feed-1" not in b["feeds"]
            and ip_a not in txt
            and "a.person@" not in txt
            and "never" in b["sent"],
        )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    r = bug_report({"note": "test"})
    check("bug report: the route's builder answers with this dashboard's version", r["dashboard"]["version"] == VERSION)


    known = sorted(DATA)[0]
    odd = "mine-" + secrets.token_hex(3)
    old_site, old_feeds = SITE.get("id"), dict(FEED_STATE)
    try:
        FEED_STATE.clear()
        FEED_STATE.update({known: "ok", odd: "OSError"})
        SITE["id"] = "cust-" + secrets.token_hex(3)
        r1 = bug_report({"note": "test"})
        SITE["id"] = "preprod"
        r2 = bug_report({"note": "test"})
    finally:
        SITE["id"] = old_site
        FEED_STATE.clear()
        FEED_STATE.update(old_feeds)
    check(
        "bug report: the route keeps a defined feed name and masks any other, and masks a customer site id",
        known in r1["feeds"]
        and odd not in r1["feeds"]
        and odd not in _bugreport.as_text(r1)
        and r1["feeds"].get("feed-1") == "OSError"
        and r1["dashboard"]["site"] == "[site]"
        and r2["dashboard"]["site"] == "preprod",
    )


def _ships(name):
    pass
    return os.path.isfile(os.path.join(HERE, name))


def dispositions_self_test(check, tmp):
    pass
    root = os.path.join(tmp, "dispo")
    beh, fnd = os.path.join(root, "db", "behavior"), os.path.join(root, "farm", "tools", "behavior_findings")
    for d in (os.path.join(beh, "backtests"), os.path.join(beh, "tuning"), fnd):
        os.makedirs(d)
    p = {"db": os.path.join(root, "db"), "farm": os.path.join(root, "farm")}
    p.update(
        report=os.path.join(beh, "backtests", "LAST.json"),
        log=os.path.join(beh, "dispositions.jsonl"),
        tuning=os.path.join(beh, "tuning"),
        map=os.path.join(fnd, "disposition-map.json"),
    )
    saved = (CFG["db"], CFG["farm"])
    CFG["db"], CFG["farm"] = os.path.join(root, "db"), os.path.join(root, "farm")
    check(
        "dispositions: the feed reads only DataDrive behavior and the tools-repo map",
        _dispo_paths() == {"db": p["db"], "farm": p["farm"]}
        and DISPO_FILES["map"][0] == "farm"
        and all(DISPO_FILES[k][0] == "db" and DISPO_FILES[k][1][0] == "behavior" for k in ("report", "log", "tuning")),
    )
    CFG["db"], CFG["farm"] = saved
    try:
        dispositions_summary(p)
        check("dispositions: no backtest is not available", False)
    except NotAvailable:
        check("dispositions: no backtest is not available", True)
    dmap = {
        "version": 1,
        "labels": list(DISPO_LABELS),
        "map_values": {
            "Open": {"label": None, "why": "open"},
            "Confirmed error": {"label": "Important", "why": "real"},
            "Benign expected": {"label": "False Positive", "why": "expected"},
            "Inconclusive": {"label": "Save for Later", "why": "later"},
        },
    }
    with open(p["map"], "w") as f:
        json.dump(dmap, f)

    def rec(i, old, code="NOT DUE"):
        return {
            "finding_id": "F-%d" % i,
            "created_at": "2026-10-%02dT12:00:00+00:00" % (1 + i % 28),
            "severity": "LOW",
            "entity": {"name": "Bot%d" % (i % 3)},
            "behavior": {"code": code, "text": "<b>row %d</b>" % i},
            "imported": {"disposition": old} if old else {},
        }

    records = [rec(i, "Benign expected") for i in range(7)] + [
        rec(7, "Confirmed error", "DELIVERABLE MISSING"),
        rec(8, "Inconclusive", "CLEAN"),
        rec(9, "Open"),
        rec(10, None),
        rec(11, "Gone value"),
    ]
    use_cases = [
        {"usecase_id": "uc-1", "name": "Missed run", "condition_text": "no start receipt", "entity": {"name": "Bot1"}}
    ]
    with open(p["report"], "w") as f:
        json.dump(
            {
                "ran_at": "2026-11-19T13:28:00+00:00",
                "snapshot": {"window": "2026-10-12 to 2026-11-13"},
                "records": records,
                "use_cases": use_cases,
            },
            f,
        )
    with open(p["log"], "w") as f:
        for e in (
            {
                "at": "2026-11-20T10:00:00+00:00",
                "kind": "finding",
                "target": "F-0",
                "label": "Important",
                "by": "Owner",
                "reason": "real",
            },
            {
                "at": "2026-11-23T10:00:00+00:00",
                "kind": "finding",
                "target": "F-9",
                "label": "Reviewed",
                "by": "Owner",
                "reason": "seen",
            },
            {
                "at": "2026-11-22T10:00:00+00:00",
                "kind": "finding",
                "target": "F-9",
                "label": "False Positive",
                "by": "Owner",
                "reason": "last line wins",
            },
            {
                "at": "2026-11-22T11:00:00+00:00",
                "kind": "use_case",
                "target": "uc-1",
                "label": "Reviewed",
                "by": "Owner",
                "reason": "ok",
            },
            {
                "at": "2026-11-22T12:00:00+00:00",
                "kind": "finding",
                "target": "F-404",
                "label": "Important",
                "by": "Owner",
                "reason": "unknown",
            },
            {
                "at": "2026-11-22T13:00:00+00:00",
                "kind": "finding",
                "target": "F-1",
                "label": "Bogus",
                "by": "Owner",
                "reason": "bad",
            },
        ):
            f.write(json.dumps(e) + "\n")
        f.write("not json\n")
    for name, body in (
        ("tuning-2026-W46.md", "## Proposals\n\n- None this week.\n"),
        ("tuning-2027-W01.md", "# x\n\n## Proposals\n\n- review the detector NOT DUE: 6 of 7.\n"),
        ("tuning-2026-W9.md", "## Proposals\n\n- not a week file\n"),
        ("notes.md", "## Proposals\n\n- other\n"),
    ):
        with open(os.path.join(p["tuning"], name), "w") as f:
            f.write(body)
    s = dispositions_summary(p)
    lab = {k: v["count"] for k, v in s["labels"].items()}
    check(
        "dispositions: imported map plus log, the last log line per target wins (not the newest time), unknown targets ignored: %s"
        % lab,
        lab == {"False Positive": 7, "Important": 2, "Reviewed": 1, "Save for Later": 1},
    )
    check(
        "dispositions: a use case label counts apart from findings",
        s["labels"]["Reviewed"]["use_cases"] == 1 and s["labels"]["Reviewed"]["findings"] == 0,
    )
    check(
        "dispositions: waiting = findings with no label (Open, no value, unmapped value)",
        s["waiting"] == {"count": 2, "open": 0, "no_value": 1},
    )
    check(
        "dispositions: at most five rows per group, newest first",
        len(s["labels"]["False Positive"]["newest"]) == DISPO_TOP
        and s["labels"]["False Positive"]["newest"][0]["id"] == "F-9"
        and all(len(d["newest"]) <= DISPO_TOP for d in s["detectors"])
        and s["detector_count"] == 3,
    )
    check(
        "dispositions: needs a look is Important and Save for Later, the log entry first",
        s["attention"]["count"] == 3
        and s["attention"]["newest"][0]["id"] == "F-0"
        and s["attention"]["newest"][0]["by"] == "Owner",
    )
    check(
        "dispositions: log lines read and refused are counted",
        s["log"] == {"exists": True, "lines": 7, "refused": 2, "targets": 3, "unknown": 1},
    )
    check(
        "dispositions: the newest tuning week is read and only YYYY-Www files count",
        s["tuning"]["file"] == "tuning-2027-W01.md"
        and s["tuning"]["proposals"] == 1
        and s["tuning"]["week"] == "2027-W01",
    )
    check(
        "dispositions: map values carry their finding counts",
        {v["value"]: v["findings"] for v in s["map"]["values"]}.get("Benign expected") == 7 and s["map"]["ok"],
    )
    check(
        "dispositions: text is passed as data (the widget escapes it)",
        any(i["text"] == "<b>row 7</b>" for i in s["attention"]["newest"]),
    )
    with open(p["map"], "w") as f:
        json.dump(dict(dmap, map_values={"Open": {"label": "Closed", "why": "x"}}), f)
    s2 = dispositions_summary(p)
    check(
        "dispositions: a map with a label outside the four is refused and only log labels count",
        not s2["map"]["ok"] and "refused" in s2["map"]["note"] and s2["labels"]["Important"]["count"] == 1,
    )
    with open(p["map"], "w") as f:
        json.dump(dict(dmap, map_values={"Open": {"why": "no label key"}}), f)
    check("dispositions: a map entry with no label key is refused", not dispositions_summary(p)["map"]["ok"])
    os.remove(p["map"])
    check("dispositions: no map is reported, not fatal", not dispositions_summary(p)["map"]["ok"])
    with open(p["map"], "w") as f:
        json.dump(dmap, f)
    os.rename(p["log"], p["log"] + ".kept")
    s3 = dispositions_summary(p)
    check(
        "dispositions: with no log yet the imported Behavior Log labels still count",
        not s3["log"]["exists"]
        and s3["labels"]["False Positive"]["count"] == 7
        and s3["labels"]["Important"]["count"] == 1,
    )
    os.rename(p["log"] + ".kept", p["log"])
    outside = os.path.join(root, "outside")
    os.makedirs(outside)
    with open(os.path.join(outside, "LAST.json"), "w") as f:
        json.dump({"records": []}, f)

    def refused(label):
        try:
            dispositions_summary(p)
            check("dispositions: " + label, False)
        except ValueError:
            check("dispositions: " + label, True)

    os.rename(p["report"], p["report"] + ".real")
    os.symlink(os.path.join(outside, "LAST.json"), p["report"])
    refused("a backtest file that links outside DataDrive behavior is refused")
    os.remove(p["report"])
    os.symlink(p["report"] + ".real", p["report"])
    refused("a backtest file that is a link is refused even inside the folder")
    os.remove(p["report"])
    os.rename(p["report"] + ".real", p["report"])
    bt = os.path.dirname(p["report"])
    os.rename(bt, bt + ".real")
    os.symlink(outside, bt)
    refused("a linked backtests folder is refused (the allowed root does not move)")
    os.remove(bt)
    os.rename(bt + ".real", bt)
    os.rename(p["tuning"], p["tuning"] + ".real")
    os.symlink(p["tuning"] + ".real", p["tuning"])
    refused("a linked tuning folder is refused")
    os.remove(p["tuning"])
    os.rename(p["tuning"] + ".real", p["tuning"])
    check("dispositions: served after the links are gone", dispositions_summary(p)["total"] == len(records))
    with open(p["log"], "ab") as f:
        f.truncate(DISPO_MAX["log"] + 1)
    try:
        dispositions_summary(p)
        check("dispositions: an oversized log is refused", False)
    except ValueError:
        check("dispositions: an oversized log is refused", True)
    w = next((x for x in catalog() if x["id"] == "behavior-dispositions"), None)
    if EDITION != "tester":
        lay = layout("owner")["pages"]
        check(
            "dispositions: widget listed with its feed, above Scores and promotion on Lab and compact on the Health summary",
            w is not None
            and w["data"] == ["dispositions"]
            and [x["widget"] for x in lay["farm"]][:2] == ["behavior-dispositions", "scores-promotion"]
            and any(
                x["widget"] == "behavior-dispositions" and (x.get("opts") or {}).get("compact")
                for x in lay["health-summary"]
            ),
        )
    js = read_text(os.path.join(widgets_dir(), "behavior-dispositions", "widget.js"))
    check(
        "dispositions: the widget never writes (no submit, fetch or form)",
        not re.search(r"\b(submit|fetch|XMLHttpRequest|<form|<button)\b", js) and "dispositions" in DATA,
    )
    lan_ok = LanHandler.lan_route_ok(None, "/api/data/dispositions")
    phone = type("P", (), {"full": lambda self: False})()
    phone_full = type("P", (), {"full": lambda self: True})()
    check(
        "dispositions: not served on the LAN view nor the phone view without sign-in; served to a signed-in phone",
        not lan_ok
        and not MobileHandler.lan_route_ok(phone, "/api/data/dispositions")
        and MobileHandler.lan_route_ok(phone_full, "/api/data/dispositions")
        and "dispositions" not in MOBILE_DATA,
    )


def release_cache_self_test(check):
    pass

    global RELEASE_CACHE_S
    tmp = tempfile.mkdtemp(prefix="relcache-")
    real_repo, real_ttl, calls = CFG["release"], RELEASE_CACHE_S, []

    def fake(cmd, timeout=5):
        calls.append(cmd)
        return 0, "abc1234 2026-12-09T03:53:00-05:00 test\n" if "log" in cmd else (
            "1 2\n" if "rev-list" in cmd else "abc1234\n"
        )

    def bump(path):
        st = os.stat(path)
        os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000_000))

    try:
        g = os.path.join(tmp, ".git")
        os.makedirs(os.path.join(g, "refs", "remotes", "origin"))
        os.makedirs(os.path.join(g, "refs", "heads"))
        with open(os.path.join(g, "HEAD"), "w") as f:
            f.write("ref: refs/heads/prod\n")
        for b in ("dev", "preprod", "prod"):
            with open(os.path.join(g, "refs", "remotes", "origin", b), "w") as f:
                f.write("0" * 40 + "\n")
        with open(os.path.join(g, "packed-refs"), "w") as f:
            f.write("# pack-refs\n")
        CFG["release"] = tmp
        _RELEASE_CACHE["entry"] = None
        a = d_release(fake)
        b = d_release(fake)
        check("release feed: a second request with no ref change runs no git (cached)", len(calls) == 10 and a == b)
        bump(os.path.join(g, "refs", "remotes", "origin", "dev"))
        d_release(fake)
        check("release feed: a moved ref runs git again", len(calls) == 20)
        bump(os.path.join(g, "packed-refs"))
        d_release(fake)
        check("release feed: pack-refs (packed-refs changed) runs git again", len(calls) == 30)
        with open(os.path.join(g, "HEAD"), "w") as f:
            f.write("1" * 40 + "\n")
        d_release(fake)
        check("release feed: a detached HEAD runs git again", len(calls) == 40)
        b["dev"] = "changed by the caller"
        check(
            "release feed: callers get a copy, the cache is not changed",
            d_release(fake)["dev"] != "changed by the caller",
        )
        _rl_tree = {"origin/dev:dashboard": "a" * 40, "origin/preprod:dashboard": "a" * 40}

        def fake_tree(cmd):
            return (0, _rl_tree.get(cmd[-1], "b" * 40) + "\n") if ":dashboard" in cmd[-1] else fake(cmd)

        _RELEASE_CACHE["entry"] = None
        _rl = d_release(fake_tree)
        check(
            "release feed: a lane with the same dashboard folder says so, however many commits differ",
            _rl["preprod_vs_dev"] == {"ahead": 2, "behind": 1, "same_dashboard": True}
            and _rl["prod_vs_preprod"]["same_dashboard"] is False
            and a["preprod_vs_dev"]["same_dashboard"] is False,
        )
        RELEASE_CACHE_S = 0
        d_release(fake)
        check("release feed: the time bound expires the cache", len(calls) == 56)
        RELEASE_CACHE_S = real_ttl
        CFG["release"] = os.path.join(tmp, "no-repo")
        d_release(fake)
        d_release(fake)
        check("release feed: no .git folder means no cache (git runs every time)", len(calls) == 76)
    finally:
        CFG["release"], RELEASE_CACHE_S = real_repo, real_ttl
        _RELEASE_CACHE["entry"] = None
        shutil.rmtree(tmp, ignore_errors=True)


def self_test():
    import http.client

    global \
        SITE, \
        OVERLAY, \
        LOCAL_MODELS, \
        GATE, \
        EDITION, \
        FARM_CARDS_FIXTURE, \
        MOBILE_HOME, \
        MOBILE_GATE, \
        JOURNAL_LOCK, \
        LATEST_URL
    LATEST_URL = ""
    results = []
    left_running = []
    live_journal_lock = JOURNAL_LOCK
    JOURNAL_LOCK = os.path.join(tempfile.mkdtemp(prefix="dash-lock-"), "journal-append.lock")
    FARM_CARDS_FIXTURE = True
    gate_real, GATE = GATE, None
    up_layout = "starter" if EDITION == "tester" else "owner"
    models_real, LOCAL_MODELS = (
        LOCAL_MODELS,
        True,
    )
    feeds_real = dict(DATA)
    DATA.update(_LOCAL_MODEL_FEEDS)
    site_real = SITE
    SITE = _sites().by_id(_sites().load())["dev"]

    def check(name, cond):
        results.append((name, bool(cond)))



    _d = datetime.date(2026, 12, 2)
    _idx = {
        "cards": [
            {"id": "TKT-1", "status": "complete", "last_edited_time": "2026-12-02T15:00:00Z"},
            {"id": "TKT-2", "status": "retired", "last_edited_time": "2026-12-03T03:00:00Z"},
            {"id": "TKT-3", "status": "complete", "last_edited_time": "2026-12-02T04:00:00Z"},
            {"id": "TKT-4", "status": "working", "last_edited_time": "2026-12-02T15:00:00Z"},
        ]
    }
    check("score: cards closed on the ET day", score_closed(_idx, _d) == (2, ["TKT-1", "TKT-2"]))
    check("score: unreadable index is No data", score_closed({"x": 1}, _d) is None)
    _rec = [
        (
            parse_ts("2026-12-02T12:13:00Z"),
            {
                "candidates": [
                    {"path": "_staging/vendor/k-a.md", "outcome": "merged"},
                    {"path": "_staging/system/c-1.md", "outcome": "merged"},
                    {"path": "_staging/vendor/k-b.md", "outcome": "rejected"},
                ]
            },
        ),
        (parse_ts("2026-12-01T12:13:00Z"), {"candidates": [{"path": "_staging/vendor/k-c.md", "outcome": "merged"}]}),
    ]
    check("score: knowledge cards filed counts merged vendor notes of the day", score_filed(_rec, _d) == 1)
    check(
        "score: idle hours sum the models",
        score_idle({"models": {"beta": {"idle_min": 90}, "gamma": {"idle_min": 30}}})[0] == 2.0,
    )
    check("score: a bad idle count is No data", score_idle({"models": {"beta": {"idle_min": "x"}}}) is None)
    check(
        "score: failed jobs from guard status and brain merge",
        score_failed(
            [{"label": "com.conuco.a", "state": "FAILED"}, {"label": "com.conuco.b", "state": "OK"}],
            {"state": "PARKED"},
        )
        == (2, ["a", "brain-merge"]),
    )


    _now = datetime.datetime(2026, 12, 9, 15, 40, tzinfo=datetime.timezone.utc)
    _td = today_digest(
        "\n".join(
            [
                "- Job com.conuco.expected-jobs FAILED at 2026-12-09T08:05:06.7-05:00 (exit 1 after 1 attempts): exit 1; see the job's own log. Owner Claude, fix by 2026-12-09. [event com.conuco.expected-jobs--2026-12-09T07:35:07-05:00]",
                "- Job com.conuco.expected-jobs FAILED at 2026-12-09T05:05:08-05:00 (exit 1 after 1 attempts): exit 1; see the job's own log. Owner Claude, fix by 2026-12-09. [event x]",
                "- Job com.conuco.board-sync PARKED at 2026-12-09T06:39:10-05:00 (exit 124 after unknown attempts): runner wall-clock cap exhausted (840 s). Owner Claude, fix by 2026-12-09. [event y]",
                "- Brain merge PARKED at 2026-12-09T07:17:40-05:00 (exit 3 after 1 attempts): unexpected merge exit 2 without a matching result: /opt/homebrew/bin/python3:",
                "- Job com.conuco.old-job FAILED at 2026-12-07T08:05:06-05:00 (exit 1 after 1 attempts): exit 1; see the job's own log.",
                "- 2026-12-09 01:45 ET card pipeline 0.4.1: 340 card drafts (144 parked; 641 of 1312 points passed span and support checks; 0 failed, 0 unreadable sources) (a, b)",
                "- 2026-12-06 01:45 ET card pipeline 0.4.0: 10 card drafts (1 parked; 5 of 10 points passed span and support checks; 0 failed, 0 unreadable sources)",
                "- Inbox gate held 2 folder(s) with no class home at 2026-12-09 08:13 ET: _staging/x, _staging/y",
                "- \ufffd damaged line at 2026-12-09T09:00:00-05:00",
            ]
        ),
        now=_now,
    )
    _tj = {j["job"]: j for j in _td["jobs"]}
    check(
        "1.45.4 parse_ts: 1, 3, 6 and 9 fractional digits read on Python 3.9",
        parse_ts("2026-12-09T08:05:06.7-05:00")
        == datetime.datetime(2026, 12, 9, 8, 5, 6, 700000, tzinfo=datetime.timezone(datetime.timedelta(hours=-5)))
        and parse_ts("2026-12-09T08:05:06.123Z").microsecond == 123000
        and parse_ts("2026-12-09T08:05:06.123456+00:00").microsecond == 123456
        and parse_ts("2026-12-09T08:05:06.123456789-05:00").microsecond == 123456
        and parse_ts("2026-12-09") is not None
        and parse_ts("nope") is None,
    )
    check(
        "today: failing jobs grouped by job inside 24 h",
        sorted(_tj) == ["board-sync", "brain-merge", "expected-jobs"] and _tj["expected-jobs"]["count"] == 2,
    )
    check(
        "today: plain reasons, no paths or event ids",
        _tj["board-sync"]["reason"] == "ran out of time and was stopped"
        and _tj["expected-jobs"]["reason"] == "stopped with an error (exit 1)"
        and "/" not in _tj["brain-merge"]["reason"]
        and "[event" not in json.dumps(_td)
        and "com.conuco" not in json.dumps(_td),
    )
    check(
        "today: pipeline totals only the window, trend keeps older runs",
        _td["pipeline"]["drafts"] == 340 and _td["pipeline"]["runs"] == 1 and len(_td["pipeline"]["trend"]) == 2,
    )
    check("today: inbox holds counted, damaged lines left out", _td["held"]["count"] == 2 and not _td["other"])
    check(
        "today: empty text is an empty digest",
        today_digest("", now=_now)["jobs"] == [] and today_digest("", now=_now)["pipeline"]["last"] is None,
    )
    _rr = research_roots_model(
        {
            "defense-ai": [
                {"id": "m1", "title": "Paper", "publisher": "RAND", "license_flag": "NONE"},
                {"id": "m2", "title": "P2", "license_flag": "NONE"},
            ],
            "gardening": [{"id": "g1", "title": "G", "license_flag": "UNREVIEWED: link-only until Owner decides"}],
            "brand-new-area": [{"id": "n1", "title": "N"}],
            "hosts": {"not": "a list"},
        },
        {
            "m1": {"versions": [{"fetched_at": "2026-12-08T01:00:00+00:00"}], "last_error": None},
            "n1": {"versions": [], "last_error": "404"},
        },
        {"agent-ops": "# Agent operations practices research pack\n\nBuilt 2026-11-11 by Claude"},
        None,
        "abc123",
        now=_now,
    )
    _ra = {a["id"]: a for a in _rr["areas"]}
    check(
        "roots: shelf, licence hold and not fetched counted per source",
        _rr["totals"] == {"sources": 4, "shelf": 1, "held": 1, "waiting": 2, "errors": 1, "areas": 3, "packs": 1},
    )
    check(
        "roots: an area first filed in the last 14 days is new",
        _ra["defense-ai"]["new"] and not _ra["gardening"]["new"] and _rr["new_areas"] == ["defense-ai"],
    )
    check(
        "roots: an unmapped area lands under Other, never dropped",
        [t["id"] for t in _rr["themes"]] == ["ai", "home", "other"],
    )
    check(
        "roots: pack title and build date read from PACK.md",
        _rr["packs"]
        == [{"id": "agent-ops", "name": "Agent operations practices", "built": "2026-11-11", "new": False}],
    )
    check("roots: the as-of date is the newest filing", _rr["as_of"] == "2026-12-08")
    _al = today_digest(
        "- 10:05 ET local heartbeat ALERT: no output from com.conuco.beta-night at 2026-12-09T09:00:00-05:00, see /Users/x/Library/Logs/a.log [event e1]",
        now=_now,
    )["alerts"]
    check(
        "today: alert text scrubbed of paths, job labels and event ids",
        len(_al) == 1
        and "/" not in _al[0]["text"]
        and "com.conuco" not in _al[0]["text"]
        and "[event" not in _al[0]["text"]
        and "beta night" in _al[0]["text"],
    )
    check(
        "today: a one-segment path is scrubbed, a fraction is kept",
        _td_scrub("see /tmp and ~/x.log, 3/4 done") == "see a file and a file, 3/4 done",
    )
    _ok = _rr_parse_batch(b"a1 blob 2\nhi\nb2 missing\n", ["x", "y"])

    def _refused(buf):
        try:
            _rr_parse_batch(buf, ["x"])
        except NotAvailable:
            return True
        return False

    check(
        "roots: cat-file answers parsed; missing skipped; short or broken refused",
        _ok == {"x": "hi"} and _refused(b"a1 blob 9\nhi\n") and _refused(b"") and _refused(b"a1 tree 2\nhi\n"),
    )

    def _read_refused():
        try:
            _rr_read_mirror(
                "/nonexistent", runner=lambda c, timeout=5: (0, "manifest/a.json\n"), batch=lambda g, sp: (128, b"")
            )
        except NotAvailable:
            return True
        return False

    check("roots: a failed cat-file is refused, not raised", _read_refused())



    here = os.path.dirname(os.path.abspath(__file__))
    sums_path = os.path.join(here, "SHA256SUMS" if _ships("SHA256SUMS") else "SHA256SUMS.txt")
    stale, listed = [], 0
    if os.path.isfile(sums_path):
        for n, line in enumerate(open(sums_path, encoding="utf-8"), 1):
            h, _, name = line.rstrip("\n").partition("  ")
            if not re.fullmatch(r"[0-9a-f]{64}", h) or not name:
                stale.append("line %d malformed" % n)
                continue
            listed += 1
            fp = os.path.join(here, name)
            if not os.path.isfile(fp) or hashlib.sha256(open(fp, "rb").read()).hexdigest() != h:
                stale.append(name)
    check(
        "SHA256SUMS exists, lists files and matches every one (refresh it when a file changes): %s"
        % (", ".join(stale) if stale else ("%d files match" % listed if listed else "missing or empty")),
        listed > 0 and not stale,
    )


    inst_path = os.path.join(here, "install.sh")
    inst = ""
    if os.path.isfile(inst_path):
        with open(inst_path, encoding="utf-8") as f:
            inst = f.read()
    templates = (
        ("dashboard", r'^cat > "\$AGENTS/\$L1\.plist" <<PL\n(.*?)\nPL$'),
        ("feeds", r'^cat > "\$AGENTS/\.\$L4\.plist\.new" <<PL\n(.*?)\nPL$'),
        ("native site", r'^  put_job "com\.conuco\.dashboard-\$S" "\$HEAD\n(.*?</dict></plist>)"$'),
    )
    for job, pattern in templates if _ships("install.sh") else ():
        template = re.search(pattern, inst, re.MULTILINE | re.DOTALL)
        parsed = None
        if template is not None:

            body = re.sub(r"\$\{?[A-Za-z_][A-Za-z0-9_]*\}?", "x", template[1]).replace('\\"', '"')
            if not body.lstrip().startswith("<?xml"):
                body = '<?xml version="1.0" encoding="UTF-8"?>\n' + body
            try:
                parsed = plistlib.loads(body.encode())
            except Exception:
                parsed = None
        check(
            "install.sh: %s plist parses and sets ProcessType Interactive (not throttled)" % job,
            isinstance(parsed, dict) and parsed.get("ProcessType") == "Interactive",
        )


    check(
        "jobs: a KeepAlive service up 5 minutes or more after an exit 1 is ok with a note",
        job_outcome("com.conuco.pos-demo", "1", "58469", True, uptime=lambda p: 75000)
        == ("ok", "running; restarted after exit 1"),
    )
    check(
        "jobs: a KeepAlive service up under 5 minutes (may be crash-looping) stays failed",
        job_outcome("com.conuco.pos-demo", "1", "58469", True, uptime=lambda p: 12)[0] == "failed",
    )
    check(
        "jobs: a KeepAlive service whose uptime cannot be read stays failed",
        job_outcome("com.conuco.pos-demo", "1", "58469", True, uptime=lambda p: None)[0] == "failed",
    )
    check("jobs: ps etime parses for this process", proc_uptime_s(os.getpid()) is not None)
    check(
        "jobs: a KeepAlive service with exit 1 and no pid is failed",
        job_outcome("com.conuco.pos-demo", "1", None, True)[0] == "failed",
    )
    check(
        "jobs: a scheduled job with a pid and exit 1 is still failed",
        job_outcome("com.conuco.card-pipeline", "1", "33894", False)[0] == "failed",
    )
    check(
        "jobs: guardrail-batch exit 1 is below the bar, exit 2 is failed",
        job_outcome("com.conuco.guardrail-batch", "1")[0] == "below_bar"
        and job_outcome("com.conuco.guardrail-batch", "2")[0] == "failed",
    )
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
            f.write(
                "| R-1 | Owner | Owner | OPEN | do a thing | TKT-12 | 11-05 |\n| R-2 | home server | Claude | IN PROGRESS | build | TKT-13 | 11-05 |\n"
            )
        with open(os.path.join(tmp, "board/export/last_run.json"), "w") as f:
            json.dump({"card_count": 2, "exported_at": "2026-11-05T00:10:05Z", "partial": False}, f)
        recent = datetime.datetime.now(datetime.timezone.utc).isoformat()
        for cid, lane, ver in (("TKT-12", "System", "PASS"), ("TKT-13", "Garden", "FAIL")):
            with open(os.path.join(tmp, "board/export/cards/%s.json" % cid), "w") as f:
                json.dump(
                    {
                        "page_id": "40e6805e-df4e-8134-bce1-c5ef0168741" + cid[-1],
                        "properties": {
                            "ID": cid,
                            "Lane": lane,
                            "Verification result": ver,
                            "Updated": recent,
                            "Producer": "Scout",
                            "Task": "t",
                        },
                    },
                    f,
                )

        _ci_nas, _ci_read, _ci_opened = CFG["nas"], read_json, []
        _ci_index = os.path.join(tmp, "board/export/index.json")

        def _ci_put(rows, **kw):
            with open(_ci_index, "w") as f:
                json.dump(dict({"cards": [{"id": i, "last_edited_time": t} for i, t in rows]}, **kw), f)

        def _ci_card(cid, stamp, task):
            with open(os.path.join(tmp, "board/export/cards/%s.json" % cid), "w") as f:
                json.dump({"last_edited_time": stamp, "properties": {"ID": cid, "Task": task}}, f)

        def _ci_note(path):
            _ci_opened.append(os.path.basename(path))
            return _ci_read(path)

        def _ci_tasks():
            del _ci_opened[:]
            return sorted(c["task"] for c in _build_cards())

        try:
            CFG["nas"] = tmp
            globals()["read_json"] = _ci_note
            _ci_card("TKT-71", "t1", "one")
            _ci_card("TKT-72", "t1", "two")
            _ci_card("TKT-73", "t1", "not listed")
            _ci_put([("TKT-71", "t1"), ("TKT-72", "t1"), ("../TKT-73", "t1"), ("TKT-79", "t1")])
            _ci_a = _ci_tasks()
            _ci_b = (_ci_tasks(), list(_ci_opened))
            _ci_put([("TKT-71", "t2"), ("TKT-72", "t1")])
            _ci_c = (_ci_tasks(), list(_ci_opened))
            _ci_card("TKT-71", "t2", "one changed")
            _ci_d = (_ci_tasks(), list(_ci_opened), _ci_tasks(), list(_ci_opened))
            check(
                "cards: the index says which files to open; an unchanged card is not opened again, a changed one is",
                _ci_a == ["one", "two"]
                and _ci_b == (["one", "two"], ["index.json", "TKT-79.json"])
                and _ci_c == (["one", "two"], ["index.json", "TKT-71.json"])
                and _ci_d
                == (["one changed", "two"], ["index.json", "TKT-71.json"], ["one changed", "two"], ["index.json"]),
            )
            CFG["keep"] = os.path.join(tmp, "keep")
            _ci_card("TKT-72", "t3", "two changed")
            _ci_put([("TKT-71", "t2"), ("TKT-72", "t3")])
            _ci_tasks()
            _CARD_ROWS.clear()
            _ci_f = (_ci_tasks(), list(_ci_opened))
            _ci_file = os.path.join(tmp, "keep", "cards.json")
            check(
                "cards: a new start opens no card it already knows, and what is kept is its user's alone",
                _ci_f == (["one changed", "two changed"], ["index.json"])
                and os.stat(_ci_file).st_mode & 0o777 == 0o600,
            )
            with open(_ci_file, "w") as f:
                f.write('{"shape": "old", "rows": {"TKT-71": ["t2", {}]}}')
            _CARD_ROWS.clear()
            check("cards: a kept list of another shape is not used", _ci_tasks() == ["one changed", "two changed"])
            CFG["keep"] = ""
            _ci_put([("TKT-71", "t2")], partial=True)
            _ci_env = os.environ.get("CONUCO_CONTAINER")
            os.environ["CONUCO_CONTAINER"] = "1"
            try:
                _ci_e = _ci_tasks()
            finally:
                if _ci_env is None:
                    os.environ.pop("CONUCO_CONTAINER")
                else:
                    os.environ["CONUCO_CONTAINER"] = _ci_env
            check(
                "cards: in a container a half-written index keeps the last list, with no walk",
                _ci_e == ["one changed", "two changed"],
            )
            _CARD_ROWS["TKT-71"][2] = _CARD_ROWS["TKT-72"][2] = 0
            _ci_put([("TKT-71", "t2"), ("TKT-72", "t3")])
            _ci_time, _ci_seen = time.time, []
            try:
                for _day in range(KEEP_CHECK_DAYS):
                    time.time = lambda _d=_day: (30000 + _d) * 86400.0
                    for _ in range(2):
                        _ci_tasks()
                        _ci_seen += _ci_opened[1:]
            finally:
                time.time = _ci_time
            check(
                "cards: a card whose stamp never moves is still read again, once in the period",
                sorted(_ci_seen) == ["TKT-71.json", "TKT-72.json"],
            )
            _CARD_ROWS.clear()
            _ci_put([("TKT-71", "t2")], partial=True)
            os.environ["CONUCO_CONTAINER"] = "1"
            try:
                _ci_g = _ci_tasks()
            except NotAvailable:
                _ci_g = "not available"
            finally:
                if _ci_env is None:
                    os.environ.pop("CONUCO_CONTAINER")
                else:
                    os.environ["CONUCO_CONTAINER"] = _ci_env
            check("cards: a container that knows no card yet says so and does not walk", _ci_g == "not available")
        finally:
            globals()["read_json"] = _ci_read
            CFG["nas"], CFG["keep"] = _ci_nas, ""
            _CARD_ROWS.clear()
            os.unlink(_ci_index)
            for _cid in ("TKT-71", "TKT-72", "TKT-73"):
                os.unlink(os.path.join(tmp, "board/export/cards/%s.json" % _cid))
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
        check(
            "launcher probe: a closed port is not reachable, and says why in plain words (1.65.0)",
            launch_probe(pb + "/")[0] == "red" and "nothing is listening" in launch_probe(pb + "/")[1],
        )
        check(
            "launcher: every probed app is a url tile and every app path is an app tile",
            all(LAUNCH[k][0] == "url" for k in PROBE) and all(LAUNCH[k][0] == "app" for k in APP_PATH),
        )
        check("launcher: keycloak and tailscale are listed", "keycloak" in LAUNCH and "tailscale" in LAUNCH)
        nq = parse_queue(SAMPLE_QUEUE_NEW)
        nd = {i["id"]: i for i in nq}
        check("new format: one item per number", [i["id"] for i in nq] == ["A4", "A5", "A6", "A7"])
        check("new format: State line waits on Owner", nd["A4"]["needs_owner"] and nd["A4"]["notes"] == 1)
        check(
            "new format: first title kept, newest ask appended",
            nd["A4"]["title"] == "New format ask for TKT-14 | WAITING ON OWNER (A4-N1).",
        )
        f1 = parse_queue("## A8 (2026-11-10) Old ask\n- State: CLOSED. Previously WAITING ON OWNER.\n")
        check("review F1: a closed State that mentions waiting does not wait", not f1[0]["needs_owner"])
        f1b = parse_queue("## A8 (2026-11-10) Ask\n- State: A8-N2: WAITING ON OWNER (pick one).\n")
        check("review F1: a note-id prefix before the waiting token still waits", f1b[0]["needs_owner"])
        f2 = parse_queue(
            "## A9 (2026-11-10) Ask\n- State: WAITING ON OWNER (x).\n\n## A9 NOTE (2026-11-11) CLOSED follow-up\ntext\n"
        )
        check("review F2: a NOTE with no State line does not change the answer", f2[0]["needs_owner"])
        f3 = parse_queue(
            "## A10 (2026-11-10) Ask\n- State: WAITING ON OWNER (x).\n\n## A10 NOTE (2026-11-11) More\n- State: WAITING ON OWNER (y).\n"
            '- 2026-11-11 09:00 ET Owner words (home server dashboard, APPROVE): "ok"\n' + "pad " * 1200 + "\n"
        )
        check("review F3: a decision line survives a long newest section", bool(DASH_RE.findall(f3[0]["_dash_src"])))
        check("new format: APPROVED header does not wait", not nd["A5"]["needs_owner"])
        check("new format: a later note closes the ask", not nd["A6"]["needs_owner"])
        check("new format: OPEN state with work left does not wait", not nd["A7"]["needs_owner"])
        ins = insert_in_section(SAMPLE_QUEUE_NEW, "A4", "- X")
        check(
            "new format: decision lands in the newest section",
            ins.split("## A4 NOTE")[1].split("## A6 NOTE")[0].rstrip().endswith("- X"),
        )
        items = {i["id"]: i for i in d_queue()}
        check("queue parses 3 items", len(items) == 3)
        check("A2 needs Owner", items["A2"]["needs_owner"])
        check("A1 and A3 do not", not items["A1"]["needs_owner"] and not items["A3"]["needs_owner"])
        check("A2 card and sha", items["A2"]["cards"] == ["TKT-12"] and items["A2"]["sha256"] == "ab" * 32)
        check("register rows", len(d_register()) == 2)


        load_cards()
        with _CACHE_LOCK:
            fresh = _CACHE["cards"]
            _CACHE["cards"] = (fresh[0] - 600, fresh[1])
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
                with _CARDS_BUILD:
                    fut = ex.submit(load_cards)
                    try:
                        served_stale = fut.result(timeout=2) is fresh[1]
                    except concurrent.futures.TimeoutError:
                        served_stale = False
            check("cards: a stale answer is served at once while a rebuild holds the build lock", served_stale)

            global _build_cards
            real_build, gate = _build_cards, threading.Event()

            def slow_build():
                gate.wait(5)
                return real_build()

            _build_cards = slow_build
            try:
                with _CACHE_LOCK:
                    _CACHE["cards"] = (fresh[0] - 600, fresh[1])
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
                    fut = ex.submit(load_cards)
                    try:
                        not_waited = fut.result(timeout=2) is fresh[1]
                    except concurrent.futures.TimeoutError:
                        not_waited = False
                check(
                    "1.46.3 cards: a stale list is served at once and rebuilt in the background",
                    not_waited and _CARDS_BUILD.locked(),
                )
                gate.set()


                end = time.monotonic() + 10
                while _CARDS_BUILD.locked() and time.monotonic() < end:
                    time.sleep(0.02)
                with _CACHE_LOCK:
                    refreshed = _CACHE["cards"][0] > fresh[0] - 600
                check(
                    "1.46.3 cards: the background rebuild stores a fresh list and frees the build lock",
                    refreshed and not _CARDS_BUILD.locked(),
                )
            finally:
                gate.set()
                _build_cards = real_build
            with _CACHE_LOCK:
                _CACHE["cards"] = (fresh[0] - 7200, fresh[1])
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
                with _CARDS_BUILD:
                    fut = ex.submit(load_cards)
                    try:
                        fut.result(timeout=2)
                        too_old = False
                    except NotAvailable:
                        too_old = True
                    except concurrent.futures.TimeoutError:
                        too_old = False
            check("cards: an answer over 30 minutes old is not served while a rebuild runs (not available)", too_old)
        finally:
            with _CACHE_LOCK:
                _CACHE["cards"] = fresh
        lanes = {r["lane"]: r for r in d_lanes()}
        check("lane System 100", lanes["System"]["score"] == 100 and lanes["Garden"]["score"] == 0)
        check(
            "tree awake Scout",
            any(b["name"] == "Scout" and b["awake"] for br in d_tree()["branches"] for b in br["bots"]),
        )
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
        check(
            "journal row shape",
            rec["id"] == "TKT-12"
            and rec["field"] == "Handoff"
            and rec["op"] == "append"
            and all(isinstance(rec[k], str) for k in ("id", "page_id", "field", "op", "value", "author", "at")),
        )
        check("journal newline", read_text(os.path.join(tmp, "journal/writes.jsonl")).endswith("\n"))

        jl = os.path.join(tmp, "journal-append.lock")
        jp = os.path.join(tmp, "journal/writes.jsonl")
        held = os.open(jl, os.O_RDWR | os.O_CREAT, 0o600)
        fcntl.flock(held, fcntl.LOCK_EX)
        try:
            before_j = read_text(jp)
            busy_ok = journal_append_locked(jp, b'{"x": 1}\n', lock_path=jl, wait_s=0.3)
            same_j = read_text(jp) == before_j
        finally:
            os.close(held)
        free_ok = journal_append_locked(jp, b'{"x": 2}\n', lock_path=jl, wait_s=0.3)
        check(
            "journal lock: busy writes nothing, free appends the whole line",
            busy_ok is False and same_j and free_ok and read_text(jp).endswith('{"x": 2}\n'),
        )

        real_write, calls = os.write, []

        def short_then_fail(fd, data):
            calls.append(1)
            if len(calls) == 1:
                return real_write(fd, bytes(data[:3]))
            raise OSError(errno.EIO, "injected")

        before_j = read_text(jp)
        os.write = short_then_fail
        try:
            try:
                journal_append_locked(jp, b'{"x": 3}\n', lock_path=jl, wait_s=0.3)
                cut_ok = False
            except OSError:
                cut_ok = read_text(jp) == before_j
        finally:
            os.write = real_write
        check("journal lock: a write that fails midway leaves no partial line", cut_ok)
        journal_keep_pending(b'{"x": 4}\n', jp, lock_path=jl)
        journal_keep_pending(b'{"x": 2}\n', jp, lock_path=jl)
        left = journal_flush_pending(jp, lock_path=jl, wait_s=0.3)
        with open(os.path.join(journal_pending_dir(jl, jp), "0" * 64 + ".jsonl"), "wb") as f_bad:
            f_bad.write(b'{"x": 5')
        bad_left = journal_flush_pending(jp, lock_path=jl, wait_s=0.3)
        check(
            "journal lock: a kept file that is not a whole line is left and counted, never dropped",
            bad_left == 1 and os.path.exists(os.path.join(journal_pending_dir(jl, jp), "0" * 64 + ".jsonl")),
        )
        os.remove(os.path.join(journal_pending_dir(jl, jp), "0" * 64 + ".jsonl"))
        with open(jp, "ab") as f_torn:
            f_torn.write(b'{"torn"')
        try:
            journal_append_locked(jp, b'{"x": 6}\n', lock_path=jl, wait_s=0.3)
            torn_ok = False
        except OSError:
            torn_ok = read_text(jp).endswith('{"torn"')
        journal_keep_pending(b'{"torn"\n', jp, lock_path=jl)
        torn_left = journal_flush_pending(jp, lock_path=jl, wait_s=0.3)
        check(
            "journal lock: a torn tail neither takes nor drops a kept line",
            torn_left == 1 and len(os.listdir(journal_pending_dir(jl, jp))) == 1,
        )
        for n_left in os.listdir(journal_pending_dir(jl, jp)):
            os.remove(os.path.join(journal_pending_dir(jl, jp), n_left))
        with open(jp, "rb+") as f_heal:
            f_heal.truncate(len(read_text(jp).encode()) - len(b'{"torn"'))
        check("journal lock: a journal that ends mid-line is refused, nothing appended", torn_ok)
        check(
            "journal lock: kept lines are written once and removed",
            left == 0
            and read_text(jp).count('{"x": 2}') == 1
            and read_text(jp).endswith('{"x": 4}\n')
            and not os.listdir(journal_pending_dir(jl, jp)),
        )
        with open(jp, "w") as f_restore:
            f_restore.write(before_j)
        check("A2 decided", d_queue()[1]["dashboard"]["decision"] == "approve")
        check("brief excludes decided", d_brief()["needs_owner_count"] == 0)
        _wt = (d_queue, d_register, d_jobs, load_cards)
        try:
            _job = {"pid": None, "held": True, "loaded": False, "outcome": "ok", "outcome_note": "", "next_run": None}
            globals().update(
                d_queue=lambda: [],
                d_register=lambda: [
                    {"id": "R-1", "item": "open", "status": "OPEN", "machine": "Owner", "owner": "Owner"},
                    {"id": "R-2", "item": "going", "status": "IN PROGRESS", "machine": "Owner", "owner": "Owner"},
                    {"id": "R-3", "item": "shut", "status": "DONE 12-01", "machine": "Owner", "owner": "Owner"},
                    {"id": "R-4", "item": "mini", "status": "ACTIVE", "machine": "home server", "owner": "Conuco maintainers"},
                ],
                load_cards=lambda *a, **k: [
                    {"id": "TKT-1", "task": "mine", "next_owner": "Owner", "status": "ready", "updated": "2026-12-25"},
                    {"id": "TKT-2", "task": "done", "next_owner": "Owner", "status": "retired", "updated": "2026-12-25"},
                ],
                d_jobs=lambda: [dict(_job, label="com.conuco.h%d" % n) for n in range(58)],
            )
            _wd, _wb = d_decisions(), d_brief()
            _wy = [x["ref"]["id"] for x in _wd if x["needs_owner"]]
            check(
                "waiting on you: Home's number and the page behind it hold the same items, each once",
                _wy == ["R-1", "R-2", "TKT-1"]
                and len(_wy) == _wb["needs_owner_count"] + _wb["owner_tasks_count"] + _wb["owner_cards_count"],
            )
            check(
                "held jobs are all in the feed and counted, none cut off",
                sum(1 for x in _wd if x["state"] == "grey") == 58
                and _wb["jobs_held"] == 58
                and _wb["jobs_total"] == 58,
            )
        finally:
            globals().update(zip(("d_queue", "d_register", "d_jobs", "load_cards"), _wt))
        _hs = (hw_probe_all, d_shares)
        try:
            _hn = [d for d in hw_load()["devices"] if d.get("icon") == "nas"]
            if _hn:
                _said = []
                globals().update(
                    hw_probe_all=lambda devs: [
                        {"id": d["id"], "reachable": False, "ip": "192.0.2.1", "open_ports": {}} for d in devs
                    ]
                )
                for _st in ("green", "red"):
                    globals().update(d_shares=lambda _st=_st: {"shares": [{"state": "green"}, {"state": _st}]})
                    _CACHE.pop("hw_status:" + _hn[0]["id"], None)
                    _said.append(hw_status(_hn[0]["id"])[0]["shares_ok"])
                check("storage box: up when its shares read well, not when one does not", _said == [True, False])
                _CACHE.pop("hw_status:" + _hn[0]["id"], None)
        finally:
            globals().update(zip(("hw_probe_all", "d_shares"), _hs))
        _fs_jobs, _fs_nas, _fs_q, _fs_r = d_jobs, CFG["nas"], d_queue, d_register
        try:
            globals().update(d_jobs=lambda: [], d_queue=lambda: [], d_register=lambda: [])
            CFG["nas"] = os.path.join(tmp, "fs-nas")
            _CACHE.pop("jobs_shared", None)
            _fs_a = d_brief()
            os.makedirs(os.path.join(tmp, "fs-nas", "status", "jobs"))
            for _fs_n, _fs_s in (("one", "FAILED"), ("two", "OK")):
                with open(os.path.join(tmp, "fs-nas", "status", "jobs", "com.conuco.%s.json" % _fs_n), "w") as f:
                    json.dump({"label": "com.conuco." + _fs_n, "state": _fs_s}, f)
            _CACHE.pop("jobs_shared", None)
            _fs_b = d_brief()
            globals().update(
                d_jobs=lambda: [
                    {"label": "com.conuco." + x, "loaded": True, "outcome": o, "outcome_note": ""}
                    for x, o in (("one", "below_bar"), ("two", "failed"), ("three", "failed"), ("four", "below_bar"))
                ]
            )
            _fs_c = d_brief()
            _fs_s = {}
            score_tiles(lambda t, fn: (fn(t), _fs_s.update({t["id"]: t})) if t["id"] == "score-failed" else None)
        finally:
            CFG["nas"] = _fs_nas
            globals().update(d_jobs=_fs_jobs, d_queue=_fs_q, d_register=_fs_r)
            _CACHE.pop("jobs_shared", None)
        check(
            "brief: where the machine and the jobs' status files disagree, both tiles count the files, and a job without a file is listed apart",
            (_fs_c["failed_jobs"], _fs_c["failed_from"], _fs_c["failed_unreported"])
            == (["com.conuco.one"], "status files", ["com.conuco.three"])
            and [j["label"] for j in _fs_c["below_bar_jobs"]] == ["com.conuco.four"]
            and _fs_s["score-failed"]["value"] == len(_fs_c["failed_jobs"]) == 1,
        )
        check(
            "brief: a site that sees no job takes the failed ones from their status files, and says so",
            (_fs_a["failed_jobs"], _fs_a["failed_from"]) == ([], None)
            and (_fs_b["failed_jobs"], _fs_b["failed_from"]) == (["com.conuco.one"], "status files"),
        )
        with open(os.path.join(tmp, "board/approvals/QUEUE.md"), "a") as f:
            f.write(
                '\n- (A2) 2099-01-01 00:00 ET Owner words (home server dashboard, HOLD): "Hold A2" Parked, stays visible.\n'
            )
        dq = {i["id"]: i for i in d_queue()}
        check(
            "appended line credited to its item",
            dq["A2"]["dashboard"]["decision"] == "hold" and dq["A3"]["dashboard"] is None,
        )
        check("no em dash in line", "\u2014" not in r["queue_line"])
        check("cards board names", d_cards()["cards"][0].get("Verification result") in ("PASS", "FAIL"))
        check("roster bots", len(d_roster()["bots"]) >= 20)
        try:
            d_usage()
            check("usage missing is NotAvailable", False)
        except NotAvailable:
            check("usage missing is NotAvailable", True)

        rb_tmp = os.path.join(tmp, "rb")
        os.makedirs(rb_tmp, exist_ok=True)
        check(
            "review budget: no tool is not_installed",
            _review_budget_read(os.path.join(rb_tmp, "none.py"))["state"] == "not_installed",
        )
        rb_ok = os.path.join(rb_tmp, "ok.py")
        with open(rb_ok, "w") as f:
            f.write(
                'import json\nprint(json.dumps({"reviewers": [{"reviewer": "muse", "cap": 60, "used": 3}], "uses_24h": 3}))\n'
            )
        rb = _review_budget_read(rb_ok)
        check("review budget: status read", rb["state"] == "ok" and rb["reviewers"][0]["reviewer"] == "muse")
        rb_bad = os.path.join(rb_tmp, "bad.py")
        with open(rb_bad, "w") as f:
            f.write('import sys\nsys.stderr.write("boom")\nsys.exit(1)\n')
        check(
            "review budget: failing tool is an error",
            _review_budget_read(rb_bad) == {"state": "error", "error": "boom"},
        )
        with open(rb_bad, "w") as f:
            f.write('print("not json")\n')
        check("review budget: bad output is an error", _review_budget_read(rb_bad)["state"] == "error")
        with open(rb_bad, "w") as f:
            f.write('print("[1, 2]")\n')
        check("review budget: JSON without reviewers is an error", _review_budget_read(rb_bad)["state"] == "error")
        with open(rb_bad, "w") as f:
            f.write("import sys\nsys.exit(4)\n")
        check(
            "review budget: silent failure names its exit",
            _review_budget_read(rb_bad) == {"state": "error", "error": "exit 4"},
        )
        _CACHE.pop("review_budget", None)
        rb_keep = globals()["REVIEW_BUDGET_TOOL"]
        try:
            globals()["REVIEW_BUDGET_TOOL"] = rb_ok
            check("review budget: data key wired", DATA["review_budget"]()["state"] == "ok")
        finally:
            globals()["REVIEW_BUDGET_TOOL"] = rb_keep
            _CACHE.pop("review_budget", None)

        _CACHE.pop("status", None)
        st = {t["id"]: t for t in status_tiles()}
        check(
            "status: missing heartbeat is No data and red",
            st["heartbeat"]["state"] == "nodata" and st["heartbeat"]["colour"] == "red",
        )
        check(
            "status: missing usage roll-up is No data",
            st["usage"]["state"] == "nodata" and st["usage"]["value"] is None,
        )
        check(
            "status: no tile is green unless live",
            all(t["colour"] != "green" or t["state"] == "live" for t in st.values()),
        )
        os.makedirs(os.path.join(tmp, "db"), exist_ok=True)
        old_at = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=16)).isoformat()
        with open(os.path.join(tmp, "db", "health.json"), "w") as f:
            json.dump({"checked_at": old_at, "state": "OK", "probes": [{"probe": "x", "state": "OK"}]}, f)
        with open(os.path.join(tmp, "db", "heartbeat.json"), "w") as f:
            json.dump({"written_at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "failed": []}, f)
        os.makedirs(os.path.join(tmp, "usage"), exist_ok=True)
        with open(os.path.join(tmp, "usage", "rollup.json"), "w") as f:
            json.dump(
                {
                    "written_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    "state": "error",
                    "error": "boom",
                    "weekly": [],
                },
                f,
            )
        st = {t["id"]: t for t in status_tiles()}
        check(
            "status: health older than 15 minutes is Stale, not green",
            st["pipes"]["state"] == "stale" and st["pipes"]["colour"] == "neutral",
        )
        check(
            "status: fresh heartbeat with no failed feeds is live green",
            st["heartbeat"]["state"] == "live" and st["heartbeat"]["colour"] == "green",
        )
        check("status: usage error record is No data", st["usage"]["state"] == "nodata")
        check(
            "status: every tile carries id, unit, link and a state",
            all(
                t["unit"] and t["link"].startswith("#") and t["state"] in ("live", "stale", "nodata")
                for t in st.values()
            ),
        )
        check(
            "status: live tiles carry their data time and age",
            all(t["data_at"] and t["age_s"] is not None for t in st.values() if t["state"] == "live"),
        )
        os.makedirs(os.path.join(tmp, "status"), exist_ok=True)
        lq_path, oll_was, oll_seen = os.path.join(tmp, "status", "local-queue-heartbeat.json"), CFG["ollama"], []

        def behique_tile():
            _CACHE.pop("launcher", None)
            return {a["id"]: a for a in d_launcher()}["alpha"]["state"]

        oll_tiles = []
        CFG["ollama"] = "http://127.0.0.1:9"
        for back, extra in (
            (59, {}),
            (61, {}),
            (-10, {}),
            (None, None),
            (1, {"alpha": {"last_output_at": "x"}, "odd": 3}),
        ):
            at = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=back or 0)).isoformat()
            with open(lq_path, "w") as f:
                f.write(
                    "{not json"
                    if back is None
                    else json.dumps(
                        {"models": dict({"beta": {"last_output_at": at}, "gamma": {"last_output_at": None}}, **extra)}
                    )
                )
            oll_seen.append(d_ollama())
            oll_tiles.append(behique_tile())
        with open(lq_path, "w") as f:
            json.dump(
                {"models": {"alpha": {"last_output_at": datetime.datetime.now(datetime.timezone.utc).isoformat()}}}, f
            )
        oll_tiles.append(behique_tile())
        CFG["ollama"] = oll_was
        os.remove(lq_path)
        _CACHE.pop("launcher", None)
        check(
            "local models: with Ollama off, a model that answered in the last hour is in use; an old, future or broken time proves nothing",
            [(o["up"], o["loaded"]) for o in oll_seen] == [(True, ["beta"])] + [(False, [])] * 3 + [(True, ["beta"])],
        )
        check(
            "local models: Beta's answers never turn the Alpha tile green; Alpha's own answer does",
            oll_tiles == ["red"] * 5 + ["green"],
        )
        lq_states = []
        for body in (
            "{not json",
            json.dumps({"at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "models": None}),
            json.dumps(
                {
                    "at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    "models": {"beta": {"done_60m": None, "failed_60m": 0}},
                }
            ),
        ):
            with open(lq_path, "w") as f:
                f.write(body)
            lq_states.append({t["id"]: t for t in status_tiles()}["localq"])
        os.remove(lq_path)
        check(
            "status: a malformed local queue heartbeat is No data through status_tiles, and the page still builds",
            all(t["state"] == "nodata" and t["colour"] == "red" and t["value"] is None for t in lq_states),
        )
        old = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=46)
        with open(lq_path, "w") as f:
            json.dump(
                {
                    "at": old.isoformat(),
                    "next_due_at": (old + datetime.timedelta(minutes=30)).isoformat(),
                    "models": {"beta": {"done_60m": 1, "failed_60m": 0}},
                },
                f,
            )
        lq_old = {t["id"]: t for t in status_tiles()}["localq"]
        os.remove(lq_path)
        lq_none = {t["id"]: t for t in status_tiles()}["localq"]
        check(
            "status: a missed or missing local queue heartbeat is red, on the Home strip too",
            (lq_old["state"], lq_old["colour"], lq_none["state"], lq_none["colour"])
            == ("stale", "red", "nodata", "red")
            and strip_state_of(lq_old) == strip_state_of(lq_none) == "red",
        )
        check("status: data name served", "status" in DATA)
        try:
            d_brain_activity()
            check("brain activity missing is NotAvailable", False)
        except NotAvailable:
            check("brain activity missing is NotAvailable", True)
        _CACHE.pop("brain_board", None)
        bb = d_brain_board()
        check(
            "brain board answers every block",
            all(k in bb for k in ("layers", "guardrail", "lessons", "critic", "today", "gaps")),
        )
        check(
            "brain board marks project memory No data",
            any(l.get("id") == "memory" and l.get("state") == "nodata" for l in bb.get("layers") or []),
        )
        check(
            "brain board layer without a reading is No data",
            all(l.get("state") == "nodata" or l.get("at") for l in bb.get("layers") or []),
        )
        _bix = os.path.join(
            tempfile.mkdtemp(prefix="bix-"), "index.sqlite"
        )
        try:
            behique_index_state(_bix)
            _bix_missing = False
        except NotAvailable:
            _bix_missing = not os.path.exists(_bix)
        check("alpha index: a missing index raises and creates no file", _bix_missing)
        _bdb = sqlite3.connect(_bix)
        _bdb.executescript(
            "CREATE TABLE files (path TEXT, chunks INTEGER); CREATE TABLE meta (k TEXT, v TEXT);"
            "INSERT INTO files VALUES ('a', 3), ('b', 4);"
        )
        _bdb.commit()
        check("alpha index: never fully built has no time", behique_index_state(_bix) == (7, None))
        _bdb.execute("INSERT INTO meta VALUES ('built_at', '2026-12-08T05:15:13-0500')")
        _bdb.commit()
        _bdb.close()
        check("alpha index: chunks and build time", behique_index_state(_bix) == (7, "2026-12-08T05:15:13-05:00"))
        shutil.rmtree(os.path.dirname(_bix), ignore_errors=True)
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
        check(
            "brain board keeps its answer for 5 minutes",
            _CACHE.get("brain_board") and time.time() - _CACHE["brain_board"][0] < 300,
        )

        _cw_runs = []

        def _cw_slow():
            _cw_runs.append(1)
            time.sleep(0.5)
            return {"n": len(_cw_runs)}

        _CACHE["cw-test"] = (time.time() - 400, {"n": 0})
        _t0 = time.time()
        _cw_answers = [cached_warm("cw-test", 300, _cw_slow) for _ in range(4)]
        check(
            "warm cache: a stale answer comes back at once",
            time.time() - _t0 < 0.2 and all(a == {"n": 0} for a in _cw_answers),
        )
        time.sleep(0.8)
        check(
            "warm cache: one background rebuild for four callers",
            len(_cw_runs) == 1 and _CACHE["cw-test"][1] == {"n": 1},
        )
        check(
            "warm cache: a fresh answer is served without a rebuild",
            cached_warm("cw-test", 300, _cw_slow) == {"n": 1} and len(_cw_runs) == 1,
        )
        _CACHE["cw-test"] = (time.time() - 4000, {"n": 0})
        _t0 = time.time()
        check(
            "warm cache: an answer past stale is served at once while it is rebuilt (1.40.3)",
            cached_warm("cw-test", 300, _cw_slow) == {"n": 0} and time.time() - _t0 < 0.2,
        )
        time.sleep(0.8)
        check(
            "warm cache: the past-stale rebuild lands",
            _CACHE["cw-test"][1] == {"n": 2} and not _warm_lock("cw-test").locked(),
        )
        _cw_fail_runs = []

        def _cw_fail():
            _cw_fail_runs.append(1)
            raise OSError("share gone")

        _CACHE["cw-test"] = (time.time() - 400, {"n": 7})
        check("warm cache: a failed rebuild keeps the last answer", cached_warm("cw-test", 300, _cw_fail) == {"n": 7})
        time.sleep(0.2)
        check(
            "warm cache: the failed rebuild ran once and the lock is free",
            len(_cw_fail_runs) == 1 and not _warm_lock("cw-test").locked(),
        )

        _stuck = _warm_lock("cw-test")
        _stuck.acquire()
        try:
            _CACHE["cw-test"] = (time.time() - 4000, {"n": 9})
            _t0 = time.time()
            check(
                "warm cache: a stuck build gives the last answer after the wait, however old",
                cached_warm("cw-test", 300, _cw_slow, wait=0.3) == {"n": 9} and time.time() - _t0 < 2,
            )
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
        check(
            "warm cache: a refresh thread that cannot start frees the lock",
            _cw_nt == {"n": 5} and not _warm_lock("cw-test").locked(),
        )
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
        check(
            "warm cache: cold callers get 'not available' within their budget, not a hang",
            _cold_out == ["na"] * 4 and time.time() - _t0 < 1.5,
        )
        check("warm cache: four cold callers start one build", len(_cold_runs) == 1)
        _cold_go.set()
        time.sleep(0.2)
        check(
            "warm cache: the cold build lands for the next caller",
            cached_warm("cw-cold", 300, _cw_cold, wait=0.3) == {"ok": True, "n": 1},
        )
        _CACHE["cw-cold"] = (time.time() - 400, {"ok": True, "n": 1})
        cached_warm("cw-cold", 300, lambda: {"ok": False, "error": "share gone"})
        time.sleep(0.2)
        check(
            "warm cache: a failed rebuild ({ok: false}) keeps the last good answer",
            _CACHE["cw-cold"][1] == {"ok": True, "n": 1} and _WARM_ERR.get("cw-cold", (0, {}))[1].get("ok") is False,
        )
        _CACHE.pop("cw-cold", None)
        check(
            "warm cache: a cold failure is returned, not cached",
            cached_warm("cw-cold", 300, lambda: {"ok": False, "error": "share gone"}, wait=1)
            == {"ok": False, "error": "share gone"}
            and "cw-cold" not in _CACHE,
        )
        _CACHE.pop("cw-cold", None)
        _WARM_ERR.pop("cw-cold", None)
        _WARM_FAIL_AT.pop("cw-cold", None)



        def _cw_raise():
            raise OSError("share gone")

        try:
            cached_warm("cw-cold", 300, _cw_raise, wait=1)
            check("warm cache: a failed cold build answers not available", False)
        except NotAvailable as e:
            check(
                "warm cache: a failed cold build answers not available", "OSError" in str(e) and "cw-cold" not in _CACHE
            )
        _WARM_ERR.pop("cw-cold", None)
        _WARM_FAIL_AT.pop("cw-cold", None)


        _n2_runs = []
        _CACHE["cw-n2"] = (time.time(), {"n": 1})
        check(
            "warm cache: no rebuild once a fresh answer has landed",
            _warm_refresh("cw-n2", lambda: _n2_runs.append(1) or {"n": 2}, 300) is False
            and not _n2_runs
            and not _warm_lock("cw-n2").locked(),
        )
        _CACHE.pop("cw-n2", None)
        _n3_runs = []

        def _n3_fail():
            _n3_runs.append(1)
            return {"ok": False, "error": "share gone"}

        _n3_out = [cached_warm("cw-n3", 300, _n3_fail, wait=1) for _ in range(5)]
        check(
            "warm cache: five cold callers after a failure start one build, not five",
            len(_n3_runs) == 1 and all(o == {"ok": False, "error": "share gone"} for o in _n3_out),
        )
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
        check(
            "warm cache: an outage with a stale answer rebuilds once per retry window, not per caller",
            len(_so_runs) == 1 and all(o == {"ok": True, "n": 1} for o in _so_out),
        )
        _CACHE.pop("cw-so", None)
        _WARM_ERR.pop("cw-so", None)
        _WARM_FAIL_AT.pop("cw-so", None)
        _dc_runs = []
        with _CACHE_LOCK:
            _WARM_ERR["cw-dc"] = (time.time(), {"ok": False, "error": "share gone"})
            _WARM_FAIL_AT["cw-dc"] = time.monotonic()
        check(
            "warm cache: a delayed cold caller does not start a second build right after a failure",
            _warm_refresh("cw-dc", lambda: _dc_runs.append(1) or {"ok": True}, 300) is False
            and not _dc_runs
            and not _warm_lock("cw-dc").locked(),
        )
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
            check(
                "warm cache: a background build waits past the request budget for a feed it needs",
                _bg_out == [{"n": 42}],
            )
        finally:
            globals()["WARM_WAIT_S"] = _saved_ww
            _held.release()
            _CACHE.pop("cw-held", None)
        _bi_saved = _CACHE.get("brain_index")
        _CACHE["brain_index"] = (
            time.time(),
            {
                "ok": True,
                "generation": "g1",
                "published_at": "2026-11-20T00:00:00Z",
                "classes": [{"id": "000", "divisions": []}],
                "items": [{"id": "a"}, {"id": "b"}],
                "cards": {"a": {}},
                "today": ["t"],
                "gaps": [],
            },
        )
        _bis = d_brain_index_summary()
        check(
            "brain index summary: counts without items or card faces",
            _bis.get("item_count") == 2
            and _bis.get("card_count") == 1
            and "items" not in _bis
            and "cards" not in _bis
            and _bis.get("classes")
            and _bis.get("today") == ["t"],
        )
        _bi_obj = _CACHE["brain_index"][1]
        _r1 = data_reply_bytes("brain_index", _bi_obj)
        _r1d = json.loads(_r1)
        check(
            "1.47.4 brain index reply: same bytes as json.dumps of the envelope",
            _r1
            == json.dumps(
                {"ok": True, "name": "brain_index", "at": _r1d["at"], "data": _bi_obj}, ensure_ascii=False
            ).encode("utf-8"),
        )
        _held_bytes = _JSON_REUSE["brain_index"][1]
        data_reply_bytes("brain_index", _bi_obj)
        check("1.47.4 brain index reply: the same object reuses its JSON", _JSON_REUSE["brain_index"][1] is _held_bytes)
        _bi_lan = without_faces(_bi_obj)
        check(
            "brain index: a view off this machine without sign-in gets no card faces, and the kept answer is untouched",
            _bi_lan["cards"] == {}
            and _bi_lan["generation"] == _bi_obj["generation"]
            and _bi_obj["cards"] == {"a": {}}
            and LanHandler.local_ok(types.SimpleNamespace(client_address=("192.0.2.7", 1))) is False
            and LanHandler.local_ok(types.SimpleNamespace(client_address=("127.0.0.1", 1))) is True,
        )
        _bi_new = dict(_bi_obj, generation="g2", today=["\u00e9"])
        _r2 = json.loads(data_reply_bytes("brain_index", _bi_new))
        check(
            "1.47.4 brain index reply: a rebuilt answer is serialized afresh",
            _r2["data"]["generation"] == "g2" and _r2["data"]["today"] == ["\u00e9"] and _r2["ok"] is True,
        )
        _JSON_REUSE.pop("brain_index", None)
        _CACHE["brain_index"] = (time.time(), {"ok": False, "error": "index not reachable: x"})
        check("brain index summary passes an error through", d_brain_index_summary().get("ok") is False)
        if _bi_saved:
            _CACHE["brain_index"] = _bi_saved
        else:
            _CACHE.pop("brain_index", None)
        check(
            "brain index summary is served on the LAN view",
            "brain_index_summary" in DATA and "brain_index_summary" not in LAN_BLOCKED_DATA,
        )
        check("status: trend window is 24 hours", TREND_WINDOW_S == 86400 and TREND_WINDOW_S // TREND_STEP_S == 96)
        _self_test_1340(check, tmp)
        for f in ("db/health.json", "db/heartbeat.json", "usage/rollup.json"):
            os.remove(os.path.join(tmp, f))
        _CACHE.clear()
        brain_tmp = os.path.join(tmp, "brain")
        os.makedirs(os.path.join(brain_tmp, "system"))
        wk = now_et().date().isoformat()
        with open(os.path.join(brain_tmp, "system", "c-1.md"), "w") as f:
            f.write(
                "---\nid: c-1\ntitle: Check the card\ntype: lesson\nkind: correct\nsource: card:TKT-5\n"
                "occurrences: [2026-10-01 card:TKT-5, %s card:TKT-9]\n---\nbody\n" % wk
            )
        with open(os.path.join(brain_tmp, "system", "s-1.md"), "w") as f:
            f.write(
                "---\nid: s-1\ntitle: Keep it\ntype: lesson\nkind: sustain\nenforced_by: [rule:STANDARD x]\n"
                "enforcement_ref: card:TKT-23\n---\n"
            )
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
            json.dump(
                {
                    "schema": "farm-lessons/1",
                    "checked_at": (nowz - datetime.timedelta(hours=13)).isoformat(),
                    "pending": 4,
                },
                f,
            )
        check("lessons queue older than 12 h is stale", d_lessons_queue()["stale"] is True)
        with open(lqp, "w") as f:
            json.dump({"schema": "other", "pending": 4}, f)
        try:
            d_lessons_queue()
            bad_schema = False
        except NotAvailable:
            bad_schema = True
        check("lessons queue refuses another schema", bad_schema)
        os.remove(lqp)
        try:
            d_lessons_queue()
            missing = False
        except NotAvailable:
            missing = True
        check("lessons queue missing file is not available", missing)
        _cc = _mod("conuco_core", "conuco_core.py")
        _cs = _mod("conuco_sites", "conuco_sites.py")
        check(
            "lessons queue tab on the Workbench, shown on prod and test sites",
            "lessons-queue" in [t["id"] for t in _cc.MENU[1]["tabs"]]
            and _cc.group_of("lessons-queue") is not None
            and "lessons-queue" in _cs.PAGES["prod"]
            and "lessons-queue" in _cs.PAGES["test"],
        )

        syn = [
            {
                "account": "A",
                "symbol": "XFUND",
                "name": "Fund X",
                "asset_class": "US Stock",
                "qty": 10.0,
                "price": 10.0,
                "market_value": 100.0,
                "as_of": "2026-01-02",
                "note": "vested balance 60 of 150",
            },
            {
                "account": "B",
                "symbol": "XFUND",
                "name": "Fund X",
                "asset_class": "US Stock",
                "qty": 5.0,
                "price": 9.0,
                "market_value": 45.0,
                "as_of": "2026-01-02",
                "note": "",
            },
            {
                "account": "B",
                "symbol": "YCO",
                "name": "Y Co",
                "asset_class": "US Stock",
                "qty": 2.0,
                "price": 50.0,
                "market_value": 100.0,
                "as_of": "2026-01-02",
                "note": "",
            },
            {
                "account": "A",
                "symbol": "ZTRUST",
                "name": "Z Trust",
                "asset_class": "Bonds",
                "qty": 1.0,
                "price": 55.0,
                "market_value": 55.0,
                "as_of": "2026-01-01",
                "note": "",
            },
        ]
        pf = build_portfolio(
            syn,
            quotes={"YCO": {"price": 60.0, "at": "t"}, "XFUND": {"price": 99.0}},
            config={"groups": {"Mix": ["XFUND", "ZTRUST"]}, "no_quote": {"ZTRUST"}, "single_company": {"YCO"}},
        )
        xr = {r["symbol"]: r for r in pf["rows"]}
        check(
            "invest rollup by symbol",
            pf["symbols"] == 3
            and xr["XFUND"]["qty"] == 15.0
            and xr["XFUND"]["value"] == 145.0
            and len(xr["XFUND"]["accounts"]) == 2,
        )
        check(
            "invest live price applied and wild quote rejected",
            xr["YCO"]["value"] == 120.0
            and xr["XFUND"]["price_source"] == "csv"
            and any(f["kind"] == "quote_rejected" for f in pf["flags"]),
        )
        check(
            "invest two-price flag",
            xr["XFUND"]["price_conflict"] and any(f["kind"] == "two_prices" for f in pf["flags"]),
        )
        check(
            "invest total, order, group",
            pf["total"] == 320.0
            and pf["rows"][0]["symbol"] == "XFUND"
            and pf["groups"][0]["value"] == 200.0
            and pf["groups"][0]["pct"] == 62.5,
        )
        check(
            "invest vested parsed",
            next(a for a in pf["accounts"] if a["account"] == "A")["vested"] == {"vested": 60.0, "of": 150.0},
        )
        os.makedirs(os.path.join(tmp, "inv", "drop"))
        with open(os.path.join(tmp, "inv", "drop", "holdings_2026-01-02.csv"), "w") as f:
            f.write(
                "account,symbol,name,asset_class,qty,price,market_value,as_of,note\nA,XFUND,Fund X,US Stock,10,10,100,2026-01-02,\n"
            )
        old_inv, old_q = CFG["investments"], CFG["quotes"]
        CFG["investments"], CFG["quotes"] = os.path.join(tmp, "inv"), False
        try:
            h1 = _holdings_build()
            h2 = _holdings_build()
        finally:
            CFG["investments"], CFG["quotes"] = old_inv, old_q
        snaps = read_text(os.path.join(tmp, "inv", "snapshots.jsonl")).splitlines()
        check(
            "invest drop read and snapshot appended once",
            h1["total"] == 100.0 and len(h2["history"]) == 1 and len(snaps) == 1,
        )
        old_console = CFG["console"]
        CFG["console"] = "http://127.0.0.1:9"
        try:
            dc = d_console()
        finally:
            CFG["console"] = old_console
        check("console down reported", dc["up"] is False and dc["url"] == "http://127.0.0.1:9" and dc.get("error"))
        check(
            "lessons from brain notes",
            len(lb["lessons"]) == 2
            and byid["s-1"]["became_rule"]
            and byid["c-1"]["occ"] == ["2026-10-01", wk]
            and byid["c-1"]["body"] == "body"
            and byid["c-1"]["occ_refs"][0] == "2026-10-01 card:TKT-5"
            and byid["s-1"]["rule_id"] == "STANDARD x"
            and byid["c-1"]["used_count"] == 2
            and len(lb["violations"]) == 1
            and lb["violations"][0]["week_count"] == 1
            and lb["violations"][0]["cards"] == ["TKT-9"],
        )
        sg = suggest({"raw": "Solar panel voltage math", "keywords": ["solar", "voltage"]})
        sg2 = suggest({"raw": "Differential equations", "keywords": []})
        check("suggest ids", sg["id"] == "S-1" and sg2["id"] == "S-2" and len(_suggestions_build()["items"]) == 2)
        with _CACHE_LOCK:
            _CACHE["suggestions"] = (time.time(), {"items": ["old"], "gen": _SUG_GEN[0]})
        check(
            "1.44.4 suggestions: a fresh cached list is served without a share read",
            d_suggestions()["items"] == ["old"],
        )
        with _CACHE_LOCK:
            _CACHE["suggestions"] = (time.time(), {"items": ["old"], "gen": _SUG_GEN[0] - 1})
        check(
            "1.44.4 suggestions: a list older than the newest suggestion is read again",
            d_suggestions()["items"] != ["old"],
        )
        suggest({"raw": "Cache drop check", "keywords": []})
        check("1.44.4 suggestions: a new suggestion drops the cached list", "suggestions" not in _CACHE)
        _sg_gen0 = _SUG_GEN[0]
        _sg_real = _suggestions_read
        _sg_calls = []

        def _sg_racing():
            _sg_calls.append(1)
            if len(_sg_calls) == 1:
                _SUG_GEN[0] += 1
            return _sg_real()

        globals()["_suggestions_read"] = _sg_racing
        try:
            _suggestions_build()
        finally:
            globals()["_suggestions_read"] = _sg_real
        check(
            "1.44.4 suggestions: a build overtaken by a new suggestion reads again",
            len(_sg_calls) == 2 and _SUG_GEN[0] == _sg_gen0 + 1,
        )
        old_inv, old_q = (
            CFG["investments"],
            CFG["quotes"],
        )
        CFG["investments"], CFG["quotes"] = os.path.join(tmp, "inv"), False
        try:
            with _CACHE_LOCK:
                _CACHE["holdings"] = (time.time() - 3 * WARM_FEED_TTL, {"rows": [], "old": True})
            check(
                "1.44.4 holdings: a stale answer is served at once while it rebuilds", d_holdings().get("old") is True
            )
            _hd = time.monotonic() + 30
            while _warm_lock("holdings").locked() and time.monotonic() < _hd:
                time.sleep(0.02)
            check(
                "1.44.4 holdings: the background rebuild lands",
                not _warm_lock("holdings").locked() and (_CACHE.get("holdings") or (0, {}))[1].get("total") == 100.0,
            )
        finally:
            _hd = time.monotonic() + 30
            while _warm_lock("holdings").locked() and time.monotonic() < _hd:
                time.sleep(0.02)
            CFG["investments"], CFG["quotes"] = old_inv, old_q
            with _CACHE_LOCK:
                _CACHE.pop("holdings", None)
        try:
            suggest({"raw": "", "keywords": []})
            check("empty suggestion refused", False)
        except ValueError:
            check("empty suggestion refused", True)
        check("catalog loads", isinstance(catalog(), list))
        dispositions_self_test(check, tmp)
        gr = d_graph()
        os.makedirs(os.path.join(tmp, "sources", "text", "networking"))
        with open(os.path.join(tmp, "sources", "text", "networking", "a.md"), "w") as f:
            f.write("x" * 4096)
        kn = d_knowledge()
        check(
            "knowledge areas", kn["areas"][0]["name"] == "networking" and kn["total_kb"] == 4 and 0 < kn["growth"] < 1
        )
        CFG["keep"] = os.path.join(tmp, "keep")
        try:
            _kn_real = os.stat
            _kn_seen = []
            for _kn_round in (0, 1):
                with _CACHE_LOCK:
                    _CACHE.pop("knowledge", None)
                del _kn_seen[:]
                os.stat = lambda p, *a, **k: (_kn_seen.append(str(p)), _kn_real(p, *a, **k))[1]
                try:
                    _kn_kb = d_knowledge()["total_kb"]
                finally:
                    os.stat = _kn_real
        finally:
            CFG["keep"] = ""
        CFG["keep"] = os.path.join(tmp, "keep")
        _kn_env, _kn_walk, _kn_walks = os.environ.get("CONUCO_CONTAINER"), os.walk, []
        os.environ["CONUCO_CONTAINER"] = "1"
        os.walk = lambda p, *a, **k: (_kn_walks.append(str(p)), _kn_walk(p, *a, **k))[1]
        try:
            with _CACHE_LOCK:
                _CACHE.pop("knowledge", None)
            _kn_c = (d_knowledge()["total_kb"], len(_kn_walks))
            _keep("source-areas", "1", dict(_kept("source-areas", "1"), day=1))
            with _CACHE_LOCK:
                _CACHE.pop("knowledge", None)
            _kn_d = (d_knowledge()["total_kb"], len(_kn_walks) > 0)
        finally:
            os.walk = _kn_walk
            CFG["keep"] = ""
            if _kn_env is None:
                os.environ.pop("CONUCO_CONTAINER")
            else:
                os.environ["CONUCO_CONTAINER"] = _kn_env
        check("knowledge: a container walks the source folders once a week", _kn_c == (4, 0) and _kn_d == (4, True))
        _nl_saved = CFG["brain"], CFG["nas"]
        CFG["keep"], CFG["nas"] = os.path.join(tmp, "keep"), os.path.join(tmp, "nl")
        CFG["brain"] = os.path.join(tmp, "nl-no-copy")
        os.makedirs(os.path.join(tmp, "nl", "system"))
        with open(os.path.join(tmp, "nl", "system", "n1.md"), "w") as f:
            f.write("---\nmodified: 2026-12-01\nsupersedes: note:n0\n---\nSee [[n2]] and TKT-7.\n")
        _nl_it = {"id": "n1", "title": "One", "path": "system/n1.md", "date": "2026-12-01"}
        _nl_out = dict(_nl_it, id="n9", path="../keep/cards.json")
        _nl_read, _nl_open = read_text, []
        globals()["read_text"] = lambda p, *a, **k: (_nl_open.append(os.path.basename(p)), _nl_read(p, *a, **k))[1]
        try:
            _nl_a = (_notes_links([_nl_it, _nl_out]), list(_nl_open))
            _nl_b = (_notes_links([_nl_it, _nl_out]), list(_nl_open))
            _notes_links([dict(_nl_it, date="2026-12-24")])
        finally:
            globals()["read_text"] = _nl_read
            CFG["keep"], (CFG["brain"], CFG["nas"]) = "", _nl_saved
        check(
            "brain graph: a note on the share is opened once, again when its index line changes, never outside it",
            _nl_a[0] == [(_nl_it, ["2026-12-01", ["n0", "n2"], ["TKT-7"]])]
            and _nl_a[1] == ["n1.md"]
            and _nl_b == _nl_a
            and _nl_open == ["n1.md", "n1.md"],
        )
        check(
            "knowledge: a source file's size is asked for once and kept",
            _kn_kb == 4 and not [p for p in _kn_seen if p.endswith("a.md")],
        )
        check("graph nodes and edges", len(gr["nodes"]) >= 22 and any(e for e in gr["edges"]))
        _cf_dir = os.path.join(tmp, "faces")
        os.makedirs(_cf_dir)
        for _cf_id in ("k-1", "k-2", "stray"):
            with open(os.path.join(_cf_dir, _cf_id + ".json"), "w") as f:
                json.dump({"id": _cf_id, "title": "t " + _cf_id, "summary": "s" * 900, "problems": ["not shown"]}, f)
        CFG["keep"] = os.path.join(tmp, "keep")
        _cf_read, _cf_open = read_text, []
        globals()["read_text"] = lambda p, *a, **k: (_cf_open.append(os.path.basename(p)), _cf_read(p, *a, **k))[1]
        try:
            _cf_want = {"k-1", "k-2", "gone", "../faces/stray", ""}
            _cf_a = (_card_faces(_cf_dir, _cf_want), sorted(_cf_open))
            del _cf_open[:]
            _cf_b = (_card_faces(_cf_dir, _cf_want), list(_cf_open))
            _cf_c = (_card_faces(os.path.join(tmp, "no-such"), _cf_want | {"stray", "/etc/x"}), list(_cf_open))
            _cf_d = _card_faces(_cf_dir, {"k-2"})
            _cf_e = sorted(_kept("card-faces", "1 " + " ".join(CARD_FACE_KEYS)))
        finally:
            globals()["read_text"] = _cf_read
            CFG["keep"] = ""
        check(
            "card faces: only cards of an index item are opened, each once; an id with a path in it opens nothing",
            _cf_a[1] == ["k-1.json", "k-2.json"]
            and sorted(_cf_a[0][0]) == ["k-1", "k-2"]
            and len(_cf_a[0][0]["k-1"]["summary"]) == 600
            and "problems" not in _cf_a[0][0]["k-1"]
            and _cf_b == (_cf_a[0], []),
        )
        check(
            "card faces: a failed listing opens nothing and keeps the known ones, a card whose item left the index goes",
            _cf_c == (_cf_a[0], []) and list(_cf_d[0]) == ["k-2"] and _cf_e == ["k-2"],
        )

        check("knowledge feed uses the warm cache", "knowledge" in _WARM_LOCKS)
        _smp_items = (
            [{"id": "a%d" % i, "division": "010"} for i in range(50)]
            + [{"id": "b%d" % i, "division": "310"} for i in range(5)]
            + [{"id": "c%d" % i, "division": "910"} for i in range(40)]
        )
        _smp = brain_graph_sample(_smp_items, {"010": "000", "310": "300", "910": "900"}, 30)
        check(
            "Library sample: every class keeps items under the cap, a small class whole, order kept (1.57.0)",
            len(_smp) == 30
            and sum(1 for x in _smp if x["id"].startswith("b")) == 5
            and sum(1 for x in _smp if x["id"].startswith("c")) >= 10
            and [x["id"] for x in _smp if x["id"].startswith("a")][:2] == ["a0", "a1"]
            and brain_graph_sample(_smp_items, {}, 500) == _smp_items
            and [x["kind"] for x in _spread_by_kind([{"kind": "source"}] * 5 + [{"kind": "note"}] * 5, 4)]
            == ["source", "note", "source", "note"],
        )
        _ll_keep = CFG["nas"]
        _ll_dir = tempfile.mkdtemp(prefix="conuco-liblist-")
        try:
            os.makedirs(os.path.join(_ll_dir, "status", "library-list"))
            with open(os.path.join(_ll_dir, "status", "library-list", "cards-300.jsonl"), "w") as _f:
                for _i in range(250):
                    _f.write(
                        json.dumps(
                            {
                                "id": "c%03d" % _i,
                                "title": "Card %d" % _i,
                                "class": "300",
                                "status": "draft",
                                "text": "never shown",
                            }
                        )
                        + "\n"
                    )
                _f.write("not json\n")
            with open(os.path.join(_ll_dir, "status", "library-list", "sources.jsonl"), "w") as _f:
                _f.write(
                    json.dumps(
                        {"id": "s1", "title": "Alpha guide", "class": "300", "in_index": False, "state": "link-only"}
                    )
                    + "\n"
                )
                _f.write(json.dumps({"id": "s2", "title": "Beta book", "class": "900", "in_index": True}) + "\n")
            CFG["nas"] = _ll_dir
            _ll1 = library_list("cards", "300", 200, 100)
            _ll2 = library_list("sources", "", 0, 100, "ALPHA")
            _ll3 = library_list("cards", "400")
            with open(os.path.join(_ll_dir, "status", "library-list", "cards-000.jsonl"), "w") as _f:
                _f.write(json.dumps({"id": "c0", "title": "Lab card", "class": "000", "status": "parked"}) + "\n")
            _ll4 = library_list("cards", "")
            check(
                "Library list: cards with no section are every section joined, not section 000 (1.64.0)",
                _ll4["total"] == 251
                and _ll4["class"] == ""
                and _ll4["rows"][0]["id"] == "c0"
                and library_list("cards", "", 0, 100, "card 249")["total"] == 1
                and library_list("cards", "000")["total"] == 1,
            )
            check(
                "Library list: pages with a true total, searches, bounded fields, a missing file says so (1.62.0)",
                _ll1["total"] == 250
                and len(_ll1["rows"]) == 50
                and _ll1["rows"][0]["id"] == "c200"
                and "text" not in _ll1["rows"][0]
                and _ll2["total"] == 1
                and _ll2["rows"][0]["state"] == "link-only"
                and _ll2["rows"][0]["in_index"] is False
                and library_list("sources", "900")["total"] == 1
                and _ll3["total"] == 0
                and "not on the Brain share yet" in _ll3["note"]
                and len(library_list("cards", "300", 0, 9999)["rows"]) == LIB_LIST_PAGE_MAX,
            )
            _ll_bad = 0
            for _args in (("everything",), ("cards", "30"), ("cards", "../x")):
                try:
                    library_list(*_args)
                except ValueError:
                    _ll_bad += 1
            check("Library list: an unknown kind or a class that is not three digits is refused", _ll_bad == 3)
        finally:
            CFG["nas"] = _ll_keep
            _LIB_LIST_KEPT.clear()
            _LIB_LIST_ALL.clear()
            shutil.rmtree(_ll_dir, ignore_errors=True)
        check(
            "Library list is not served on the home-network view",
            not LanHandler.lan_route_ok(None, "/api/library/list"),
        )
        _mv_items = [
            {"id": "n1", "kind": "note", "division": "270"},
            {"id": "n2", "kind": "note", "division": "270"},
            {"id": "s1", "kind": "source", "division": "270"},
            {"id": "n3", "kind": "note", "division": "340"},
        ]
        _mv_out, _mv_d = brain_apply_note_divisions(
            _mv_items,
            {"270": "200", "340": "300"},
            {
                "n1": ("340", "300", "270"),
                "s1": ("340", "300", "270"),
                "n3": ("910", "900", "270"),
                "n2": ("990", "999", "270"),
            },
        )
        check(
            "Library: a note moves to its real division only while the index still has it on the shelf division (1.59.0)",
            [x["division"] for x in _mv_out] == ["340", "270", "270", "340"]
            and _mv_d == {"D:270": -1, "C:200": -1, "D:340": 1, "C:300": 1}
            and _mv_items[0]["division"] == "270",
        )
        _bg = d_brain_graph()
        check("tree feed uses the warm cache", "brain_graph" in _WARM_LOCKS and isinstance(_bg, dict))
        _wb_src = inspect.getsource(warm_brain)
        check(
            "warm_brain keeps the tree and knowledge feeds warm",
            "d_brain_graph" in _wb_src and "d_knowledge" in _wb_src,
        )

        _bb = os.path.join(HERE, "widgets", "brain-board")
        _3v = {
            "three.module.js": "104f56145899722094556490d787aae0617cc2fc3382f31df02d724ea1aee341",
            "three.core.js": "613e370f76638fdef83926642bf256dc9615684922de1ce1f63a8583e5d78578",
        }
        check(
            "3D canopy: vendored three.js 0.187.0 files match the npm release",
            all(
                os.path.isfile(os.path.join(_bb, "vendor", "three", f))
                and hashlib.sha256(open(os.path.join(_bb, "vendor", "three", f), "rb").read()).hexdigest() == h
                for f, h in _3v.items()
            )
            and os.path.isfile(os.path.join(_bb, "vendor", "three", "LICENSE-three.txt")),
        )
        _c3 = read_text(os.path.join(_bb, "canopy3d.js"), 200000)
        _tj = read_text(os.path.join(_bb, "tree.js"), 400000)
        check(
            "3D canopy: no outside script source, loads the vendored module, desktop-only gate in both files",
            not re.search(r"https?://", re.sub(r"(?s)/\*.*?\*/", "", _c3))
            and '"/widgets/brain-board/vendor/three/three.module.js"' in _c3
            and _c3.count("(min-width: 1024px) and (hover: hover) and (pointer: fine)") >= 2
            and _tj.count("(min-width: 1024px) and (hover: hover) and (pointer: fine)") >= 2
            and "prefers-reduced-motion" in _c3
            and "canopy3d.js" in _tj,
        )


        burst, waiting, serving = SiteServer(("127.0.0.1", 0), Handler), [], None
        joined = answered = 0
        try:
            for _ in range(24):
                try:
                    waiting.append(socket.create_connection(burst.server_address, timeout=3))
                except OSError:
                    break
            joined = len(waiting)
            serving = threading.Thread(target=burst.serve_forever, daemon=True)
            serving.start()
            for s in waiting:
                s.settimeout(10)
                try:
                    s.sendall(b"GET /static/app.css HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n")
                except OSError:
                    pass
            for s in waiting:
                try:
                    with s.makefile("rb") as reply:
                        answered += reply.readline(200).split()[1:2] == [b"200"]
                except OSError:
                    pass
        finally:
            for s in waiting:
                s.close()
            if serving is not None and serving.ident is not None:
                burst.shutdown()
            burst.server_close()
        check(
            "24 requests at once: none is lost (%d joined, %d answered)" % (joined, answered), joined == answered == 24
        )
        with open(os.path.abspath(__file__), encoding="utf-8") as f:
            _plain = [
                n.lineno
                for n in ast.walk(ast.parse(f.read()))
                if isinstance(n, ast.Call)
                and getattr(n.func, "id", getattr(n.func, "attr", "")) == "ThreadingHTTPServer"
                and not (n.args and ast.unparse(n.args[0]) == "('127.0.0.1', 0)")
            ]
        check(
            "every listener that serves pages uses SiteServer; plain servers are the tests' own %s" % _plain, not _plain
        )
        _et = datetime.timezone(datetime.timedelta(hours=-5))
        _mn = datetime.datetime(2026, 12, 24, 20, 30, tzinfo=_et)
        check(
            "the next Brain merge is the run, not its deadline; a file without a coming run leaves the fixed times",
            [
                brain_next_merge(x, _mn).strftime("%d %H:%M %Z")
                for x in (
                    {"next_slot_at": "2026-12-25T12:13:00Z", "next_due_at": "2026-12-25T16:00:00Z"},
                    {"next_due_at": "2026-12-25T14:13:00+00:00"},
                    {"next_slot_at": "soon", "next_due_at": "2026-12-25T14:13:00+00:00"},
                    {"next_due_at": "2026-12-25T02:13:00+00:00"},
                    {"next_slot_at": "2099-01-01T12:13:00Z", "next_due_at": "2099-01-01T14:13:00Z"},
                    {"next_slot_at": None, "next_due_at": 7},
                    None,
                    [],
                )
            ]
            == ["25 07:13 EST"] * 8

            and [
                brain_next_merge(x, _mn).strftime("%d %H:%M")
                for x in (
                    {"next_slot_at": "2026-12-25T15:13:00Z"},
                    {"next_due_at": "2026-12-25T17:13:00Z"},
                    {"next_slot_at": "2026-12-25T05:40:00Z", "next_due_at": "2026-12-25T17:13:00Z"},
                )
            ]
            == ["25 10:13", "25 10:13", "25 00:40"]
            and brain_next_merge(None, _mn.replace(hour=10, minute=13)).strftime("%d %H:%M") == "24 13:13",
        )
        check(
            "the next Brain merge stays 7:13 Eastern on the morning after either clock change",
            [
                brain_next_merge(None, datetime.datetime.fromisoformat(x)).astimezone(datetime.timezone.utc).isoformat()
                for x in ("2026-10-31T20:30:00-04:00", "2027-03-13T20:30:00-05:00")
            ]
            == ["2026-11-01T12:13:00+00:00", "2027-03-14T11:13:00+00:00"],
        )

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

        def _got(path, **h):
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            c.request("GET", path, headers={k.replace("_", "-"): v for k, v in h.items()})
            r = c.getresponse()
            return r.status, dict(r.getheaders()), r.read()

        _app = open(os.path.join(HERE, "static", "app.js"), "rb").read()
        _p1, _p2 = _got("/static/app.js"), _got("/static/app.js", Accept_Encoding="br, gzip;q=0.8")
        _p3 = _got("/static/app.js", Accept_Encoding="gzip", If_None_Match='"x", ' + _p1[1]["ETag"])
        _p4 = _got("/static/icon-192.png", Accept_Encoding="gzip")
        check(
            "page files: packed when the browser takes it, the same bytes either way, and a file it has is not sent again",
            _p1[2] == _app
            and "Content-Encoding" not in _p1[1]
            and _p2[1]["Content-Encoding"] == "gzip"
            and gzip.decompress(_p2[2]) == _app
            and len(_p2[2]) < len(_app) / 2
            and _p3[0] == 304
            and _p3[2] == b""
            and "Content-Length" not in _p3[1]
            and "Content-Encoding" not in _p4[1]
            and all(
                x[1]["Cache-Control"] == "private, no-cache" and x[1]["Vary"] == "Accept-Encoding" for x in (_p1, _p3)
            )
            and all("Content-Security-Policy" in x[1] for x in (_p1, _p2, _p3)),
        )
        _p5 = _got("/api/data/freeze", Accept_Encoding="gzip", If_None_Match="*")
        check(
            "page files: data is never kept by the browser and never packed",
            _p5[0] == 200 and _p5[1]["Cache-Control"] == "no-store" and not {"ETag", "Content-Encoding"} & set(_p5[1]),
        )
        _sf = os.path.join(tmp, "copy.js")
        _sv = []
        for _n in (b"a" * 3000, b"b" * 3001):
            with open(_sf, "wb") as f:
                f.write(_n)
            _sv.append(static_copy(_sf, ".js"))
        check(
            "page files: a changed file is read again and gets a new tag; gzip with a weight of 0 is a no",
            _sv[1][0] == b"b" * 3001
            and _sv[0][1] != _sv[1][1]
            and static_copy(_sf, ".js")[0] is _sv[1][0]
            and not takes_gzip("gzip;q=0")
            and not takes_gzip("br")
            and not takes_gzip(None)
            and takes_gzip("gzip"),
        )

        Wc = {"Content-Type": "application/json", "X-Conuco": "1"}
        st, b = req("GET", "/api/data/menu")
        jm = json.loads(b)["data"]
        if EDITION == "tester":
            check(
                "adopter menu: Home, Workbench, Health, Library, Settings, each opening on its Summary (1.40.0)",
                st == 200
                and [g["label"] for g in jm["menu"]] == ["Home", "Workbench", "Health", "Library", "Settings"]
                and [g["tabs"][0]["id"] for g in jm["menu"][1:]]
                == ["workbench-summary", "health-summary", "library-summary", "settings-summary"],
            )
        else:
            check(
                "core menu: Home, Workbench, Health, Library, Settings; Workbench opens on its Summary (1.36.0)",
                st == 200
                and [g["label"] for g in jm["menu"]] == ["Home", "Workbench", "Health", "Library", "Settings"]
                and jm["menu"][1]["tabs"][0]["id"] == "workbench-summary"
                and jm["old_pages"]["ops"] == "approvals",
            )
        st, b = req("GET", "/api/data/roles")
        jr = json.loads(b)["data"]
        if EDITION == "tester":
            check(
                "tester: the admin persona only, with every tab of the site (prod and Settings)",
                list(jm["roles"]) == ["sysadmin"]
                and jm["roles"]["sysadmin"]["tabs"] == _site_tabs()
                and [r["id"] for r in jr["roles"]] == ["sysadmin"]
                and "command_demo" not in jr,
            )
        else:
            check(
                "core menu: system admin has no release pipeline, owner does",
                "releases" not in jm["roles"]["sysadmin"]["tabs"] and "releases" in jm["roles"]["owner"]["tabs"],
            )
            check(
                "roles feed: squadron command view is counts only",
                st == 200
                and "soldiers" not in jr["command_demo"]["squadron"]
                and jr["command_demo"]["troop"]["soldiers"],
            )
        st, b = req(
            "POST",
            "/api/guardrails/save",
            json.dumps({"preset": "low", "custom": {"no_logins_to_bots": False}}),
            Wc,
        )
        jg = json.loads(b)
        check("guardrails save refuses going below the floor", st == 200 and jg["saved"] is False)
        st, b = req(
            "POST", "/api/guardrails/save", json.dumps({"preset": "medium", "custom": {"local_model_only": True}}), Wc
        )
        gp = _guard_file()
        check(
            "guardrails save tightens and writes an owner-only file",
            st == 200 and json.loads(b)["saved"] and (os.stat(gp).st_mode & 0o777) == 0o600,
        )
        st, b = req("GET", "/api/data/guardrails")
        check(
            "guardrails feed: floor on, saved preset effective",
            st == 200
            and json.loads(b)["data"]["effective"]["effective"]["local_model_only"] is True
            and json.loads(b)["data"]["effective"]["effective"]["sanitize_outbound"] is True,
        )
        st, b = req(
            "POST", "/api/updates/save", json.dumps({"settings": {"channel": "current", "auto_install": True}}), Wc
        )
        check("updates save refuses automatic install", st == 200 and json.loads(b)["saved"] is False)
        st, b = req(
            "POST",
            "/api/updates/save",
            json.dumps({"settings": {"channel": "one_behind", "window_start": "01:00", "window_end": "04:00"}}),
            Wc,
        )
        st2, b2 = req("GET", "/api/data/updates")
        ju = json.loads(b2)["data"]
        check(
            "updates: one-behind channel saved, running version shown, rollback target named, never auto install",
            st == 200
            and json.loads(b)["saved"]
            and ju["settings"]["channel"] == "one_behind"
            and ju["running"] == VERSION
            and ju["auto_install"] is False
            and (ju["rollback_to"] or EDITION == "tester")
            and ju["notice"]["version"] == VERSION,
        )

        _lu, _lf = LATEST_URL, os.path.join(tmp, "latest.json")
        try:
            with open(_lf, "w") as f:
                json.dump(
                    {
                        "version": "99.0.0",
                        "date": "2026-12-10",
                        "title": "Next <b>",
                        "notes_url": "https://example.com/x",
                    },
                    f,
                )
            LATEST_URL = "file://" + _lf
            _LATEST_ALLOW_FILE[0] = True
            _rec = fetch_latest()
            check(
                "latest: a newer published version is read, title cleaned, links kept inside the public repo",
                _rec["ok"]
                and _rec["latest"]["version"] == "99.0.0"
                and "<" not in _rec["latest"]["title"]
                and _rec["latest"]["notes_url"].startswith("https://github.com/dafbwd14/Conuco/"),
            )
            st, b = req("GET", "/api/data/update_check")
            _uc = json.loads(b)["data"] if st == 200 else {}
            check(
                "latest: the feed says a newer version is out",
                _uc.get("state") == "ok" and _uc.get("newer") is True and _uc.get("running") == VERSION,
            )
            with open(_lf, "w") as f:
                f.write("{not json")
            _rec = fetch_latest()
            check(
                "latest: a broken file keeps the last good answer and never errors",
                _rec["ok"] is False and _rec["latest"]["version"] == "99.0.0",
            )
            st, b = req(
                "POST", "/api/updates/save", json.dumps({"settings": {"channel": "current", "notify_new": False}}), Wc
            )
            st2, b2 = req("GET", "/api/data/update_check")
            check(
                "latest: turned off in Settings means no check and no note",
                json.loads(b)["saved"]
                and json.loads(b2)["data"]["state"] == "off"
                and json.loads(b2)["data"]["newer"] is False,
            )
            req(
                "POST",
                "/api/updates/save",
                json.dumps({"settings": {"channel": "one_behind", "window_start": "01:00", "window_end": "04:00"}}),
                Wc,
            )
            check(
                "latest: notes links outside the public repo are replaced",
                all(
                    _core().latest_from_doc({"version": "1.0.0", "notes_url": x})["notes_url"]
                    == "https://github.com/dafbwd14/Conuco/releases"
                    for x in (
                        "https://github.com/dafbwd14/Conuco/../evil",
                        "https://github.com/dafbwd14/Conuco/x?y=1",
                        "https://github.com.evil.io/dafbwd14/Conuco/x",
                        "https://github.com/dafbwd14/Conuco/%2e%2e/x",
                        "javascript:alert(1)",
                        "https://github.com:8443/dafbwd14/Conuco/x",
                    )
                )
                and _core()
                .latest_from_doc(
                    {"version": "1.0.0", "notes_url": "https://github.com/dafbwd14/Conuco/blob/main/releases/1.0.0.md"}
                )["notes_url"]
                .endswith("1.0.0.md"),
            )
            _LATEST_ALLOW_FILE[0] = False
            check("latest: only https is read outside the self-test", fetch_latest()["ok"] is False)
            _LATEST_ALLOW_FILE[0] = True
            check(
                "latest: version compare is numeric",
                _core().version_newer("1.10.0", "1.9.9") and not _core().version_newer("1.46.3", "1.46.3"),
            )
        finally:
            LATEST_URL = _lu
            _LATEST_ALLOW_FILE[0] = False
        ans = {
            "name": "Test Academy",
            "fqdn": "academy.example.org",
            "product": "academy",
            "modules": ["courses", "labs"],
            "hosts": [{"name": "core1", "role": "admin_console", "target": "linux", "address": "192.0.2.5"}],
            "first_admin": {"name": "Sam", "email": "sam@example.org"},
            "roles": ["student"],
            "guardrail_preset": "high",
        }
        st, b = req("POST", "/api/instance/build", json.dumps({"answers": ans}), Wc)
        ji = json.loads(b)
        check(
            "customer intake builds an instance config and its admin panels",
            st == 200
            and ji["valid"]
            and ji["config"]["product"] == "academy"
            and any(x["id"] == "module:labs" for x in ji["panels"])
            and not any(x["id"] == "module:exams" for x in ji["panels"]),
        )
        st, b = req(
            "POST",
            "/api/instance/save",
            json.dumps({"answers": dict(ans, hosts=[{"name": "pc", "role": "admin_console", "target": "windows"}])}),
            Wc,
        )
        check("customer intake refuses a Windows box", st == 200 and json.loads(b)["saved"] is False)
        st, b = req("POST", "/api/instance/save", json.dumps({"answers": ans}), Wc)
        st2, b2 = req("GET", "/api/data/core_intake")
        check(
            "customer intake saves one instance file, listed with its panel count",
            st == 200 and json.loads(b)["saved"] and json.loads(b2)["data"]["saved"][0]["slug"] == "test-academy",
        )
        st, b = req(
            "POST",
            "/api/instance/build",
            json.dumps(
                {
                    "kind": "friends",
                    "answers": {
                        "name": "Partner",
                        "brain": "skip",
                        "guardrail_preset": "medium",
                        "hosts": [{"name": "m", "role": "admin_console", "target": "macos"}],
                    },
                }
            ),
            Wc,
        )
        check(
            "friends intake builds a beta instance seeded with published lessons only",
            st == 200 and json.loads(b)["valid"] and json.loads(b)["config"]["channel"] == "beta",
        )
        st, b = req("GET", "/api/data/notes")
        check(
            "release notes come from the changelog, newest first",
            st == 200 and json.loads(b)["data"]["releases"][0]["version"] == VERSION,
        )
        st, b = req("GET", "/api/data/runbook")
        check(
            "runbook is built from this install",
            st == 200 and json.loads(b)["data"]["procedures"] and json.loads(b)["data"]["sites"],
        )
        st, b = req("POST", "/api/killswitch/set", json.dumps({"act": "stop"}), Wc)
        st2, b2 = req("POST", "/api/killswitch/set", json.dumps({"act": "resume", "name": "com.conuco.dashboard"}), Wc)
        st3, b3 = req("GET", "/api/data/killswitch")
        kd = json.loads(b3)["data"]
        check(
            "kill switch: stop writes the runner file, resume adds one job, the feed shows both",
            st == 200
            and json.loads(b)["saved"]
            and st2 == 200
            and kd["state"]["active"] is True
            and kd["state"]["resumed"] == ["com.conuco.dashboard"]
            and os.path.isfile(CFG["kill"]),
        )
        open(CFG["kill"], "w").write("{broken")
        check("kill switch: an unreadable file reads as on (fail closed)", _kill_read()["active"] is True)
        st, b = req("POST", "/api/killswitch/set", json.dumps({"act": "resume", "name": "rm -rf"}), Wc)
        check(
            "kill switch: a resume name that is not a job label or action is refused",
            st == 200 and json.loads(b)["saved"] is False,
        )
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
        check(
            "http home strip answers a state and never green with a source missing",
            st == 200
            and jd["ok"]
            and jd["data"]["state"] in STRIP_RANK
            and (jd["data"]["state"] != "green" or not jd["data"]["problems"]),
        )
        st, b = req("POST", "/api/approve", json.dumps({"item": "A2"}), {"Content-Type": "application/json"})
        check("post without header 403", st == 403)
        st, b = req("GET", "/api/data/freeze", headers={"Host": "evil.example"})
        check("bad host 403", st == 403)

        W = {"Content-Type": "application/json", "X-Conuco": "1"}
        ex = {}
        if HAS_INTAKE:
            st, b = req("GET", "/api/data/intake")
            jd = json.loads(b)
            check(
                "intake data: spec, a draft from the machine, no saved file yet",
                st == 200
                and jd["ok"]
                and jd["data"]["draft_source"] == "detected"
                and any(c["id"] == "local_model" and not c["core"] for c in jd["data"]["spec"]["components"]),
            )
            ex = si.example_site()
            st, b = req("POST", "/api/intake/save", json.dumps({"site": ex}), W)
            jd = json.loads(b)
            sp = os.path.join(CFG["site_dir"], "site.json")
            check(
                "intake save writes a private draft",
                st == 200
                and jd["ok"]
                and jd["valid"]
                and os.path.isfile(sp)
                and (os.stat(sp).st_mode & 0o777) == 0o600,
            )
            bad = json.loads(json.dumps(ex))
            bad["components"]["local_model"]["deploy"] = False
            st, b = req("POST", "/api/intake/save", json.dumps({"site": bad}), W)
            jd = json.loads(b)
            check(
                "intake save reports a broken dependency",
                st == 200 and not jd["valid"] and any("needs Local model" in e["error"] for e in jd["errors"]),
            )
            req("POST", "/api/intake/save", json.dumps({"site": ex}), W)
            st, b = req("POST", "/api/intake/check", json.dumps({"phase": "preflight"}), W)
            jd = json.loads(b)
            check(
                "intake check runs against the saved file, keeps the report, and blocks until the boxes are read",
                st == 200
                and jd["report"]["phase"] == "preflight"
                and not jd["report"]["ready"]
                and jd["report"]["blocked"] == ["discovery"]
                and os.path.isfile(os.path.join(CFG["site_dir"], "report-preflight.json")),
            )
            disc = _mod("conuco_discovery", "discovery.py")

            class _FakeDisc(disc.System):
                def local(self):
                    return (
                        0,
                        "OS=Darwin\nOSVER=macOS 15.6\nCPU=10\nRAMB=68719476736\nDISKKB=976490576\nFREEKB=9\nFQDN=shop.example\n",
                        "",
                    )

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
            check(
                "discovery reads the box and writes it into the saved form; then the check is ready",
                st == 200 and jd["results"][0]["discovery"] == "pass" and jd2["report"]["ready"],
            )
            probe = "selftest-" + secrets.token_hex(16)
            st, b = req(
                "POST",
                "/api/intake/keyref",
                json.dumps({"name": "notion_keyref", "value": probe}),
                {"Content-Type": "application/json"},
            )
            check("intake secret without the header 403", st == 403)
            st, b = req("POST", "/api/intake/keyref", json.dumps({"name": "notion_keyref", "value": probe}), W)
            st2, b2 = req("GET", "/api/data/intake")
            check(
                "intake secret stored, never echoed, never served back",
                st == 200
                and json.loads(b).get("stored") is True
                and probe.encode() not in b
                and probe.encode() not in b2
                and not any(
                    probe in open(os.path.join(CFG["site_dir"], f)).read()
                    for f in os.listdir(CFG["site_dir"])
                    if f.endswith(".json")
                ),
            )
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
        check(
            "site data: switcher of four, pages, banner off prod",
            len(sv["sites"]) == 4
            and ("setup" in sv["pages"] or EDITION == "tester")
            and "Dev" in sv["banner"]
            and sv["brand"]["name"] == "CONUCO",
        )
        with open(CFG["brand"], "w") as f:
            json.dump({"name": "ACME OPS", "sub": "Customer pane <script>"}, f)
        bv = brand()
        check(
            "a customer brand is applied; unsafe text is ignored",
            bv["name"] == "ACME OPS" and bv["sub"] == BRAND_DEFAULT["sub"],
        )

        ov = os.path.join(tmp, "overlay")
        for d in ("static", "layouts", "widgets/lab-status", "widgets/training"):
            os.makedirs(os.path.join(ov, d))
        for rel, text in (
            ("static/tokens.css", ":root{--accent:#9B7DEB}"),
            ("static/app.js", "overlay-app"),
            (
                "layouts/academy.json",
                json.dumps(
                    {"name": "academy", "view": "external", "pages": {"status": [{"widget": "lab-status", "w": 12}]}}
                ),
            ),
            ("layouts/%s.json" % up_layout, json.dumps({"name": "hijack"})),
            (
                "widgets/lab-status/widget.json",
                json.dumps(
                    {
                        "id": "lab-status",
                        "title": "Lab status",
                        "page": "status",
                        "tag": "external",
                        "data": ["hardware", "not-a-feed"],
                        "entry": "widget.js",
                    }
                ),
            ),
            ("widgets/lab-status/widget.js", "/* lab-status */"),
            ("widgets/training/widget.json", json.dumps({"id": "training", "title": "overlay-training"})),
            ("widgets/training/widget.js", "overlay-training"),
        ):
            with open(os.path.join(ov, rel), "w") as f:
                f.write(text)
        ov_saved = (OVERLAY, LOCAL_MODELS, CFG["layout"])
        OVERLAY, CFG["layout"] = os.path.realpath(ov), "academy"
        LOCAL_MODELS = (
            True
        )
        try:
            cat = {w["id"]: w for w in catalog()}
            check(
                "overlay: a customer widget joins the catalog with known feeds only",
                cat.get("lab-status", {}).get("overlay") is True and cat["lab-status"]["data"] == ["hardware"],
            )
            check(
                "overlay: an upstream widget id cannot be replaced",
                "overlay" not in cat["training"] and cat["training"]["title"] != "overlay-training",
            )
            st, b = req("GET", "/widgets/lab-status/widget.js")
            check("overlay: a customer widget is served", st == 200 and b"lab-status" in b)
            st, b = req("GET", "/widgets/training/widget.js")
            check("overlay: the upstream widget file wins", st == 200 and b"overlay-training" not in b)
            st, b = req("GET", "/static/tokens.css")
            check("overlay: the customer theme replaces tokens.css", st == 200 and b"#9B7DEB" in b)
            st, b = req("GET", "/api/data/site")
            check(
                "overlay: the loading screen keeps the customer's trunk picture",
                st == 200 and json.loads(b)["data"]["light_tree"] is False,
            )
            _ovs = OVERLAY
            with tempfile.TemporaryDirectory(prefix="conuco-empty-ov-") as _empty:
                OVERLAY = os.path.realpath(_empty)
                try:
                    check(
                        "overlay: an empty overlay folder (dev, pre-prod) is not a customer logo",
                        overlay_has_logo() is False,
                    )
                finally:
                    OVERLAY = _ovs
            st, b = req("GET", "/static/app.js")
            check("overlay: app.js cannot be replaced", st == 200 and b"overlay-app" not in b)
            st, b = req("GET", "/api/layout/current")
            check(
                "overlay: the current layout is the customer's",
                st == 200 and json.loads(b)["data"]["name"] == "academy",
            )

            _lay = os.path.join(ov, "layouts", "academy.json")
            _lay_text = read_text(_lay)

            def _relay(**keys):
                with open(_lay, "w") as f:
                    json.dump(dict({"name": "academy", "view": "external", "pages": {}}, **keys), f)
                return d_site(), d_menu()

            _edn, EDITION = EDITION, "owner"
            try:
                sv0, mn0 = _relay()
                check(
                    "layout keys: none set, nothing hidden and every role previews",
                    sv0["hide"] == [] and set(mn0["roles"]) == set(_core().ROLES),
                )
                sv1, mn1 = _relay(
                    product="academy", hide=["tree", "sites"], labels={"health": "Lab", "status": "Lab runs"}
                )
                check(
                    "layout keys: product lists its own roles and the core roles only",
                    set(mn1["roles"]) == set(_core().roles_for_product("academy"))
                    and not any(v["product"] in ("mca", "pos") for v in mn1["roles"].values()),
                )
                check(
                    "layout keys: hide takes the site pills and the Tree button",
                    sv1["hide"] == ["sites", "tree"] and sv1["sites"] == [],
                )
                _names = {g["id"]: g["label"] for g in mn1["menu"]}
                _names.update({t["id"]: t["label"] for g in mn1["menu"] for t in g["tabs"]})
                check(
                    "layout keys: labels rename a menu and a tab, the rest keep theirs",
                    _names.get("health") == "Lab"
                    and _names.get("status") == "Lab runs"
                    and _names.get("home") == "Home",
                )
                sv2, mn2 = _relay(hide=["roles"])
                check("layout keys: hide roles leaves no role preview", list(mn2["roles"]) == ["owner"])
                sv3, mn3 = _relay(
                    hide="everything", product="nope", labels={"health": "x" * 41, "home": 7, "jobs": "<b>"}
                )
                _n3 = {g["id"]: g["label"] for g in mn3["menu"]}
                check(
                    "layout keys: a bad hide or product hides more, a bad label is dropped",
                    sv3["hide"] == list(LAYOUT_HIDE)
                    and sv3["sites"] == []
                    and list(mn3["roles"]) == ["owner"]
                    and _n3.get("health") == "Health"
                    and _n3.get("home") == "Home",
                )
                _relay(pages={"home": [{"widget": "lab-status", "w": 12}]})
                st, b = req("GET", "/api/layout/current")
                check(
                    "layout keys: a Home page of widgets is served with the layout",
                    st == 200 and json.loads(b)["data"]["pages"]["home"][0]["widget"] == "lab-status",
                )
                os.makedirs(os.path.join(ov, "feeds"))
                for _fn, _ft in (
                    ("lab.json", '{"racks": 3}'),
                    ("site.json", "{}"),
                    ("Bad-Name.json", "{}"),
                    ("broken.json", "{"),
                ):
                    with open(os.path.join(ov, "feeds", _fn), "w") as f:
                        f.write(_ft)
                _added = overlay_feeds_register()
                try:
                    check(
                        "customer feed: files join the data names as x_<name>, bad names do not",
                        _added == ["x_broken", "x_lab", "x_site"] and DATA["site"] is d_site,
                    )
                    st, b = req("GET", "/api/data/x_lab")
                    _xl = json.loads(b)
                    check(
                        "customer feed: served with its age",
                        st == 200 and _xl["ok"] and _xl["data"]["data"] == {"racks": 3} and _xl["data"]["age_s"] < 60,
                    )
                    st, b = req("GET", "/api/data/x_broken")
                    check(
                        "customer feed: a file that is not JSON is a plain message, not an error dump",
                        st == 200 and json.loads(b)["ok"] is False and "not JSON" in json.loads(b)["error"],
                    )
                    with open(os.path.join(ov, "widgets", "lab-status", "widget.json")) as f:
                        _wj = f.read()
                    with open(os.path.join(ov, "widgets", "lab-status", "widget.json"), "w") as f:
                        json.dump(dict(json.loads(_wj), data=["hardware", "x_lab", "x_nope"]), f)
                    check(
                        "customer feed: an overlay widget may read it",
                        {w["id"]: w for w in catalog()}["lab-status"]["data"] == ["hardware", "x_lab"],
                    )
                    with open(os.path.join(ov, "widgets", "lab-status", "widget.json"), "w") as f:
                        f.write(_wj)
                    os.remove(os.path.join(ov, "feeds", "lab.json"))
                    st, b = req("GET", "/api/data/x_lab")
                    check(
                        "customer feed: a removed file says so",
                        st == 200 and "no file" in json.loads(b).get("error", ""),
                    )
                finally:
                    for _k in _added:
                        DATA.pop(_k, None)
                    shutil.rmtree(os.path.join(ov, "feeds"), ignore_errors=True)
            finally:
                EDITION = _edn
                with open(_lay, "w") as f:
                    f.write(_lay_text)
            st, b = req("GET", "/api/layout/" + up_layout)
            check("overlay: an upstream layout wins", st == 200 and json.loads(b)["data"].get("name") != "hijack")
            check("overlay: the site view names the layout", d_site()["layout"] == "academy")
            with open(os.path.join(ov, "layouts", "academy.json"), "w") as f:
                json.dump(
                    {
                        "name": "academy",
                        "view": "external",
                        "nav": ["home", "runs", "status", "brain-x"],
                        "home": ["links", "hardware"],
                        "pages": {},
                    },
                    f,
                )
            edition_real, EDITION = EDITION, "tester"
            sv_one = d_site()
            menu_one = [t["id"] for g in d_menu()["menu"] for t in g["tabs"]]
            EDITION = "owner"
            sv_scope = d_site()
            menu_scope = [t["id"] for g in d_menu()["menu"] for t in g["tabs"]]
            EDITION = edition_real
            check(
                "tester edition: one site, the layout's menu is the whole menu, no switcher",
                sv_one["pages"] == ["home", "runs", "status"]
                and "brain-x" not in sv_one["pages"]
                and sv_one["sites"] == []
                and sv_one["banner"] == ""
                and menu_one == sv_one["pages"],
            )
            check(
                "layout nav and home narrow the site view (order kept, unknown names ignored)",
                sv_scope["pages"] == [p for p in ("home", "status") if p in sv_scope["pages"]]
                and "status" in sv_scope["pages"]
                and "brain" not in sv_scope["pages"]
                and sv_scope["home"] == ["hardware", "links"]
                and menu_scope == [p for p in ("home", "status") if p in sv_scope["pages"]],
            )
            with open(os.path.join(ov, "layouts", "academy.json"), "w") as f:
                json.dump({"name": "academy", "nav": "everything", "home": ["all"], "pages": {}}, f)
            sv_bad = d_site()
            check(
                "a malformed nav or home narrows to Home and Hardware, never widens",
                sv_bad["pages"] == ["home"] and sv_bad["home"] == ["hardware"],
            )
            with open(os.path.join(ov, "layouts", "academy.json"), "w") as f:
                json.dump(
                    {"name": "academy", "view": "external", "pages": {"status": [{"widget": "lab-status", "w": 12}]}}, f
                )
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
            check(
                "local models off: their widgets leave the catalog (in the adopter package they stay, picked or not)",
                (EDITION == "tester" or not (ids & LOCAL_MODEL_WIDGETS))
                and "lab-status" in ids
                and "usage-cost" in ids,
            )
            check(
                "local models off: Ollama is not called",
                d_ollama() == {"up": False, "loaded": [], "models": [], "off": True},
            )
            st, b = req("GET", "/api/console/status")
            check("local models off: the console relay is closed", st == 404)
            st, b = req("POST", "/api/bridge/task", json.dumps({"task": {}}), W)
            check("local models off: AI bridge writes are refused", st == 404)
            sv_off = d_site()
            check(
                "local models off: the site view says so and drops their pages",
                sv_off["local_models"] is False and not (set(sv_off["pages"]) & LOCAL_MODEL_PAGES),
            )
        finally:
            OVERLAY, LOCAL_MODELS, CFG["layout"] = ov_saved
        st, b = req("GET", "/api/layout/current")
        check("no overlay: the current layout is the owner's", st == 200 and json.loads(b)["ok"])
        check(
            "the board sync time is the owner's clock, summer and winter, and says so when unknown",
            [
                _clock_et(x, datetime.datetime(2026, 12, 25, 4, 0, tzinfo=datetime.timezone.utc))
                for x in (
                    "2026-12-24T21:55:03+00:00",
                    "2026-07-01T04:05:00Z",
                    "2026-12-24T21:55:03",
                    "2026-12-24T04:59:00Z",
                    "",
                    None,
                )
            ]
            == [
                "4:55 PM ET",
                "Jul 1, 12:05 AM ET",
                "4:55 PM ET",
                "Dec 23, 11:59 PM ET",
                "at an unknown time",
                "at an unknown time",
            ],
        )


        bad_ov = os.path.join(tmp, "overlay-bad")
        for wid, meta in (
            ("list-meta", "[1]"),
            ("bad-feeds", json.dumps({"id": "bad-feeds", "data": 5})),
            ("dict-feeds", json.dumps({"id": "dict-feeds", "data": [{"a": 1}]})),
            ("bad-entry", json.dumps({"id": "bad-entry", "entry": "../x.js"})),
            ("good-one", json.dumps({"id": "good-one", "data": ["hardware"]})),
        ):
            os.makedirs(os.path.join(bad_ov, "widgets", wid))
            with open(os.path.join(bad_ov, "widgets", wid, "widget.json"), "w") as f:
                f.write(meta)
        ov_saved = OVERLAY
        OVERLAY = os.path.realpath(bad_ov)
        try:
            ids = {w["id"] for w in catalog()}
            check(
                "overlay: malformed widget.json entries are skipped, the catalog still answers",
                "good-one" in ids and not ids & {"list-meta", "bad-feeds", "dict-feeds", "bad-entry"},
            )
        finally:
            OVERLAY = ov_saved

        def boot(extra, args=(), probe=None):
            pass
            p_port = _free_port()
            env = dict(os.environ, HOME=os.path.join(tmp, "child-home"), CONUCO_SITE="prod", **extra)
            for k in [
                k
                for k in env
                if k.startswith(("CONUCO_DASHBOARD_LAN", "CONUCO_DASHBOARD_TLS", "CONUCO_DASHBOARD_GRAFANA"))
            ]:
                env.pop(k)
            for k in ("CONUCO_OVERLAY", "CONUCO_LAYOUT", "CONUCO_LOCAL_MODELS"):
                if k not in extra:
                    env.pop(k, None)
            env.setdefault("CONUCO_LOCAL_MODELS", "1")
            env.setdefault("CONUCO_AUTH", "0")
            child = subprocess.Popen(
                [sys.executable, "-I", "-B", os.path.join(HERE, "server.py"), "--port", str(p_port)] + list(args),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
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
                    try:
                        child.wait(10)
                    except subprocess.TimeoutExpired:
                        child.kill()
                        try:
                            child.wait(60)
                        except subprocess.TimeoutExpired:
                            left_running.append(
                                "WARNING: test copy of the server (pid %d) has not ended after 70 s; "
                                "it ends when its read returns" % child.pid
                            )
                            print(left_running[-1], file=sys.stderr, flush=True)

        def call(p_port, method, path, body=None):


            c = http.client.HTTPConnection("127.0.0.1", p_port, timeout=60)
            c.request(
                method,
                path,
                body=body,
                headers={"Host": "127.0.0.1", "X-Conuco": "1", "Content-Type": "application/json"},
            )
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
            check(
                "local models off (child): the brief answers and carries no training run (or has no data here)",
                not brief.get("ok") or (brief["data"].get("training") or {}).get("run") is None,
            )
            check(
                "local models off (child): no status tile is the training tile",
                "training" not in json.dumps(status_doc.get("data") or {}).replace("training\\", ""),
            )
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
        st, b = req(
            "POST",
            "/api/admin/promote",
            json.dumps({"from": "dev", "to": "preprod"}),
            dict(W, Origin="http://127.0.0.1:%d" % port),
        )
        jd = json.loads(b)
        check(
            "admin promote files one runner request",
            st == 200 and jd["ok"] and os.path.isfile(os.path.join(CFG["runner"], "requests", jd["id"] + ".json")),
        )
        st, b = req("POST", "/api/admin/promote", json.dumps({"from": "dev", "to": "prod"}), W)
        check("promotion that skips pre-prod is refused", st == 400)
        st, b = req(
            "POST",
            "/api/admin/promote",
            json.dumps({"from": "preprod", "to": "prod"}),
            dict(W, Origin="http://127.0.0.1:%d" % (port + 1 if port < 65535 else port - 1)),
        )
        check("a write from another site's origin is refused", st == 403)

        global FRONTDOOR_PORT
        fd_real = FRONTDOOR_PORT
        fd_port = port + 1 if port < 65535 else port - 1
        try:
            FRONTDOOR_PORT = 0
            st, b = req("GET", "/api/frontdoor/allow?path=/api/data/register", None, {"Host": "127.0.0.1"})
            check("front door: with no CONUCO_FRONTDOOR_PORT the allow check does not exist", st != 204)
            FRONTDOOR_PORT = fd_port
            st, b = req("GET", "/api/frontdoor/allow?path=/api/data/register", None, {"Host": "127.0.0.1"})
            check("front door: the allow check says yes when the sign-in gate lets the request through", st == 204)
            st, b = req("GET", "/api/frontdoor/allow?path=/etc/passwd", None, {"Host": "127.0.0.1"})
            check("front door: the allow check takes only /api/data/<name>", st == 400)
            st, b = req(
                "POST",
                "/api/admin/promote",
                json.dumps({"from": "dev", "to": "preprod"}),
                dict(W, Origin="http://127.0.0.1:%d" % fd_port, Host="127.0.0.1:%d" % fd_port),
            )
            check(
                "front door: a write whose Origin and Host are the front door's passes the Origin check (not 403)",
                st != 403,
            )
            st, b = req(
                "POST",
                "/api/admin/promote",
                json.dumps({"from": "dev", "to": "preprod"}),
                dict(W, Origin="http://127.0.0.1:%d" % fd_port),
            )
            check("front door: the front door's Origin with this server's own Host is refused", st == 403)
            FRONTDOOR_PORT = 0
            st, b = req(
                "POST",
                "/api/admin/promote",
                json.dumps({"from": "dev", "to": "preprod"}),
                dict(W, Origin="http://127.0.0.1:%d" % fd_port),
            )
            check("front door: without the setting that Origin is still refused", st == 403)
        finally:
            FRONTDOOR_PORT = fd_real
        if EDITION == "tester":
            bm = _bridge()
            bm.NEUTRAL = False
            cfgx = bm.default_config()
            bm.NEUTRAL = True
            os.makedirs(CFG["bridge"], exist_ok=True)
            with open(os.path.join(CFG["bridge"], "bridge.json"), "w", encoding="utf-8") as f:
                json.dump(cfgx, f)
        task = {
            "type": "option",
            "owner_ai": "Claude",
            "context": "Which share fix goes first today?",
            "options": ["Remount", "Reboot"],
            "owner_choice": "A",
        }
        st, b = req("POST", "/api/bridge/task", json.dumps({"task": task}), W)
        check("a handoff task is recorded on a test site", st == 200 and json.loads(b)["ok"])
        st, b = req("GET", "/api/data/handoffs")
        hv = json.loads(b)["data"]
        check(
            "handoffs show counts, never the owner's choice",
            hv["shadow"]["periods"][0]["tasks"] == 1 and "Remount" not in b.decode(),
        )
        st, b = req("GET", "/api/data/bridge")
        check(
            "bridge settings and ladder are served on admin and test sites",
            st == 200 and json.loads(b)["ok"] and "ladder_names" in json.loads(b)["data"],
        )

        _bridge().log_upscale(
            CFG["bridge"], "dev", "alpha", "fix the share", "Remount the share now.", 0, "u-dev-20261114212100-a1b2c3"
        )
        if EDITION == "owner":
            check(
                "handoffs name the send target: a new chat in the Claude app",
                hv["send"]["id"] == "claude-chat" and hv["send"]["base"].startswith("claude://claude.ai/new?q="),
            )
            sent = {
                "id": "u-dev-20261114212100-a1b2c3",
                "target": "claude-chat",
                "via": "link",
                "edited": False,
                "chars": 22,
            }
        else:
            check("adopter: handoffs offer no send target, even when an old setting names one", hv["send"] is None)
            st, b = req(
                "POST",
                "/api/bridge/upscale-sent",
                json.dumps(
                    {
                        "id": "u-dev-20261114212100-a1b2c3",
                        "target": "claude-chat",
                        "via": "link",
                        "edited": False,
                        "chars": 22,
                    }
                ),
                W,
            )
            check("adopter: a send to a named provider is refused; only a copy is logged", st == 400)
            sent = {"id": "u-dev-20261114212100-a1b2c3", "target": "none", "via": "copy", "edited": False, "chars": 22}
        st, b = req("POST", "/api/bridge/upscale-sent", json.dumps(sent), W)
        st2, b2 = req("POST", "/api/bridge/upscale-sent", json.dumps(dict(sent, id="u-dev-20261114212100-ffffff")), W)
        st3, b3 = req("GET", "/api/data/upscale")
        uv = json.loads(b3)["data"]
        check(
            "a send (owner) or copy (adopter) is logged by id and counted; an unknown id is refused",
            st == 200
            and json.loads(b)["ok"]
            and st2 == 400
            and "Remount" not in b3.decode()
            and (uv["sent"] == 1 if EDITION == "owner" else (uv["copied"] == 1 and uv["sent"] == 0)),
        )
        st, b = req("POST", "/api/intake/discover", json.dumps({}), W)
        check("discovery route answers (needs boxes in the saved form)", st in (200, 400))
        ll = lock_lessons(
            {
                "lessons": [
                    {"id": "a", "title": "Open", "body": "x"},
                    {"id": "b", "title": "Paid one", "tier": "subscriber", "body": "secret text"},
                ]
            },
            False,
        )
        check(
            "subscriber-only lessons keep their title, lose their body and show locked",
            ll["locked_count"] == 1
            and ll["lessons"][1]["locked"]
            and "body" not in ll["lessons"][1]
            and ll["lessons"][0]["tier"] == "free"
            and "body" in ll["lessons"][0],
        )
        check(
            "subscribers see everything",
            lock_lessons({"lessons": [{"id": "b", "tier": "subscriber", "body": "y"}]}, True)["locked_count"] == 0,
        )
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
        for modname, filename in (
            ("conuco_sites", "conuco_sites.py"),
            ("conuco_ai_bridge", "ai_bridge.py"),
            ("conuco_discovery", "discovery.py"),
        ):
            if not os.path.isfile(os.path.join(HERE, filename)):
                continue
            import contextlib
            import io as _io

            buf = _io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = _mod(modname, filename).self_test()
            check("%s self-test (%s)" % (filename, buf.getvalue().strip().splitlines()[-1]), rc == 0)
        _ares = _apps().self_test()
        check(
            "apps.py self-test (%d of %d; failing: %s)"
            % (sum(1 for _, ok in _ares if ok), len(_ares), ", ".join(n for n, ok in _ares if not ok)[:200] or "none"),
            all(ok for _, ok in _ares),
        )
        check("apps feed is known and kept off the LAN view", "apps" in DATA and "apps" in LAN_BLOCKED_DATA)
        st, b = req("GET", "/metrics")
        mt = b.decode("utf-8")
        check(
            "metrics page",
            st == 200
            and 'conuco_dashboard_info{version="%s"} 1' % VERSION in mt
            and 'conuco_metrics_section_ok{section="cards"} 1' in mt
            and "conuco_cards_open" in mt
            and 'conuco_bot_cards{bot="Scout",result="pass"} 1' in mt
            and "TKT-" not in mt,
        )
        check(
            "metrics lines well formed",
            all(
                re.match(r"^(# (HELP|TYPE) \S+ .+|[a-z_]+(\{[^{}]*\})? -?[0-9.e+-]+)$", ln)
                for ln in mt.strip().split("\n")
            ),
        )
        st, b = req("GET", "/metrics", headers={"Host": "host.docker.test:8770"})
        check("metrics container host name served", st == 200)
        st, b = req("GET", "/metrics", headers={"Host": "evil.example"})
        check("metrics bad host 403", st == 403)
        mm = _Metrics()
        mm.add("x", 1, "h", {"a": 'q"u\\o\nt\re\x00'})
        mm.add("x", "nan", "h")
        mm.add("x", None, "h")
        check(
            "metrics label escaping",
            mm.text().split("\n")[2] == 'x{a="q\\"u\\\\o t e "} 1' and mm.text().count("\n") == 3,
        )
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
                    return self._out(
                        b'{"t": "conv", "v": 1}\n{"t": "piece", "c": "hi"}\n{"t": "done"}\n',
                        ctype="application/x-ndjson",
                    )
                self._out({"id": 7, "status": "queued"})

        fake = ThreadingHTTPServer(("127.0.0.1", 0), FakeConsole)
        threading.Thread(target=fake.serve_forever, daemon=True).start()
        old_console = CFG["console"]
        CFG["console"] = "http://127.0.0.1:%d" % fake.server_address[1]
        try:
            st, b = req("GET", "/api/console/status")
            check("console relay read", st == 200 and json.loads(b)["version"] == "fake" and seen[-1][2] is None)
            st, b = req(
                "POST",
                "/api/console/tasks",
                json.dumps({"prompt": "x"}),
                {"Content-Type": "application/json", "X-Conuco": "1"},
            )
            check(
                "console relay write carries header",
                st == 200 and json.loads(b)["id"] == 7 and seen[-1][:3] == ("POST", "/api/tasks", "1"),
            )
            st, b = req("POST", "/api/console/tasks", json.dumps({"prompt": "x"}), {"Content-Type": "application/json"})
            check("console write without header 403", st == 403)
            st, b = req("POST", "/api/console/sources/read", json.dumps({}), {"X-Conuco": "1"})
            check("console route not allowed 404", st == 404)
            st, b = req("GET", "/api/console/../../etc/passwd")
            check("console traversal 404", st == 404)
            st, b = req(
                "POST",
                "/api/console/chat",
                json.dumps({"message": "hi"}),
                {"Content-Type": "application/json", "X-Conuco": "1"},
            )
            check("console chat streams", st == 200 and b.count(b"\n") == 3 and b'"piece"' in b)
        finally:
            CFG["console"] = old_console
            fake.shutdown()
        srv.shutdown()
        _CACHE.clear()
        reg = hw_load()
        check(
            "hardware registry seeds 2 devices (tester: none)",
            [d["id"] for d in reg["devices"]] == ([] if EDITION == "tester" else ["mac-mini-shop", "home-nas"])
            and not reg["errors"],
        )
        check(
            "hardware launch URLs",
            hw_url("vnc", "h.example", 5900) == "vnc://h.example"
            and hw_url("https", "198.51.100.60", 5001) == "https://198.51.100.60:5001"
            and hw_url("smb", "198.51.100.60", 445, "home") == "smb://198.51.100.60/home"
            and hw_url("ssh", "h.example", 22, "", "u") == "ssh://u@h.example"
            and hw_url("rdp", "w1", 3389) == "rdp://full%20address=s:w1:3389",
        )
        check("hardware malformed entry refused", hw_validate({"id": "x"}, 0)[1] is not None)


        _hl = socket.socket()
        _hl.bind(("127.0.0.1", 0))
        _hl.listen(64)
        _hp = _hl.getsockname()[1]

        def _hdev(i, host):
            return {
                "id": "t%d" % i,
                "host": host,
                "aliases": [],
                "health": {"port": _hp, "timeout_ms": 2000},
                "actions": [],
            }

        _real_gai, _gai_calls = socket.getaddrinfo, []

        def _fake_gai(host, *a, **k):
            if not threading.current_thread().name.startswith("hw-dns"):
                return _real_gai(host, *a, **k)
            _gai_calls.append(host)
            if host == "down.hwtest.invalid" and _gai_calls.count(host) <= 2:
                raise socket.gaierror("no such host")
            if str(host).endswith(".hwtest.invalid"):
                return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 0))]
            return _real_gai(host, *a, **k)

        socket.getaddrinfo = _fake_gai
        try:
            _lit = hw_probe_all([_hdev(i, "127.0.0.1") for i in range(26)])
            check("hardware status: 26 address devices all reachable", sum(1 for r in _lit if r["reachable"]) == 26)
            check("hardware status: an address is never looked up", not _gai_calls)
            _nam = hw_probe_all([_hdev(i, "n%d.hwtest.invalid" % i) for i in range(26)])
            check(
                "hardware status: 26 named devices all reachable",
                sum(1 for r in _nam if r["reachable"]) == 26 and not any("error" in r for r in _nam),
            )
            _n = len(_gai_calls)
            hw_resolve("n0.hwtest.invalid")
            check("hardware lookup: a good answer is cached", len(_gai_calls) == _n)
            check(
                "hardware lookup: a failed answer is not cached",
                hw_resolve("down.hwtest.invalid") == [] and hw_resolve("down.hwtest.invalid") == ["127.0.0.1"],
            )
            _hang, _hung = threading.Event(), []

            def _slow_gai(host, *a, **k):
                if host == "hang.hwtest.invalid":
                    _hung.append(1)
                    _hang.wait(5)
                    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 0))]
                return _fake_gai(host, *a, **k)

            socket.getaddrinfo = _slow_gai
            _r = [hw_resolve("hang.hwtest.invalid", 0.1) for _ in range(12)]
            check(
                "hardware lookup: a hung name holds one worker, not one per poll",
                _r == [[]] * 12 and len(_hung) == 1 and hw_resolve("n1.hwtest.invalid") == ["127.0.0.1"],
            )
            _hang.set()
            _again = hw_resolve("hang.hwtest.invalid", 2.0)
            for _ in range(100):
                if not _HW_DNS_INFLIGHT:
                    break
                time.sleep(0.02)
            check("hardware lookup: a finished lookup frees its slot", _again == ["127.0.0.1"] and not _HW_DNS_INFLIGHT)
            socket.getaddrinfo = _fake_gai
            check(
                "hardware lookup: address literals",
                hw_literal("192.168.1.7") == "192.168.1.7"
                and hw_literal("[fe80::1%en0]") == "fe80::1"
                and hw_literal("nas.example") is None,
            )
        finally:
            socket.getaddrinfo = _real_gai
            _hl.close()
            _CACHE.clear()

        check(
            "lan cidr match",
            lan_client_ok("198.51.100.20", ["198.51.100.0/24"])
            and not lan_client_ok("203.0.113.5", ["198.51.100.0/24"])
            and lan_client_ok("::ffff:198.51.100.9", ["198.51.100.0/24"])
            and not lan_client_ok("junk", ["198.51.100.0/24"]),
        )

        gsaved, lsaved = dict(GRAFANA), dict(LAN)

        class _FakeGrafana(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _answer(self):
                if self.path.startswith("/d/conuco-shop/redir"):
                    loc = {"a": "//evil.test/x", "b": "/\\evil.test/x", "c": "/d/conuco-shop/shop"}[self.path[-1]]
                    self.send_response(302)
                    self.send_header("Location", loc)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                body = json.dumps(
                    {
                        "database": "ok",
                        "version": "13.3.0",
                        "method": self.command,
                        "path": self.path,
                        "host": self.headers.get("Host"),
                        "cookie": self.headers.get("Cookie"),
                        "data": {"activeTargets": [{"labels": {"job": "node"}, "health": "up"}]},
                    }
                ).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                self._answer()

            def do_POST(self):
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                self._answer()

        GRAFANA.update({"url": "http://127.0.0.1:9", "prom": "http://127.0.0.1:9"})
        _CACHE_M = d_metrics()
        check(
            "metrics stopped stack is red, not an error",
            _CACHE_M["state"] == "red" and len(_CACHE_M["panels"]) == 6 and not _CACHE_M["grafana"]["up"],
        )
        _CACHE.pop("metrics", None)
        fsrv = ThreadingHTTPServer(("127.0.0.1", 0), _FakeGrafana)
        threading.Thread(target=fsrv.serve_forever, daemon=True).start()
        GRAFANA.update(
            {
                "url": "http://127.0.0.1:%d" % fsrv.server_address[1],
                "prom": "http://127.0.0.1:%d" % fsrv.server_address[1],
            }
        )
        LAN.update({"clients": ["127.0.0.0/8"], "hosts": ["mini.test"]})
        psrv = GrafanaServer(("127.0.0.1", 0), GrafanaLan)
        threading.Thread(target=psrv.serve_forever, daemon=True).start()
        try:
            good_expr = sorted(grafana_exprs())[0]

            def qbody(**over):
                item = {
                    "refId": "A",
                    "datasource": {"type": "prometheus", "uid": GRAFANA_DS_UID},
                    "expr": good_expr,
                    "maxDataPoints": 800,
                    "intervalMs": 15000,
                }
                item.update(over.pop("item", {}))
                doc = {"queries": [item] * over.pop("n", 1), "from": "1794000000000", "to": "1794010800000"}
                doc.update(over)
                return json.dumps(doc).encode()

            def greq(method, path, host="mini.test", body=None, origin="https://mini.test:%d" % GRAFANA["lan_port"]):
                c = http.client.HTTPConnection("127.0.0.1", psrv.server_address[1], timeout=10)
                c.request(
                    method,
                    path,
                    body=(body if body is not None else qbody()) if method == "POST" else None,
                    headers={
                        "Host": host,
                        "Cookie": "grafana_session=x",
                        "Origin": origin,
                        "Content-Type": "application/json",
                    },
                )
                r = c.getresponse()
                raw = r.read()
                c.close()
                return r.status, raw, r.getheader("Location")

            st, raw, _ = greq("GET", "/d-solo/conuco-shop/shop?orgId=1&panelId=1&kiosk")
            got = json.loads(raw) if st == 200 else {}
            check(
                "grafana lan GET passes through, cookie dropped",
                st == 200
                and got.get("path", "").startswith("/d-solo/conuco-shop/shop?orgId=1")
                and got.get("cookie") is None
                and got.get("host", "").startswith("127.0.0.1:"),
            )
            check(
                "grafana lan panel query POST allowed",
                len(grafana_exprs()) >= 12 and greq("POST", "/api/ds/query")[0] == 200,
            )
            check(
                "grafana lan query outside the panels refused",
                greq("POST", "/api/ds/query", body=qbody(item={"expr": "up"}))[0] == 403
                and greq(
                    "POST", "/api/ds/query", body=qbody(item={"datasource": {"type": "prometheus", "uid": "other"}})
                )[0]
                == 403
                and greq(
                    "POST",
                    "/api/ds/query",
                    body=qbody(item={"datasource": {"type": "__expr__", "uid": GRAFANA_DS_UID}}),
                )[0]
                == 403
                and greq("POST", "/api/ds/query", body=qbody(n=9))[0] == 403
                and greq("POST", "/api/ds/query", body=qbody(item={"maxDataPoints": 500000}))[0] == 403
                and greq("POST", "/api/ds/query", body=qbody(to="1899999999999"))[0] == 403
                and greq("POST", "/api/ds/query", body=b"{}")[0] == 403
                and greq("POST", "/api/ds/query", body=b"[1")[0] == 403,
            )
            check(
                "grafana lan query from another origin refused",
                greq("POST", "/api/ds/query", origin="https://evil.test")[0] == 403
                and greq("POST", "/api/ds/query", origin="http://mini.test:%d" % GRAFANA["lan_port"])[0] == 403
                and greq("POST", "/api/ds/query", origin="https://mini.test:9999")[0] == 403
                and greq("POST", "/api/ds/query", origin="null")[0] == 403,
            )
            check(
                "grafana lan query fields are a closed list",
                greq("POST", "/api/ds/query", body=qbody(item={"datasourceId": 42}))[0] == 403
                and greq(
                    "POST",
                    "/api/ds/query",
                    body=qbody(
                        item={
                            "datasourceId": 1,
                            "range": True,
                            "instant": False,
                            "format": "time_series",
                            "legendFormat": "x",
                            "interval": "",
                        }
                    ),
                )[0]
                == 200
                and greq("POST", "/api/ds/query", body=qbody(item={"expr": ["up"]}))[0] == 403
                and greq("POST", "/api/ds/query", body=qbody(item={"instant": True}))[0] == 403
                and greq("POST", "/api/ds/query", body=qbody(item={"queryType": "sql"}))[0] == 403
                and greq("POST", "/api/ds/query", body=qbody(item={"exemplar": True}))[0] == 403
                and greq("POST", "/api/ds/query", body=qbody(item={"somethingNew": 1}))[0] == 403
                and greq("POST", "/api/ds/query", body=qbody(debug=True))[0] == 403
                and greq("POST", "/api/ds/query", body=qbody(**{"from": "9" * 400}))[0] == 403
                and greq("POST", "/api/ds/query", body=qbody(**{"from": 1794000000000}))[0] == 403,
            )
            check(
                "grafana lan annotations only for our dashboards, bounded",
                greq("GET", "/api/annotations?dashboardUID=conuco-ops&from=1794000000000&to=1794010800000&limit=100")[
                    0
                ]
                == 200
                and greq("GET", "/api/annotations")[0] == 403
                and greq("GET", "/api/annotations?dashboardUID=other")[0] == 403
                and greq("GET", "/api/annotations?dashboardUID=conuco-ops&limit=100000")[0] == 403
                and greq("GET", "/api/annotations?dashboardUID=conuco-ops&tags=x")[0] == 403
                and greq("GET", "/api/annotations?dashboardUID=conuco-ops&from=1794010800000&to=1794000000000")[0]
                == 403
                and greq("GET", "/api/annotations?dashboardUID=conuco-ops&from=1&to=1794000000000")[0] == 403
                and greq("GET", "/api/annotations?dashboardUID=conuco-ops&type=other")[0] == 403,
            )
            time.sleep(0.3)
            base_open = psrv.open_count("127.0.0.1")
            held = []
            for _ in range(GRAFANA_MAX_CONNS_PER_CLIENT - base_open):
                hc = http.client.HTTPConnection("127.0.0.1", psrv.server_address[1], timeout=10)
                hc.request("GET", "/api/health", headers={"Host": "mini.test"})
                hr = hc.getresponse()
                hr.read()
                held.append(hc)
            ninth = socket.create_connection(("127.0.0.1", psrv.server_address[1]), timeout=5)
            ninth.sendall(b"GET /api/health HTTP/1.1\r\nHost: mini.test\r\n\r\n")
            try:
                ninth_raw = ninth.recv(4096)
            except OSError:
                ninth_raw = b""
            ninth.close()
            other_ok = psrv.verify_request(object(), ("203.0.113.9", 1))
            for hc in held:
                hc.request("GET", "/api/health", headers={"Host": "mini.test"})
                hr = hc.getresponse()
                hr.read()
            still = hr.status
            for hc in held:
                hc.close()
            time.sleep(0.5)
            check(
                "grafana lan one client holds at most %d connections; the next is closed unanswered; others are admitted"
                % GRAFANA_MAX_CONNS_PER_CLIENT,
                ninth_raw == b"" and other_ok and still == 200 and psrv.open_count("127.0.0.1") <= base_open + 1,
            )
            old_req = GRAFANA_CONN_REQUESTS
            globals()["GRAFANA_CONN_REQUESTS"] = 3
            lc = http.client.HTTPConnection("127.0.0.1", psrv.server_address[1], timeout=10)
            seen_close = []
            try:
                for _ in range(3):
                    lc.request("GET", "/api/health", headers={"Host": "mini.test"})
                    lr = lc.getresponse()
                    lr.read()
                    seen_close.append((lr.getheader("Connection") or "").lower())
            finally:
                lc.close()
                globals()["GRAFANA_CONN_REQUESTS"] = old_req
            check("grafana lan a connection is closed after its request limit", seen_close == ["", "", "close"])
            pp = socket.create_connection(("127.0.0.1", psrv.server_address[1]), timeout=10)
            pp.sendall(
                b"DELETE /api/x HTTP/1.1\r\nHost: mini.test\r\nContent-Length: 4\r\n\r\nabcd"
                b"GET /api/health HTTP/1.1\r\nHost: mini.test\r\n\r\n"
            )
            ppraw = b""
            while True:
                part = pp.recv(65536)
                if not part:
                    break
                ppraw += part
            pp.close()
            pq = socket.create_connection(("127.0.0.1", psrv.server_address[1]), timeout=10)
            pq.sendall(
                b"POST /api/ds/query HTTP/1.1\r\nHost: mini.test\r\nContent-Length: 2\r\nContent-Length: 2\r\n\r\n{}"
                b"GET /api/health HTTP/1.1\r\nHost: mini.test\r\n\r\n"
            )
            pqraw = b""
            while True:
                part = pq.recv(65536)
                if not part:
                    break
                pqraw += part
            pq.close()
            check(
                "grafana lan a second request sent behind a refusal or bad framing gets no answer",
                ppraw.count(b"HTTP/1.1 ") == 1
                and ppraw.startswith(b"HTTP/1.1 403")
                and b"database" not in ppraw
                and pqraw.count(b"HTTP/1.1 ") == 1
                and pqraw.startswith(b"HTTP/1.1 400")
                and b"database" not in pqraw,
            )
            check(
                "grafana lan routes outside the panels refused",
                greq("GET", "/api/datasources/proxy/uid/conuco-prom/api/v1/query?query=up")[0] == 403
                and greq("GET", "/api/search")[0] == 403
                and greq("GET", "/api/datasources")[0] == 403
                and greq("GET", "/d/other-board/x")[0] == 403
                and greq("GET", "/explore")[0] == 403
                and greq("GET", "/public/build/app.js")[0] == 200
                and greq("GET", "/api/dashboards/uid/conuco-ops")[0] == 200,
            )
            check(
                "grafana lan other POST refused",
                greq("POST", "/login")[0] == 403 and greq("POST", "/api/dashboards/db")[0] == 403,
            )
            check(
                "grafana lan wrong host 421, DELETE 403",
                greq("GET", "/", host="other.test")[0] == 421 and greq("DELETE", "/api/x")[0] == 403,
            )
            check(
                "grafana lan encoded traversal 404",
                greq("GET", "/public/%2e%2e/%2e%2e/etc/passwd")[0] == 404
                and greq("GET", "/public/%252e%252e/x")[0] == 404,
            )
            bt = tempfile.mkdtemp(prefix="dash-blank-")
            for nm, body in (
                ("ascii", b" " * 100001),
                ("nbsp", "\u00a0".encode("utf-8") * 50001),
                ("em-space", "\u2003".encode("utf-8") * 33334),
            ):
                bp = os.path.join(bt, nm + ".md")
                with open(bp, "wb") as f_blank:
                    f_blank.write(body)
                check(
                    "tile tail: a %s-blank file longer than the window gives no lines" % nm,
                    _bi_lines(bp, newest=True) == [],
                )
            for nm, body, want in (
                (
                    "long entry, then a Unicode-blank line",
                    b"- " + b"x" * 100500 + "\n\u00a0".encode("utf-8"),
                    ["x" * 300],
                ),
                ("long entry, then a rule", b"- " + b"x" * 100500 + b"\n---\n", ["x" * 300]),
                ("long entry, then a short one", b"x" * 100500 + b"\n- newest\n", ["newest"]),
                ("blank line longer than the window, then a heading", b" " * 100500 + b"\n# Heading\n", []),
                ("blank line longer than the window, then a rule", b" " * 100500 + b"\n---\n", []),
                ("heading longer than the window", b"# " + b"x" * 100500 + b"\n", []),
                ("entry longer than both windows", b"- " + b"x" * 1000500 + b"\n", []),
                ("line that starts exactly on the window", b"- old\n- " + b"y" * 99997 + b"\n", ["y" * 300]),
                ("stray byte at the start", b"\x80- damaged\n", []),
                ("stray byte exactly on the window", b"- old\n\x80" + b"y" * 99998 + b"\n", ["old"]),
                ("bad bytes only", b"\xff\xfe", []),
                ("bad line after a good one", b"- good\n- b\xffd\n", ["good"]),
            ):
                bp = os.path.join(bt, nm + ".md")
                with open(bp, "wb") as f_blank:
                    f_blank.write(body)
                check("tile tail: %s: only whole, readable entries show" % nm, _bi_lines(bp, newest=True) == want)
            lq_now = datetime.datetime.now(datetime.timezone.utc)
            lq_at = lq_now - datetime.timedelta(minutes=40)
            lq = {
                "at": lq_at.isoformat(),
                "next_due_at": (lq_at + datetime.timedelta(minutes=45)).isoformat(),
                "models": {
                    "alpha": {"done_60m": 38, "failed_60m": 0, "idle_min": 1},
                    "beta": {"done_60m": 0, "failed_60m": 19, "idle_min": 158},
                },
                "alert": None,
            }

            def lqt(d, at=lq_at, now=lq_now):
                return local_queue_settle(_tile("localq", "areas", "x", "y", "#"), d, at, "f", now)

            t1, t2 = lqt(lq), lqt(dict(lq, alert="queue silent 30 min"))
            t2b, t2c = lqt(dict(lq, model_alert="beta down")), lqt(dict(lq, recovery_request={"id": "r1"}))
            t3 = lqt(dict(lq, models={"alpha": {"done_60m": 3, "failed_60m": 0}}))
            edge = lq_at + datetime.timedelta(minutes=60)
            t_at = lqt(lq, now=edge)
            t_after = lqt(lq, now=edge + datetime.timedelta(seconds=1))
            young = lq_now - datetime.timedelta(minutes=10)
            t_young = lqt(dict(lq, next_due_at=(young - datetime.timedelta(minutes=20)).isoformat()), at=young)
            t4 = lqt(
                dict(lq, next_due_at=(lq_at + datetime.timedelta(hours=5)).isoformat()),
                now=lq_at + datetime.timedelta(hours=2, seconds=1),
            )
            t5 = lqt(dict(lq, models={}))
            t6 = lqt(dict(lq, models={"beta": None}))
            t7 = lqt(dict(lq, models={"beta": {"done_60m": 1, "failed_60m": "x"}}))
            check(
                "local queue tile: colours (failed amber; alert, model alert, recovery request red; clean green)",
                t1["value"] == 19
                and t1["colour"] == "amber"
                and t1["state"] == "live"
                and t2["colour"] == "red"
                and t2b["colour"] == "red"
                and t2c["colour"] == "red"
                and t3["colour"] == "green"
                and t3["value"] == 0,
            )
            t_half = lqt(lq, now=edge + datetime.timedelta(seconds=0.5))
            t_zero = lqt(dict(lq, next_due_at=(lq_at - datetime.timedelta(minutes=20)).isoformat()))
            check(
                "local queue tile: half a second past the expiry is stale; an expiry of 0 stays 0",
                t_half["state"] == "stale" and t_zero["max_age_s"] == 0 and t_zero["state"] == "stale",
            )
            check(
                "local queue tile: live through next_due_at + 15 min, stale one second later; capped at 2 h; "
                "a young reading past its own due time is stale",
                t_at["state"] == "live"
                and t_after["state"] == "stale"
                and t4["state"] == "stale"
                and t_young["state"] == "stale"
                and t1["max_age_s"] == 3600,
            )
            check(
                "local queue tile: no models, a null model or a non-number count is No data, never green",
                t5["state"] == t6["state"] == t7["state"] == "nodata" and t6["value"] is None,
            )
            js = read_text(os.path.join(HERE, "static", "app.js"))
            check(
                "page: the large Brain feeds are fetched once and shared for five minutes, a failed fetch not kept (1.58.0)",
                "HEAVY_FEEDS = {brain_index: 1, brain_graph: 1, lessons: 1}" in js
                and "now - h.at < (HEAVY_FEEDS[name] ? HEAVY_LIFE_MS : 2000)" in js
                and "delete heavy[name]" in js
                and js.count('fetch("/api/data/" + name') == 1,
            )
            m_js = re.search(r"  function sbTileState\(t, nowMs, pageMaxAge\) \{.*?\n  \}\n", js, re.S)
            js_ok = None
            if m_js and os.path.exists("/usr/bin/osascript"):
                base = datetime.datetime(2026, 12, 2, 12, 0, 0, 800000, tzinfo=datetime.timezone.utc)
                t_rend = local_queue_settle(
                    _tile("localq", "areas", "x", "y", "#"),
                    dict(lq, at=base.isoformat(), next_due_at=(base + datetime.timedelta(minutes=45)).isoformat()),
                    base,
                    "f",
                    base + datetime.timedelta(minutes=40),
                )
                ms = lambda d: int(d.timestamp() * 1000)
                dl = base + datetime.timedelta(minutes=60)
                cases = [
                    [t_rend, ms(base + datetime.timedelta(minutes=40)), 900, "live"],
                    [
                        {"state": "live", "data_at": t_rend["data_at"]},
                        ms(base + datetime.timedelta(minutes=40)),
                        900,
                        "stale",
                    ],
                    [t_rend, ms(dl) - 500, 900, "live"],
                    [t_rend, ms(dl) + 500, 900, "stale"],
                    [dict(t_rend, expires_at=base.isoformat(timespec="milliseconds")), ms(base) + 1000, 900, "stale"],
                ]
                prog = (
                    m_js.group(0)
                    + "\nvar c = "
                    + json.dumps(cases)
                    + ";\nJSON.stringify(c.map(function (x) { return sbTileState(x[0], x[1], x[2]).state === x[3]; }));"
                )
                try:
                    out_js = subprocess.run(
                        ["/usr/bin/osascript", "-l", "JavaScript", "-e", prog],
                        capture_output=True,
                        text=True,
                        timeout=30,
                    ).stdout.strip()
                    js_ok = json.loads(out_js) == [True] * len(cases)
                except Exception:
                    js_ok = False
            check(
                "local queue tile: the page's own state rule (run in JavaScript): a 40-minute queue reading stays Live, "
                "an equally old ordinary tile is Stale, live 0.5 s before the exact expiry and stale 0.5 s after, "
                "zero expiry stale after 1 s",
                m_js is not None and js_ok is not False,
            )

            m_core = re.search(r"  function runsCore\(\) \{.*?\n  \}\n", js, re.S)
            core_ok = None
            if m_core and os.path.exists("/usr/bin/osascript"):
                prog = (
                    m_core.group(0)
                    + r"""
var C = runsCore(), out = [];
var wk = [{week: "11-23", week_of: "2026-11-23", by_service: {Claude: 4, Alpha: 2}},
  {week: "11-30", week_of: "2026-11-30", by_service: {Claude: 10, Grok: 6, Alpha: 4, unknown: 5}},
  {week: "12-07", week_of: "2026-12-07", by_service: {Claude: 6, Grok: 9, Beta: 3, script: 3, unknown: 1, Muse: 0}}];
var g = C.weekGrid(wk, 6);
out.push(g.models.join(",") === "Claude,Grok,Alpha,Beta,script,unknown");
out.push(JSON.stringify(g.totals) === "[6,25,22]" && g.cell("Grok", 0) === 0 && g.local[2] === 6 && g.named[2] === 21);
out.push(C.weekGrid(wk, 2).weeks.join(",") === "11-30,12-07" && C.weekGrid([null, 3].concat(wk), 6).weeks.length === 3);
var h = C.headline(wk, new Date("2026-12-09T12:00:00").getTime());
out.push(h.units === 22 && h.last === 25 && h.change === -12 && h.top === "Grok" && h.topUnits === 9 && h.day === 3 && h.partial === true && h.pace === 51 && h.paceChange === 105);
out.push(Math.abs(h.localShare - 6 / 21) < 1e-9);
out.push(C.headline([], 0).units === null && C.headline([], 0).top === null);
out.push(C.where("Beta") === "local" && C.where("alpha") === "local" && C.where("Claude") === "cloud" && C.where("unknown") === "not named");
out.push(C.color("Claude").indexOf("var(--ds-series-1,") === 0 && C.color("Brandnew").indexOf("var(--ds-series-other") === 0 && C.color("", 1).indexOf("var(--ds-series-2,") === 0);
out.push(C.incidentType("Expected-jobs check alerts 2026-12-09 (TKT-1498)") === "Expected-jobs check alerts" && C.incidentType("Outage recoveries 2026-12-05") === "Outage recoveries" && C.incidentType("Incident: fence failed ()") === "Incident: fence failed");
var now = new Date("2026-12-09T12:00:00").getTime();
var gi = C.groupIncidents([{at: "2026-12-09T08:35:08-05:00", title: "Expected-jobs check alerts 2026-12-09 (TKT-1498)", card: "TKT-1498"},
  {at: "2026-12-04T17:05:30-05:00", title: "Expected-jobs check alerts 2026-12-04 (TKT-1498)", card: "TKT-1498"},
  {at: "2026-12-07T08:12:16-05:00", title: "Outage recoveries 2026-12-07"}, {at: "bad", title: "Outage recoveries 2026-11-01"},
  {at: "2026-11-20T08:00:00-05:00", title: "Fleet health alerts 2026-11-20 (TKT-1856)"}], now);
out.push(gi.length === 3 && gi[0].type === "Expected-jobs check alerts" && gi[0].week === 1 && gi[0].last7 === 2 && gi[0].total === 2);
out.push(gi[1].type === "Outage recoveries" && gi[1].total === 2 && gi[1].week === 1 && gi[2].week === 0 && gi[2].last7 === 0);
var a1 = C.age(new Date(now - 600000).toISOString(), now, 1800), a2 = C.age(new Date(now - 7200000).toISOString(), now, 1800), a3 = C.age(null, now);
out.push(a1.stale === false && a1.text === "10 min ago" && a2.stale === true && a2.text === "2 h ago" && a3.stale === true);
out.push(C.when("2026-12-09T08:35:08", now).indexOf("Wed") === 0 && C.when("2026-12-02T08:35:08", now).indexOf("Dec 2") === 0 && C.when("x", now) === "");
JSON.stringify(out);"""
                )
                try:
                    out_c = subprocess.run(
                        ["/usr/bin/osascript", "-l", "JavaScript", "-e", prog],
                        capture_output=True,
                        text=True,
                        timeout=30,
                    ).stdout.strip()
                    core_ok = json.loads(out_c)
                except Exception:
                    core_ok = False
            check(
                "runs core (run in JavaScript): models grouped cloud, local, not named; weekly totals, local share; headline "
                "this week vs last with a partial week; incidents grouped by type with week and 7-day counts; age and "
                "staleness; local times in words: %s" % core_ok,
                m_core is not None and (core_ok is None or core_ok == [True] * 13),
            )
            cs = containers_summary(
                {"a": 0.9, "b": 0.2, "c": 0.1, "d": 0.05, "e": 0.01, "f": 0.0, "g": 0.0},
                {"a": 1, "b": 2, "c": 3, "d": 4, "e": 5, "f": 300, "g": 1},
                1000,
                {n: [[0, 0.1], [300, 0.2]] for n in "abcdefg"},
                None,
            )
            check(
                "containers: top three by CPU plus any over a threshold; history is the top five and other",
                cs["shown"] == ["a", "b", "c", "f"]
                and cs["over"] == ["a", "f"]
                and [h["name"] for h in cs["cpu_hist"]] == ["a", "b", "c", "d", "e", "other"]
                and cs["cpu_hist"][-1]["points"] == [[0, 0.2], [300, 0.4]]
                and cs["mem_hist"] == [],
            )
            check(
                "containers: no memory total leaves the share empty, not zero",
                containers_summary({"a": 0.1}, {"a": 5}, None)["rows"][0]["mem_share"] is None,
            )
            check(
                "grafana lan off-site redirect not passed on",
                greq("GET", "/d/conuco-shop/redira")[0] == 302
                and greq("GET", "/d/conuco-shop/redira")[2] is None
                and greq("GET", "/d/conuco-shop/redirb")[2] is None
                and greq("GET", "/d/conuco-shop/redirc")[2] == "/d/conuco-shop/shop",
            )
            kc = http.client.HTTPConnection("127.0.0.1", psrv.server_address[1], timeout=10)
            codes = []
            for _ in range(3):
                kc.request("GET", "/api/health", headers={"Host": "mini.test"})
                kr = kc.getresponse()
                kr.read()
                codes.append((kr.status, kr.version))
            kc.close()
            check("grafana lan keep-alive serves three requests on one connection", codes == [(200, 11)] * 3)

            def gclose(method, path, extra):
                c = http.client.HTTPConnection("127.0.0.1", psrv.server_address[1], timeout=10)
                c.putrequest(method, path, skip_host=True)
                c.putheader("Host", "mini.test")
                for k, v in extra.items():
                    c.putheader(k, v)
                c.endheaders()
                r = c.getresponse()
                r.read()
                c.close()
                return r.status, (r.getheader("Connection") or "").lower()

            check(
                "grafana lan chunked, Expect and GET-with-body refused and closed",
                gclose("POST", "/api/ds/query", {"Transfer-Encoding": "chunked"}) == (400, "close")
                and gclose("POST", "/api/ds/query", {"Expect": "100-continue", "Content-Length": "2"}) == (417, "close")
                and gclose("GET", "/api/health", {"Content-Length": "5"}) == (400, "close"),
            )
            check(
                "grafana lan Content-Length must be one plain number",
                gclose("POST", "/api/ds/query", {"Content-Length": "+2"})[0] == 400
                and gclose("POST", "/api/ds/query", {})[0] == 400
                and gclose("POST", "/api/ds/query", {"Content-Length": "2", "content-length": "3"}) == (400, "close"),
            )
            ex = socket.create_connection(("127.0.0.1", psrv.server_address[1]), timeout=10)
            ex.sendall(
                b"POST /api/ds/query HTTP/1.1\r\nHost: mini.test\r\nExpect: 100-continue\r\nContent-Length: 2\r\n\r\n"
            )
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
            check(
                "grafana lan Expect gets no 100 Continue, HEAD refusal has no body",
                b" 100 " not in exraw
                and exraw.startswith(b"HTTP/1.1 417")
                and exraw.count(b"HTTP/1.") == 1
                and hdraw.startswith(b"HTTP/1.1 403")
                and hdraw.endswith(b"\r\n\r\n"),
            )
            check(
                "grafana lan refused methods close the connection",
                gclose("DELETE", "/api/x", {"Content-Length": "9"}) == (403, "close")
                and gclose("PUT", "/api/x", {}) == (403, "close")
                and gclose("POST", "/login", {"Content-Length": "9"}) == (403, "close"),
            )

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
            check(
                "lan refusal is the only answer on the wire (client outside the networks gets no content)",
                w1.count(b"HTTP/1.") == 1
                and w1.startswith(b"HTTP/1.0 403")
                and b"version" not in w1
                and w2.count(b"HTTP/1.") == 1
                and b" 403 " in w2.split(b"\r\n")[0]
                and b"database" not in w2,
            )
            check("grafana lan client outside the allowed networks 403", greq("GET", "/")[0] == 403)
        finally:
            psrv.shutdown()
            fsrv.shutdown()
            GRAFANA.clear()
            GRAFANA.update(gsaved)
            LAN.clear()
            LAN.update(lsaved)
            _CACHE.pop("metrics", None)
        saved = dict(LAN)
        LAN.update({"clients": ["127.0.0.0/8"], "hosts": ["mini.test"]})
        lsrv = ThreadingHTTPServer(("127.0.0.1", 0), LanHandler)
        threading.Thread(target=lsrv.serve_forever, daemon=True).start()
        try:

            def lreq(method, path, host="mini.test"):
                c = http.client.HTTPConnection("127.0.0.1", lsrv.server_address[1], timeout=10)
                c.request(
                    method,
                    path,
                    body=b"{}" if method == "POST" else None,
                    headers={"Host": host, "X-Conuco": "1", "Content-Type": "application/json"},
                )
                r = c.getresponse()
                r.read()
                c.close()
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
            check(
                "lan serves listed routes only",
                lreq("GET", "/api/data/freeze") == 200
                and lreq("GET", "/api/data/%68oldings") == 404
                and lreq("GET", "/api/hardware/rdp/x/1") == 403
                and lreq("GET", "/api/nope") == 403
                and lreq("GET", "/static//x") == 404
                and lreq("GET", "/api/data/nope") == 403,
            )
            check(
                "lan route shapes",
                lreq("GET", "/api/card/TKT-12/extra") == 403
                and lreq("GET", "/api/layout/a/b") == 403
                and lreq("GET", "/static/.hidden") == 403
                and lreq("GET", "/static/app.js") == 200
                and lreq("GET", "/api/layout/" + up_layout) == 200
                and lreq("GET", "/api/card/TKT-12") in (200, 404),
            )
            check(
                "lan refuses every other method",
                all(lreq(mth, "/healthz") == 403 for mth in ("PUT", "PATCH", "OPTIONS", "HEAD")),
            )

            def lwire(raw):
                sk = socket.create_connection(("127.0.0.1", lsrv.server_address[1]), timeout=10)
                sk.sendall(raw)
                got = b""
                while True:
                    part = sk.recv(65536)
                    if not part:
                        break
                    got += part
                sk.close()
                return got

            wires = [
                lwire(b"GET /healthz HTTP/1.0\r\nHost: evil.test\r\n\r\n"),
                lwire(b"GET /api/data/holdings HTTP/1.0\r\nHost: mini.test\r\n\r\n"),
                lwire(b"POST /api/approve HTTP/1.0\r\nHost: mini.test\r\nContent-Length: 2\r\n\r\n{}"),
                lwire(b"PUT /healthz HTTP/1.0\r\nHost: mini.test\r\n\r\n"),
            ]
            check(
                "lan refusals are the only answer on the wire (host, blocked route, POST, PUT)",
                all(w.count(b"HTTP/1.") == 1 and b"version" not in w and b'holdings"' not in w for w in wires)
                and [w.split(b" ")[1] for w in wires] == [b"421", b"403", b"403", b"403"],
            )
            LAN["clients"] = ["10.0.0.0/8"]
            check("lan client outside cidr refused", lreq("GET", "/healthz") == 403)
        finally:
            lsrv.shutdown()
            LAN.clear()
            LAN.update(saved)
        saved = dict(LAN)
        LAN["clients"] = []
        check("lan off unless fully configured", start_lan() is None)
        LAN.clear()
        LAN.update(saved)

        moved = os.environ.get("CONUCO_HOME")
        try:
            os.environ["CONUCO_HOME"] = os.path.join(tmp, "moved")
            check(
                "one folder: CONUCO_HOME moves the settings, the accounts and the agents together",
                conuco_home("brand.json") == os.path.join(tmp, "moved", "brand.json")
                and (os.environ.get("CONUCO_ACCOUNTS") or _auth.accounts_path() == conuco_home("accounts.json"))
                and _adopter().home() == os.path.join(tmp, "moved"),
            )
            if EDITION == "tester":
                away = os.path.join(tmp, "away")
                os.mkdir(away)
                press = (
                    "import importlib.util as u, json, sys; s = u.spec_from_file_location('d', sys.argv[1]); "
                    "m = u.module_from_spec(s); s.loader.exec_module(m); "
                    "print(json.dumps(m.killswitch_set({'act': 'stop'})))"
                )
                run = subprocess.run(
                    [sys.executable, "-I", "-B", "-c", press, os.path.abspath(__file__)],
                    env=dict(os.environ, HOME=away),
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                check(
                    "one folder: the kill switch writes there and nothing lands in the home folder",
                    '"saved": true' in run.stdout
                    and os.path.isfile(os.path.join(tmp, "moved", "runner", "KILL.json"))
                    and not os.listdir(away),
                )
        finally:
            os.environ.pop("CONUCO_HOME", None)
            if moved is not None:
                os.environ["CONUCO_HOME"] = moved

        msaved = dict(MOBILE)
        try:
            base_cfg = dict(
                MOBILE, addr="100.64.0.1", hosts=["mini.tailnet.example"], cert="c", key="k", clients=["100.64.0.0/10"]
            )
            check("phone view: a tailnet address is accepted", mobile_problem(base_cfg) == "")
            envf = os.path.join(tmp, "dashboard-mobile.env")
            with open(envf, "w") as f:
                f.write(
                    "# saved by phone-setup.sh\nCONUCO_DASHBOARD_MOBILE_ADDR=100.64.0.1\nCONUCO_DASHBOARD_MOBILE_HOSTS=mini.tailnet.example,100.64.0.1\n"
                )
            os.chmod(envf, 0o600)
            got, why = mobile_env_file(envf, environ={})
            got2, _ = mobile_env_file(envf, environ={"CONUCO_DASHBOARD_MOBILE_ADDR": "100.64.0.9"})
            os.chmod(envf, 0o666)
            got3, why3 = mobile_env_file(envf, environ={})
            os.chmod(envf, 0o600)
            with open(envf, "a") as f:
                f.write("PATH=/tmp\n")
            got4, why4 = mobile_env_file(envf, environ={})
            check(
                "phone settings file: read when the environment sets none; others-writable or foreign keys refuse it all",
                got.get("CONUCO_DASHBOARD_MOBILE_ADDR") == "100.64.0.1"
                and why == ""
                and got2 == {}
                and got3 == {}
                and "refused" in why3
                and got4 == {}
                and "refused" in why4
                and mobile_env_file(os.path.join(tmp, "none.env"), environ={}) == ({}, ""),
            )
            check(
                "phone view: never on the home network or every address",
                "not a tailnet" in mobile_problem(dict(base_cfg, addr="198.51.100.32"))
                and "not a tailnet" in mobile_problem(dict(base_cfg, addr="0.0.0.0"))
                and "outside the tailnet" in mobile_problem(dict(base_cfg, clients=["10.50.0.0/16"]))
                and "outside the tailnet" in mobile_problem(dict(base_cfg, clients=["100.64.0.0/10", "0.0.0.0/0"])),
            )
            check(
                "phone view: off unless configured",
                mobile_problem(dict(base_cfg, cert="")) == "not configured"
                and mobile_problem(dict(base_cfg, port=8778, enrol_port=8778)).startswith("the three"),
            )
            MOBILE.update({"addr": "", "cert": ""})
            check(
                "phone view: start refuses without settings",
                start_mobile() is False and MOBILE_STATE.get("dashboard") == "off",
            )
            man = json.load(open(os.path.join(HERE, "static", "manifest.webmanifest")))
            sizes = {}
            for ic in man.get("icons", []):
                with open(os.path.join(HERE, ic["src"].lstrip("/")), "rb") as f:
                    head = f.read(24)
                sizes[ic["src"]] = (
                    head[:8] == b"\x89PNG\r\n\x1a\n",
                    int.from_bytes(head[16:20], "big"),
                    int.from_bytes(head[20:24], "big"),
                    ic["sizes"],
                )
            check(
                "phone app manifest is installable (name, standalone, start inside scope, 192 and 512 PNG icons, maskable)",
                man.get("name")
                and man.get("short_name")
                and man.get("display") == "standalone"
                and man.get("start_url", "").startswith(man.get("scope", "/"))
                and all(ok and "%dx%d" % (w, h) == sz for ok, w, h, sz in sizes.values())
                and {"192x192", "512x512"} <= {v[3] for v in sizes.values()}
                and any(ic.get("purpose") == "maskable" for ic in man["icons"]),
            )
            swtext = open(os.path.join(HERE, "static", "sw.js")).read()
            check(
                "phone app service worker shell matches this version and never stores /api/",
                ('"conuco-shell-%s"' % VERSION) in swtext and 'indexOf("/api/") === 0' in swtext,
            )
            idx = open(os.path.join(HERE, "static", "index.html")).read()
            check(
                "phone app index links the manifest and the home-screen icon",
                'rel="manifest" href="/manifest.webmanifest"' in idx and 'rel="apple-touch-icon"' in idx,
            )
            MOBILE.update({"clients": ["127.0.0.0/8"], "hosts": ["phone.test"]})
            msrv = ThreadingHTTPServer(("127.0.0.1", 0), MobileHandler)
            threading.Thread(target=msrv.serve_forever, daemon=True).start()

            def mreq(method, path, host="phone.test", port=None):
                c = http.client.HTTPConnection("127.0.0.1", port or msrv.server_address[1], timeout=10)
                c.request(method, path, body=b"{}" if method == "POST" else None, headers={"Host": host})
                r = c.getresponse()
                b = r.read()
                c.close()
                return r.status, r.getheader("Content-Type") or "", b, r.getheader("Content-Security-Policy") or ""

            try:
                st, ct, b, csp = mreq("GET", "/")
                check("phone view serves the app page with the manifest", st == 200 and b'rel="manifest"' in b)
                check(
                    "phone view frames only its own Grafana port",
                    ("https://phone.test:%d" % MOBILE["grafana_port"]) in csp,
                )
                st, ct, b, _ = mreq("GET", "/manifest.webmanifest")
                check(
                    "phone view serves the manifest as a web app manifest",
                    st == 200 and ct.startswith("application/manifest+json"),
                )
                st, ct, b, _ = mreq("GET", "/sw.js")
                check(
                    "phone view serves the service worker as JavaScript", st == 200 and ct.startswith("text/javascript")
                )
                check(
                    "phone view serves the icons",
                    all(mreq("GET", ic["src"])[0] == 200 for ic in man["icons"])
                    and mreq("GET", "/static/apple-touch-icon.png")[0] == 200,
                )
                check(
                    "phone view: health and allowed data served",
                    mreq("GET", "/healthz")[0] == 200 and mreq("GET", "/api/data/freeze")[0] == 200,
                )
                check(
                    "phone view: writes, blocked data and other hosts refused",
                    mreq("POST", "/api/approve")[0] == 403
                    and mreq("GET", "/api/data/mobile")[0] == 403
                    and mreq("GET", "/api/data/holdings")[0] == 403
                    and mreq("GET", "/api/console/status")[0] == 403
                    and mreq("GET", "/healthz", host="mini.conuco.example")[0] == 421,
                )

                def mpost(path, origin="https://phone.test:%d" % MOBILE["port"], conuco="1", body=b"{}"):
                    c = http.client.HTTPConnection("127.0.0.1", msrv.server_address[1], timeout=10)
                    hd = {"Host": "phone.test", "Content-Type": "application/json"}
                    if origin:
                        hd["Origin"] = origin
                    if conuco:
                        hd["X-Conuco"] = conuco
                    c.request("POST", path, body=body, headers=hd)
                    r = c.getresponse()
                    rb = r.read()
                    c.close()
                    return r.status, rb


                st, rb = mpost("/api/bridge/upscale-sent", body=b'{"id": "u-x"}')
                check(
                    "phone view: the Upscaler's writes pass the phone gates (refused only by the write itself)",
                    st == (400 if "/api/bridge/upscale-sent" in SITE_WRITES and LOCAL_MODELS else 404)
                    and b"phone" not in rb
                    and b"origin" not in rb,
                )
                check(
                    "phone view: an Upscaler write from another origin, with none, or without X-Conuco is refused",
                    mpost("/api/bridge/upscale-sent", origin="https://evil.test:%d" % MOBILE["port"])[0] == 403
                    and mpost("/api/bridge/upscale-sent", origin="http://phone.test:%d" % MOBILE["port"])[0] == 403
                    and mpost("/api/bridge/upscale-sent", origin="")[0] == 403
                    and mpost("/api/bridge/upscale-sent", conuco="")[0] == 403,
                )
                check(
                    "phone view: every other write is still refused, with the right origin too",
                    all(
                        mpost(w)[0] == 403
                        for w in (
                            "/api/bridge/save",
                            "/api/bridge/task",
                            "/api/shadow/reveal",
                            "/api/approve",
                            "/api/killswitch/set",
                            "/api/intake/save",
                            "/api/launch",
                        )
                    ),
                )
                check(
                    "phone view: the Upscaler feed is served when local models are on; the LAN view still refuses it",
                    mreq("GET", "/api/data/handoffs")[0] == (200 if "handoffs" in DATA else 403)
                    and not LanHandler.lan_route_ok(None, "/api/data/handoffs")
                    and mreq("GET", "/api/data/bridge")[0] == 403,
                )


                gate_mobile_real = MOBILE_GATE
                MOBILE_GATE = _auth.Gate(
                    _auth.Store(os.path.join(tmp, "phone-acct", "accounts.json")),
                    _auth.Sessions(),
                    lambda ip: False,
                    secure=True,
                )
                try:

                    def mcall(method, path, cookie="", body=None, origin="https://phone.test:%d" % MOBILE["port"]):
                        c = http.client.HTTPConnection("127.0.0.1", msrv.server_address[1], timeout=20)
                        hd = {"Host": "phone.test", "Content-Type": "application/json", "X-Conuco": "1"}
                        if origin:
                            hd["Origin"] = origin
                        if cookie:
                            hd["Cookie"] = cookie
                        c.request(
                            method,
                            path,
                            body=body if body is not None else (b"{}" if method != "GET" else None),
                            headers=hd,
                        )
                        r = c.getresponse()
                        rb = r.read()
                        c.close()
                        return r.status, rb, r.getheader("Set-Cookie") or "", r.getheader("Location") or ""

                    said = []
                    pw = "phone pass for tests 1"
                    rc_dry = phone_accounts_cli("add", "owner1", dry=True, ask=lambda q: pw, out=said.append)
                    check(
                        "phone accounts: a dry run changes nothing and the view stays read-only",
                        rc_dry == 0
                        and not os.path.exists(MOBILE_GATE.store.path)
                        and mcall("GET", "/api/data/holdings")[0] == 403,
                    )
                    rc_bad = phone_accounts_cli(
                        "add", "owner1", ask=(lambda it: lambda q: next(it))(iter([pw, pw + "x"])), out=said.append
                    )
                    rc = phone_accounts_cli("add", "owner1", ask=lambda q: pw, out=said.append)
                    mode = os.stat(MOBILE_GATE.store.path).st_mode & 0o777
                    check(
                        "phone accounts: differing passwords refused; the account is created owner-only (0600)",
                        rc_bad == 2 and rc == 0 and mode == 0o600 and MOBILE_GATE.store.public()[0]["role"] == "owner",
                    )
                    st, rb, ck, loc = mcall("GET", "/")
                    check(
                        "phone full mode: without a session the page goes to sign-in, data and writes answer 401",
                        st == 303
                        and loc == "/login"
                        and mcall("GET", "/api/data/freeze")[0] == 401
                        and mcall("POST", "/api/approve")[0] == 401
                        and mcall("POST", "/api/bridge/upscale-sent")[0] == 401,
                    )
                    check(
                        "phone full mode: the sign-in page and the app install files answer without a session",
                        mcall("GET", "/login")[0] == 200
                        and mcall("GET", "/manifest.webmanifest")[0] == 200
                        and mcall("GET", "/static/icon-192.png")[0] == 200
                        and mcall("GET", "/api/auth/state")[0] == 200,
                    )
                    st_bad = mcall(
                        "POST",
                        "/api/auth/login",
                        body=json.dumps({"name": "owner1", "password": "wrong one here"}).encode(),
                    )[0]
                    st_org = mcall(
                        "POST",
                        "/api/auth/login",
                        body=json.dumps({"name": "owner1", "password": pw}).encode(),
                        origin="https://evil.test:%d" % MOBILE["port"],
                    )[0]
                    st, rb, ck, _ = mcall(
                        "POST", "/api/auth/login", body=json.dumps({"name": "owner1", "password": pw}).encode()
                    )
                    cookie = ck.split(";")[0]
                    check(
                        "phone full mode: wrong password 401, other origin 403, sign-in sets an HttpOnly Secure Strict cookie",
                        st_bad == 401
                        and st_org == 403
                        and st == 200
                        and "Secure" in ck
                        and "HttpOnly" in ck
                        and "SameSite=Strict" in ck,
                    )
                    st_h = mcall("GET", "/api/data/holdings", cookie)[0]
                    st_w, rb_w, _, _ = mcall("POST", "/api/bridge/save", cookie)
                    st_x = mcall("POST", "/api/bridge/save", cookie, origin="https://evil.test:%d" % MOBILE["port"])[0]
                    check(
                        "phone full mode: signed in, local-only data is served and control-plane writes are taken (other origin still 403)",
                        st_h not in (401, 403)
                        and mcall("GET", "/api/data/freeze", cookie)[0] == 200
                        and st_w != 403
                        and b"only on this machine" not in rb_w
                        and b"read-only" not in rb_w
                        and st_x == 403,
                    )
                    check(
                        "phone full mode: a forged cookie is refused",
                        mcall("GET", "/api/data/freeze", "conuco_session=" + "A" * 40)[0] == 401,
                    )
                    os.chmod(MOBILE_GATE.store.path, 0o644)
                    check(
                        "phone full mode: an account file others can read never turns full mode on",
                        mcall("GET", "/api/data/holdings", cookie)[0] == 403,
                    )
                    os.chmod(MOBILE_GATE.store.path, 0o600)
                    rc_off = phone_accounts_cli("off", out=said.append)
                    check(
                        "phone accounts: off moves the file aside and the view is read-only plus the Upscaler again",
                        rc_off == 0
                        and not os.path.exists(MOBILE_GATE.store.path)
                        and mcall("GET", "/api/data/holdings", cookie)[0] == 403
                        and mcall("POST", "/api/approve", cookie)[0] == 403,
                    )
                    rc_again = phone_accounts_cli("add", "owner1", ask=lambda q: pw, out=said.append)
                    check(
                        "phone accounts: turned on again, a session from before off is refused (Gemini review M4)",
                        rc_again == 0 and mcall("GET", "/api/data/freeze", cookie)[0] == 401,
                    )
                    st_un, rb_un, _, _ = mcall("GET", "/api/auth/state")
                    check(
                        "phone full mode: the open sign-in state names no account and no session",
                        st_un == 200
                        and json.loads(rb_un).get("name") is None
                        and json.loads(rb_un).get("signed_in") is False
                        and b"owner1" not in rb_un,
                    )
                    os.unlink(MOBILE_GATE.store.path)
                    os.symlink(os.path.join(tmp, "phone-acct", "elsewhere.json"), MOBILE_GATE.store.path)
                    with open(os.path.join(tmp, "phone-acct", "elsewhere.json"), "w") as f:
                        json.dump({"accounts": {"x": {"role": "owner", "hash": "h"}}}, f)
                    os.chmod(os.path.join(tmp, "phone-acct", "elsewhere.json"), 0o600)
                    check(
                        "phone full mode: an account file that is a link never turns full mode on",
                        mcall("GET", "/api/data/holdings")[0] == 403,
                    )
                    os.unlink(MOBILE_GATE.store.path)
                finally:
                    MOBILE_GATE = gate_mobile_real
                MOBILE["clients"] = ["100.64.0.0/10"]
                st, ct, b, _ = mreq("GET", "/healthz")
                check("phone view: a client outside the tailnet is refused", st == 403 and b"private network" in b)
            finally:
                msrv.shutdown()
            capem = (
                "-----BEGIN CERTIFICATE-----\n"
                + base64.b64encode(b"conuco test root " * 8).decode()
                + "\n-----END CERTIFICATE-----\n"
            )
            cafile = os.path.join(tmp, "mobile-ca.crt")
            with open(cafile, "w") as f:
                f.write("junk before\n" + capem)
            MOBILE.update({"clients": ["127.0.0.0/8"], "hosts": ["phone.test"], "ca": cafile})
            esrv = ThreadingHTTPServer(("127.0.0.1", 0), EnrolHandler)
            threading.Thread(target=esrv.serve_forever, daemon=True).start()
            try:
                ep = esrv.server_address[1]
                st, ct, b, _ = mreq("GET", "/", port=ep)
                fp = ca_fingerprint(capem)
                check(
                    "enrolment page shows the fingerprint and both phone guides",
                    st == 200
                    and fp.encode() in b
                    and b"Certificate Trust Settings" in b
                    and b"CA certificate" in b
                    and b"Add to Home Screen" in b,
                )
                st, ct, b, _ = mreq("GET", "/conuco-ca.crt", port=ep)
                check(
                    "enrolment hands out the root certificate only",
                    st == 200
                    and ct.startswith("application/x-x509-ca-cert")
                    and b == capem.encode()
                    and b"junk" not in b,
                )
                st, ct, b, _ = mreq("GET", "/conuco-ca.mobileconfig", port=ep)
                prof = plistlib.loads(b)
                check(
                    "enrolment Apple profile installs one root certificate",
                    st == 200
                    and ct.startswith("application/x-apple-aspen-config")
                    and prof["PayloadType"] == "Configuration"
                    and [x["PayloadType"] for x in prof["PayloadContent"]] == ["com.apple.security.root"]
                    and prof["PayloadContent"][0]["PayloadContent"] == ssl.PEM_cert_to_DER_cert(capem),
                )
                check(
                    "enrolment serves nothing else",
                    mreq("GET", "/api/data/freeze", port=ep)[0] == 404
                    and mreq("GET", "/static/app.js", port=ep)[0] == 404
                    and mreq("POST", "/", port=ep)[0] == 405
                    and mreq("GET", "/", host="evil.test", port=ep)[0] == 421,
                )
                MOBILE["clients"] = ["100.64.0.0/10"]
                check("enrolment refuses clients outside the tailnet", mreq("GET", "/conuco-ca.crt", port=ep)[0] == 403)
            finally:
                esrv.shutdown()
            mh = os.path.join(tmp, "mobile-home")
            os.makedirs(mh)
            with open(os.path.join(mh, "state.json"), "w") as f:
                json.dump({"on": False}, f)
            mh_real, MOBILE_HOME = MOBILE_HOME, mh
            _CACHE.pop("mobile", None)
            try:
                off = d_mobile()
                with open(os.path.join(mh, "state.json"), "w") as f:
                    json.dump({"on": True, "addr": "127.0.0.1", "port": 9, "names": ["phone.test"]}, f)
                _CACHE.pop("mobile", None)
                down = d_mobile()
            finally:
                MOBILE_HOME = mh_real
                _CACHE.pop("mobile", None)
            check(
                "phone feed: off is grey with how to turn it on; on but not answering is red",
                off["state"] == "grey"
                and "phone-setup.sh" in off["turn_on"]
                and down["state"] == "red"
                and down["live"]["ok"] is False,
            )
        finally:
            MOBILE.clear()
            MOBILE.update(msaved)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        si = sys.modules.get("conuco_site_intake")
        if si is not None and "si_real_sys" in locals():
            si.SYS, si.run_check = si_real_sys, si_real_check
    release_cache_self_test(check)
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
    sys.stdout.flush()
    for line in left_running:
        print(line, file=sys.stderr, flush=True)
    print("%d/%d passed" % (len(results) - len(bad), len(results)))
    JOURNAL_LOCK = live_journal_lock
    return 0 if not bad else 1


def phone_accounts_cli(action, name="", dry=False, ask=None, out=None):
    pass


    import getpass

    ask = ask or getpass.getpass
    out = out or (lambda m: sys.stdout.write(m + "\n"))
    store = MOBILE_GATE.store
    path = store.path
    try:
        accts = store.public()
    except Exception as error:
        out("REFUSED: the phone account file cannot be read (%s)" % type(error).__name__)
        return 3
    if action == "list":
        out("phone accounts in %s: %s" % (path, ", ".join("%s (%s)" % (x["name"], x["role"]) for x in accts) or "none"))
        out(
            "phone view: %s"
            % ("FULL dashboard, sign-in required" if accts else "read-only plus the Upscaler (no account)")
        )
        return 0
    if action == "off":
        if not accts:
            out("nothing to do: no phone accounts, the phone view is already read-only plus the Upscaler")
            return 0
        aside = path + ".off-" + time.strftime("%Y%m%dT%H%M%S")
        if dry:
            out(
                "[dry run] would move %s to %s; the phone view would go back to read-only plus the Upscaler"
                % (path, aside)
            )
            return 0
        os.replace(path, aside)
        out(
            "moved %s to %s; the phone view is read-only plus the Upscaler again (restart signs out open sessions)"
            % (path, aside)
        )
        return 0
    if action not in ("add", "password") or not name:
        out("usage: server.py --phone-account add NAME | password NAME | list | off  [--dry-run]")
        return 2
    name = name.strip().lower()
    if not _auth.NAME_RE.match(name):
        out("REFUSED: an account name is 2 to 32 of a-z, 0-9, dot, dash and underscore")
        return 2
    exists = any(x["name"] == name for x in accts)
    if action == "add" and exists:
        out("REFUSED: %s already exists; use password %s to change its password" % (name, name))
        return 2
    if action == "password" and not exists:
        out("REFUSED: no phone account named %s" % name)
        return 2
    if dry:
        out(
            "[dry run] would %s phone account %s (owner) in %s, asking for the password twice here; %s"
            % (
                "create" if action == "add" else "set a new password for",
                name,
                path,
                "the phone view becomes the FULL dashboard behind sign-in"
                if not accts
                else "the phone view stays the full dashboard",
            )
        )
        return 0
    pw = ask("New password for %s (at least %d characters): " % (name, _auth.MIN_PW_LEN))
    if pw != ask("Same password again: "):
        out("REFUSED: the two passwords differ; nothing changed")
        return 2
    try:
        if action == "add":
            store.add(name, pw, "owner")
        else:
            store.set_password(name, pw)
    except (ValueError, PermissionError) as error:
        out("REFUSED: %s; nothing changed" % error)
        return 2
    out(
        "%s phone account %s. The phone view is now the full dashboard: sign in on the phone or the MacBook with this name."
        % ("created" if action == "add" else "new password set for", name)
    )
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Conuco v1 dashboard")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--catalog", action="store_true")
    ap.add_argument("--port", type=int, default=CFG["port"])
    ap.add_argument(
        "--phone-account",
        nargs="+",
        metavar=("ACTION", "NAME"),
        help="add NAME | password NAME | list | off: the phone view's sign-in accounts (1.42.0)",
    )
    ap.add_argument(
        "--dry-run", action="store_true", help="with --phone-account: say what would change, change nothing"
    )
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.phone_account:
        return phone_accounts_cli(a.phone_account[0], (a.phone_account[1:] or [""])[0], dry=a.dry_run)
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
        sys.stderr.write(
            "%s request log: %s (rotates at %d bytes, %d kept)\n"
            % (iso(), request_log_path(), REQUEST_LOG_MAX_BYTES, REQUEST_LOG_BACKUPS)
        )
    if EDITION == "tester":
        _adopter().start_scheduler()
    else:
        CFG["keep"] = CFG["keep"] or os.path.join(CFG["bridge"], "share-cache")
        warm_cards()
        warm_brain()
        try:
            kept = journal_flush_pending(nas("journal", "writes.jsonl"))
            if kept:
                sys.stderr.write("%s %d kept board journal lines still waiting\n" % (iso(), kept))
        except OSError as error:
            sys.stderr.write("%s kept board journal lines not written: %s\n" % (iso(), type(error).__name__))
    start_lan()
    start_mobile()
    srv = SiteServer((CFG["host"], a.port), Handler)
    sys.stderr.write(
        "%s Conuco dashboard %s, %s site, on http://%s:%d\n" % (iso(), VERSION, SITE["label"], CFG["host"], a.port)
    )
    srv.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
