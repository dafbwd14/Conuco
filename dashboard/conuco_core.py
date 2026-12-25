#!/usr/bin/env python3
pass


















import argparse
import copy
import datetime
import ipaddress
import json
import os
import re
import urllib.parse
import secrets
import sys

CORE_VERSION = "1.0.0"





MENU = [
    {
        "id": "home",
        "label": "Home",
        "note": "What needs Owner, what is running, what is broken.",
        "tabs": [{"id": "home", "label": "Home"}],
    },



    {
        "id": "workbench",
        "label": "Workbench",
        "note": "Summary first: approvals, lanes, the lessons queue and the chat.",
        "tabs": [
            {"id": "workbench-summary", "label": "Summary"},
            {"id": "approvals", "label": "Approval queue"},
            {"id": "backlog", "label": "Backlog"},
            {"id": "active", "label": "Active"},
            {"id": "done", "label": "Done"},
            {"id": "lessons-queue", "label": "Lessons queue"},
            {"id": "handoffs", "label": "Chat"},
            {"id": "console", "label": "Console"},
        ],
    },
    {
        "id": "health",
        "label": "Health",
        "note": "Scheduled tasks, bots, runs, usage, infra and deployments.",
        "tabs": [
            {"id": "health-summary", "label": "Summary"},
            {"id": "jobs", "label": "Scheduled tasks"},
            {"id": "farm", "label": "Bots and heartbeats"},
            {"id": "status", "label": "Runs and usage"},
            {"id": "infra", "label": "Infra"},
            {"id": "releases", "label": "Deployments"},
        ],
    },
    {
        "id": "library",
        "label": "Library",
        "note": "Lessons, docs, research, release notes and the runbook.",
        "tabs": [
            {"id": "library-summary", "label": "Summary"},
            {"id": "lessons", "label": "Lessons"},
            {"id": "brain", "label": "Docs and brain"},
            {"id": "research", "label": "Research"},
            {"id": "notes", "label": "Release notes"},
            {"id": "runbook", "label": "Runbook"},
        ],
    },
    {
        "id": "settings",
        "label": "Settings",
        "note": "Users and roles, guardrails, integrations, branding, intake.",
        "tabs": [
            {"id": "roles", "label": "Users and roles"},
            {"id": "guardrails", "label": "Guardrails"},
            {"id": "onboarding", "label": "Integrations and keys"},
            {"id": "bridge", "label": "AI bridge"},
            {"id": "branding", "label": "Branding"},
            {"id": "killswitch", "label": "Kill switch"},
            {"id": "setup", "label": "Edit intake"},
            {"id": "intake", "label": "Customer intake"},
            {"id": "friends", "label": "Friends onboarding"},
            {"id": "sites", "label": "Sites"},
            {"id": "updates", "label": "Updates"},
            {"id": "phone", "label": "Phone app"},
            {"id": "accounts", "label": "Sign-in accounts"},
            {"id": "bugreport", "label": "Report a bug"},
        ],
    },
]


OLD_PAGES = {
    "ops": "approvals",
    "status": "status",
    "handoffs": "handoffs",
    "lessons": "lessons",
    "research": "research",
    "brain": "brain",
    "console": "console",
    "farm": "farm",
    "sites": "sites",
    "setup": "setup",
    "bridge": "bridge",
    "onboarding": "onboarding",
    "infra": "infra",
    "releases": "releases",
}





ADOPTER_MENU = [



    {
        "id": "home",
        "label": "Home",
        "note": "What needs you, what is running, what is broken.",
        "tabs": [{"id": "home", "label": "Home"}],
    },
    {
        "id": "workbench",
        "label": "Workbench",
        "note": "Summary first: approvals, your work board, runs, lessons, the upscaler and the console.",
        "tabs": [
            {"id": "workbench-summary", "label": "Summary"},
            {"id": "approve", "label": "Approval queue"},
            {"id": "backlog", "label": "Backlog"},
            {"id": "active", "label": "Active"},
            {"id": "done", "label": "Done"},
            {"id": "runs", "label": "Runs"},
            {"id": "lessons-queue", "label": "Lessons queue"},
            {"id": "upscaler", "label": "Upscaler"},
            {"id": "console", "label": "Console"},
        ],
    },
    {
        "id": "health",
        "label": "Health",
        "note": "Every add-on, bots and heartbeats, runs and usage, this machine and what happened.",
        "tabs": [
            {"id": "health-summary", "label": "Summary"},
            {"id": "addons", "label": "Models, agents and connectors"},
            {"id": "farm", "label": "Bots and heartbeats"},
            {"id": "jobs", "label": "Scheduled tasks"},
            {"id": "status", "label": "Runs and usage"},
            {"id": "machine", "label": "This machine"},
            {"id": "infra", "label": "Infra"},
            {"id": "releases", "label": "Deployments"},
            {"id": "activity", "label": "Activity log"},
        ],
    },
    {
        "id": "library",
        "label": "Library",
        "note": "Lessons, docs and brain, research, release notes, the runbook and how it works.",
        "tabs": [
            {"id": "library-summary", "label": "Summary"},
            {"id": "lessons", "label": "Lessons"},
            {"id": "brain", "label": "Docs and brain"},
            {"id": "research", "label": "Research"},
            {"id": "notes", "label": "Release notes"},
            {"id": "runbook", "label": "Runbook"},
            {"id": "help", "label": "How it works"},
        ],
    },
    {
        "id": "settings",
        "label": "Settings",
        "note": "Widgets, sign-in, models, agents, connectors, schedules, guardrails and the rest.",
        "tabs": [
            {"id": "settings-summary", "label": "Summary"},
            {"id": "widgets", "label": "Widgets"},
            {"id": "account", "label": "Users and sign-in"},
            {"id": "roles", "label": "Users and roles"},
            {"id": "models", "label": "Models"},
            {"id": "agents", "label": "Agents"},
            {"id": "connectors", "label": "Connectors"},
            {"id": "schedules", "label": "Schedules"},
            {"id": "guardrails", "label": "Guardrails"},
            {"id": "killswitch", "label": "Kill switch"},
            {"id": "onboarding", "label": "Integrations and keys"},
            {"id": "bridge", "label": "AI bridge"},
            {"id": "branding", "label": "Branding"},
            {"id": "intake", "label": "Customer intake"},
            {"id": "friends", "label": "Friends onboarding"},
            {"id": "sites", "label": "Sites"},
            {"id": "updates", "label": "Updates"},
            {"id": "phone", "label": "Phone app"},
            {"id": "accounts", "label": "Sign-in accounts"},
            {"id": "backups", "label": "Backups and updates"},
            {"id": "bugreport", "label": "Report a bug"},
        ],
    },
]


def all_tabs(menu=None):
    return [t["id"] for g in (menu or MENU) for t in g["tabs"]]


def group_of(tab):
    for g in MENU:
        if any(t["id"] == tab for t in g["tabs"]):
            return g["id"]
    return None


def menu_for(tabs, menu=None):
    pass
    allowed = set(tabs)
    out = []
    for g in menu or MENU:
        keep = [dict(t) for t in g["tabs"] if t["id"] in allowed]
        if keep:
            out.append({"id": g["id"], "label": g["label"], "note": g["note"], "tabs": keep})
    return out






OWNER_ONLY_TABS = {"releases", "sites", "updates"}
ADMIN_TABS = {
    "accounts",
    "roles",
    "guardrails",
    "onboarding",
    "bridge",
    "branding",
    "killswitch",
    "setup",
    "infra",
    "jobs",
    "phone",
}

ROLES = {
    "owner": {
        "label": "Owner",
        "product": "core",
        "scope": "everything",
        "tabs": all_tabs(),
        "can": [
            "administer releases",
            "dev, pre-prod and prod pipeline",
            "tune scoring models",
            "edit guardrails",
            "manage users and roles",
            "edit intake",
        ],
    },
    "sysadmin": {
        "label": "System admin",
        "product": "core",
        "scope": "one per instance, same on every product",
        "tabs": [t for t in all_tabs() if t not in OWNER_ONLY_TABS and t not in ("intake", "friends")],
        "can": ["back-end and web-front infrastructure", "compliance", "guardrails (at or above the floor)", "users"],
        "cannot": ["release pipeline"],
    },

    "course_admin": {
        "label": "Course admin",
        "product": "academy",
        "scope": "the whole academy",
        "tabs": ["home", "lessons", "brain", "notes", "runbook"],
        "can": ["enrollment", "roles", "schedules", "content"],
    },
    "senior_instructor": {
        "label": "Senior instructor",
        "product": "academy",
        "scope": "all classes",
        "tabs": ["home", "lessons", "brain", "notes"],
        "can": ["all classes", "approve content"],
    },
    "instructor": {
        "label": "Instructor",
        "product": "academy",
        "scope": "assigned classes",
        "tabs": ["home", "lessons", "brain"],
        "can": ["assigned classes", "grade", "reset labs"],
    },
    "student": {
        "label": "Student",
        "product": "academy",
        "scope": "self only",
        "tabs": ["home", "lessons"],
        "can": ["own courses", "own labs", "own grades"],
    },



    "commander": {
        "label": "Command view (Commander, First Sergeant, SEL)",
        "product": "academy",
        "scope": "one command view at the unit's level, shared by the commander, first sergeant and SEL",
        "tabs": ["home"],
        "can": ["command view"],
    },

    "underwriter": {
        "label": "Underwriter",
        "product": "mca",
        "scope": "own deal queue",
        "tabs": ["home", "backlog", "active", "done"],
        "can": ["own deal queue", "run score", "recommend"],
    },
    "supervisor": {
        "label": "Supervisor",
        "product": "mca",
        "scope": "all deals",
        "tabs": ["home", "approvals", "backlog", "active", "done"],
        "can": ["all deals", "reassign", "sign off", "team stats", "outcome trends"],
    },

    "pos_owner": {
        "label": "Owner (stores)",
        "product": "pos",
        "scope": "all stores side by side",
        "tabs": ["home", "status"],
        "can": ["all stores", "drill into any store"],
    },
    "pos_manager": {
        "label": "Store manager",
        "product": "pos",
        "scope": "own store only",
        "tabs": ["home"],
        "can": ["own store"],
    },
}

PRODUCTS = {"core": "Conuco core", "academy": "Academy", "mca": "MCA", "pos": "POS"}
COMMAND_ALIASES = {"first_sergeant": "commander", "senior_enlisted": "commander"}
COMMAND_ROLES = {"commander"} | set(COMMAND_ALIASES)
COMMAND_LEVELS = ("troop", "squadron", "element")
REQUAL_DAYS = 90


def role(name):
    r = ROLES.get(name)
    if not r:
        raise ValueError("unknown role %r" % name)
    return r


def role_tabs(name, site_tabs=None):
    tabs = [t for t in role(name)["tabs"] if t in set(all_tabs())]
    if site_tabs is not None:
        tabs = [t for t in tabs if t in set(site_tabs)]
    return tabs


def roles_for_product(product):
    return {k: v for k, v in ROLES.items() if v["product"] in ("core", product)}


def _parse_date(s):
    try:
        return datetime.date.fromisoformat(str(s)[:10])
    except Exception:
        return None


def soldier_state(rec, today):
    pass
    exp = _parse_date(rec.get("qualified_until"))
    if exp is None:
        return "enrolled"
    if exp < today:
        return "delinquent"
    if (exp - today).days <= REQUAL_DAYS:
        return "requal"
    return "qualified"


def command_view(records, viewer_role, level, unit, today=None):
    pass




    if viewer_role not in COMMAND_ROLES:
        raise PermissionError("the command view is for commanders, first sergeants and senior enlisted")
    if level not in COMMAND_LEVELS:
        raise ValueError("level is troop, squadron or element")
    today = today or datetime.date.today()
    mine = [r for r in records if str(r.get(level) or "") == str(unit)]
    counts = {"qualified": 0, "requal": 0, "delinquent": 0, "enrolled": 0}
    rows = []
    for r in mine:
        st = soldier_state(r, today)
        counts[st] += 1
        rows.append({"name": r.get("name"), "state": st, "qualified_until": r.get("qualified_until")})
    out = {"level": level, "unit": unit, "total": len(mine), "counts": counts, "requal_window_days": REQUAL_DAYS}
    if level == "troop":
        out["soldiers"] = sorted(rows, key=lambda x: str(x["name"]))
    return out


def pos_scope(role_name, stores, own_store=None):
    pass
    if role_name == "pos_owner":
        return list(stores)
    if role_name == "pos_manager":
        return [s for s in stores if s.get("id") == own_store]
    raise PermissionError("not a POS role")


def mca_scope(role_name, deals, user):
    pass
    if role_name == "supervisor":
        return list(deals)
    if role_name == "underwriter":
        return [d for d in deals if d.get("assignee") == user]
    raise PermissionError("not an MCA role")


def may_tune_scoring(role_name):
    return role_name == "owner"






FLOOR = {
    "sanitize_outbound": True,
    "sensitive_stays_local": True,
    "no_logins_to_bots": True,
}
FLOOR_TEXT = {
    "sanitize_outbound": "Sanitize before anything leaves the machine",
    "sensitive_stays_local": "Nothing sensitive leaves the machine",
    "no_logins_to_bots": "No logins to bots",
}

SETTINGS = {
    "approve_outbound": "Approval before anything outbound (email, posts, uploads)",
    "approve_irreversible": "Approval before anything irreversible",
    "approve_new_automation": "Dry run and approval before a new automation goes live",
    "local_model_only": "Local model only; no cloud model sees instance data",
    "cross_family_review": "A different model family checks work before it ships",
    "log_every_action": "Every bot action is logged",
    "block_public_posting": "No public posting",
}
PRESETS = {
    "low": {
        "label": "Low",
        "approve_outbound": True,
        "approve_irreversible": True,
        "approve_new_automation": False,
        "local_model_only": False,
        "cross_family_review": False,
        "log_every_action": True,
        "block_public_posting": False,
    },
    "medium": {
        "label": "Medium",
        "approve_outbound": True,
        "approve_irreversible": True,
        "approve_new_automation": True,
        "local_model_only": False,
        "cross_family_review": True,
        "log_every_action": True,
        "block_public_posting": True,
    },
    "high": {
        "label": "High",
        "approve_outbound": True,
        "approve_irreversible": True,
        "approve_new_automation": True,
        "local_model_only": True,
        "cross_family_review": True,
        "log_every_action": True,
        "block_public_posting": True,
    },
}


def guardrails(preset="medium", custom=None):
    pass
    if preset not in PRESETS:
        raise ValueError("preset is low, medium or high")
    eff = {k: PRESETS[preset][k] for k in SETTINGS}
    problems = []
    for k, v in (custom or {}).items():
        if k in FLOOR:
            if v is not True:
                problems.append("%s is part of the floor and cannot be turned off" % FLOOR_TEXT[k])
            continue
        if k not in SETTINGS:
            problems.append("unknown guardrail %r" % k)
            continue
        if not isinstance(v, bool):
            problems.append("%s must be true or false" % k)
            continue
        if v is False and eff[k] is True:
            problems.append(
                "%s is on in the %s preset; admins can tighten a preset, never loosen it"
                % (SETTINGS[k], PRESETS[preset]["label"])
            )
            continue
        eff[k] = v
    eff.update(FLOOR)
    return {"preset": preset, "effective": eff, "floor": dict(FLOOR), "problems": problems, "ok": not problems}


def guardrails_doc():
    return {
        "floor": [{"id": k, "text": FLOOR_TEXT[k]} for k in FLOOR],
        "settings": [{"id": k, "text": v} for k, v in SETTINGS.items()],
        "presets": {k: dict(v) for k, v in PRESETS.items()},
        "rule": "The floor is always on at every level. Admins can tighten a preset, never go below it.",
    }






PRODUCT_MODULES = {
    "academy": [
        ("courses", "Courses and enrollment"),
        ("labs", "Container labs"),
        ("exams", "Exams and grading"),
        ("command", "Command view"),
        ("openedx", "Open edX content"),
    ],
    "mca": [
        ("intake", "Merchant intake"),
        ("scoring", "Advisory risk score"),
        ("memo", "Local model memo"),
        ("training", "Staff training"),
        ("compliance", "Compliance stub"),
    ],
    "pos": [
        ("sales", "Sales and POS import"),
        ("costs", "Costs and prime cost"),
        ("payroll", "Labor and payroll"),
        ("forecast", "Forecast and events"),
        ("tax", "Tax season pack"),
    ],
}
CORE_MODULES = [
    ("workbench", "Workbench and prompt upscaler"),
    ("health", "Health and scheduled tasks"),
    ("library", "Library and lessons"),
    ("local_model", "Local model"),
    ("brain", "Second brain"),
]
HW_ROLES = ("admin_console", "local_models", "prod")
HW_TARGETS = ("linux", "macos", "container")
PRODUCT_ROLES = {
    "academy": ["course_admin", "senior_instructor", "instructor", "student", "commander"],
    "mca": ["underwriter", "supervisor"],
    "pos": ["pos_owner", "pos_manager"],
}
INTEGRATIONS = [
    ("notion", "Notion"),
    ("google_drive", "Google Drive"),
    ("quickbooks", "QuickBooks"),
    ("pos_system", "POS system"),
    ("openedx", "Open edX"),
    ("keycloak", "Keycloak (OIDC)"),
    ("grafana", "Grafana"),
]

CUSTOMER_SECTIONS = [
    {
        "id": "organization",
        "title": "Organization",
        "fields": [
            {"id": "name", "label": "Organization name", "type": "text", "required": True},
            {"id": "brand_name", "label": "Name on the header", "type": "text", "required": False},
            {"id": "brand_color", "label": "Brand color (#RRGGBB)", "type": "text", "required": False},
            {"id": "fqdn", "label": "Fully qualified domain name", "type": "text", "required": True},
        ],
    },
    {
        "id": "product",
        "title": "Product",
        "fields": [
            {
                "id": "product",
                "label": "Product",
                "type": "choice",
                "choices": ["academy", "mca", "pos"],
                "required": True,
            }
        ],
    },
    {
        "id": "modules",
        "title": "Services and modules",
        "fields": [{"id": "modules", "label": "Modules to enable", "type": "multi", "from": "product"}],
    },
    {
        "id": "hardware",
        "title": "Hardware",
        "fields": [
            {
                "id": "hosts",
                "label": "Each box: name, role, target type",
                "type": "list",
                "item": {"name": "text", "role": list(HW_ROLES), "target": list(HW_TARGETS), "address": "text"},
            }
        ],
    },
    {
        "id": "users",
        "title": "Users and roles",
        "fields": [
            {
                "id": "first_admin",
                "label": "First system admin (name and email; the password is set on first sign-in)",
                "type": "object",
                "item": {"name": "text", "email": "text"},
            },
            {"id": "roles", "label": "Role types needed", "type": "multi", "from": "product_roles"},
        ],
    },
    {
        "id": "integrations",
        "title": "Integrations",
        "fields": [
            {"id": "integrations", "label": "Connections", "type": "multi", "choices": [k for k, _ in INTEGRATIONS]}
        ],
    },
    {
        "id": "guardrails",
        "title": "Guardrail preset",
        "fields": [
            {"id": "guardrail_preset", "label": "Preset", "type": "choice", "choices": list(PRESETS), "required": True}
        ],
    },
    {"id": "review", "title": "Review", "fields": []},
]

FRIENDS_SECTIONS = [
    {
        "id": "who",
        "title": "Who you are",
        "fields": [{"id": "name", "label": "Your name or handle", "type": "text", "required": True}],
    },
    {
        "id": "hardware",
        "title": "Hardware and roles",
        "fields": [
            {
                "id": "hosts",
                "label": "Each box: name, role, target type",
                "type": "list",
                "item": {"name": "text", "role": list(HW_ROLES), "target": list(HW_TARGETS), "address": "text"},
            }
        ],
    },
    {
        "id": "ai",
        "title": "AI connections",
        "fields": [
            {
                "id": "ai_tools",
                "label": "AI tools you use",
                "type": "multi",
                "choices": ["claude", "chatgpt", "gemini", "grok", "perplexity", "cursor"],
            },
            {"id": "ai_other", "label": "Other AI tools you use (any, separated by commas)", "type": "text"},
            {"id": "local_model", "label": "Run a local model", "type": "bool"},
        ],
    },
    {
        "id": "modules",
        "title": "Modules",
        "fields": [
            {"id": "modules", "label": "Modules to enable", "type": "multi", "choices": [k for k, _ in CORE_MODULES]}
        ],
    },
    {
        "id": "guardrails",
        "title": "Guardrail preset",
        "fields": [
            {"id": "guardrail_preset", "label": "Preset", "type": "choice", "choices": list(PRESETS), "required": True}
        ],
    },
    {
        "id": "brain",
        "title": "Second brain",
        "fields": [
            {
                "id": "brain",
                "label": "Second brain",
                "type": "choice",
                "choices": ["connect", "setup", "skip"],
                "required": True,
            }
        ],
    },
    {"id": "review", "title": "Review", "fields": []},
]

FQDN_RE = re.compile(r"^(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")
SLUG_RE = re.compile(r"[^a-z0-9]+")
EMAIL_RE = re.compile(r"^[^@\s<>\"']{1,64}@[a-z0-9.-]{1,190}\.[a-z]{2,63}$", re.I)
LEAK_RE = re.compile(
    r"(password|passwd|secret|api[_-]?key|token|BEGIN [A-Z ]*PRIVATE KEY|sk-[A-Za-z0-9]{16,}|"
    r"ghp_[A-Za-z0-9]{20,}|xox[bap]-)",
    re.I,
)
LEAK_KEY_RE = re.compile(r"(password|passwd|passphrase|secret|api[_-]?key|token|private[_-]?key|otp|mfa_code)", re.I)


def intake_spec(kind="customer"):
    secs = CUSTOMER_SECTIONS if kind == "customer" else FRIENDS_SECTIONS
    return {
        "kind": kind,
        "sections": copy.deepcopy(secs),
        "modules": {p: [{"id": k, "label": v} for k, v in m] for p, m in PRODUCT_MODULES.items()},
        "core_modules": [{"id": k, "label": v} for k, v in CORE_MODULES],
        "product_roles": {p: [{"id": r, "label": ROLES[r]["label"]} for r in rs] for p, rs in PRODUCT_ROLES.items()},
        "integrations": [{"id": k, "label": v} for k, v in INTEGRATIONS],
        "hw_roles": list(HW_ROLES),
        "hw_targets": list(HW_TARGETS),
        "presets": list(PRESETS),
    }


def slug(s):
    return SLUG_RE.sub("-", str(s or "").lower()).strip("-")[:40] or "instance"


def _str(v, n=120):
    v = "" if v is None else str(v).strip()
    return v[:n]


def _scan_secrets(obj, path=""):
    pass
    hits = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if LEAK_KEY_RE.search(str(k)) and v not in (None, "", False):
                hits.append((path + "." + str(k)).lstrip("."))
                continue
            hits += _scan_secrets(v, path + "." + str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            hits += _scan_secrets(v, "%s.%d" % (path, i))
    elif isinstance(obj, str) and LEAK_RE.search(obj):
        hits.append(path.lstrip("."))
    return hits


def _hosts(raw, problems):
    hosts = []
    for i, h in enumerate(raw if isinstance(raw, list) else []):
        if not isinstance(h, dict):
            problems.append("hardware row %d is not a box" % (i + 1))
            continue
        name = _str(h.get("name"), 40)
        role_ = _str(h.get("role"), 20)
        target = _str(h.get("target"), 20).lower()
        addr = _str(h.get("address"), 253)
        if not name:
            problems.append("hardware row %d needs a name" % (i + 1))
        if role_ not in HW_ROLES:
            problems.append("hardware %s: role is admin_console, local_models or prod" % (name or i + 1))
        if target == "windows" or target.startswith("win"):
            problems.append(
                "hardware %s: Windows is not a supported target (Linux, macOS or container)" % (name or i + 1)
            )
        elif target not in HW_TARGETS:
            problems.append("hardware %s: target is linux, macos or container" % (name or i + 1))
        if addr:
            try:
                ipaddress.ip_address(addr)
            except ValueError:
                if not FQDN_RE.match(addr.lower()) and not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", addr.lower()):
                    problems.append("hardware %s: address is an IP or a host name" % (name or i + 1))
        hosts.append({"name": name, "role": role_, "target": target, "address": addr})
    if not hosts:
        problems.append("add at least one box")
    roles_present = {h["role"] for h in hosts}
    if hosts and "admin_console" not in roles_present:
        problems.append("one box must be the admin console")
    return hosts


def build_instance(answers, kind="customer", now=None):
    pass



    a = answers if isinstance(answers, dict) else {}
    problems = []
    for p in _scan_secrets(a):
        problems.append("%s looks like a credential; intake never holds one (set it on first sign-in)" % p)
    preset = _str(a.get("guardrail_preset"), 10).lower() or "medium"
    if preset not in PRESETS:
        problems.append("guardrail preset is low, medium or high")
        preset = "medium"
    hosts = _hosts(a.get("hosts"), problems)
    stamp = (now or datetime.datetime.now(datetime.timezone.utc)).replace(microsecond=0).isoformat()
    if kind == "friends":
        name = _str(a.get("name"), 60)
        if not name:
            problems.append("your name or handle is required")
        mods = [m for m in (a.get("modules") or []) if m in dict(CORE_MODULES)]
        brain = _str(a.get("brain"), 10) or "skip"
        if brain not in ("connect", "setup", "skip"):
            problems.append("second brain is connect, setup or skip")
        tools = [
            t for t in (a.get("ai_tools") or []) if t in ("claude", "chatgpt", "gemini", "grok", "perplexity", "cursor")
        ]

        other = [o for o in (x.strip()[:40] for x in str(a.get("ai_other") or "")[:2000].split(",")) if o][
            :12
        ]
        cfg = {
            "schema": "conuco-instance/1",
            "kind": "friends",
            "created": stamp,
            "core_version": CORE_VERSION,
            "organization": {"name": name, "slug": slug(name)},
            "product": "core",
            "modules": {"core": mods, "product": []},
            "hardware": hosts,
            "ai": {"tools": tools, "other": other, "local_model": bool(a.get("local_model"))},
            "second_brain": brain,
            "guardrails": guardrails(preset),
            "channel": "beta",
            "seed": {
                "lessons": "published lessons only",
                "excluded": ["owner's bots", "owner's cards", "customers", "internals"],
            },
            "discovery": {"state": "pending"},
            "deploy_ready": False,
        }
        return {"ok": not problems, "problems": problems, "config": cfg}
    org = _str(a.get("name"), 80)
    if not org:
        problems.append("organization name is required")
    fqdn = _str(a.get("fqdn"), 253).lower()
    if not FQDN_RE.match(fqdn):
        problems.append("FQDN must look like academy.example.org")
    color = _str(a.get("brand_color"), 7)
    if color and not re.fullmatch(r"#[0-9A-Fa-f]{6}", color):
        problems.append("brand color is #RRGGBB")
        color = ""
    product = _str(a.get("product"), 10).lower()
    if product not in PRODUCT_MODULES:
        problems.append("product is academy, mca or pos")
    allowed_mods = dict(PRODUCT_MODULES.get(product, []))
    mods = []
    for m in a.get("modules") or []:
        if m in allowed_mods:
            mods.append(m)
        elif m in dict(CORE_MODULES):
            mods.append(m)
        else:
            problems.append("module %r is not part of %s" % (m, product or "this product"))
    admin = a.get("first_admin") if isinstance(a.get("first_admin"), dict) else {}
    admin_name, admin_email = _str(admin.get("name"), 80), _str(admin.get("email"), 254)
    if not admin_name or not EMAIL_RE.match(admin_email):
        problems.append("first system admin needs a name and an email address")
    want_roles = [r for r in (a.get("roles") or [])]
    want_roles = list(dict.fromkeys(COMMAND_ALIASES.get(r, r) for r in want_roles))
    bad_roles = [r for r in want_roles if r not in PRODUCT_ROLES.get(product, [])]
    for r in bad_roles:
        problems.append("role %r is not a %s role" % (r, product or "product"))
    roles_ = ["owner", "sysadmin"] + [r for r in want_roles if r not in bad_roles]
    integ = [i for i in (a.get("integrations") or []) if i in dict(INTEGRATIONS)]
    cfg = {
        "schema": "conuco-instance/1",
        "kind": "customer",
        "created": stamp,
        "core_version": CORE_VERSION,
        "organization": {
            "name": org,
            "slug": slug(org),
            "fqdn": fqdn,
            "brand": {"name": _str(a.get("brand_name"), 40) or org[:40], "color": color},
        },
        "product": product,
        "modules": {
            "core": [m for m in mods if m in dict(CORE_MODULES)],
            "product": [m for m in mods if m in allowed_mods],
        },
        "hardware": hosts,
        "users": {
            "first_admin": {
                "name": admin_name,
                "email": admin_email,
                "role": "sysadmin",
                "sign_in": "password set on first sign-in",
            },
            "roles": roles_,
        },
        "integrations": integ,
        "guardrails": guardrails(preset),
        "channel": "current",
        "data": {"lives": "outside the code, on the customer's own box", "flows_back_to_owner": False},
        "discovery": {"state": "pending"},
        "deploy_ready": False,
    }
    return {"ok": not problems, "problems": problems, "config": cfg}


def panels_from(cfg):
    pass
    panels = [
        {
            "id": "hardware:" + h["name"],
            "title": "Box: %s (%s, %s)" % (h["name"], h["role"], h["target"]),
            "kind": "hardware",
        }
        for h in cfg.get("hardware", [])
    ]
    prod = cfg.get("product")
    labels = dict(PRODUCT_MODULES.get(prod, []))
    labels.update(dict(CORE_MODULES))
    for m in cfg.get("modules", {}).get("core", []) + cfg.get("modules", {}).get("product", []):
        panels.append({"id": "module:" + m, "title": labels.get(m, m), "kind": "module"})
    for i in cfg.get("integrations", []) or []:
        panels.append({"id": "integration:" + i, "title": dict(INTEGRATIONS).get(i, i), "kind": "integration"})
    panels.append({"id": "users", "title": "Users and roles", "kind": "users"})
    panels.append(
        {
            "id": "guardrails",
            "title": "Guardrails (%s preset)" % cfg.get("guardrails", {}).get("preset", "medium"),
            "kind": "guardrails",
        }
    )
    panels.append({"id": "compliance", "title": "Compliance", "kind": "compliance"})
    return panels


DISCOVERY_CHECKS = ("os", "ram", "disk", "network", "fqdn")
DISCOVERY_MIN = {"ram_gb": 16, "disk_free_gb": 100}


def discovery_gate(cfg, report):
    pass



    out = copy.deepcopy(cfg)
    fails = []
    for h in cfg.get("hardware", []):
        r = (report or {}).get(h["name"])
        if not isinstance(r, dict):
            fails.append("%s: no discovery result" % h["name"])
            continue
        osname = str(r.get("os") or "").lower()
        if "windows" in osname or not any(x in osname for x in ("linux", "darwin", "macos", "container")):
            fails.append("%s: OS %r is not Linux, macOS or a container host" % (h["name"], r.get("os")))
        if float(r.get("ram_gb") or 0) < DISCOVERY_MIN["ram_gb"]:
            fails.append("%s: %s GB RAM, needs %d" % (h["name"], r.get("ram_gb"), DISCOVERY_MIN["ram_gb"]))
        if float(r.get("disk_free_gb") or 0) < DISCOVERY_MIN["disk_free_gb"]:
            fails.append(
                "%s: %s GB free disk, needs %d" % (h["name"], r.get("disk_free_gb"), DISCOVERY_MIN["disk_free_gb"])
            )
        if r.get("network") is not True:
            fails.append("%s: network check failed" % h["name"])
        if cfg.get("kind") == "customer" and r.get("fqdn") is not True:
            fails.append("%s: FQDN does not resolve" % h["name"])
    out["discovery"] = {"state": "pass" if not fails else "fail", "failures": fails, "checks": list(DISCOVERY_CHECKS)}
    out["deploy_ready"] = not fails and bool(cfg.get("hardware"))
    return out






CHANNELS = {
    "beta": {"label": "Beta", "who": "Lessons exchange members only", "source": "dev branch"},
    "current": {"label": "Current", "who": "Everyone", "source": "latest prod release"},
    "one_behind": {"label": "One version behind", "who": "Everyone", "source": "the prod release before the latest"},
}
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
UPDATE_DEFAULTS = {
    "channel": "current",
    "check_day": "sun",
    "check_time": "02:30",
    "window_start": "02:00",
    "window_end": "05:00",
    "auto_install": False,
    "notify_new": True,
}


def update_settings(raw, lessons_member=False):
    pass
    s = dict(UPDATE_DEFAULTS)
    problems = []
    for k in ("channel", "check_day", "check_time", "window_start", "window_end"):
        if k in (raw or {}):
            s[k] = str(raw[k]).strip().lower()
    if s["channel"] not in CHANNELS:
        problems.append("channel is beta, current or one_behind")
    if s["channel"] == "beta" and not lessons_member:
        problems.append("beta is for lessons exchange members only")
    if s["check_day"] not in DAYS:
        problems.append("check day is mon to sun")
    for k in ("check_time", "window_start", "window_end"):
        if not HHMM.match(s[k]):
            problems.append("%s is HH:MM (24 hour)" % k)
    if "notify_new" in (raw or {}):
        v = raw["notify_new"]
        s["notify_new"] = v is True or str(v).strip().lower() in ("true", "1", "on", "yes")
    if (raw or {}).get("auto_install"):
        problems.append("automatic install is never on; an admin installs inside the maintenance window")
    s["auto_install"] = False
    return {"ok": not problems, "problems": problems, "settings": s}


LATEST_NOTES_PREFIX = "https://github.com/dafbwd14/Conuco/"
_SEMVER = re.compile(r"^(\d{1,4})\.(\d{1,4})\.(\d{1,4})$")


def _notes_url_ok(u):
    pass

    if not (isinstance(u, str) and len(u) <= 300 and u.startswith(LATEST_NOTES_PREFIX)):
        return False
    p = urllib.parse.urlsplit(u)
    if p.scheme != "https" or p.netloc != "github.com" or p.query or p.fragment:
        return False
    segs = p.path.split("/")
    return (
        p.path.startswith("/dafbwd14/Conuco/")
        and re.fullmatch(r"[A-Za-z0-9/._-]+", p.path) is not None
        and not any(s in (".", "..") for s in segs)
    )


def latest_from_doc(doc):
    pass

    if not isinstance(doc, dict):
        return None
    v, d, t, u = doc.get("version"), doc.get("date"), doc.get("title"), doc.get("notes_url")
    if not (isinstance(v, str) and _SEMVER.match(v)):
        return None
    if not (isinstance(d, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d)):
        d = ""
    t = re.sub(r"[\x00-\x1f<>]", "", t)[:160] if isinstance(t, str) else ""
    if not _notes_url_ok(u):
        u = LATEST_NOTES_PREFIX + "releases"
    return {"version": v, "date": d, "title": t, "notes_url": u}


def version_newer(latest, running):
    pass
    a, b = _SEMVER.match(str(latest or "")), _SEMVER.match(str(running or ""))
    return bool(a and b) and tuple(int(x) for x in a.groups()) > tuple(int(x) for x in b.groups())


VER_RE = re.compile(r"^## (\d+)\.(\d+)\.(\d+) \((\d{4}-\d{2}-\d{2})\)\s*$")


def releases_from_changelog(text):
    pass
    out, cur = [], None
    for line in (text or "").splitlines():
        m = VER_RE.match(line)
        if m:
            cur = {"version": "%s.%s.%s" % m.group(1, 2, 3), "date": m.group(4), "title": "", "body": []}
            out.append(cur)
        elif cur is not None:
            if not cur["title"] and line.strip():
                cur["title"] = line.strip()
            else:
                cur["body"].append(line)
    for r in out:
        r["body"] = "\n".join(r["body"]).strip()
    return out


def _vt(v):
    return tuple(int(x) for x in str(v).split("."))


def channel_version(channel, releases, beta_version=None):
    vers = sorted({r["version"] for r in releases}, key=_vt, reverse=True)
    if not vers:
        return None
    if channel == "beta":
        return beta_version or vers[0]
    if channel == "current":
        return vers[0]
    if channel == "one_behind":
        return vers[1] if len(vers) > 1 else vers[0]
    raise ValueError("unknown channel")


def in_window(settings, at):
    pass
    hm = at.strftime("%H:%M")
    a, b = settings["window_start"], settings["window_end"]
    return a <= hm < b if a <= b else (hm >= a or hm < b)


def plan_update(running, settings, releases, at, beta_version=None):
    pass
    target = channel_version(settings["channel"], releases, beta_version)
    plan = {
        "running": running,
        "channel": settings["channel"],
        "target": target,
        "action": "none",
        "auto_install": False,
        "in_window": in_window(settings, at),
    }
    if target and _vt(target) != _vt(running):
        plan["action"] = "admin may install" if plan["in_window"] else "wait for the maintenance window"
        plan["direction"] = "upgrade" if _vt(target) > _vt(running) else "downgrade"
    return plan


def rollback_target(running, releases):
    pass
    vers = sorted({r["version"] for r in releases}, key=_vt)
    older = [v for v in vers if _vt(v) < _vt(running)]
    return older[-1] if older else None


def notice(releases, version):
    for r in releases:
        if r["version"] == version:
            return {"version": r["version"], "date": r["date"], "title": r["title"]}
    return None







def save_json(path, obj):
    d = os.path.dirname(path)
    os.makedirs(d, mode=0o700, exist_ok=True)
    tmp = path + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(obj, f, indent=2, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)
    return path


def load_json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default







def self_test():
    results = []

    def check(name, ok):
        results.append((name, bool(ok)))

    tabs = all_tabs()
    check(
        "c01 five top menus in order",
        [g["label"] for g in MENU] == ["Home", "Workbench", "Health", "Library", "Settings"],
    )
    check("c02 every tab has one home", len(tabs) == len(set(tabs)))
    check(
        "c03 Workbench, Health and Library open on their Summary tab",
        all(MENU[i]["tabs"][0] == {"id": MENU[i]["id"] + "-summary", "label": "Summary"} for i in (1, 2, 3)),
    )
    check("c04 every old page maps to a tab", all(v in tabs for v in OLD_PAGES.values()))
    check("c05 owner sees every tab, including Deployments", role_tabs("owner") == tabs and "releases" in tabs)
    sa = role_tabs("sysadmin")
    check(
        "c06 system admin: no release pipeline",
        not (set(sa) & OWNER_ONLY_TABS) and "guardrails" in sa and "roles" in sa,
    )
    check("c07 student sees self-only tabs", role_tabs("student") == ["home", "lessons"])
    check("c08 menu_for drops empty groups", [g["id"] for g in menu_for(["home", "lessons"])] == ["home", "library"])
    check(
        "c09 MCA has no analyst role",
        "analyst" not in ROLES and set(PRODUCT_ROLES["mca"]) == {"underwriter", "supervisor"},
    )
    check("c10 only the owner tunes scoring", may_tune_scoring("owner") and not may_tune_scoring("supervisor"))
    today = datetime.date(2026, 11, 17)
    recs = [
        {"name": "Able", "troop": "A", "squadron": "1", "element": "E", "qualified_until": "2027-06-01"},
        {"name": "Baker", "troop": "A", "squadron": "1", "element": "E", "qualified_until": "2026-12-20"},
        {"name": "Charlie", "troop": "B", "squadron": "1", "element": "E", "qualified_until": "2026-10-01"},
        {"name": "Delta", "troop": "B", "squadron": "1", "element": "E"},
    ]
    tv = command_view(recs, "commander", "troop", "A", today)
    check("c11 troop view lists its soldiers by name", [s["name"] for s in tv["soldiers"]] == ["Able", "Baker"])
    sq = command_view(recs, "commander", "squadron", "1", today)
    check(
        "c12 squadron view is counts only, no names",
        "soldiers" not in sq
        and "Able" not in json.dumps(sq)
        and sq["counts"] == {"qualified": 1, "requal": 1, "delinquent": 1, "enrolled": 1},
    )
    el = command_view(recs, "senior_enlisted", "element", "E", today)
    check(
        "c13a Command view is one role, not three",
        [k for k in ROLES if ROLES[k]["product"] == "academy" and "command view" in ROLES[k]["can"]] == ["commander"],
    )
    check(
        "c13 senior enlisted see what the commander sees",
        el == command_view(recs, "commander", "element", "E", today) and "Baker" not in json.dumps(el),
    )
    try:
        command_view(recs, "instructor", "troop", "A", today)
        check("c14 instructors have no command view", False)
    except PermissionError:
        check("c14 instructors have no command view", True)
    stores = [{"id": "s1"}, {"id": "s2"}, {"id": "s3"}]
    check(
        "c15 POS owner sees all three stores, manager only their own",
        len(pos_scope("pos_owner", stores)) == 3 and pos_scope("pos_manager", stores, "s2") == [{"id": "s2"}],
    )
    deals = [{"id": 1, "assignee": "u1"}, {"id": 2, "assignee": "u2"}]
    check(
        "c16 MCA underwriter sees own queue, supervisor all",
        mca_scope("underwriter", deals, "u1") == [deals[0]] and len(mca_scope("supervisor", deals, "x")) == 2,
    )
    g = guardrails("low")
    check("c17 floor is on at the Low preset", all(g["effective"][k] for k in FLOOR) and g["ok"])
    g2 = guardrails("high", {"sanitize_outbound": False})
    check("c18 floor cannot be turned off", not g2["ok"] and g2["effective"]["sanitize_outbound"] is True)
    g3 = guardrails("medium", {"approve_new_automation": False})
    check("c19 an admin cannot loosen a preset", not g3["ok"] and g3["effective"]["approve_new_automation"] is True)
    g4 = guardrails("low", {"local_model_only": True})
    check("c20 an admin can tighten a preset", g4["ok"] and g4["effective"]["local_model_only"] is True)
    good = {
        "name": "Example Academy",
        "fqdn": "academy.example.org",
        "product": "academy",
        "modules": ["courses", "labs", "command", "workbench"],
        "hosts": [
            {"name": "core1", "role": "admin_console", "target": "linux", "address": "192.0.2.5"},
            {"name": "gpu1", "role": "local_models", "target": "container", "address": "gpu1"},
        ],
        "first_admin": {"name": "Sam Admin", "email": "sam@example.org"},
        "roles": ["instructor", "student", "commander"],
        "integrations": ["openedx", "keycloak"],
        "guardrail_preset": "high",
        "brand_color": "#224466",
    }
    b = build_instance(good)
    check(
        "c21 customer intake builds one instance config",
        b["ok"]
        and b["config"]["schema"] == "conuco-instance/1"
        and b["config"]["product"] == "academy"
        and b["config"]["deploy_ready"] is False,
    )
    p = [x["id"] for x in panels_from(b["config"])]
    check(
        "c22 admin panels come only from what intake selected",
        "module:labs" in p and "module:scoring" not in p and "hardware:gpu1" in p and "integration:quickbooks" not in p,
    )
    w = dict(good, hosts=[{"name": "pc", "role": "admin_console", "target": "windows"}])
    check("c23 Windows is refused as a target", not build_instance(w)["ok"])
    s = dict(good, first_admin={"name": "Sam", "email": "sam@example.org", "password": secrets.token_urlsafe(12)})
    check("c24 a credential in intake is refused", not build_instance(s)["ok"])
    check("c25 a role from another product is refused", not build_instance(dict(good, roles=["underwriter"]))["ok"])
    rep = {
        "core1": {"os": "Linux 6.8", "ram_gb": 64, "disk_free_gb": 900, "network": True, "fqdn": True},
        "gpu1": {
            "os": "Linux 6.8 (container host)",
            "ram_gb": 128,
            "disk_free_gb": 2000,
            "network": True,
            "fqdn": True,
        },
    }
    check(
        "c26 deploy only on a passing discovery",
        discovery_gate(b["config"], rep)["deploy_ready"] is True
        and discovery_gate(b["config"], {"core1": rep["core1"]})["deploy_ready"] is False,
    )
    rep2 = dict(rep, gpu1=dict(rep["gpu1"], ram_gb=8))
    check(
        "c27 discovery fails a box under the minimums",
        discovery_gate(b["config"], rep2)["discovery"]["state"] == "fail",
    )
    f = build_instance(
        {
            "name": "Partner B",
            "hosts": [{"name": "mini", "role": "admin_console", "target": "macos"}],
            "ai_tools": ["claude", "gemini"],
            "local_model": True,
            "modules": ["workbench", "brain"],
            "guardrail_preset": "medium",
            "brain": "setup",
        },
        kind="friends",
    )
    check(
        "c28 friends intake builds a beta instance seeded with lessons only",
        f["ok"] and f["config"]["channel"] == "beta" and f["config"]["seed"]["lessons"] == "published lessons only",
    )
    check(
        "c29 auto install can never be turned on",
        not update_settings({"auto_install": True})["ok"]
        and update_settings({"auto_install": True})["settings"]["auto_install"] is False,
    )
    check(
        "c30 beta is for lessons exchange members only",
        not update_settings({"channel": "beta"})["ok"]
        and update_settings({"channel": "beta"}, lessons_member=True)["ok"],
    )
    log = "# x\n\n## 1.34.0 (2026-11-17)\nNEW\n- a\n\n## 1.33.2 (2026-11-15)\nFIX\n\n## 1.33.1 (2026-11-14)\nOLD\n"
    rels = releases_from_changelog(log)
    check(
        "c31 changelog parses newest first",
        [r["version"] for r in rels] == ["1.34.0", "1.33.2", "1.33.1"] and rels[0]["title"] == "NEW",
    )
    st = update_settings({})["settings"]
    at_in = datetime.datetime(2026, 11, 22, 3, 0)
    at_out = datetime.datetime(2026, 11, 22, 12, 0)
    check(
        "c32 current channel: admin may install inside the window",
        plan_update("1.33.2", st, rels, at_in)["action"] == "admin may install"
        and plan_update("1.33.2", st, rels, at_out)["action"] == "wait for the maintenance window",
    )
    ob = update_settings({"channel": "one_behind"})["settings"]
    check(
        "c33 one-behind channel targets the release before the latest",
        plan_update("1.33.2", ob, rels, at_in)["target"] == "1.33.2"
        and plan_update("1.33.2", ob, rels, at_in)["action"] == "none",
    )
    bt = update_settings({"channel": "beta"}, lessons_member=True)["settings"]
    check(
        "c34 beta channel targets the dev build",
        plan_update("1.34.0", bt, rels, at_in, beta_version="1.35.0")["target"] == "1.35.0",
    )
    check(
        "c35 rollback puts back the release before the running one",
        rollback_target("1.34.0", rels) == "1.33.2" and rollback_target("1.33.1", rels) is None,
    )
    night = dict(st, window_start="23:00", window_end="02:00")
    check(
        "c36 a window across midnight works",
        in_window(night, datetime.datetime(2026, 1, 1, 0, 30))
        and not in_window(night, datetime.datetime(2026, 1, 1, 12, 0)),
    )
    for name, ok in results:
        print(("PASS " if ok else "FAIL ") + name)
    bad = [n for n, ok in results if not ok]
    print("%d/%d passed" % (len(results) - len(bad), len(results)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Conuco core %s" % CORE_VERSION)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--spec", choices=["customer", "friends"])
    ap.add_argument("--build", metavar="ANSWERS_JSON", help="build an instance config from an answers file")
    ap.add_argument("--kind", choices=["customer", "friends"], default="customer")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.spec:
        print(json.dumps(intake_spec(a.spec), indent=2))
        return 0
    if a.build:
        with open(a.build) as f:
            r = build_instance(json.load(f), kind=a.kind)
        print(json.dumps(r, indent=2))
        return 0 if r["ok"] else 2
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
