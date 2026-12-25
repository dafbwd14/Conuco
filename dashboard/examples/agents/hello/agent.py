pass







import datetime
import json
import os
import sys

AGENT_DIR = os.environ.get("CONUCO_AGENT_DIR") or os.path.dirname(os.path.abspath(__file__))
MAY = [m for m in (os.environ.get("CONUCO_MAY") or "").split(",") if m]


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1)
    os.replace(tmp, path)


def stopped():
    pass
    k = read(os.environ.get("CONUCO_KILL") or "", {}) or {}
    return bool(k.get("active"))


def log(action, detail=""):
    with open(os.path.join(AGENT_DIR, "activity.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"at": now(), "action": action, "detail": detail}) + "\n")


def main():
    if stopped():
        print("kill switch is on; did nothing")
        return 0
    guard = (read(os.environ.get("CONUCO_GUARDRAILS") or "", {}) or {}).get("effective", {})
    log(
        "started",
        "may: " + (", ".join(MAY) or "nothing") + "; local model only: %s" % bool(guard.get("local_model_only")),
    )


    q = os.path.join(AGENT_DIR, "approvals", "tidy-notes.json")
    d = os.path.join(AGENT_DIR, "approvals", "tidy-notes.decision.json")
    if not os.path.exists(q):
        write(
            q,
            {
                "title": "Tidy the notes folder?",
                "risk": "low",
                "asked": now(),
                "detail": "The hello agent would sort the files in its own notes folder by date. Nothing is deleted.",
            },
        )
        log("asked", "tidy-notes")
    elif os.path.exists(d):
        answer = (read(d, {}) or {}).get("decision")
        if answer == "approved" and "write files" in MAY and not stopped():
            notes = os.path.join(AGENT_DIR, "notes")
            os.makedirs(notes, exist_ok=True)
            with open(os.path.join(notes, "tidied-%s.txt" % now()[:10]), "w", encoding="utf-8") as f:
                f.write("Notes tidied on %s\n" % now())
            log("tidied notes", "approved by %s" % (read(d, {}) or {}).get("by"))
        elif answer == "approved":
            log("skipped", "approved, but this agent may not write files (Settings, Agents)")
        else:
            log("skipped", "the admin said no")


    ln = os.path.join(AGENT_DIR, "lessons", "ask-first.json")
    if not os.path.exists(ln):
        write(
            ln,
            {
                "title": "Ask before changing files",
                "at": now(),
                "body": "Write the question to approvals/ and wait for the decision file before any change.",
            },
        )
        log("proposed lesson", "ask-first")
    log("finished")
    print("hello: checked in, %d permission(s)" % len(MAY))
    return 0


if __name__ == "__main__":
    sys.exit(main())
