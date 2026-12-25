pass


















import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import tempfile
import threading
import time

ROLES = ("owner", "admin", "viewer")
WRITE_ROLES = ("owner", "admin")
READ_ONLY_POSTS = frozenset(("/api/bugreport/build",))
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,31}$")
MIN_PW_LEN = 12
MAX_PW_LEN = 256
ITERATIONS = 310000
SESSION_MAX_S = 12 * 3600
SESSION_IDLE_S = 2 * 3600
LOCK_S = 15 * 60
FAILS_PER_NAME = 5
FAILS_PER_ADDR = 20
COOKIE = "conuco_session"

OPEN_PATHS = frozenset(
    (
        "/login",
        "/healthz",
        "/conuco/status.json",
        "/static/login.js",
        "/static/login.css",
        "/static/tokens.css",
        "/static/favicon.svg",
        "/static/logo-mark.svg",
        "/api/auth/state",
        "/api/auth/login",
        "/api/auth/setup",
    )
)


def enabled(edition):
    raw = os.environ.get("CONUCO_AUTH")
    if raw not in (None, "", "0", "1"):
        raise SystemExit("CONUCO_AUTH must be 0 or 1, not %r" % raw)
    if raw == "0":
        return False
    return raw == "1" or edition == "tester"


def accounts_path():
    home = os.environ.get("CONUCO_HOME") or "~/.conuco"
    return os.path.abspath(os.path.expanduser(os.environ.get("CONUCO_ACCOUNTS") or os.path.join(home, "accounts.json")))


def hash_password(password, salt=None, iterations=ITERATIONS):
    salt = salt or secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return "pbkdf2_sha256$%d$%s$%s" % (iterations, base64.b64encode(salt).decode(), base64.b64encode(dk).decode())


def verify_password(password, stored):
    try:
        algo, iters, salt, want = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        got = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), base64.b64decode(salt), int(iters))
        return hmac.compare_digest(got, base64.b64decode(want))
    except (ValueError, TypeError):
        return False


_DUMMY = []


def _dummy():
    if not _DUMMY:
        _DUMMY.append(hash_password(secrets.token_urlsafe(16)))
    return _DUMMY[0]


def check_password_rules(name, password):
    if not isinstance(password, str) or len(password) < MIN_PW_LEN:
        return "the password needs at least %d characters" % MIN_PW_LEN
    if len(password) > MAX_PW_LEN:
        return "the password is too long"
    if name and name in password.lower():
        return "the password must not contain the account name"
    return ""


class Store:
    pass

    def __init__(self, path=None):
        self.path = path or accounts_path()
        self.lock = threading.Lock()

    def _read(self):
        p = self.path
        if os.path.islink(p):
            raise PermissionError("the accounts file is a link, refused")
        if not os.path.exists(p):
            return {"schema": "conuco-accounts/1", "accounts": {}}
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or not isinstance(data.get("accounts"), dict):
            raise ValueError("the accounts file is not in the expected shape")
        return data

    def _write(self, data):
        folder = os.path.dirname(self.path)
        os.makedirs(folder, mode=0o700, exist_ok=True)
        if os.path.islink(folder) or os.path.islink(self.path):
            raise PermissionError("the accounts folder or file is a link, refused")
        fd, tmp = tempfile.mkstemp(prefix=".accounts-", dir=folder)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=1, sort_keys=True)
            os.chmod(tmp, 0o600)
            os.replace(tmp, self.path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

    def accounts(self):
        with self.lock:
            return self._read()["accounts"]

    def empty(self):
        return not self.accounts()

    def public(self):
        return [
            {"name": n, "role": a.get("role"), "created": a.get("created")} for n, a in sorted(self.accounts().items())
        ]

    def add(self, name, password, role, first=False):
        name = (name or "").strip().lower()
        if not NAME_RE.match(name):
            raise ValueError(
                "an account name is 2 to 32 of a-z, 0-9, dot, dash and underscore, starting with a letter or digit"
            )
        if role not in ROLES:
            raise ValueError("role must be owner, admin or viewer")
        why = check_password_rules(name, password)
        if why:
            raise ValueError(why)
        with self.lock:
            data = self._read()
            if first and data["accounts"]:
                raise PermissionError("setup is done: sign in instead")
            if first and role != "owner":
                raise ValueError("the first account must be an owner")
            if name in data["accounts"]:
                raise ValueError("that account already exists")
            data["accounts"][name] = {
                "role": role,
                "hash": hash_password(password),
                "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
            self._write(data)

    def remove(self, name):
        with self.lock:
            data = self._read()
            acct = data["accounts"].get(name)
            if not acct:
                raise ValueError("no such account")
            owners = [n for n, a in data["accounts"].items() if a.get("role") == "owner"]
            if acct.get("role") == "owner" and len(owners) <= 1:
                raise ValueError("the last owner account cannot be removed")
            del data["accounts"][name]
            self._write(data)

    def set_password(self, name, password):
        why = check_password_rules(name, password)
        if why:
            raise ValueError(why)
        with self.lock:
            data = self._read()
            if name not in data["accounts"]:
                raise ValueError("no such account")
            data["accounts"][name]["hash"] = hash_password(password)
            self._write(data)

    def check(self, name, password):
        pass
        acct = self.accounts().get((name or "").strip().lower()) if isinstance(name, str) else None
        if not acct or not isinstance(password, str) or len(password) > MAX_PW_LEN:
            verify_password(password if isinstance(password, str) else "", _dummy())
            return None
        return acct.get("role") if verify_password(password, acct.get("hash", "")) else None


class Sessions:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.items = {}
        self.fails = {}
        self.lock = threading.Lock()

    def start(self, name, role):
        token = secrets.token_urlsafe(32)
        now = self.clock()
        with self.lock:
            self.items[token] = {"name": name, "role": role, "start": now, "seen": now}
        return token

    def get(self, token):
        if not token:
            return None
        now = self.clock()
        with self.lock:
            s = self.items.get(token)
            if not s:
                return None
            if now - s["start"] > SESSION_MAX_S or now - s["seen"] > SESSION_IDLE_S:
                del self.items[token]
                return None
            s["seen"] = now
            return dict(s)

    def end(self, token):
        with self.lock:
            self.items.pop(token, None)

    def end_user(self, name):
        with self.lock:
            for t in [t for t, s in self.items.items() if s["name"] == name]:
                del self.items[t]

    def locked(self, key, limit):
        now = self.clock()
        with self.lock:
            f = self.fails.get(key)
            if not f:
                return False
            if now - f["first"] > LOCK_S:
                del self.fails[key]
                return False
            return f["n"] >= limit

    def fail(self, key):
        now = self.clock()
        with self.lock:
            if len(self.fails) > 10000:
                for k in [k for k, f in self.fails.items() if now - f["first"] > LOCK_S]:
                    del self.fails[k]
            f = self.fails.get(key)
            if not f or now - f["first"] > LOCK_S:
                f = self.fails[key] = {"n": 0, "first": now}
            f["n"] += 1

    def clear(self, key):
        with self.lock:
            self.fails.pop(key, None)


def cookie_token(headers):
    raw = headers.get("Cookie") or ""
    for part in raw.split(";"):
        k, _, v = part.strip().partition("=")
        if k == COOKIE and re.fullmatch(r"[A-Za-z0-9_-]{20,100}", v or ""):
            return v
    return ""


def set_cookie(token, max_age=SESSION_MAX_S, secure=False):

    return "%s=%s; Path=/; HttpOnly; SameSite=Strict; Max-Age=%d%s" % (
        COOKIE,
        token,
        max_age,
        "; Secure" if secure else "",
    )


class Gate:
    pass


    def __init__(self, store, sessions, is_local, single=False, secure=False):

        self.store, self.sessions, self.is_local, self.single, self.secure = store, sessions, is_local, single, secure

    def _cookie(self, token, max_age=SESSION_MAX_S):
        return set_cookie(token, max_age, self.secure)

    def _body(self, h):
        n = int(h.headers.get("Content-Length") or 0)
        if n < 0 or n > 4096:
            raise ValueError("body too large")
        body = json.loads(h.rfile.read(n) or b"{}")
        if not isinstance(body, dict):
            raise ValueError("send a JSON object")
        return body

    def _write_ok(self, h):
        return h.headers.get("X-Conuco") == "1" and h.origin_ok()

    def handle(self, h, method, path):
        ip = h.client_address[0]
        token = cookie_token(h.headers)
        sess = self.sessions.get(token)
        if path == "/login" and method == "GET":
            return h.file(h.static_dir(), "login.html") or True
        if path == "/api/auth/state" and method == "GET":
            h.send(
                200,
                {
                    "ok": True,
                    "setup_needed": self.store.empty(),
                    "setup_here": self.is_local(ip),
                    "signed_in": bool(sess),
                    "name": sess and sess["name"],
                    "role": sess and sess["role"],
                    "label": "System admin" if self.single and sess and sess["role"] == "owner" else None,
                },
            )
            return True
        if path == "/api/auth/login" and method == "POST":
            if not self._write_ok(h):
                h.send(403, {"ok": False, "error": "forbidden"})
                return True
            try:
                body = self._body(h)
            except ValueError as e:
                h.send(400, {"ok": False, "error": str(e)})
                return True
            name = str(body.get("name") or "").strip().lower()[:64]
            if self.sessions.locked("n:" + name, FAILS_PER_NAME) or self.sessions.locked("a:" + ip, FAILS_PER_ADDR):
                h.send(429, {"ok": False, "error": "too many failed sign-ins; try again in 15 minutes"})
                return True
            role = self.store.check(name, body.get("password"))
            if not role:
                self.sessions.fail("n:" + name)
                self.sessions.fail("a:" + ip)
                h.send(401, {"ok": False, "error": "wrong name or password"})
                return True
            self.sessions.clear("n:" + name)
            t = self.sessions.start(name, role)
            h.extra_headers = [("Set-Cookie", self._cookie(t))]
            h.send(200, {"ok": True, "name": name, "role": role})
            return True
        if path == "/api/auth/setup" and method == "POST":
            if not self._write_ok(h):
                h.send(403, {"ok": False, "error": "forbidden"})
                return True
            if not self.is_local(ip):
                h.send(403, {"ok": False, "error": "the first account is set up only on this machine"})
                return True
            try:
                body = self._body(h)
                self.store.add(body.get("name"), body.get("password"), "owner", first=True)
            except PermissionError as e:
                h.send(409, {"ok": False, "error": str(e)})
                return True
            except ValueError as e:
                h.send(400, {"ok": False, "error": str(e)})
                return True
            name = str(body.get("name")).strip().lower()
            t = self.sessions.start(name, "owner")
            h.extra_headers = [("Set-Cookie", self._cookie(t))]
            h.send(200, {"ok": True, "name": name, "role": "owner"})
            return True
        if path in OPEN_PATHS:
            return False
        if not sess:
            if path.startswith("/api/") or method != "GET":
                h.send(401, {"ok": False, "error": "sign in first", "login": "/login"})
            else:
                h.send_redirect("/login")
            return True
        h.session = sess
        if path == "/api/auth/logout" and method == "POST":
            if not self._write_ok(h):
                h.send(403, {"ok": False, "error": "forbidden"})
                return True
            self.sessions.end(token)
            h.extra_headers = [("Set-Cookie", self._cookie("x" * 20, 0))]
            h.send(200, {"ok": True})
            return True
        if path == "/api/auth/password" and method == "POST":
            return self._password(h, token, sess)
        if path == "/api/auth/signout-all" and method == "POST":
            if not self._write_ok(h):
                h.send(403, {"ok": False, "error": "forbidden"})
                return True
            self.sessions.end_user(sess["name"])
            h.extra_headers = [("Set-Cookie", self._cookie("x" * 20, 0))]
            h.send(200, {"ok": True})
            return True
        if path == "/api/auth/me" and method == "GET":
            h.send(
                200,
                {
                    "ok": True,
                    "data": {
                        "name": sess["name"],
                        "role": sess["role"],
                        "single": self.single,
                        "min_password": MIN_PW_LEN,
                        "session_hours": SESSION_MAX_S // 3600,
                        "idle_hours": SESSION_IDLE_S // 3600,
                    },
                },
            )
            return True
        if path == "/api/auth/accounts":
            return self._accounts(h, method, sess)
        if (
            method in ("POST", "DELETE")
            and sess["role"] not in WRITE_ROLES
            and not (method == "POST" and path in READ_ONLY_POSTS)
        ):
            h.send(403, {"ok": False, "error": "this account can read only (viewer)"})
            return True
        return False

    def _password(self, h, token, sess):
        pass
        if not self._write_ok(h):
            h.send(403, {"ok": False, "error": "forbidden"})
            return True
        try:
            body = self._body(h)
        except ValueError as e:
            h.send(400, {"ok": False, "error": str(e)})
            return True
        key = "n:" + sess["name"]
        if self.sessions.locked(key, FAILS_PER_NAME):
            h.send(429, {"ok": False, "error": "too many wrong passwords; try again in 15 minutes"})
            return True
        if not self.store.check(sess["name"], body.get("current")):
            self.sessions.fail(key)
            h.send(400, {"ok": False, "error": "the current password is wrong"})
            return True
        try:
            self.store.set_password(sess["name"], body.get("password"))
        except ValueError as e:
            h.send(400, {"ok": False, "error": str(e)})
            return True
        self.sessions.clear(key)
        self.sessions.end_user(sess["name"])
        t = self.sessions.start(sess["name"], sess["role"])
        h.extra_headers = [("Set-Cookie", self._cookie(t))]
        h.send(200, {"ok": True, "others_signed_out": True})
        return True

    def _accounts(self, h, method, sess):
        if sess["role"] != "owner":
            h.send(403, {"ok": False, "error": "only an owner manages accounts"})
            return True
        if method == "GET":
            h.send(
                200,
                {
                    "ok": True,
                    "data": {"accounts": self.store.public(), "roles": list(ROLES), "min_password": MIN_PW_LEN},
                },
            )
            return True
        if method != "POST" or not self._write_ok(h):
            h.send(403, {"ok": False, "error": "forbidden"})
            return True
        try:
            body = self._body(h)
            act, name = body.get("action"), str(body.get("name") or "").strip().lower()
            if act == "add":
                if self.single:
                    raise ValueError("this dashboard has one admin account; no others are added")
                self.store.add(name, body.get("password"), body.get("role"))
            elif act == "remove":
                if name == sess["name"]:
                    raise ValueError("you cannot remove the account you are signed in with")
                self.store.remove(name)
                self.sessions.end_user(name)
            elif act == "password":
                self.store.set_password(name, body.get("password"))
                self.sessions.end_user(name)
            else:
                raise ValueError("action must be add, remove or password")
        except (ValueError, PermissionError) as e:
            h.send(400, {"ok": False, "error": str(e)})
            return True
        h.send(200, {"ok": True, "data": {"accounts": self.store.public()}})
        return True
