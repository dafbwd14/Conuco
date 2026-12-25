pass
















































import ipaddress
import json
import os
import platform
import re
import time

VERSION = "1.5.0"
MAX_LOG_LINES = 40
MAX_NOTE = 4000
MAX_LOG_BYTES = 262144

_SECRET_KEY = (
    r"(?:password|passwd|passphrase|pwd|secret|client[\s_-]?secret|token|access[\s_-]?token|refresh[\s_-]?token"
    r"|api[\s_-]?key|apikey|private[\s_-]?key|auth|authorization|cookie|session(?:[\s_-]?id)?|credentials?)"
)
_IDENT_KEY = (
    r"(?:user(?:[\s_-]?name)?|login|owner|host(?:[\s_-]?name)?|e-?mail|ip(?:[\s_-]?addr(?:ess)?)?|address|home|path)"
)
SECRET_KEY_RE = re.compile(r"(?i)^[\w.-]*(?:" + _SECRET_KEY + r"|" + _IDENT_KEY + r")[\w.-]*$")

_QUOTED_OR_BARE = r"(?:\"(?:[^\"\\]|\\.){0,4000}\"?|'(?:[^'\\]|\\.){0,4000}'?|[^\s\"',;}]+)"
OWN_FILES = (
    "adopter.py",
    "ai_bridge.py",
    "auth.py",
    "bugreport.py",
    "content_pkg.py",
    "conuco_core.py",
    "conuco_sites.py",
    "discovery.py",
    "server.py",
    "site_intake.py",
    "login.js",
    "app.js",
    "index.html",
    "login.html",
)

_FILE_EXT = (
    "py",
    "pyc",
    "js",
    "mjs",
    "ts",
    "json",
    "jsonl",
    "log",
    "txt",
    "md",
    "html",
    "htm",
    "css",
    "sh",
    "plist",
    "yaml",
    "yml",
    "toml",
    "db",
    "sqlite",
    "csv",
    "conf",
    "cfg",
    "ini",
    "err",
    "out",
    "tar",
    "gz",
    "tgz",
    "zip",
    "png",
    "jpg",
    "jpeg",
    "svg",
    "pdf",
    "lock",
    "pid",
    "sock",
    "tmp",
    "bak",
    "old",
    "jinja",
    "j2",
    "env",
    "c",
    "h",
    "so",
    "dylib",
    "app",
    "command",
    "service",
    "timer",
    "rs",
    "go",
    "rb",
    "pl",
    "xml",
    "gguf",
    "bin",
)
_HOST_RE = re.compile(
    r"(?i)(?<![\w.@-])((?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+([a-z][a-z0-9-]{1,62}))(?![\w-]|\.[a-z0-9])"
)
_IP4_RE = re.compile(r"(?<![\w.])(\d{1,3}(?:\.\d{1,3}){3})(?![\w]|\.\d)")
_IP6_RE = re.compile(
    r"(?i)(?<![\w:.])((?:[0-9a-f]{0,4}:){2,7}(?:\d{1,3}(?:\.\d{1,3}){3}|[0-9a-f]{0,4})(?:%[\w.-]+)?)(?![\w:.])"
)

_RULES = [

    (re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE[ ]KEY-----.*?-----END [A-Z0-9 ]*PRIVATE[ ]KEY-----", re.S), "[key removed]"),
    (re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE[ ]KEY-----.*\Z", re.S), "[key removed]"),
    (re.compile(r"\A(?:(?!-----BEGIN ).)*?-----END [A-Z0-9 ]*PRIVATE[ ]KEY-----", re.S), "[key removed]"),

    (
        re.compile(
            r"(?im)(\b(?:set-cookie|cookie|authorization|proxy-authorization|x-api-key|x-auth-token)\s*:\s*).*$"
        ),
        r"\1[removed]",
    ),
    (
        re.compile(
            r"\b(?:ghp|gho|ghs|ghu|ghr|github_pat|glpat|xox[abprs]|sk-ant|sk|hf|tskey|npm|pk|rk)[-_][A-Za-z0-9_-]{8,}"
        ),
        "[token removed]",
    ),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[token removed]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{4,}\.[A-Za-z0-9_-]{4,}\.[A-Za-z0-9_-]{4,}"), "[token removed]"),

    (re.compile(r"(?i)\b(bearer|basic|token)\s+(?!\[)[A-Za-z0-9._~+/=-]+"), r"\1 [token removed]"),

    (re.compile(r"(?i)(" + _SECRET_KEY + r"[\"']?\s*[:=]\s*)" + _QUOTED_OR_BARE), r"\1[removed]"),
    (re.compile(r"(?i)(\b" + _IDENT_KEY + r"[\"']?\s*[:=]\s*)" + _QUOTED_OR_BARE), r"\1[removed]"),
    (re.compile(r"(?i)\b([a-z][a-z0-9+.-]*://)[^/\s@]+@"), r"\1[user:pass removed]@"),
    (
        re.compile(
            r"(?i)\b([a-z][a-z0-9+.-]*://(?:\[user:pass removed\]@)?)(?!(?:localhost|127\.0\.0\.1|\[::1\])(?:[:/\s]|$))[^/\s?#\]\[]+(?:\[[^\]]*\])?"
        ),
        r"\1[host removed]",
    ),
    (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "[email removed]"),
    (re.compile(r"(?<![\w.-])[A-Za-z0-9._-]+@[A-Za-z0-9._-]+"), "[user@host removed]"),
    (re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b"), "[mac removed]"),
    (re.compile(r"(/Users/|/home/)[^/\s\"']+"), r"\1[user]"),
    (re.compile(r"(?i)\b([a-z]:\\users\\)[^\\\s\"']+"), r"\1[user]"),

    (re.compile(r"(\\\\)[^\\\s\"']+"), r"\1[host removed]"),
]


def _ip4(m):
    try:
        ip = ipaddress.IPv4Address(m.group(1))
    except ValueError:
        return m.group(0)
    return m.group(0) if (ip.is_loopback or str(ip) == "0.0.0.0") else "[ip removed]"


def _ip6(m):
    cand = m.group(1)
    if cand.count(":") < 2:
        return m.group(0)
    try:
        ip = ipaddress.IPv6Address(cand.split("%", 1)[0])
    except ValueError:
        return m.group(0)
    return m.group(0) if (ip.is_loopback or ip.is_unspecified) else "[ip removed]"


def _host(m):
    name = m.group(1)
    if name.lower() in ("localhost",) or name in OWN_FILES:
        return m.group(0)
    return "[host removed]"


def scrub(text, extra=()):
    pass
    s = str(text)
    for rx, rep in _RULES:
        s = rx.sub(rep, s)
    s = _IP6_RE.sub(_ip6, s)
    s = _IP4_RE.sub(_ip4, s)
    s = _HOST_RE.sub(_host, s)
    for word in extra:
        if not word:
            continue
        pat = re.escape(word) if len(word) >= 4 else r"(?<![A-Za-z0-9])" + re.escape(word) + r"(?![A-Za-z0-9])"
        s = re.sub(pat, "[removed]", s, flags=re.I)
    return s


def scrub_obj(obj, extra=(), key=None):
    pass
    if key is not None and SECRET_KEY_RE.match(re.sub(r"[\s]+", "_", str(key).strip())):
        return "[removed]"
    if isinstance(obj, dict):
        return _scrub_dict(obj, extra, lambda k, v: scrub_obj(v, extra, k))
    if isinstance(obj, (list, tuple)):
        return [scrub_obj(v, extra) for v in obj]
    if obj is None or isinstance(obj, (bool, int, float)):
        return obj
    return scrub(obj, extra)


def _scrub_dict(d, extra, value_fn, value_cut=None):
    pass
    out = {}
    for k, v in sorted(d.items(), key=lambda kv: str(kv[0])):
        sk = scrub(k, extra)
        name, n = sk, 2
        while name in out:
            name, n = "%s (%d)" % (sk, n), n + 1
        val = value_fn(k, v)
        out[name] = val[:value_cut] if (value_cut and isinstance(val, str)) else val
    return out


def machine_words():
    words = []
    for k in ("USER", "LOGNAME"):
        if os.environ.get(k):
            words.append(os.environ[k])
    try:
        words.append(platform.node().split(".")[0])
    except Exception:
        pass
    home = os.path.expanduser("~").rstrip("/")
    if home:
        words.append(os.path.basename(home))
    return [w for w in dict.fromkeys(words) if w]


import builtins as _builtins

KNOWN_CLASSES = frozenset(
    [n for n in dir(_builtins) if n.endswith(("Error", "Exception", "Warning", "Exit", "Interrupt"))]
    + [
        "URLError",
        "HTTPError",
        "JSONDecodeError",
        "SSLError",
        "SSLCertVerificationError",
        "IncompleteRead",
        "RemoteDisconnected",
        "NotAvailable",
        "timeout",
        "gaierror",
    ]
)
_DIAG_KIND = re.compile(r"\b([A-Za-z][A-Za-z0-9]{2,40})\b")
FEED_STATES = frozenset(["ok", "not available"]) | KNOWN_CLASSES
EDITIONS = ("owner", "tester", "adopter", "open")
VERSION_RE = re.compile(r"\d{1,4}\.\d{1,4}\.\d{1,4}(?:-[a-z0-9]{1,12})?")


def _safe_version(v):
    v = str(v or "")
    return v if VERSION_RE.fullmatch(v) else None


def _os_release(raw):
    pass
    m = re.match(r"\d{1,4}(?:\.\d{1,4}){0,3}", str(raw or ""))
    return m.group(0) if m else ""


_DIAG_WHERE = re.compile(
    r"\b(" + "|".join(re.escape(f) for f in OWN_FILES if f.endswith(".py")) + r")\"?,? (?:line |:)(\d{1,6})\b"
)


def diagnostics(path, n=MAX_LOG_LINES):
    pass

    if not path or not os.path.isfile(path) or os.path.islink(path):
        return [], "missing"
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - MAX_LOG_BYTES))
            raw = f.read(MAX_LOG_BYTES)
    except OSError:
        return [], "unreadable"
    counts, order, where = {}, [], ""
    for ln in raw.decode("utf-8", "replace").splitlines():
        if ln.startswith("Traceback ("):
            where = ""
        w = _DIAG_WHERE.search(ln)
        if w:
            where = "%s:%s" % (w.group(1), w.group(2))
        kinds = [m.group(1) for m in _DIAG_KIND.finditer(ln) if m.group(1) in KNOWN_CLASSES]
        if kinds or re.search(r"(?i)\b(error|failed|refused)\b", ln):
            key = (kinds[0] if kinds else "error", where)
            if key not in counts:
                order.append(key)
            counts[key] = counts.get(key, 0) + 1
            where = ""
    items = [{"kind": k, "where": w, "count": counts[(k, w)]} for k, w in order]
    return items[-n:], "ok"


def _vkey(v):
    pass
    m = re.match(r"\s*v?(\d{1,6})\.(\d{1,6})(?:\.(\d{1,6}))?(.*)$", str(v or ""))
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))


def _vsuffix(v):
    m = re.match(r"\s*v?\d{1,6}\.\d{1,6}(?:\.\d{1,6})?(.*)$", str(v or ""))
    return (m.group(1) if m else "").strip()


def version_check(running, latest, extra=()):
    pass

    r_ok, l_ok = _safe_version(running), _safe_version(latest)
    r_txt, l_txt = r_ok or "a version this report cannot show", l_ok or "a version this report cannot show"
    kr, kl = _vkey(r_ok), _vkey(l_ok)
    if not l_ok or kl is None or kr is None:
        return {
            "state": "unknown",
            "message": "This box has no record of a newer version. If you know of one, update first.",
        }
    if kr < kl:
        return {
            "state": "behind",
            "message": "You run %s and %s is out. Only the latest version is supported: please update, then check the bug is still there."
            % (r_txt, l_txt),
        }
    if kr > kl:
        return {
            "state": "ahead",
            "message": "You run %s, newer than the newest version this box knows of (%s)." % (r_txt, l_txt),
        }
    if _vsuffix(r_ok) != _vsuffix(l_ok):
        return {
            "state": "other-build",
            "message": "You run %s and the newest this box knows of is %s, another build of the same version. Update to that build, then check the bug is still there."
            % (r_txt, l_txt),
        }
    return {"state": "current", "message": "You run the latest version this box knows of (%s)." % r_txt}


def _feed_state(v):
    pass
    v = str(v or "")
    return v if v in FEED_STATES else "[other]"


def _feeds(feeds, known):
    pass
    known = set(str(k) for k in (known or ()))
    items = sorted((feeds or {}).items(), key=lambda kv: str(kv[0]))
    out, n = {}, 0
    for k, v in items:
        if str(k) in known:
            out[str(k)] = _feed_state(v)
    for k, v in items:
        if str(k) not in known:
            n += 1
            while "feed-%d" % n in out:
                n += 1
            out["feed-%d" % n] = _feed_state(v)
    return out


def _dash(info, known_sites):
    pass
    ed = str(info.get("edition") or "")
    ver = str(info.get("version") or "")
    com = str(info.get("commit") or "")
    site = str(info.get("site") or "")
    return {
        "version": _safe_version(ver) or "[other]",
        "edition": ed if ed in EDITIONS else "[other]",
        "site": site if site in set(known_sites or ()) else "[site]",
        "commit": com if re.fullmatch(r"[0-9a-f]{7,40}", com) else "",
    }


def build(info, feeds, log_path, note="", latest=None, clock=time.time, known_feeds=(), known_sites=()):
    pass

    words = machine_words()
    info = info or {}
    vc = version_check(info.get("version"), latest, words)
    log, log_status = diagnostics(log_path)
    bundle = {
        "schema": "conuco-bug-report/1",
        "made": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(clock())),
        "dashboard": _dash(info, known_sites),
        "version_check": vc,
        "system": {
            "python": platform.python_version(),
            "os": platform.system(),
            "os_release": _os_release(platform.release()),
            "machine": platform.machine(),
            "container": os.environ.get("CONUCO_CONTAINER") == "1",
        },
        "feeds": _feeds(feeds, known_feeds),
        "log": log,
        "log_status": log_status,
        "note": scrub(str(note or ""), words)[:MAX_NOTE],
        "sent": "never by the dashboard: you save this file and share it yourself if you want to",
    }
    return bundle


def as_text(bundle):
    return json.dumps(bundle, indent=1, ensure_ascii=False, sort_keys=False)
