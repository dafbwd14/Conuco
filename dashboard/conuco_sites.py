#!/usr/bin/env python3
pass




























import argparse
import datetime
import fcntl
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request

VERSION = "1.2.0"
HERE = os.path.dirname(os.path.abspath(__file__))
SITES_FILE = os.path.join(HERE, "sites.json")
ROLES = ("admin", "test", "prod")
SITE_IDS = ("admin", "dev", "preprod", "prod")
BRANCH_RE = re.compile(r"^[a-z][a-z0-9-]{0,30}$")
COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
REPO = os.path.expanduser("~/conuco-code/release-repo")
BASE = os.path.expanduser("~/Library/Application Support/conuco-dashboard")
RUNNER = os.path.join(os.path.abspath(os.path.expanduser(os.environ.get("CONUCO_HOME") or "~/.conuco")), "runner")
KEEP_BUILDS = 3
SELFTEST_TIMEOUT = 900
RUNTIMES = ("native", "container")
IMAGE = "conuco-dashboard"
COMPOSE_PROJECT = "conuco-sites"
HEALTH_WAIT = 120
TREE_RE = re.compile(r"^[0-9a-f]{40}$")
DOCKER_CANDIDATES = ("/opt/homebrew/bin/docker", "/usr/local/bin/docker", "/usr/bin/docker")
TEST_STATE = os.path.expanduser("~/.conuco-sites")


CUSTOMER_FILE = os.path.join(
    os.path.abspath(os.path.expanduser(os.environ.get("CONUCO_HOME") or "~/.conuco")), "customer.json"
)





OPS_PAGES = [
    "home",
    "workbench-summary",
    "health-summary",
    "library-summary",
    "handoffs",
    "approvals",
    "backlog",
    "active",
    "done",
    "lessons-queue",
    "console",
    "jobs",
    "farm",
    "status",
    "lessons",
    "brain",
    "research",
    "notes",
    "runbook",
]
ADMIN_PAGES = [
    "roles",
    "guardrails",
    "onboarding",
    "bridge",
    "branding",
    "killswitch",
    "setup",
    "intake",
    "friends",
    "sites",
    "infra",
    "releases",
    "updates",
    "phone",
    "lessons",
    "notes",
    "runbook",
]
PAGES = {
    "prod": OPS_PAGES,
    "admin": ["home"] + ADMIN_PAGES,
    "test": OPS_PAGES + [p for p in ADMIN_PAGES if p not in OPS_PAGES],
}

ADMIN_WRITES = (
    "/api/admin/promote",
    "/api/intake/save",
    "/api/intake/check",
    "/api/intake/keyref",
    "/api/intake/discover",
    "/api/bridge/save",
    "/api/shadow/reveal",
    "/api/shadow/promote",
    "/api/onboarding/save",
    "/api/guardrails/save",
    "/api/updates/save",
    "/api/instance/build",
    "/api/instance/save",
    "/api/branding/save",
    "/api/killswitch/set",
)


class SiteError(Exception):
    pass





def load(path=None):
    pass
    with open(path or SITES_FILE, encoding="utf-8") as f:
        doc = json.load(f)
    if not isinstance(doc, dict) or doc.get("schema") != "conuco-sites/1":
        raise SiteError("sites.json: schema must be conuco-sites/1")
    sites, ports, ids = [], set(), set()
    for i, s in enumerate(doc.get("sites") or []):
        if not isinstance(s, dict):
            raise SiteError("sites[%d] is not an object" % i)
        sid, role, branch, port, color = s.get("id"), s.get("role"), s.get("branch"), s.get("port"), s.get("color")
        if sid not in SITE_IDS or sid in ids:
            raise SiteError("sites[%d].id must be one of %s, once each" % (i, ", ".join(SITE_IDS)))
        if role not in ROLES:
            raise SiteError("sites[%d].role must be one of %s" % (i, ", ".join(ROLES)))
        if not isinstance(branch, str) or not BRANCH_RE.match(branch):
            raise SiteError("sites[%d].branch is not a branch name" % i)
        if not isinstance(port, int) or isinstance(port, bool) or not 1024 <= port <= 65535 or port in ports:
            raise SiteError("sites[%d].port must be a free number from 1024 to 65535" % i)
        if not isinstance(color, str) or not COLOR_RE.match(color):
            raise SiteError("sites[%d].color must be #RRGGBB" % i)
        runtime = s.get("host_runtime", "native")
        if runtime not in RUNTIMES or (role == "prod" and runtime != "native"):
            raise SiteError("sites[%d].host_runtime must be native or container (prod is installed natively)" % i)
        ids.add(sid)
        ports.add(port)
        sites.append(
            {
                "id": sid,
                "label": str(s.get("label") or sid)[:20],
                "role": role,
                "branch": branch,
                "port": port,
                "color": color,
                "host_runtime": runtime,
            }
        )
    if ids != set(SITE_IDS):
        raise SiteError("sites.json must list admin, dev, preprod and prod")
    if [x for x in sites if x["id"] == "prod"][0]["role"] != "prod" or [x for x in sites if x["id"] == "admin"][0][
        "role"
    ] != "admin":
        raise SiteError("prod must have role prod and admin role admin")
    promos = []
    for pair in doc.get("promotions") or []:
        if not (isinstance(pair, list) and len(pair) == 2 and all(p in ids for p in pair) and pair[0] != pair[1]):
            raise SiteError("promotions must be [from, to] pairs of site ids")
        promos.append((pair[0], pair[1]))
    return {"sites": sites, "promotions": promos}


def by_id(doc):
    return {s["id"]: s for s in doc["sites"]}


def current(env=None, doc=None):
    pass
    env = os.environ if env is None else env
    doc = doc or load()
    sid = (env.get("CONUCO_SITE") or "prod").strip()
    site = by_id(doc).get(sid)
    if not site:
        raise SiteError("CONUCO_SITE=%r is not a site in sites.json" % sid)
    return site


def pages(role):
    return list(PAGES.get(role) or PAGES["prod"])


def write_allowed(site, path):
    pass
    return not (site["role"] == "prod" and path in ADMIN_WRITES)


def in_container(env=None):
    return (os.environ if env is None else env).get("CONUCO_CONTAINER") == "1"


def public_view(site, doc=None, commit="", env=None):
    pass
    doc = doc or load()
    boxed = in_container(env)
    banner = (
        ""
        if site["role"] == "prod"
        else ("%s site: builds from branch %s. Not production." % (site["label"], site["branch"]))
    )
    if boxed and site["role"] != "prod":
        banner += " Runs in a container: the host's launchd jobs, Keychain and Console are not visible here."
    return {
        "id": site["id"],
        "label": site["label"],
        "role": site["role"],
        "branch": site["branch"],
        "port": site["port"],
        "color": site["color"],
        "commit": commit,
        "pages": pages(site["role"]),
        "container": boxed,
        "banner": banner,
        "sites": [
            {
                "id": s["id"],
                "label": s["label"],
                "role": s["role"],
                "port": s["port"],
                "color": s["color"],
                "branch": s["branch"],
            }
            for s in doc["sites"]
        ],
    }





def _git(repo, *args, timeout=60, binary=False):
    p = subprocess.run(
        ["git", "-C", repo] + list(args),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
        env=dict(os.environ, GIT_TERMINAL_PROMPT="0", LC_ALL="C"),
    )
    out = p.stdout if binary else p.stdout.decode("utf-8", "replace")
    return p.returncode, out, p.stderr.decode("utf-8", "replace")


def branch_head(repo, branch):
    pass
    if not BRANCH_RE.match(branch):
        return None
    rc, out, _ = _git(repo, "log", "-1", "--format=%H%x00%s%x00%cI", "refs/heads/" + branch, "--")
    if rc != 0 or "\x00" not in out:
        return None
    sha, subject, date = out.strip().split("\x00", 2)
    return {"sha": sha, "short": sha[:7], "subject": subject[:160], "date": date}


def refresh_branches(repo, branches, fetch=True):
    pass



    names = [b for b in branches if BRANCH_RE.match(b)]
    if fetch and names:
        try:
            if _git(repo, "fetch", "--quiet", "origin", *names, timeout=120)[0] != 0:
                return []
        except subprocess.TimeoutExpired:
            return []

    def checked_out():
        rc, wt, _ = _git(repo, "worktree", "list", "--porcelain")
        return (
            {l.split("refs/heads/", 1)[1] for l in wt.splitlines() if l.startswith("branch refs/heads/")}
            if rc == 0
            else None
        )

    busy = checked_out()
    if busy is None:
        return []
    moved = []
    for b in names:
        if b in busy:
            continue
        rc1, loc, _ = _git(repo, "rev-parse", "--verify", "--quiet", "refs/heads/" + b)
        rc2, rem, _ = _git(repo, "rev-parse", "--verify", "--quiet", "refs/remotes/origin/" + b)
        loc, rem = loc.strip(), rem.strip()
        if rc2 != 0 or not rem or loc == rem:
            continue
        if rc1 == 0 and _git(repo, "merge-base", "--is-ancestor", loc, rem)[0] != 0:
            continue
        old = loc if rc1 == 0 else "0" * len(rem)
        if _git(repo, "update-ref", "refs/heads/" + b, rem, old)[0] != 0:
            continue
        now = checked_out()
        if now is None or b in now:
            _git(repo, "update-ref", "refs/heads/" + b, old, rem) if rc1 == 0 else _git(
                repo, "update-ref", "-d", "refs/heads/" + b, rem
            )
            continue
        moved.append((b, loc[:7], rem[:7]))
    return moved


def branch_log(repo, branch, n=8):
    if not BRANCH_RE.match(branch):
        return []
    rc, out, _ = _git(repo, "log", "-%d" % n, "--format=%h%x00%s%x00%cI", "refs/heads/" + branch, "--")
    if rc != 0:
        return []
    rows = []
    for line in out.splitlines():
        parts = line.split("\x00")
        if len(parts) == 3:
            rows.append({"short": parts[0], "subject": parts[1][:160], "date": parts[2]})
    return rows





def site_url(site, env=None):
    pass


    env = os.environ if env is None else env
    if not in_container(env):
        return "http://127.0.0.1:%d" % site["port"]
    if env.get("CONUCO_ALL_CONTAINERS") == "1" or site.get("host_runtime") == "container":
        return "http://%s:%d" % (site["id"], site["port"])
    return "http://host.docker.test:%d" % site["port"]


def health(site, timeout=1.5, opener=None):
    pass
    url = site_url(site) + "/healthz"
    try:
        op = opener or urllib.request.urlopen
        with op(urllib.request.Request(url, headers={"Host": "127.0.0.1"}), timeout=timeout) as r:
            d = json.loads(r.read(65536).decode("utf-8"))
        return {
            "up": bool(d.get("ok")),
            "version": str(d.get("version") or ""),
            "site": str(d.get("site") or ""),
            "commit": str(d.get("commit") or ""),
        }
    except Exception as error:
        return {"up": False, "error": type(error).__name__}


STATUS_STATES = ("ok", "degraded", "down")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_STATUS_OPENER = urllib.request.build_opener(_NoRedirect, urllib.request.ProxyHandler({}))


def lane_status(site, timeout=1.5, opener=None):
    pass


    url = site_url(site) + "/conuco/status.json"
    try:
        op = opener or _STATUS_OPENER.open
        with op(urllib.request.Request(url, headers={"Host": "127.0.0.1"}), timeout=timeout) as r:
            d = json.loads(r.read(16384).decode("utf-8"))
    except urllib.error.HTTPError as error:
        return {"state": "not served yet" if error.code == 404 else "unknown", "error": "HTTP %d" % error.code}
    except Exception as error:
        return {"state": "unknown", "error": type(error).__name__}
    if not isinstance(d, dict) or d.get("v") != 1 or d.get("state") not in STATUS_STATES:
        return {"state": "unknown", "error": "not the v1 status shape"}
    counts = d.get("counts") if isinstance(d.get("counts"), dict) else {}
    w = d.get("waiting_on_owner")
    le = d.get("last_error")
    return {
        "state": d["state"],
        "counts": {
            str(k)[:40]: v for k, v in list(counts.items())[:12] if isinstance(v, int) and not isinstance(v, bool)
        },
        "waiting_on_owner": w if isinstance(w, int) and not isinstance(w, bool) else None,
        "last_error": le[:200] if isinstance(le, str) else None,
    }


def overview(repo=REPO, doc=None, health_fn=health, status_fn=None):
    pass

    doc = doc or load()
    status_fn = status_fn or lane_status
    rows = []
    for s in doc["sites"]:
        h = health_fn(s)
        head = branch_head(repo, s["branch"])
        running = h.get("commit") or ""
        if not h.get("up"):
            state = "down"
        elif not head or not running or running == "dev":
            state = "unknown"
        elif head["sha"].startswith(running) or running.startswith(head["short"]):
            state = "current"
        else:
            state = "behind"
        lane = status_fn(s) if h.get("up") else {"state": "down"}
        rows.append(dict(s, health=h, head=head, state=state, lane=lane))
    return {"sites": rows, "promotions": [{"from": a, "to": b} for a, b in doc["promotions"]]}





def version_key(v):
    pass
    m = re.match(r"^(\d{1,4})\.(\d{1,4})\.(\d{1,4})$", str(v or ""))
    return tuple(int(x) for x in m.groups()) if m else None


def promote_request(frm, to, runner_dir=RUNNER, doc=None, card="", now=None, health_fn=None):
    pass



    doc = doc or load()
    if (frm, to) not in doc["promotions"]:
        raise SiteError("promotion must be one of: " + ", ".join("%s to %s" % p for p in doc["promotions"]))
    if card and not re.match(r"^TKT-\d{1,6}$", card):
        raise SiteError("card must look like TKT-123")
    s = by_id(doc)
    if health_fn:
        va, vb = (version_key((health_fn(s[x]) or {}).get("version")) for x in (frm, to))
        if va and vb and va < vb:
            raise SiteError(
                "%s runs %s, older than %s on %s: promoting would move %s back. Bring %s up to date first."
                % (
                    s[frm]["label"],
                    ".".join(map(str, va)),
                    ".".join(map(str, vb)),
                    s[to]["label"],
                    s[to]["label"],
                    s[frm]["label"],
                )
            )
    req_dir = os.path.join(runner_dir, "requests")
    if not os.path.isdir(req_dir):
        raise SiteError("conuco-runner request folder not found on this machine")
    for folder in ("requests", "processing"):
        d = os.path.join(runner_dir, folder)
        for name in os.listdir(d) if os.path.isdir(d) else []:
            if name.startswith("promote-%s-" % to) and name.endswith(".json"):
                raise SiteError("a promotion to %s is already waiting (%s)" % (to, name[:-5]))
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(now))
    rid = "promote-%s-%s" % (to, stamp)
    req = {
        "id": rid,
        "action": "release_promote",
        "args": {"from": s[frm]["branch"], "to": s[to]["branch"], "card": card},
        "reason": "Admin site: promote %s to %s" % (s[frm]["label"], s[to]["label"]),
    }
    fd, tmp = tempfile.mkstemp(prefix=".%s." % rid, suffix=".tmp", dir=req_dir)
    with os.fdopen(fd, "w") as f:
        json.dump(req, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, os.path.join(req_dir, rid + ".json"))
    return {"id": rid, "from": frm, "to": to, "branch_from": s[frm]["branch"], "branch_to": s[to]["branch"]}


def runner_results(runner_dir=RUNNER, prefix="promote-", limit=10):
    pass
    out = []
    rdir = os.path.join(runner_dir, "results")
    names = [
        n for n in (os.listdir(rdir) if os.path.isdir(rdir) else []) if n.startswith(prefix) and n.endswith(".json")
    ]
    for name in sorted(names, reverse=True)[:limit]:
        try:
            with open(os.path.join(rdir, name), encoding="utf-8") as f:
                r = json.load(f)
            out.append(
                {
                    "id": r.get("id"),
                    "status": r.get("status"),
                    "finished": r.get("finished"),
                    "note": str(r.get("note") or "")[:200],
                    "out": str(r.get("stdout_tail") or "")[-300:],
                    "err": str(r.get("stderr_tail") or "")[-300:],
                }
            )
        except (OSError, ValueError):
            continue
    for folder in ("requests", "processing"):
        d = os.path.join(runner_dir, folder)
        for name in os.listdir(d) if os.path.isdir(d) else []:
            if name.startswith(prefix) and name.endswith(".json"):
                out.insert(0, {"id": name[:-5], "status": "waiting" if folder == "requests" else "running"})
    return out





def _safe_members(tf):
    for m in tf.getmembers():
        name = m.name
        if not name.startswith("dashboard/") and name != "dashboard":
            raise SiteError("archive has a path outside dashboard/: %s" % name[:80])
        rel = name[len("dashboard/") :] if name != "dashboard" else ""
        if rel.startswith("/") or ".." in rel.split("/"):
            raise SiteError("archive has an unsafe path: %s" % name[:80])
        if m.issym() or m.islnk() or not (m.isfile() or m.isdir()):
            raise SiteError("archive has a link or special file: %s" % name[:80])
        yield m, rel


def extract_tree(repo, sha, dest):
    pass
    if not SHA_RE.match(sha):
        raise SiteError("not a commit id")
    rc, data, err = _git(repo, "archive", "--format=tar", sha, "dashboard", timeout=300, binary=True)
    if rc != 0:
        raise SiteError("git archive failed: " + err.strip()[:200])
    os.makedirs(dest, mode=0o755)
    with tarfile.open(fileobj=io.BytesIO(data)) as tf:
        for m, rel in _safe_members(tf):
            if not rel:
                continue
            target = os.path.join(dest, rel)
            if m.isdir():
                os.makedirs(target, mode=0o755, exist_ok=True)
                continue
            os.makedirs(os.path.dirname(target), mode=0o755, exist_ok=True)
            src = tf.extractfile(m)
            with open(target, "wb") as f:
                shutil.copyfileobj(src, f)
            os.chmod(target, 0o755 if m.mode & 0o111 else 0o644)


def check_sums(root):
    pass
    sums = os.path.join(root, "SHA256SUMS")
    if not os.path.isfile(sums):
        raise SiteError("SHA256SUMS missing")
    listed = {}
    with open(sums, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            m = re.match(r"^([0-9a-f]{64})  (\S.*)$", line)
            if not m:
                raise SiteError("SHA256SUMS has a malformed line")
            listed[m.group(2)] = m.group(1)
    found = set()
    for d, _, files in os.walk(root):
        for name in files:
            rel = os.path.relpath(os.path.join(d, name), root)
            if rel == "SHA256SUMS":
                continue
            found.add(rel)
    if found != set(listed):
        extra, missing = sorted(found - set(listed)), sorted(set(listed) - found)
        raise SiteError("SHA256SUMS does not match the tree (unlisted %s; missing %s)" % (extra[:3], missing[:3]))
    for rel, want in listed.items():
        h = hashlib.sha256()
        with open(os.path.join(root, rel), "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        if h.hexdigest() != want:
            raise SiteError("checksum mismatch: %s" % rel)
    return len(listed)


def _site_dir(base, sid):
    return os.path.join(base, "sites", sid)


def container_state(base, sid):
    pass
    try:
        with open(os.path.join(_site_dir(base, sid), "container.json"), encoding="utf-8") as f:
            st = json.load(f)
        return st if isinstance(st, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_container_state(base, sid, st):
    d = _site_dir(base, sid)
    os.makedirs(d, mode=0o755, exist_ok=True)
    tmp = os.path.join(d, ".container.json.tmp-%d" % os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f)
    os.replace(tmp, os.path.join(d, "container.json"))


def installed(base, sid, runtime="native"):
    pass
    if runtime == "container":
        return str(container_state(base, sid).get("commit") or "")[:40]
    try:
        with open(os.path.join(_site_dir(base, sid), "current", ".conuco-commit"), encoding="utf-8") as f:
            return f.read().strip()[:40]
    except OSError:
        return ""


def _log_deploy(base, sid, entry):
    d = _site_dir(base, sid)
    os.makedirs(d, mode=0o755, exist_ok=True)
    entry = dict(entry, at=datetime.datetime.now().astimezone().isoformat(timespec="seconds"), site=sid)
    with open(os.path.join(d, "deploys.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def deploy_log(base, sid, limit=10):
    path = os.path.join(_site_dir(base, sid), "deploys.jsonl")
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.readlines()[-200:]
    except OSError:
        return []
    out = []
    for line in reversed(lines):
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
        if len(out) >= limit:
            break
    return out


class Host:
    pass

    def selftest(self, root):
        p = subprocess.run(
            [sys.executable, "-I", os.path.join(root, "server.py"), "--self-test"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=SELFTEST_TIMEOUT,
            env={k: v for k, v in os.environ.items() if not k.startswith("CONUCO_DASHBOARD_LAN")},
        )
        tail = p.stdout.decode("utf-8", "replace").strip().splitlines()[-1:] or [""]
        return p.returncode == 0, tail[0][:200]

    def kick(self, sid):
        if sys.platform != "darwin":
            return False, "not macOS; restart the site's container or service"
        label = "gui/%d/com.conuco.dashboard-%s" % (os.getuid(), sid)
        p = subprocess.run(
            ["launchctl", "kickstart", "-k", label], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60
        )
        return p.returncode == 0, p.stderr.decode("utf-8", "replace").strip()[:200]


    def _docker(self, *args, env_extra=None, timeout=900):
        exe = next((c for c in DOCKER_CANDIDATES if os.access(c, os.X_OK)), None) or shutil.which("docker")
        if not exe:
            return 127, "", "no docker CLI on this machine"
        env = dict(os.environ)

        env["PATH"] = ":".join(
            ["/opt/homebrew/bin", "/usr/local/bin", env.get("PATH") or "/usr/bin:/bin:/usr/sbin:/sbin"]
        )
        env.update(env_extra or {})
        try:
            p = subprocess.run(
                [exe] + list(args), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, timeout=timeout
            )
        except subprocess.TimeoutExpired:
            return 124, "", "timeout after %ds" % timeout
        out = p.stdout.decode("utf-8", "replace")
        return p.returncode, out, out.strip().splitlines()[-1][:200] if out.strip() else ""

    def image_tree(self, tag):
        pass
        rc, out, _ = self._docker(
            "image", "inspect", "--format", '{{index .Config.Labels "conuco.tree"}}', tag, timeout=60
        )
        return out.strip() if rc == 0 else ""

    def build(self, root, tag, tree, commit):
        rc, out, last = self._docker(
            "build",
            "--label",
            "conuco.tree=" + tree,
            "--build-arg",
            "CONUCO_COMMIT=" + commit,
            "-t",
            tag,
            "-f",
            os.path.join(root, "container", "Dockerfile"),
            root,
        )
        return rc == 0, last

    def tag(self, src, dst):
        rc, _, last = self._docker("tag", src, dst, timeout=60)
        return rc == 0, last

    def up(self, sid, compose_file, env):
        rc, _, last = self._docker(
            "compose",
            "-f",
            compose_file,
            "-p",
            COMPOSE_PROJECT,
            "up",
            "-d",
            "--no-deps",
            "--force-recreate",
            sid,
            env_extra=env,
            timeout=300,
        )
        return rc == 0, last

    def wait_healthy(self, site, commit, wait=HEALTH_WAIT):
        end = time.time() + wait
        h = {}
        while time.time() < end:
            h = health(site, timeout=2)
            if h.get("up") and commit.startswith(h.get("commit") or "-"):
                return True, ""
            time.sleep(3)
        return False, "not healthy within %ds (%s)" % (wait, h.get("error") or ("running " + (h.get("commit") or "?")))

    def prune(self, keep):
        rc, out, _ = self._docker("image", "ls", IMAGE, "--format", "{{.Repository}}:{{.Tag}}", timeout=60)
        if rc != 0:
            return
        for ref in out.split():
            if ref.startswith(IMAGE + ":tree-") and ref not in keep:
                self._docker("image", "rm", ref, timeout=120)


def sync_site(site, repo=REPO, base=BASE, host=None, kick=True, selftest=True):
    pass
    host = host or Host()
    sid = site["id"]
    if site["role"] == "prod":
        return {"site": sid, "result": "skip", "detail": "prod is installed by dashboard/install.sh"}
    head = branch_head(repo, site["branch"])
    if not head:
        return {"site": sid, "result": "fail", "detail": "branch %s not found in %s" % (site["branch"], repo)}
    if site.get("host_runtime") == "container":
        return sync_container(site, head, repo, base, host)
    if installed(base, sid) == head["sha"]:
        return {"site": sid, "result": "current", "commit": head["short"]}
    sdir = _site_dir(base, sid)
    os.makedirs(sdir, mode=0o755, exist_ok=True)
    build = os.path.join(sdir, head["short"])
    tmp = build + ".tmp-%d" % os.getpid()
    shutil.rmtree(tmp, ignore_errors=True)
    entry = {"commit": head["short"], "branch": site["branch"], "subject": head["subject"]}
    try:
        extract_tree(repo, head["sha"], tmp)
        if not (
            os.path.isfile(os.path.join(tmp, "sites.json")) and os.path.isfile(os.path.join(tmp, "conuco_sites.py"))
        ):
            raise SiteError(
                "branch %s is older than the four-site release (no sites.json); not deployed" % site["branch"]
            )
        n = check_sums(tmp)
        if selftest:
            ok, tail = host.selftest(tmp)
            if not ok:
                raise SiteError("self-test failed: " + tail)
        with open(os.path.join(tmp, ".conuco-commit"), "w", encoding="utf-8") as f:
            f.write(head["sha"] + "\n")
        shutil.rmtree(build, ignore_errors=True)
        os.replace(tmp, build)
        link_tmp = os.path.join(sdir, ".current.tmp-%d" % os.getpid())
        try:
            os.remove(link_tmp)
        except OSError:
            pass
        os.symlink(head["short"], link_tmp)
        os.replace(link_tmp, os.path.join(sdir, "current"))
    except Exception as error:
        shutil.rmtree(tmp, ignore_errors=True)
        detail = (
            str(error)[:300] if isinstance(error, SiteError) else "%s: %s" % (type(error).__name__, str(error)[:200])
        )
        _log_deploy(base, sid, dict(entry, result="fail", detail=detail))
        return {"site": sid, "result": "fail", "commit": head["short"], "detail": detail}
    kicked, kdetail = host.kick(sid) if kick else (False, "not restarted (--no-kick)")
    builds = sorted(
        (d for d in os.listdir(sdir) if re.match(r"^[0-9a-f]{7}$", d)),
        key=lambda d: os.path.getmtime(os.path.join(sdir, d)),
        reverse=True,
    )
    for old in builds[KEEP_BUILDS:]:
        if old != head["short"]:
            shutil.rmtree(os.path.join(sdir, old), ignore_errors=True)
    detail = "%d files verified; %s" % (n, "restarted" if kicked else kdetail)
    _log_deploy(base, sid, dict(entry, result="deployed", detail=detail))
    return {"site": sid, "result": "deployed", "commit": head["short"], "detail": detail}


def tree_of(repo, sha):
    pass
    rc, out, _ = _git(repo, "rev-parse", "--verify", "--quiet", sha + ":dashboard")
    tree = out.strip()
    if rc != 0 or not TREE_RE.match(tree):
        raise SiteError("no dashboard folder in %s" % sha[:7])
    return tree


def customer_settings(customer_file=None):
    pass

    customer_file = CUSTOMER_FILE if customer_file is None else customer_file
    doc = {}
    if os.path.isfile(customer_file):
        try:
            with open(customer_file, encoding="utf-8") as f:
                doc = json.load(f)
        except (OSError, ValueError) as error:
            raise SiteError("%s is not readable JSON: %s" % (customer_file, error))
        if not isinstance(doc, dict):
            raise SiteError("%s must be a JSON object" % customer_file)
    found = {
        "CONUCO_OVERLAY_DIR": os.environ.get("CONUCO_OVERLAY_DIR") or doc.get("overlay_dir"),
        "CONUCO_LAYOUT": os.environ.get("CONUCO_LAYOUT") or doc.get("layout"),
        "CONUCO_LOCAL_MODELS": os.environ.get("CONUCO_LOCAL_MODELS") or doc.get("local_models"),
    }
    found = {k: str(v) for k, v in found.items() if v not in (None, "")}
    if not found.get("CONUCO_OVERLAY_DIR") and not os.path.isfile(customer_file):
        return None
    if (
        set(found) != {"CONUCO_OVERLAY_DIR", "CONUCO_LAYOUT", "CONUCO_LOCAL_MODELS"}
        or found["CONUCO_LOCAL_MODELS"] not in ("0", "1")
        or not re.fullmatch(r"[a-z0-9-]{1,40}", found["CONUCO_LAYOUT"])
    ):
        raise SiteError(
            "a customer copy names its overlay folder, layout and local models (0 or 1) together, in %s "
            "or the CONUCO_OVERLAY_DIR, CONUCO_LAYOUT and CONUCO_LOCAL_MODELS settings" % customer_file
        )
    return found


def compose_env(site, head, repo, test_state=TEST_STATE, customer_file=None):
    pass
    env = {
        "CONUCO_RELEASE_REPO": repo,
        "CONUCO_SITE_COMMIT": head["short"],
        "CONUCO_TEST_STATE": test_state,
        "CONUCO_ALL_CONTAINERS": "0",
    }
    for var, path in (("CONUCO_BRAIN_SHARE", "/mnt/BrainDrive"), ("CONUCO_DB_SHARE", "/mnt/DataDrive")):
        if os.path.isdir(path):
            env[var] = path



    customer = customer_settings(customer_file)
    if customer:
        env.update(customer)
    else:
        env["CONUCO_OVERLAY_DIR"] = os.path.join(test_state, site["id"], "overlay")
        os.makedirs(env["CONUCO_OVERLAY_DIR"], exist_ok=True)
    return env


def sync_container(site, head, repo=REPO, base=BASE, host=None, test_state=TEST_STATE):
    pass


    host = host or Host()
    sid = site["id"]
    st = container_state(base, sid)
    entry = {"commit": head["short"], "branch": site["branch"], "subject": head["subject"], "runtime": "container"}
    if st.get("commit") == head["sha"]:
        h = health(site)
        if h.get("up"):
            return {"site": sid, "result": "current", "commit": head["short"]}
    try:
        compose_env(site, head, repo, test_state)
    except SiteError as error:
        _log_deploy(base, sid, dict(entry, result="fail", detail=str(error)[:300]))
        return {"site": sid, "result": "fail", "commit": head["short"], "detail": str(error)[:300]}
    sdir = _site_dir(base, sid)
    os.makedirs(sdir, mode=0o755, exist_ok=True)
    tmp = os.path.join(sdir, "build.tmp-%d" % os.getpid())
    shutil.rmtree(tmp, ignore_errors=True)
    built, tag, tree, n = "", "", "", 0
    try:
        tree = tree_of(repo, head["sha"])
        tag = "%s:tree-%s" % (IMAGE, tree[:12])
        extract_tree(repo, head["sha"], tmp)
        if not (
            os.path.isfile(os.path.join(tmp, "sites.json"))
            and os.path.isfile(os.path.join(tmp, "container", "compose.yaml"))
        ):
            raise SiteError("branch %s has no container files; not deployed" % site["branch"])
        n = check_sums(tmp)
        compose = os.path.join(sdir, "compose.yaml")
        shutil.copyfile(os.path.join(tmp, "container", "compose.yaml"), compose)
        if host.image_tree(tag) == tree:
            built = "reused image %s" % tag
        else:
            ok, last = host.build(tmp, tag, tree, head["short"])
            if not ok or host.image_tree(tag) != tree:
                raise SiteError("image build failed: " + (last or "no tree label on the image"))
            built = "built image %s" % tag
        ok, last = host.tag(tag, "%s:%s" % (IMAGE, sid))
        if not ok:
            raise SiteError("could not tag the image: " + last)
        for sub in ("state", "inbox"):
            os.makedirs(os.path.join(test_state, sid, sub), mode=0o700, exist_ok=True)
        ok, last = host.up(sid, compose, compose_env(site, head, repo, test_state))
        if not ok:
            raise SiteError("compose up failed: " + last)
        ok, last = host.wait_healthy(site, head["sha"])
        if not ok:
            raise SiteError(last)
    except Exception as error:
        shutil.rmtree(tmp, ignore_errors=True)
        detail = (
            str(error)[:300] if isinstance(error, SiteError) else "%s: %s" % (type(error).__name__, str(error)[:200])
        )
        prev = st.get("image")
        if prev and st.get("commit") and prev != tag:

            back = {"short": st["commit"][:7], "sha": st["commit"], "subject": ""}
            okt, _ = host.tag(prev, "%s:%s" % (IMAGE, sid))
            try:
                oku = (
                    okt
                    and host.up(sid, os.path.join(sdir, "compose.yaml"), compose_env(site, back, repo, test_state))[0]
                )
            except SiteError:
                oku = False
            detail += "; previous image %s %s" % (prev.split(":")[-1], "restored" if oku else "could not be restored")
        _log_deploy(base, sid, dict(entry, result="fail", detail=detail))
        return {"site": sid, "result": "fail", "commit": head["short"], "detail": detail}
    shutil.rmtree(tmp, ignore_errors=True)
    new_st = {
        "commit": head["sha"],
        "tree": tree,
        "image": tag,
        "previous": st.get("image") if st.get("image") != tag else st.get("previous"),
    }
    _write_container_state(base, sid, new_st)
    return_detail = "%d files verified; %s; container healthy" % (n, built)
    _log_deploy(base, sid, dict(entry, result="deployed", detail=return_detail))
    return {"site": sid, "result": "deployed", "commit": head["short"], "detail": return_detail}


def prune_images(base=BASE, host=None, doc=None):
    pass
    doc = doc or load()
    host = host or Host()
    keep = set()
    for s in doc["sites"]:
        st = container_state(base, s["id"])
        keep.update(x for x in (st.get("image"), st.get("previous")) if x)
    host.prune(keep)
    return sorted(keep)


def sync(repo=REPO, base=BASE, only=None, host=None, kick=True, selftest=True, doc=None, fetch=True):
    pass
    doc = doc or load()
    os.makedirs(os.path.join(base, "sites"), mode=0o755, exist_ok=True)
    lock = open(os.path.join(base, "sites", ".sync.lock"), "w")
    try:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return [{"site": only or "all", "result": "skip", "detail": "another sync is running"}]
        out = []
        if fetch:
            refresh_branches(
                repo,
                sorted(
                    {
                        s["branch"]
                        for s in doc["sites"]
                        if s.get("branch") and s.get("branch") != "prod" and (not only or s["id"] == only)
                    }
                ),
            )
        for s in doc["sites"]:
            if only and s["id"] != only:
                continue
            out.append(sync_site(s, repo, base, host, kick, selftest))
        if any(r.get("result") == "deployed" and by_id(doc)[r["site"]].get("host_runtime") == "container" for r in out):
            prune_images(base, host, doc)
        return out
    finally:
        lock.close()


def deployments(base=BASE, runner_dir=RUNNER, repo=REPO, doc=None):
    doc = doc or load()
    return {
        "sites": [
            {
                "id": s["id"],
                "label": s["label"],
                "branch": s["branch"],
                "runtime": s.get("host_runtime", "native"),
                "installed": installed(base, s["id"], s.get("host_runtime", "native"))[:7]
                if s["role"] != "prod"
                else "",
                "log": deploy_log(base, s["id"]),
                "branch_log": branch_log(repo, s["branch"], 5),
            }
            for s in doc["sites"]
        ],
        "promotions": runner_results(runner_dir),
    }





def self_test():
    results = []

    def check(name, cond):
        results.append((name, bool(cond)))
        print(("PASS " if cond else "FAIL ") + name)

    doc = load()
    check("t01 sites.json loads with four sites", sorted(s["id"] for s in doc["sites"]) == sorted(SITE_IDS))
    check(
        "t02 ports are distinct and prod keeps 8770",
        by_id(doc)["prod"]["port"] == 8770 and len({s["port"] for s in doc["sites"]}) == 4,
    )
    check(
        "t03 promotions are dev to preprod and preprod to prod only",
        doc["promotions"] == [("dev", "preprod"), ("preprod", "prod")],
    )
    tmp = tempfile.mkdtemp(prefix="conuco-sites-")
    try:
        bad = os.path.join(tmp, "bad.json")
        with open(bad, "w") as f:
            json.dump({"schema": "conuco-sites/1", "sites": doc["sites"][:3]}, f)
        try:
            load(bad)
            check("t04 a list without all four sites is refused", False)
        except SiteError:
            check("t04 a list without all four sites is refused", True)
        dup = json.loads(json.dumps({"schema": "conuco-sites/1", "sites": doc["sites"]}))
        dup["sites"][1]["port"] = dup["sites"][0]["port"]
        with open(bad, "w") as f:
            json.dump(dup, f)
        try:
            load(bad)
            check("t05 two sites on one port are refused", False)
        except SiteError:
            check("t05 two sites on one port are refused", True)
        check(
            "t06 CONUCO_SITE picks the site; default is prod",
            current({"CONUCO_SITE": "dev"}, doc)["port"] == 8776 and current({}, doc)["id"] == "prod",
        )
        try:
            current({"CONUCO_SITE": "staging"}, doc)
            check("t07 an unknown site name is refused", False)
        except SiteError:
            check("t07 an unknown site name is refused", True)
        p, a = by_id(doc)["prod"], by_id(doc)["admin"]
        check(
            "t08 prod refuses control-plane writes; admin takes them",
            not write_allowed(p, "/api/admin/promote")
            and not write_allowed(p, "/api/intake/save")
            and write_allowed(a, "/api/admin/promote")
            and write_allowed(p, "/api/approve"),
        )
        check(
            "t09 prod pages are operations only; admin has sites and setup; test has both",
            "setup" not in pages("prod")
            and "sites" not in pages("prod")
            and "sites" in pages("admin")
            and "setup" in pages("test")
            and "console" in pages("test"),
        )
        check(
            "t10 the banner is empty on prod and named elsewhere",
            public_view(p, doc)["banner"] == "" and "Dev" in public_view(by_id(doc)["dev"], doc)["banner"],
        )

        repo = os.path.join(tmp, "repo")
        os.makedirs(os.path.join(repo, "dashboard", "static"))
        env = dict(
            os.environ,
            GIT_AUTHOR_NAME="t",
            GIT_AUTHOR_EMAIL="t@localhost",
            GIT_COMMITTER_NAME="t",
            GIT_COMMITTER_EMAIL="t@localhost",
        )

        def g(*args):
            subprocess.run(
                ["git", "-C", repo] + list(args),
                check=True,
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        def write_tree(extra=""):
            files = {
                "server.py": "print('ok')\n" + extra,
                "sites.json": json.dumps({"x": 1}),
                "conuco_sites.py": "# x\n",
                "static/app.js": "1;\n",
            }
            for rel, text in files.items():
                with open(os.path.join(repo, "dashboard", rel), "w") as f:
                    f.write(text)
            lines = []
            for rel in sorted(files):
                with open(os.path.join(repo, "dashboard", rel), "rb") as f:
                    lines.append("%s  %s" % (hashlib.sha256(f.read()).hexdigest(), rel))
            with open(os.path.join(repo, "dashboard", "SHA256SUMS"), "w") as f:
                f.write("\n".join(lines) + "\n")

        subprocess.run(["git", "init", "-q", "-b", "dev", repo], check=True, env=env)
        write_tree()
        g("add", "-A")
        g("commit", "-q", "-m", "one")

        class FakeHost(Host):
            def __init__(self, ok=True):
                self.ok, self.kicked = ok, []

            def selftest(self, root):
                return self.ok, "fake"

            def kick(self, sid):
                self.kicked.append(sid)
                return True, ""

        base = os.path.join(tmp, "base")
        dev = dict(by_id(doc)["dev"], host_runtime="native")
        fh = FakeHost()
        r1 = sync_site(dev, repo, base, fh)
        head = branch_head(repo, "dev")
        check(
            "t11 sync builds the site from its branch head and restarts it",
            r1["result"] == "deployed"
            and installed(base, "dev") == head["sha"]
            and fh.kicked == ["dev"]
            and os.path.isfile(os.path.join(base, "sites", "dev", "current", "server.py")),
        )
        r2 = sync_site(dev, repo, base, fh)
        check(
            "t12 a second sync with the same head changes nothing", r2["result"] == "current" and fh.kicked == ["dev"]
        )
        with open(os.path.join(repo, "dashboard", "static", "app.js"), "w") as f:
            f.write("2;\n")
        g("commit", "-q", "-am", "unlisted change")
        r3 = sync_site(dev, repo, base, fh)
        check(
            "t13 a tree whose SHA256SUMS does not match is refused and the old build keeps running",
            r3["result"] == "fail" and "checksum" in r3["detail"] and installed(base, "dev") == head["sha"],
        )
        write_tree("# two\n")
        g("add", "-A")
        g("commit", "-q", "-m", "two")
        r4 = sync_site(dev, repo, base, FakeHost(ok=False))
        check(
            "t14 a build whose self-test fails is not swapped in",
            r4["result"] == "fail" and "self-test" in r4["detail"] and installed(base, "dev") == head["sha"],
        )
        r5 = sync_site(dev, repo, base, fh)
        check(
            "t15 the next good head is deployed",
            r5["result"] == "deployed" and installed(base, "dev") == branch_head(repo, "dev")["sha"],
        )
        os.remove(os.path.join(repo, "dashboard", "sites.json"))
        write_tree()
        os.remove(os.path.join(repo, "dashboard", "sites.json"))
        with open(os.path.join(repo, "dashboard", "SHA256SUMS")) as f:
            kept = [l for l in f if not l.rstrip().endswith("sites.json")]
        with open(os.path.join(repo, "dashboard", "SHA256SUMS"), "w") as f:
            f.writelines(kept)
        g("add", "-A")
        g("commit", "-q", "-m", "old")
        r6 = sync_site(dev, repo, base, fh)
        check(
            "t16 a branch older than the four-site release is never deployed",
            r6["result"] == "fail" and "older" in r6["detail"],
        )
        check("t17 prod is never built by sync", sync_site(by_id(doc)["prod"], repo, base, fh)["result"] == "skip")
        check(
            "t18 the deploy log keeps each result, newest first",
            [e["result"] for e in deploy_log(base, "dev")][:3] == ["fail", "deployed", "fail"],
        )

        bio = io.BytesIO()
        with tarfile.open(fileobj=bio, mode="w") as tf:
            ti = tarfile.TarInfo("dashboard/../evil")
            ti.size = 1
            tf.addfile(ti, io.BytesIO(b"x"))
        bio.seek(0)
        try:
            with tarfile.open(fileobj=bio) as tf:
                list(_safe_members(tf))
            check("t19 an archive path that climbs out is refused", False)
        except SiteError:
            check("t19 an archive path that climbs out is refused", True)

        rd = os.path.join(tmp, "runner")
        os.makedirs(os.path.join(rd, "requests"))
        os.makedirs(os.path.join(rd, "results"))
        r = promote_request("dev", "preprod", rd, doc, card="TKT-1600")
        with open(os.path.join(rd, "requests", r["id"] + ".json")) as f:
            req = json.load(f)
        check(
            "t20 promotion files one release_promote request for the runner",
            req["action"] == "release_promote" and req["args"] == {"from": "dev", "to": "preprod", "card": "TKT-1600"},
        )
        try:
            promote_request("dev", "preprod", rd, doc)
            check("t21 a second promotion to the same site waits for the first", False)
        except SiteError:
            check("t21 a second promotion to the same site waits for the first", True)
        try:
            promote_request("dev", "prod", rd, doc)
            check("t22 dev cannot jump to prod", False)
        except SiteError:
            check("t22 dev cannot jump to prod", True)
        check("t23 waiting promotions show in the results list", runner_results(rd)[0]["status"] == "waiting")
        _vers = {"preprod": "1.46.4", "prod": "1.47.4", "dev": "1.60.0"}
        try:
            promote_request("preprod", "prod", rd, doc, health_fn=lambda st: {"version": _vers[st["id"]]})
            check("t23b a promotion that would lower the target's version is refused", False)
        except SiteError as e:
            check("t23b a promotion that would lower the target's version is refused", "older than 1.47.4" in str(e))
        _vers["preprod"] = "1.60.0"
        check(
            "t23c the same promotion is filed once the source is newer, and an unknown version does not block",
            promote_request("preprod", "prod", rd, doc, health_fn=lambda st: {"version": _vers[st["id"]]})[
                "id"
            ].startswith("promote-prod-")
            and version_key("dev") is None
            and version_key("1.9.10") > version_key("1.9.9"),
        )


        class FakeDocker(Host):
            def __init__(self):
                self.images, self.tags, self.ups, self.builds, self.healthy_ok, self.pruned = {}, {}, [], [], True, None

            def image_tree(self, tag):
                return self.images.get(self.tags.get(tag, tag), "")

            def build(self, root, tag, tree, commit):
                ok = os.path.isfile(os.path.join(root, "container", "Dockerfile"))
                if ok:
                    self.images[tag] = tree
                    self.builds.append(tag)
                return ok, "" if ok else "no Dockerfile"

            def tag(self, src, dst):
                self.tags[dst] = self.tags.get(src, src)
                return True, ""

            def up(self, sid, compose_file, env):
                self.ups.append((sid, env["CONUCO_SITE_COMMIT"], self.tags.get("%s:%s" % (IMAGE, sid))))
                return os.path.isfile(compose_file), ""

            def wait_healthy(self, site, commit, wait=0):
                return self.healthy_ok, "" if self.healthy_ok else "not healthy within 0s (fake)"

            def prune(self, keep):
                self.pruned = sorted(keep)

        def add_container_files():
            os.makedirs(os.path.join(repo, "dashboard", "container"), exist_ok=True)
            with open(os.path.join(repo, "dashboard", "container", "Dockerfile"), "w") as f:
                f.write("FROM scratch\n")
            with open(os.path.join(repo, "dashboard", "container", "compose.yaml"), "w") as f:
                f.write("services: {}\n")
            with open(os.path.join(repo, "dashboard", "sites.json"), "w") as f:
                f.write(json.dumps({"x": 1}))
            rels = []
            for d, _, fs in os.walk(os.path.join(repo, "dashboard")):
                for name in fs:
                    rel = os.path.relpath(os.path.join(d, name), os.path.join(repo, "dashboard"))
                    if rel != "SHA256SUMS":
                        rels.append(rel)
            lines = []
            for rel in sorted(rels):
                with open(os.path.join(repo, "dashboard", rel), "rb") as f:
                    lines.append("%s  %s" % (hashlib.sha256(f.read()).hexdigest(), rel))
            with open(os.path.join(repo, "dashboard", "SHA256SUMS"), "w") as f:
                f.write("\n".join(lines) + "\n")

        add_container_files()
        g("add", "-A")
        g("commit", "-q", "-m", "containers")
        g("branch", "-f", "preprod")
        g("checkout", "-q", "-b", "side")
        g("commit", "-q", "--allow-empty", "-m", "same tree, another commit")
        g("branch", "-f", "preprod", "side")
        g("checkout", "-q", "dev")
        cdev = dict(by_id(doc)["dev"], host_runtime="container")
        cpre = dict(by_id(doc)["preprod"], host_runtime="container")
        tstate = os.path.join(tmp, "teststate")
        fd = FakeDocker()
        c1 = sync_container(cdev, branch_head(repo, "dev"), repo, base, fd, tstate)
        tree = tree_of(repo, branch_head(repo, "dev")["sha"])
        check(
            "t25 a container site builds one image named after its dashboard tree and starts it",
            c1["result"] == "deployed"
            and fd.builds == ["%s:tree-%s" % (IMAGE, tree[:12])]
            and fd.ups[-1][0] == "dev"
            and installed(base, "dev", "container") == branch_head(repo, "dev")["sha"]
            and os.path.isdir(os.path.join(tstate, "dev", "state")),
        )
        c2 = sync_container(cpre, branch_head(repo, "preprod"), repo, base, fd, tstate)
        check(
            "t26 pre-prod with the same dashboard tree reuses the image dev built (no second build)",
            c2["result"] == "deployed"
            and len(fd.builds) == 1
            and "reused" in c2["detail"]
            and fd.ups[-1] == ("preprod", branch_head(repo, "preprod")["short"], "%s:tree-%s" % (IMAGE, tree[:12])),
        )
        old_image = container_state(base, "dev")["image"]
        write_tree("# three\n")
        add_container_files()
        g("add", "-A")
        g("commit", "-q", "-m", "three")
        fd.healthy_ok = False
        c3 = sync_container(cdev, branch_head(repo, "dev"), repo, base, fd, tstate)
        check(
            "t27 an unhealthy new container is replaced by the previous good image",
            c3["result"] == "fail"
            and "restored" in c3["detail"]
            and fd.tags["%s:dev" % IMAGE] == old_image
            and container_state(base, "dev")["image"] == old_image,
        )
        global CUSTOMER_FILE
        saved_cf, CUSTOMER_FILE = CUSTOMER_FILE, os.path.join(tmp, "no-customer.json")
        saved_t33 = {k: os.environ.pop(k, None) for k in ("CONUCO_OVERLAY_DIR", "CONUCO_LAYOUT", "CONUCO_LOCAL_MODELS")}
        os.environ["CONUCO_OVERLAY_DIR"] = "/customer/overlay"
        try:
            builds_before, ups_before = len(fd.builds), len(fd.ups)
            c33 = sync_container(cdev, branch_head(repo, "dev"), repo, base, fd, tstate)
        finally:
            CUSTOMER_FILE = saved_cf
            os.environ.pop("CONUCO_OVERLAY_DIR", None)
            for k, v in saved_t33.items():
                if v is not None:
                    os.environ[k] = v
        check(
            "t33 a partial customer setting fails the sync before any build or start, and is logged",
            c33["result"] == "fail"
            and "customer copy" in c33["detail"]
            and len(fd.builds) == builds_before
            and len(fd.ups) == ups_before
            and deploy_log(base, "dev", 1)[0]["result"] == "fail",
        )
        fd.healthy_ok = True
        c4 = sync_container(cdev, branch_head(repo, "dev"), repo, base, fd, tstate)
        st4 = container_state(base, "dev")
        check(
            "t28 the next healthy deploy records the old image as the fallback",
            c4["result"] == "deployed" and st4["previous"] == old_image and st4["image"] != old_image,
        )
        prune_images(base, fd, {"sites": [cdev, cpre, by_id(doc)["admin"], by_id(doc)["prod"]], "promotions": []})
        check(
            "t29 pruning keeps every image a container site uses now or falls back to",
            set(fd.pruned) == {st4["image"], st4["previous"]} | {container_state(base, "preprod")["image"]},
        )
        env = {"CONUCO_CONTAINER": "1"}
        check(
            "t30 inside a container a native site is reached through host.docker.test, a container site by name",
            site_url(by_id(doc)["prod"], env) == "http://host.docker.test:8770"
            and site_url(cdev, env) == "http://dev:8776"
            and site_url(by_id(doc)["prod"], {}) == "http://127.0.0.1:8770"
            and site_url(by_id(doc)["prod"], dict(env, CONUCO_ALL_CONTAINERS="1")) == "http://prod:8770",
        )
        check(
            "t31 sites.json runs dev and pre-prod as containers and admin and prod natively",
            {s["id"]: s["host_runtime"] for s in doc["sites"]}
            == {"admin": "native", "dev": "container", "preprod": "container", "prod": "native"}
            and "container" in public_view(cdev, doc, env=env)["banner"],
        )
        ts = tempfile.mkdtemp(prefix="cs-t32-")
        keys = ("CONUCO_OVERLAY_DIR", "CONUCO_LAYOUT", "CONUCO_LOCAL_MODELS")
        saved_env = {k: os.environ.pop(k, None) for k in keys}
        cf = os.path.join(ts, "customer.json")
        try:
            ce = compose_env(cdev, {"short": "abc1234"}, "/r", test_state=ts, customer_file=cf)
            with open(cf, "w") as f:
                json.dump({"overlay_dir": "/customer/overlay", "layout": "academy", "local_models": 0}, f)
            ce2 = compose_env(cdev, {"short": "abc1234"}, "/r", test_state=ts, customer_file=cf)
            with open(cf, "w") as f:
                json.dump({"overlay_dir": "/customer/overlay"}, f)
            try:
                compose_env(cdev, {"short": "abc1234"}, "/r", test_state=ts, customer_file=cf)
                half = False
            except SiteError:
                half = True
            os.remove(cf)
            os.environ["CONUCO_OVERLAY_DIR"] = "/customer/overlay"
            try:
                compose_env(cdev, {"short": "abc1234"}, "/r", test_state=ts, customer_file=cf)
                half_env = False
            except SiteError:
                half_env = True
        finally:
            for k in keys:
                os.environ.pop(k, None)
                if saved_env[k] is not None:
                    os.environ[k] = saved_env[k]
        check(
            "t32 the home server gets an empty overlay; a customer file passes all three settings; a partial one is refused",
            ce["CONUCO_OVERLAY_DIR"] == os.path.join(ts, "dev", "overlay")
            and os.path.isdir(ce["CONUCO_OVERLAY_DIR"])
            and ce2["CONUCO_OVERLAY_DIR"] == "/customer/overlay"
            and ce2["CONUCO_LAYOUT"] == "academy"
            and ce2["CONUCO_LOCAL_MODELS"] == "0"
            and half
            and half_env,
        )
        asked = []
        ov = overview(
            repo,
            doc,
            health_fn=lambda s: {"up": s["id"] == "dev", "commit": head["short"]},
            status_fn=lambda s: asked.append(s["id"]) or {"state": "degraded"},
        )
        st = {x["id"]: x["state"] for x in ov["sites"]}
        check(
            "t24 overview marks down sites and compares the running commit with the branch head",
            st["admin"] == "down" and st["dev"] in ("behind", "current"),
        )
        lanes = {x["id"]: x["lane"]["state"] for x in ov["sites"]}
        check(
            "t24b overview asks only up sites for their status contract",
            asked == ["dev"] and lanes["dev"] == "degraded" and lanes["admin"] == "down",
        )

        class _R:
            def __init__(self, body):
                self.body = body

            def read(self, n):
                return self.body[:n]

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def _op(body):
            return lambda req, timeout: _R(body)

        def _404(req, timeout):
            raise urllib.error.HTTPError(req.full_url, 404, "nf", {}, None)

        dev = by_id(doc)["dev"]
        good = json.dumps(
            {
                "v": 1,
                "at": "2026-12-16T00:00:00Z",
                "state": "ok",
                "counts": {"feeds_ok": 3, "x": True},
                "waiting_on_owner": 2,
                "last_error": None,
            }
        ).encode()
        ls_ok = lane_status(dev, opener=_op(good))
        check(
            "t24c lane_status reads the v1 shape and drops bad counts",
            ls_ok["state"] == "ok" and ls_ok["counts"] == {"feeds_ok": 3} and ls_ok["waiting_on_owner"] == 2,
        )
        check(
            "t24d lane_status: an older lane (404) is not served yet",
            lane_status(dev, opener=_404)["state"] == "not served yet",
        )
        hs = [type(h).__name__ for h in _STATUS_OPENER.handlers]
        check(
            "t24f lane_status uses no proxy and follows no redirect",
            "_NoRedirect" in hs and "ProxyHandler" not in hs and "HTTPRedirectHandler" not in hs,
        )
        check(
            "t24e lane_status: a wrong shape is unknown", lane_status(dev, opener=_op(b'{"v":2}'))["state"] == "unknown"
        )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    t2 = tempfile.mkdtemp(prefix="conuco-sites-ff-")
    try:
        g = lambda d, *a: subprocess.run(
            ["git", "-C", d] + list(a),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=dict(
                os.environ,
                GIT_AUTHOR_NAME="t",
                GIT_AUTHOR_EMAIL="t@t",
                GIT_COMMITTER_NAME="t",
                GIT_COMMITTER_EMAIL="t@t",
            ),
        )
        org, loc = os.path.join(t2, "origin.git"), os.path.join(t2, "local")
        g(t2, "init", "-q", "--bare", org)
        g(t2, "clone", "-q", org, loc)
        g(loc, "checkout", "-q", "-b", "prod")
        open(os.path.join(loc, "f"), "w").write("1")
        g(loc, "add", "f")
        g(loc, "commit", "-q", "-m", "one")
        g(loc, "branch", "dev")
        g(loc, "branch", "side")
        g(loc, "push", "-q", "origin", "prod", "dev", "side")
        old = g(loc, "rev-parse", "dev").stdout.decode().strip()
        other = os.path.join(t2, "other")
        g(t2, "clone", "-q", org, other)
        g(other, "checkout", "-q", "dev")
        open(os.path.join(other, "f"), "w").write("2")
        g(other, "commit", "-q", "-am", "two")
        g(other, "push", "-q", "origin", "dev")
        g(other, "checkout", "-q", "side")
        open(os.path.join(other, "f"), "w").write("3")
        g(other, "commit", "-q", "-am", "three")
        g(other, "push", "-q", "origin", "side")
        g(loc, "checkout", "-q", "side")
        moved = refresh_branches(loc, ["dev", "side"])
        new = g(loc, "rev-parse", "dev").stdout.decode().strip()
        check(
            "t40 a merged site branch on origin moves the local branch by fast-forward; a checked-out one never moves",
            [m[0] for m in moved] == ["dev"] and new != old and refresh_branches(loc, ["dev"], fetch=False) == [],
        )
        g(other, "checkout", "-q", "dev")
        open(os.path.join(other, "f"), "w").write("4")
        g(other, "commit", "-q", "-am", "four")
        g(other, "push", "-q", "origin", "dev")
        g(loc, "fetch", "-q", "origin")
        g(loc, "remote", "set-url", "origin", os.path.join(t2, "gone.git"))
        before = g(loc, "rev-parse", "dev").stdout.decode().strip()
        check(
            "t41 a failed fetch moves nothing, even when a cached origin ref is ahead",
            refresh_branches(loc, ["dev"]) == [] and g(loc, "rev-parse", "dev").stdout.decode().strip() == before,
        )
    finally:
        shutil.rmtree(t2, ignore_errors=True)
    passed = sum(1 for _, ok in results if ok)
    print("conuco_sites self-test: %d of %d passed" % (passed, len(results)))
    return 0 if passed == len(results) else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Conuco sites")
    ap.add_argument("cmd", nargs="?", choices=("sync", "overview"))
    ap.add_argument("--site", choices=SITE_IDS)
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--base", default=BASE)
    ap.add_argument("--no-kick", action="store_true")
    ap.add_argument("--no-selftest", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.cmd == "sync":
        res = sync(a.repo, a.base, a.site, kick=not a.no_kick, selftest=not a.no_selftest)
        for r in res:
            print("%s %s %s %s" % (r["site"], r["result"], r.get("commit", ""), r.get("detail", "")))
        return 1 if any(r["result"] == "fail" for r in res) else 0
    if a.cmd == "overview":
        print(json.dumps(overview(a.repo), indent=1))
        return 0
    ap.print_help()
    return 64


if __name__ == "__main__":
    sys.exit(main())
