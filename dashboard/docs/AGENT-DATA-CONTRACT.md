# Conuco agent data contract, version 1

## SUMMARY
This contract tells any agent how to tell the Conuco dashboard what it is doing.
The dashboard only reads these files and writes your decisions back.
It never starts, stops or calls your agent itself.
Any language works. It is plain folders, JSON and JSON Lines.
Status: version 1, 2026-11-20. Read by Conuco Dashboard 1.40.0 and later.

## WHO WRITES WHAT
An agent writes only `agent.json`, `heartbeat.json`, `runs.jsonl`, `activity.jsonl`, `approvals/pending/` and `lessons/pending/` in its own folder.
It never writes `approvals/decided/`, `lessons/adopted/`, `lessons/rejected/`, `control/` or `core/`.
The dashboard cannot enforce this. Agents and the dashboard run as the same user on the same machine. Run only agents you trust.

## WHERE THE FILES LIVE
```
$CONUCO_HOME            default ~/.conuco
  core/guardrails.json  written by the dashboard (Settings, Guardrails). Agents read it.
  control/KILL.json     written by the dashboard (Settings, Kill switch). Agents read it.
  agents/<agent-id>/
    agent.json          who the agent is (the agent writes it once, and on change)
    heartbeat.json      last sign of life (the agent rewrites it)
    runs.jsonl          one line per run start and one per run end (append only)
    activity.jsonl      one line per action the agent took (append only)
    approvals/pending/<id>.json    the agent asks
    approvals/decided/<id>.json    the dashboard answers
    lessons/pending/<id>.json      the agent proposes
    lessons/adopted/<id>.json      the dashboard moves it here on Adopt
    lessons/rejected/<id>.json     the dashboard moves it here on Reject
```

`<agent-id>` and every `<id>`: lowercase letters, digits and `-`, 1 to 64 characters (`^[a-z0-9][a-z0-9-]{0,63}$`).

## RULES FOR EVERY FILE

0. **Limits the dashboard enforces.**
- Whole JSON files over 256 KB are ignored.
- A `.jsonl` line over 8 KB is ignored.
- `every_s` is read between 10 and 86400 seconds.
- A heartbeat more than 5 minutes in the future counts as stale. Check the machine's clock.
- The dashboard reads at most the last 800 lines of `runs.jsonl` and the last 300 of `activity.jsonl`.
- It reads only the current files. Renamed (rotated) logs are not read. Counts and history cover the current logs only.
- `$CONUCO_HOME` itself is trusted as you configured it. It may be a link you chose.
- Below it, the dashboard checks that no folder or file on the way is a symlink before every listing, read and write. It refuses if one is.
- Its own writes (approval answers, lesson moves, the kill switch and guardrails) open each folder one level at a time without following links. They write relative to that open folder. A link swapped in meanwhile is refused.
- Reads are checked just before the open. They open without blocking and read only plain files. A pipe or device in a file's place is skipped.
- A read can still race a link swapped in at that instant by another program of the same user. That is one more reason to run only agents you trust.

1. **Version.** Every JSON object carries `"v": 1`.
2. **Time.** UTC, ISO 8601 with a `Z`, to the second: `2026-11-20T23:30:00Z`.
3. **Atomic writes.** Whole-file JSON is written to a new temporary file with a random name ending in `.tmp`. The file is created exclusively in the same folder. It is then renamed over the target. The dashboard ignores `*.tmp`.
4. **Append only.** `.jsonl` files get one complete JSON object per line. Each line is written with a single `write` call. Each line is at most 8 KB. Never rewrite earlier lines. Rotate by renaming to `runs-YYYYMMDD.jsonl` when a file passes 5 MB.
5. **No secrets, ever.** No passwords, tokens, keys or session cookies in any file. Refer to a credential by a key reference (`"keyref": "env:OPENAI_API_KEY"` or `"keychain:conuco-openai"`). The dashboard refuses to show a line that looks like a secret.
6. **Unknown fields are kept and ignored.** Newer agents work with older dashboards.
7. **Text is plain text.** No HTML. The dashboard escapes everything it shows.

## THE FILES

### agent.json
```json
{"v": 1, "id": "disk-watch", "name": "Disk watch", "description": "Checks free disk space every hour.",
 "version": "0.1.0", "model": {"endpoint": "http://127.0.0.1:11434/v1", "name": "gemma4:12b", "keyref": null},
 "jobs": [{"id": "check", "schedule": "hourly"}], "tools": ["filesystem:read"]}
```
`model` is optional. An agent may not use one. `tools` is a plain description of what it may touch. It is shown on Settings, Agents.

### heartbeat.json
```json
{"v": 1, "at": "2026-11-20T23:30:00Z", "state": "ok", "note": "idle", "every_s": 300}
```
`state`: `ok`, `degraded` or `down`. The dashboard shows the agent as **stale** when `at` is older than 2 x `every_s`.

### runs.jsonl
Start line, then an end line with the same `run`:
```json
{"v": 1, "run": "r-20261120-233000", "job": "check", "at": "2026-11-20T23:30:00Z", "event": "start"}
{"v": 1, "run": "r-20261120-233000", "job": "check", "at": "2026-11-20T23:30:04Z", "event": "end",
 "status": "ok", "summary": "42% free", "next_run": "2026-11-21T00:30:00Z"}
```
Every line carries `v`, `run` (a string, unique per agent), `job`, `at` and `event` (`start` or `end`). An end line adds `status` and may add `summary` and `next_run`.
A line with no `run` string, or an `event` other than `start` or `end`, is ignored.
An end line with no `status` shows as `unknown`, never as `ok`.
An end with no start in the current log keeps an empty start time and is marked "no start line". A run id that starts or ends twice is marked too.
`status`: `ok`, `failed`, `skipped` (kill switch on, guardrail said no, nothing to do) or `stopped` (kill switch during the run). Any other status shows as `unknown`.
Run ids must be unique per agent.
When the kill switch is on before a run would start, write nothing to `runs.jsonl` (or a start and an immediate end with `skipped`).
A start with no end after 24 hours shows as **lost**.

### activity.jsonl
```json
{"v": 1, "at": "2026-11-20T23:30:02Z", "run": "r-20261120-233000", "action": "read", "target": "/",
 "result": "ok", "detail": "statvfs"}
```
`result`: `ok`, `failed` or `blocked`. Log every action that touches something outside the agent's own folder.

### approvals
The agent writes `approvals/pending/<id>.json` and waits. It never changes that file afterwards.
`v` (1), an `id` equal to the file name, and valid `created` and `expires` times (UTC with a `Z`, `created` before `expires`) are required.
The dashboard shows a request that lacks one of them as "cannot answer" and refuses to answer it. The agent treats it as `reject`.
It must not act until it reads a decision.
```json
{"v": 1, "id": "a-20261120-233004", "created": "2026-11-20T23:30:04Z", "run": "r-20261120-233000",
 "title": "Write a cleanup report", "detail": "Free space is 9%. Write a list of the largest folders to report.txt?",
 "risk": "low", "expires": "2026-11-21T23:30:04Z",
 "action": {"kind": "write_file", "target": "~/.conuco/agents/disk-watch/report.txt"}}
```
`risk`: `low`, `medium` or `high`.
The Approvals page loads up to 5,000 waiting requests at a time (oldest first, 8 per screen). The count always shows them all.
The dashboard answers by writing `approvals/decided/<id>.json`:
```json
{"v": 1, "id": "a-20261120-233004", "decision": "approve", "by": "admin", "at": "2026-11-20T23:41:10Z",
 "note": "", "question": "Write a cleanup report", "rev": "9c1f0a7b3e2d4c55"}
```
`decision`: `approve` or `reject`.
`rev` is the request's revision: the first 16 hex characters of the SHA-256 of the request file's bytes as the page showed it.
The dashboard refuses an answer when the file changed after the page read it. A click always answers the exact request you saw.
`question` repeats the request's title so history survives if the agent deletes its pending file.
Past `expires` with no decision, the agent treats it as `reject` and logs that.
The dashboard refuses to answer at or after `expires`.
Before acting, the agent counts a decision only when it has `"v": 1`, an `id` equal to the request's, a `rev` equal to the revision of the request it wrote, a valid `at` between `created` (less 5 minutes of clock skew) and `expires`, and a `decision` of `approve` or `reject`. Anything else is not an answer.
The dashboard lists such a file as "invalid answer" and says why: wrong version, id or time, another revision of the request, or a time outside the request's window.
If the pending file changes, disappears or cannot be read while the agent waits, the agent treats the request as `reject` and asks again with a new id.
The kill switch must be off.
Never reuse a request `id`. A new question gets a new id, so an old answer can never approve it.
`action.kind` is free text shown to you (the sample uses `write_file`). The guardrail kind is decided separately, below.
The agent then deletes its pending file (or leaves it; the dashboard hides pending items that have a decision).

### lessons
The agent proposes what it learned in `lessons/pending/<id>.json`:
```json
{"v": 1, "id": "l-20261120-disk-threshold", "created": "2026-11-20T23:30:04Z", "title": "Warn at 15% free, not 10%",
 "body": "Two runs this week went from 14% to 8% between hourly checks.", "evidence": ["r-20261118-120000"],
 "tags": ["disk"]}
```
Adopt or Reject in the dashboard moves the file to `adopted/` or `rejected/` and adds `"decided": {"by", "at"}`.
Only a lesson in `pending/` can be decided. A lesson already in `adopted/` or `rejected/` is never overwritten.
If a move was cut short (a decided copy with the same text is there and the pending file is still there), deciding it again removes the pending copy and keeps the decision already made, even when the second click asked for the other one. The page says so.
A lesson in two folders, or with a decided copy that cannot be read or has different text, is shown with a warning and left for you to sort out.
The dashboard takes the exact pending copy you decided (an atomic rename) before it writes the decided one. If the agent rewrote it meanwhile, the newer copy is put back and you are asked to decide again.
While a decision is in progress the pending copy is named `pending/.taken-<id>--<rev>`. Agents must not touch such files.
If the dashboard stops in between, the next look at Lessons finishes it (a matching decided copy exists) or puts the lesson back in `pending/`. If the agent has written a newer copy meanwhile, both are kept and the page says so.
Agents read `adopted/` to use what was adopted.

### control/KILL.json (dashboard writes)
```json
{"v": 1, "stopped": true, "at": "2026-11-20T23:45:00Z", "by": "admin", "note": "testing"}
```
Agents check it **before every run and before every action**.
A file that exists counts as stopped unless it reads as JSON with `"v": 1` and `stopped` set to `true` or `false`. Unreadable, wrong shape or a missing `stopped` all mean stopped.
When `stopped` is true: start nothing, finish no pending action, end the current run as `stopped`, keep the heartbeat going with `state` `degraded` and note `kill switch on`.
A missing file means not stopped.

### core/guardrails.json (dashboard writes)
The dashboard saves `{"v": 1, "preset": "low|medium|high", "custom": {...}, "effective": {...}, "saved_at": ...}`.
Custom values can only turn a flag on.
Agents work out the effective flags: the preset's flags, plus any custom `true`, plus the floor (always on).
A missing or unreadable file, or one that is not a JSON object, means **High**.
`conuco_agent.Agent.policy()` does this for Python agents.
The presets, for agents in any language:

| Flag | Low | Medium | High |
| --- | --- | --- | --- |
| `approve_outbound` | on | on | on |
| `approve_irreversible` | on | on | on |
| `approve_new_automation` | off | on | on |
| `local_model_only` | off | off | on |
| `cross_family_review` | off | on | on |
| `log_every_action` | on | on | on |
| `block_public_posting` | off | on | on |
| floor: `sanitize_outbound`, `sensitive_stays_local`, `no_logins_to_bots` | on | on | on |

Every action an agent takes has a **kind**, and the flags decide what happens:

| Kind | Allow, ask or block |
| --- | --- |
| `read`, `write_local` | allow |
| `irreversible` (delete, overwrite, install) | ask when `approve_irreversible` |
| `outbound` (email, upload, any call that sends instance data off the machine) | ask when `approve_outbound` |
| `cloud_model` (send a prompt to a cloud model) | block when `local_model_only`, else ask when `approve_outbound` |
| `public_post` | block when `block_public_posting`, else ask when `approve_outbound` |
| `new_automation` (a new job or schedule) | ask when `approve_new_automation` |

When an action fits more than one kind, use the strictest. Overwriting or deleting a local file is `irreversible`, not `write_local`.
Effective flags are the preset's flags, plus custom `true` values, plus the floor. The `effective` object the dashboard saves can only add flags, never remove them.
"Ask" means write an approval and wait for `approve`. "Block" means log `blocked` in activity and do not do it.
The floor (sanitize before anything leaves, nothing sensitive leaves, no logins to bots) is always on and is the agent's job to honour. The dashboard cannot check it.

## WHAT THE DASHBOARD SHOWS FROM THESE FILES

| Dashboard | Source |
| --- | --- |
| Home: agents alive, stale, down | heartbeat.json |
| Home and Runs: ran, failed, lost, next | runs.jsonl |
| Approvals, with Approve and Reject | approvals/pending + decided |
| Activity log | activity.jsonl (newest first, counts by result) |
| Lessons, with Adopt and Reject | lessons/ |
| Settings, Agents | agent.json |

## CHECKING YOUR AGENT
`python3 examples/agents/disk-watch/contract_check.py [CONUCO_HOME]` reads every agent folder and reports what breaks this contract.
`python3 examples/agents/disk-watch/sample_agent.py --once` is a working example (standard library only).
