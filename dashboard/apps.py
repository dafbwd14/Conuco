pass














import datetime
import hashlib
import json
import os
import re
import urllib.request

MANIFEST = "conuco-manifest.json"
MANIFEST_MAX = 64 * 1024
STATUS_MAX = 16 * 1024
STATES = ("ok", "degraded", "down")
TYPES = ("app", "widget", "collector", "playbook", "action")
EDITIONS = ("owner", "adopter", "both")
GATES = ("none", "irreversible", "outbound", "public", "paid", "credential")
APP_ONLY = ("route", "status", "roles")
REQUIRED = ("manifest_version", "id", "name", "icon", "version", "type", "edition", "requires", "files")
KNOWN = set(REQUIRED) | {"reads", "actions", "events", "roles", "route", "status"}
MAX_APPS = 50
MAX_FILES = 2000

ID_RE = re.compile(r"^[a-z0-9]+(\.[a-z0-9-]+)+$")
ICON_RE = re.compile(r"^[A-Za-z0-9._/-]+$")
SEMVER_RE = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
READ_RE = re.compile(r"^[a-z0-9_.-]+$")
ACTION_RE = re.compile(r"^[a-z0-9_]+$")
EVENT_RE = re.compile(r"^[a-z0-9_]+(\.[a-z0-9_]+)+$")
ROUTE_RE = re.compile(r"^/app/[a-z0-9-]+/$")
STATUS_RE = re.compile(r"^http://(127\.0\.0\.1|\[::1\]):(\d{4,5})/conuco/status\.json$")
FILE_RE = re.compile(r"^(?!/)(?!.*\.\.)[A-Za-z0-9._/-]+$")
HEX64_RE = re.compile(r"^[a-f0-9]{64}$")


def iso(now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    return now.replace(microsecond=0).isoformat().replace("+00:00", "Z")





def valid_status(doc):
    pass
    if not isinstance(doc, dict):
        return ["not a JSON object"]
    errs = []
    if doc.get("v") != 1:
        errs.append("v must be 1")
    if not isinstance(doc.get("at"), str) or not doc.get("at"):
        errs.append("at must be a time")
    if doc.get("state") not in STATES:
        errs.append("state must be ok, degraded or down")
    counts = doc.get("counts")
    if not isinstance(counts, dict) or not all(
        isinstance(k, str) and isinstance(v, int) and not isinstance(v, bool) for k, v in counts.items()
    ):
        errs.append("counts must map names to whole numbers")
    w = doc.get("waiting_on_owner")
    if not isinstance(w, int) or isinstance(w, bool) or w < 0:
        errs.append("waiting_on_owner must be a whole number")
    le = doc.get("last_error")
    if le is not None and not isinstance(le, str):
        errs.append("last_error must be text or null")
    return errs


def status_doc(feed_state, waiting_on_owner=0, now=None):
    pass



    ok = sum(1 for v in feed_state.values() if v == "ok")
    na = sum(1 for v in feed_state.values() if v == "not available")
    bad = sorted(k for k, v in feed_state.items() if v not in ("ok", "not available"))
    if bad:
        last = "%d feed%s failing: %s" % (len(bad), "" if len(bad) == 1 else "s", ", ".join(bad[:5]))
        if len(bad) > 5:
            last += " and %d more" % (len(bad) - 5)
    else:
        last = None
    w = (
        waiting_on_owner
        if isinstance(waiting_on_owner, int) and not isinstance(waiting_on_owner, bool) and waiting_on_owner >= 0
        else 0
    )
    return {
        "v": 1,
        "at": iso(now),
        "state": "degraded" if bad else "ok",
        "counts": {"feeds_ok": ok, "feeds_failing": len(bad), "feeds_not_here": na},
        "waiting_on_owner": w,
        "last_error": last,
    }


def read_status(url, timeout=1.5, opener=None):
    pass
    if not isinstance(url, str) or not STATUS_RE.match(url) or not 1024 <= int(STATUS_RE.match(url).group(2)) <= 65535:
        return {"state": "unknown", "error": "status address is not a loopback status.json"}
    try:
        op = opener or _no_redirect_open
        with op(urllib.request.Request(url, headers={"Host": "127.0.0.1"}), timeout=timeout) as r:
            body = r.read(STATUS_MAX + 1)
        if len(body) > STATUS_MAX:
            return {"state": "unknown", "error": "status answer too large"}
        doc = json.loads(body.decode("utf-8"))
    except Exception as error:
        return {"state": "down", "error": type(error).__name__}
    errs = valid_status(doc)
    if errs:
        return {"state": "unknown", "error": "bad status shape: " + "; ".join(errs[:3])}
    return {
        "state": doc["state"],
        "at": doc["at"][:40],
        "counts": {k[:40]: v for k, v in list(doc["counts"].items())[:12]},
        "waiting_on_owner": doc["waiting_on_owner"],
        "last_error": (doc.get("last_error") or None) and doc["last_error"][:200],
    }


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect, urllib.request.ProxyHandler({}))


def _no_redirect_open(req, timeout):
    return _OPENER.open(req, timeout=timeout)





def validate(doc):
    pass
    if not isinstance(doc, dict):
        return ["manifest is not a JSON object"]
    errs = []
    for k in REQUIRED:
        if k not in doc:
            errs.append("missing " + k)
    extra = sorted(set(doc) - KNOWN)
    if extra:
        errs.append("unknown fields: " + ", ".join(str(x)[:30] for x in extra[:5]))
    if "manifest_version" in doc and doc["manifest_version"] != "0.1":
        errs.append("manifest_version must be 0.1")
    if "id" in doc and not (isinstance(doc["id"], str) and ID_RE.match(doc["id"])):
        errs.append("id must look like conuco.example")
    if "name" in doc and not (isinstance(doc["name"], str) and 1 <= len(doc["name"]) <= 60):
        errs.append("name must be 1 to 60 characters")
    if "icon" in doc and not (isinstance(doc["icon"], str) and ICON_RE.match(doc["icon"]) and ".." not in doc["icon"]):
        errs.append("icon must be a relative file name")
    if "version" in doc and not (isinstance(doc["version"], str) and SEMVER_RE.match(doc["version"])):
        errs.append("version must be X.Y.Z")
    if "type" in doc and doc["type"] not in TYPES:
        errs.append("type must be one of " + ", ".join(TYPES))
    if "edition" in doc and doc["edition"] not in EDITIONS:
        errs.append("edition must be owner, adopter or both")
    req = doc.get("requires")
    if "requires" in doc and not (
        isinstance(req, dict)
        and set(req) == {"dashboard", "data_contract"}
        and all(isinstance(v, str) for v in req.values())
    ):
        errs.append("requires must give dashboard and data_contract ranges, nothing else")
    if "reads" in doc:
        r = doc["reads"]
        if not (isinstance(r, list) and all(isinstance(x, str) and READ_RE.match(x) for x in r) and len(set(r)) == len(r)):
            errs.append("reads must be unique feed names")
    if "actions" in doc:
        a = doc["actions"]
        if not (
            isinstance(a, list)
            and all(
                isinstance(x, dict)
                and set(x) == {"name", "gate"}
                and isinstance(x["name"], str)
                and ACTION_RE.match(x["name"])
                and x["gate"] in GATES
                for x in a
            )
        ):
            errs.append("actions must be {name, gate} with a known gate class")
    if "events" in doc:
        e = doc["events"]
        if not (isinstance(e, list) and all(isinstance(x, str) and EVENT_RE.match(x) for x in e)):
            errs.append("events must be dotted names")
    is_app = doc.get("type") == "app"
    if is_app:
        for k in APP_ONLY:
            if k not in doc:
                errs.append("an app needs " + k)
    else:
        present = [k for k in APP_ONLY if k in doc]
        if present:
            errs.append("only an app may have " + ", ".join(present))
    if "roles" in doc and not (isinstance(doc["roles"], list) and all(isinstance(x, str) for x in doc["roles"])):
        errs.append("roles must be a list of names")
    if "route" in doc:
        rt = doc["route"]
        if not (
            isinstance(rt, dict)
            and set(rt) == {"path", "port"}
            and isinstance(rt["path"], str)
            and ROUTE_RE.match(rt["path"])
            and isinstance(rt["port"], int)
            and not isinstance(rt["port"], bool)
            and 1024 <= rt["port"] <= 65535
        ):
            errs.append("route must be /app/<id>/ on a port 1024 to 65535")
    if "status" in doc:
        m = STATUS_RE.match(doc["status"]) if isinstance(doc["status"], str) else None
        if not m or not 1024 <= int(m.group(2)) <= 65535:
            errs.append("status must be a loopback /conuco/status.json address")
    if "files" in doc:
        f = doc["files"]
        if not (
            isinstance(f, dict)
            and 1 <= len(f) <= MAX_FILES
            and all(isinstance(k, str) and FILE_RE.match(k) and isinstance(v, str) and HEX64_RE.match(v) for k, v in f.items())
        ):
            errs.append("files must map relative paths to SHA-256 hashes")
    return errs


def sha256_file(path, limit=200 * 1024 * 1024):
    h = hashlib.sha256()
    n = 0
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            n += len(chunk)
            if n > limit:
                raise ValueError("file too large")
            h.update(chunk)
    return h.hexdigest()


def check_files(root, files):
    pass

    real_root = os.path.realpath(root)
    out = {"ok": 0, "missing": [], "changed": [], "outside": []}
    for rel, want in sorted(files.items()):
        if rel == MANIFEST:
            continue
        p = os.path.realpath(os.path.join(real_root, rel))
        if not p.startswith(real_root + os.sep):
            out["outside"].append(rel)
            continue
        if not os.path.isfile(p):
            out["missing"].append(rel)
            continue
        try:
            got = sha256_file(p)
        except (OSError, ValueError):
            out["changed"].append(rel)
            continue
        if got == want:
            out["ok"] += 1
        else:
            out["changed"].append(rel)
    return out


def _whole(v):
    return v if isinstance(v, int) and not isinstance(v, bool) and v >= 0 else 0


def _read_manifest(path):
    if os.path.islink(path):
        raise ValueError("manifest is a link")
    with open(path, "rb") as f:
        raw = f.read(MANIFEST_MAX + 1)
    if len(raw) > MANIFEST_MAX:
        raise ValueError("manifest over 64 KiB")
    return json.loads(raw.decode("utf-8"))


def scan(apps_dir, edition="owner", status_fn=read_status):
    pass

    here = "adopter" if edition == "tester" else "owner"
    rows = []
    if apps_dir and os.path.isdir(apps_dir):
        for name in sorted(os.listdir(apps_dir)):
            folder = os.path.join(apps_dir, name)
            if name.startswith(".") or not os.path.isdir(folder) or os.path.islink(folder):
                continue
            mpath = os.path.join(folder, MANIFEST)
            if not os.path.exists(mpath):
                continue
            if len(rows) >= MAX_APPS:
                break
            row = {"folder": name[:80], "signed": False, "installable": False}
            try:
                doc = _read_manifest(mpath)
            except Exception as error:
                row.update(valid=False, problems=["manifest unreadable: " + type(error).__name__])
                rows.append(row)
                continue
            errs = validate(doc)
            row.update(
                valid=not errs,
                problems=errs[:8],
                id=str(doc.get("id", ""))[:80] if isinstance(doc, dict) else "",
                name=str(doc.get("name", ""))[:60] if isinstance(doc, dict) else "",
                version=str(doc.get("version", ""))[:20] if isinstance(doc, dict) else "",
                type=doc.get("type") if isinstance(doc, dict) and doc.get("type") in TYPES else None,
                edition=doc.get("edition") if isinstance(doc, dict) and doc.get("edition") in EDITIONS else None,
            )
            if errs:
                rows.append(row)
                continue
            row["for_here"] = doc["edition"] in ("both", here)
            fc = check_files(folder, doc["files"])
            row["files"] = {
                "ok": fc["ok"],
                "missing": len(fc["missing"]),
                "changed": len(fc["changed"]),
                "outside": len(fc["outside"]),
                "first_problem": (fc["outside"] + fc["changed"] + fc["missing"] or [None])[0],
            }
            row["actions"] = [{"name": a["name"], "gate": a["gate"]} for a in doc.get("actions", [])][:20]
            if doc["type"] == "app":
                row["route"] = doc["route"]["path"]
                row["status"] = status_fn(doc["status"])
            rows.append(row)
    seen = {}
    for r in rows:
        if r.get("id"):
            seen[r["id"]] = seen.get(r["id"], 0) + 1
    for r in rows:
        if r.get("id") and seen[r["id"]] > 1:
            r["valid"] = False
            r.setdefault("problems", []).append("the same id is in more than one folder")
    counts = {
        "packages": len(rows),
        "valid": sum(1 for r in rows if r.get("valid")),
        "invalid": sum(1 for r in rows if not r.get("valid")),
        "files_mismatch": sum(
            1 for r in rows if r.get("files") and (r["files"]["missing"] or r["files"]["changed"] or r["files"]["outside"])
        ),
        "unsigned": sum(1 for r in rows if not r.get("signed")),
        "apps_ok": sum(1 for r in rows if (r.get("status") or {}).get("state") == "ok"),
        "apps_degraded": sum(1 for r in rows if (r.get("status") or {}).get("state") == "degraded"),
        "apps_down": sum(1 for r in rows if (r.get("status") or {}).get("state") in ("down", "unknown")),
        "waiting_on_owner": sum(_whole((r.get("status") or {}).get("waiting_on_owner")) for r in rows),
    }
    return {
        "apps_dir": apps_dir,
        "edition": here,
        "counts": counts,
        "signing": "not checked yet: no package is loaded until the signing key and its check are in place",
        "packages": rows,
    }


def self_test():
    import tempfile

    results = []

    def check(name, cond):
        results.append((name, bool(cond)))

    sample = {
        "manifest_version": "0.1",
        "id": "conuco.academy",
        "name": "Academy demo",
        "icon": "icons/academy.svg",
        "version": "0.1.0",
        "type": "app",
        "edition": "both",
        "requires": {"dashboard": ">=1.47 <2", "data_contract": ">=1.2 <2"},
        "reads": [],
        "actions": [{"name": "restart_app", "gate": "none"}],
        "events": ["academy.course_published"],
        "roles": ["owner"],
        "route": {"path": "/app/academy/", "port": 8790},
        "status": "http://127.0.0.1:8790/conuco/status.json",
        "files": {MANIFEST: "0" * 64},
    }
    check("apps: the 12-09 sample manifest passes", validate(sample) == [])

    def bad(**kw):
        d = json.loads(json.dumps(sample))
        for k, v in kw.items():
            if v is None:
                d.pop(k, None)
            else:
                d[k] = v
        return validate(d)

    check("apps: missing id refused", any("missing id" in e for e in bad(id=None)))
    check("apps: one-part id refused", bad(id="academy"))
    check("apps: unknown field refused", bad(extra=1))
    check("apps: version must be X.Y.Z", bad(version="1.0"))
    check("apps: non-loopback status refused", bad(status="http://evil.test:8790/conuco/status.json"))
    check("apps: status port under 1024 refused", bad(status="http://127.0.0.1:80/conuco/status.json"))
    check("apps: status port over 65535 refused", bad(status="http://127.0.0.1:70000/conuco/status.json"))
    check("apps: route port out of range refused", bad(route={"path": "/app/academy/", "port": 80}))
    check("apps: route outside /app/ refused", bad(route={"path": "/admin/", "port": 8790}))
    check("apps: an app without status refused", bad(status=None))
    check("apps: unknown gate refused", bad(actions=[{"name": "x", "gate": "maybe"}]))
    check("apps: file path with .. refused", bad(files={"../x": "0" * 64}))
    check("apps: absolute file path refused", bad(files={"/etc/x": "0" * 64}))
    check("apps: requires with an extra key refused", bad(requires={"dashboard": "x", "data_contract": "y", "z": "1"}))
    w = dict(sample, type="widget")
    for k in APP_ONLY:
        w.pop(k)
    check("apps: a widget without route/status/roles passes", validate(w) == [])
    check("apps: a widget with a route refused", validate(dict(w, route=sample["route"])))
    check("apps: a list is not a manifest", validate([]) == ["manifest is not a JSON object"])

    st = status_doc({"a": "ok", "b": "not available", "c": "OSError"}, 2)
    check("status: own answer has the v1 shape", valid_status(st) == [])
    check("status: a failing feed makes it degraded", st["state"] == "degraded" and st["counts"]["feeds_failing"] == 1)
    check("status: names only in last_error", st["last_error"] == "1 feed failing: c")
    check("status: not available is not a fault", status_doc({"b": "not available"})["state"] == "ok")
    check("status: empty start is ok", status_doc({})["state"] == "ok" and status_doc({})["last_error"] is None)
    check("status: bad waiting count becomes 0", status_doc({}, -3)["waiting_on_owner"] == 0)
    check("status: a bool waiting count becomes 0", status_doc({}, True)["waiting_on_owner"] == 0)
    check("status: shape checker refuses bool counts", valid_status(dict(st, counts={"x": True})))
    check("status: shape checker refuses unknown state", valid_status(dict(st, state="red")))
    check("status: shape checker refuses bool waiting", valid_status(dict(st, waiting_on_owner=True)))

    class FakeResp:
        def __init__(self, body):
            self.body = body

        def read(self, n):
            return self.body[:n]

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def opener_for(body):
        return lambda req, timeout: FakeResp(body)

    good = json.dumps(st).encode()
    check("read_status: good answer", read_status(sample["status"], opener=opener_for(good))["state"] == "degraded")
    check(
        "read_status: non-loopback never fetched",
        read_status("http://192.0.2.5:8790/conuco/status.json", opener=lambda *a, **k: 1 / 0)["state"] == "unknown",
    )
    check("read_status: bad shape is unknown", read_status(sample["status"], opener=opener_for(b"{}"))["state"] == "unknown")
    check(
        "read_status: too large is unknown",
        read_status(sample["status"], opener=opener_for(b" " * (STATUS_MAX + 10)))["state"] == "unknown",
    )

    def boom(req, timeout):
        raise ConnectionRefusedError()

    check("read_status: refused is down", read_status(sample["status"], opener=boom)["state"] == "down")

    tmp = tempfile.mkdtemp(prefix="apps-test-")
    try:
        pk = os.path.join(tmp, "academy")
        os.makedirs(os.path.join(pk, "icons"))
        with open(os.path.join(pk, "icons", "academy.svg"), "w") as f:
            f.write("<svg/>")
        doc = dict(sample, files={MANIFEST: "0" * 64, "icons/academy.svg": sha256_file(os.path.join(pk, "icons", "academy.svg"))})
        with open(os.path.join(pk, MANIFEST), "w") as f:
            json.dump(doc, f)
        os.makedirs(os.path.join(tmp, "broken"))
        with open(os.path.join(tmp, "broken", MANIFEST), "w") as f:
            f.write("{not json")
        os.makedirs(os.path.join(tmp, "nomanifest"))
        calls = []
        out = scan(tmp, status_fn=lambda u: calls.append(u) or {"state": "ok", "waiting_on_owner": 1})
        c = out["counts"]
        check("scan: two packages, one valid", c["packages"] == 2 and c["valid"] == 1 and c["invalid"] == 1)
        row = [r for r in out["packages"] if r["folder"] == "academy"][0]
        check("scan: hashes match", row["files"]["ok"] == 1 and c["files_mismatch"] == 0)
        check("scan: app status read once from its loopback address", calls == [sample["status"]] and c["apps_ok"] == 1)
        check("scan: nothing signed, nothing installable", c["unsigned"] == 2 and not row["installable"])
        check("scan: waiting count summed", c["waiting_on_owner"] == 1)
        with open(os.path.join(pk, "icons", "academy.svg"), "w") as f:
            f.write("<svg>changed</svg>")
        out = scan(tmp, status_fn=lambda u: {"state": "down"})
        check("scan: a changed file is counted", out["counts"]["files_mismatch"] == 1 and out["counts"]["apps_down"] == 1)
        os.symlink("/etc", os.path.join(pk, "out"))
        doc["files"]["out/hosts"] = "0" * 64
        with open(os.path.join(pk, MANIFEST), "w") as f:
            json.dump(doc, f)
        row = [r for r in scan(tmp, status_fn=lambda u: {"state": "ok"})["packages"] if r["folder"] == "academy"][0]
        check("scan: a link out of the package counts as outside", row["files"]["outside"] == 1)
        os.makedirs(os.path.join(tmp, "academy2"))
        with open(os.path.join(tmp, "academy2", MANIFEST), "w") as f:
            json.dump(dict(doc, files={MANIFEST: "0" * 64}), f)
        out = scan(tmp, status_fn=lambda u: {"state": "ok"})
        check("scan: the same id twice is invalid", out["counts"]["valid"] == 0 and out["counts"]["invalid"] == 3)
        a2 = dict(doc, edition="owner", id="conuco.owneronly", files={MANIFEST: "0" * 64})
        with open(os.path.join(tmp, "academy2", MANIFEST), "w") as f:
            json.dump(a2, f)
        r2 = [r for r in scan(tmp, edition="tester", status_fn=lambda u: {"state": "ok"})["packages"] if r["folder"] == "academy2"][0]
        check("scan: an owner-only package is not for the adopter build", r2["for_here"] is False)
        for i in range(MAX_APPS + 5):
            with open(os.path.join(tmp, "+clutter%02d" % i), "w") as f:
                f.write("x")
        out = scan(tmp, status_fn=lambda u: {"state": "ok", "waiting_on_owner": True})
        check("scan: loose files before the packages do not push them past the cap", out["counts"]["packages"] == 3)
        check("scan: a bool waiting count from an app adds nothing", out["counts"]["waiting_on_owner"] == 0)
        check("scan: missing folder is empty, not an error", scan(os.path.join(tmp, "nope"))["counts"]["packages"] == 0)
    finally:
        import shutil

        shutil.rmtree(tmp, ignore_errors=True)
    return results


if __name__ == "__main__":
    res = self_test()
    bad_ = [n for n, ok in res if not ok]
    for n in bad_:
        print("FAIL", n)
    print("%d/%d" % (len(res) - len(bad_), len(res)))
    raise SystemExit(1 if bad_ else 0)
