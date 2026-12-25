#!/usr/bin/env python3
pass












import argparse
import json
import os
import re
import shutil
import sys
import tempfile

SPEC_VERSION = 1
SUPPORTED_SPECS = {"conuco-content/1"}
TYPES = ("course", "lab", "course+lab")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
IMAGE_RE = re.compile(r"^[a-z0-9][a-z0-9._/-]{0,200}(:[A-Za-z0-9._-]{1,128})?(@sha256:[0-9a-f]{64})?$")
MEM_RE = re.compile(r"^\d+(\.\d+)?\s?(MB|GB)$")
MAX_MANIFEST = 262144


def _vt(v):
    return tuple(int(x) for x in str(v).split("."))


def load_manifest(folder):
    path = os.path.join(folder, "manifest.json")
    if not os.path.isfile(path):
        raise ValueError("no manifest.json in %s" % folder)
    if os.path.getsize(path) > MAX_MANIFEST:
        raise ValueError("manifest.json is larger than %d bytes" % MAX_MANIFEST)
    with open(path) as f:
        m = json.load(f)
    if not isinstance(m, dict):
        raise ValueError("manifest.json is not an object")
    return m


def _inside(folder, rel):
    pass
    if not isinstance(rel, str) or not rel or rel.startswith("/") or "\\" in rel:
        return False
    full = os.path.realpath(os.path.join(folder, rel))
    root = os.path.realpath(folder)
    return full == root or full.startswith(root + os.sep)


def check(folder, core_version=None):
    pass
    errors, warnings = [], []
    try:
        m = load_manifest(folder)
    except (ValueError, OSError) as error:
        return {
            "id": os.path.basename(folder.rstrip("/")),
            "ok": False,
            "errors": [str(error)],
            "warnings": [],
            "manifest": None,
        }
    spec = m.get("spec")
    if spec not in SUPPORTED_SPECS:
        errors.append("spec %r is not supported (supported: %s)" % (spec, ", ".join(sorted(SUPPORTED_SPECS))))
    for k in ("name", "id", "version", "type", "owner", "min_core_version"):
        if not m.get(k):
            errors.append("missing %s" % k)
    if m.get("id") and not ID_RE.match(str(m["id"])):
        errors.append("id must be lower case letters, digits and hyphens")
    for k in ("version", "min_core_version"):
        if m.get(k) and not SEMVER_RE.match(str(m[k])):
            errors.append("%s must be X.Y.Z" % k)
    if m.get("type") and m["type"] not in TYPES:
        errors.append("type is course, lab or course+lab")
    if core_version and m.get("min_core_version") and SEMVER_RE.match(str(m["min_core_version"])):
        if _vt(m["min_core_version"]) > _vt(core_version):
            errors.append("needs core %s or later; this core is %s" % (m["min_core_version"], core_version))
    t = m.get("type") or ""
    content = m.get("content") or {}
    if "course" in t:
        ox = content.get("openedx")
        if ox is None:
            warnings.append("no Open edX importable content yet (content.openedx is null)")
        elif not _inside(folder, ox) or not os.path.exists(os.path.join(folder, ox)):
            errors.append("content.openedx %r is not a path inside the package" % ox)
        for rel in content.get("files") or []:
            if not _inside(folder, rel):
                errors.append("content file %r points outside the package" % rel)
            elif not os.path.exists(os.path.join(folder, rel)):
                errors.append("content file %r is missing" % rel)
    labs = m.get("labs") or []
    if "lab" in t and not labs:
        errors.append("type %s needs at least one lab" % t)
    if not isinstance(labs, list):
        errors.append("labs must be a list")
        labs = []
    seen = set()
    for i, lab in enumerate(labs):
        where = "lab %s" % (lab.get("id") if isinstance(lab, dict) and lab.get("id") else i + 1)
        if not isinstance(lab, dict):
            errors.append("%s is not an object" % where)
            continue
        if not lab.get("id") or not ID_RE.match(str(lab["id"])):
            errors.append("%s: id must be lower case letters, digits and hyphens" % where)
        elif lab["id"] in seen:
            errors.append("%s: duplicate lab id" % where)
        seen.add(lab.get("id"))
        imgs = lab.get("images") or []
        if not imgs:
            errors.append("%s: no container images" % where)
        for img in imgs:
            if not isinstance(img, str) or not IMAGE_RE.match(img):
                errors.append("%s: image %r is not a container image reference" % (where, img))
            elif ":" not in img.split("/")[-1] and "@sha256:" not in img:
                warnings.append("%s: image %r has no tag or digest; pin one before release" % (where, img))
        res = lab.get("resources") or {}
        try:
            if float(res.get("cpu", 0)) <= 0:
                errors.append("%s: resources.cpu must be more than 0" % where)
        except (TypeError, ValueError):
            errors.append("%s: resources.cpu must be a number" % where)
        if not MEM_RE.match(str(res.get("memory", ""))):
            errors.append("%s: resources.memory is like 512 MB or 2 GB" % where)
        try:
            if not 1 <= int(res.get("time_limit_minutes", 0)) <= 1440:
                errors.append("%s: resources.time_limit_minutes is 1 to 1440" % where)
        except (TypeError, ValueError):
            errors.append("%s: resources.time_limit_minutes must be a whole number" % where)
        net = lab.get("network")
        if not isinstance(net, dict) or not net.get("layout"):
            errors.append("%s: network.layout is required" % where)
        if not lab.get("grading"):
            errors.append("%s: grading checks are required" % where)
        if not lab.get("reset"):
            errors.append("%s: reset is required" % where)
    q = m.get("qualification")
    if not isinstance(q, dict) or not q.get("maps_to"):
        errors.append("qualification.maps_to is required (it feeds the command view counts)")
    elif q.get("validity_days") is None:
        warnings.append(
            "qualification.validity_days is not set; the command view cannot count requal or delinquent for it"
        )
    elif not isinstance(q.get("validity_days"), int) or q["validity_days"] <= 0:
        errors.append("qualification.validity_days must be a positive whole number of days")
    return {"id": m.get("id"), "ok": not errors, "errors": errors, "warnings": warnings, "manifest": m}


def scan(root, core_version=None):
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            d for d in dirnames if not d.startswith(".") and d not in ("node_modules", "__pycache__", ".venv")
        ]
        if "manifest.json" in filenames:
            try:
                spec = load_manifest(dirpath).get("spec")
            except (ValueError, OSError):
                spec = None
            if spec and str(spec).startswith("conuco-content/"):
                out.append(dict(check(dirpath, core_version), path=os.path.relpath(dirpath, root)))
    ids = [r["id"] for r in out if r["id"]]
    for r in out:
        if r["id"] and ids.count(r["id"]) > 1:
            r["ok"] = False
            r["errors"].append("package id %s is used by more than one package" % r["id"])
    return out


def _sample(folder, **over):
    m = {
        "spec": "conuco-content/1",
        "name": "Sample lab",
        "id": "sample-lab",
        "version": "0.1.0",
        "type": "course+lab",
        "owner": "customer",
        "min_core_version": "1.0.0",
        "content": {"openedx": None, "files": ["lessons/a.md"]},
        "labs": [
            {
                "id": "linux-host",
                "images": ["ubuntu:24.04"],
                "resources": {"cpu": 1, "memory": "1 GB", "time_limit_minutes": 120},
                "network": {"layout": "single host"},
                "grading": [{"id": "g1", "check": "file exists"}],
                "reset": "destroy and recreate from the image",
            }
        ],
        "qualification": {"maps_to": "sample", "validity_days": 365},
    }
    m.update(over)
    os.makedirs(os.path.join(folder, "lessons"), exist_ok=True)
    with open(os.path.join(folder, "lessons", "a.md"), "w") as f:
        f.write("# a\n")
    with open(os.path.join(folder, "manifest.json"), "w") as f:
        json.dump(m, f)
    return folder


def self_test():
    results = []

    def ck(name, ok):
        results.append((name, bool(ok)))

    tmp = tempfile.mkdtemp(prefix="conuco-pkg-")
    try:
        good = _sample(os.path.join(tmp, "good"))
        r = check(good, "1.0.0")
        ck(
            "p01 a complete package passes",
            r["ok"] and r["warnings"] == ["no Open edX importable content yet (content.openedx is null)"],
        )
        ck("p02 a package needing a newer core is refused", not check(good, "0.9.0")["ok"])
        bad = _sample(os.path.join(tmp, "bad"), content={"openedx": None, "files": ["../../etc/passwd"]})
        ck("p03 a content path outside the package is refused", not check(bad)["ok"])
        nolab = _sample(os.path.join(tmp, "nolab"), labs=[])
        ck("p04 a lab package with no lab is refused", not check(nolab)["ok"])
        res = _sample(
            os.path.join(tmp, "res"),
            labs=[
                {
                    "id": "x",
                    "images": ["frr"],
                    "resources": {"cpu": 0, "memory": "lots"},
                    "network": {},
                    "grading": [],
                    "reset": "",
                }
            ],
        )
        rr = check(res)
        ck("p05 lab resources, network, grading and reset are all checked", not rr["ok"] and len(rr["errors"]) >= 5)
        ck("p06 an unpinned image is a warning", any("no tag" in w for w in rr["warnings"]))
        oldspec = _sample(os.path.join(tmp, "old"), spec="conuco-content/0")
        ck("p07 an unsupported spec version is refused", not check(oldspec)["ok"])
        noq = _sample(os.path.join(tmp, "noq"), qualification={"maps_to": "x", "validity_days": None})
        ck(
            "p08 a missing validity period is a warning, not an error",
            check(noq)["ok"] and any("validity_days" in w for w in check(noq)["warnings"]),
        )
        dup = _sample(os.path.join(tmp, "dup"))
        s = scan(tmp, "1.0.0")
        ck(
            "p09 scan finds every package and flags a duplicate id",
            len(s) == 7 and not [x for x in s if x["path"] == "dup"][0]["ok"],
        )
        ck("p10 a folder without a manifest is refused", not check(os.path.join(tmp, "good", "lessons"))["ok"])
        del dup
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for n, ok in results:
        print(("PASS " if ok else "FAIL ") + n)
    bad_ = [n for n, ok in results if not ok]
    print("%d/%d passed" % (len(results) - len(bad_), len(results)))
    return 0 if not bad_ else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Conuco content package checker (conuco-content/%d)" % SPEC_VERSION)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--core", default=None, help="core version to check min_core_version against")
    ap.add_argument("cmd", nargs="?", choices=["check", "scan"])
    ap.add_argument("paths", nargs="*")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.cmd == "check":
        out = [check(p, a.core) for p in a.paths]
    elif a.cmd == "scan":
        out = scan(a.paths[0] if a.paths else ".", a.core)
    else:
        ap.print_help()
        return 0
    for r in out:
        r.pop("manifest", None)
    print(json.dumps(out, indent=2))
    return 0 if all(r["ok"] for r in out) else 1


if __name__ == "__main__":
    sys.exit(main())
