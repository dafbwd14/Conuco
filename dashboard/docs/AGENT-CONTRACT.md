# The Conuco agent contract (dashboard 1.40.0)

## SUMMARY
This page covers agents the dashboard starts itself.
Agents that run on their own (any language, any scheduler) use the agent folder contract in `AGENT-DATA-CONTRACT.md` instead. The sample is `examples/agents/disk-watch`.
An agent is any program that keeps to this contract.
The dashboard reads plain files. It needs no database, no cron, launchd or systemd, and no account anywhere.
The sample in `examples/agents/hello` does all of it in about 100 lines of standard-library Python.

## THE FOLDER
Everything lives under `CONUCO_HOME` (default `~/.conuco`), on your own machine:

```
~/.conuco/
  agents/<agent>/agent.json             what the agent is and how to run it (you write this)
  agents/<agent>/runs/<run>.json        one file per run (the dashboard writes these when it runs the agent)
  agents/<agent>/approvals/<id>.json    a question the agent waits on
  agents/<agent>/approvals/<id>.decision.json   the admin's answer (the dashboard writes it, once)
  agents/<agent>/activity.jsonl         what the agent did, one JSON object per line
  agents/<agent>/lessons/<id>.json      a lesson the agent proposes
  agents/<agent>/work/<id>.json         a work item the agent tracks (Backlog, Active, Done)
  work/<id>.json                        your own work items (made on Workbench, Backlog)
  settings/                             written by the Settings pages
  guardrails.json                       the effective guardrails (written when they are saved)
  KILL.json                             the kill switch
  activity.jsonl                        Settings changes, approvals and the kill switch, with who did them
  backups/                              backups made under Settings
```

Names (`<agent>`, `<id>`) are 1 to 48 of `a-z`, `0-9`, `-` and `_`, starting with a letter or digit. Anything else is ignored. Every file is UTF-8 JSON. Files over 256 KB are not read.

## AGENT.JSON

```json
{
  "name": "Hello agent",
  "description": "What it does, in a sentence or two.",
  "run": ["python3", "-I", "agent.py"],
  "timeout_s": 60,
  "version": "1.0.0"
}
```

- `run`: the program and its arguments, as a list (no shell). It runs in the agent's folder. A first item that starts with `./` is taken relative to that folder. Leave `run` out for an agent that runs some other way and only writes the files below. It then has no Run now button.
- `timeout_s`: 5 to 3600 (default 600). A run that goes past it is stopped.

A new agent starts **turned off**. The admin turns it on, and says what it may do, under Settings, Agents.

## WHEN THE DASHBOARD RUNS AN AGENT
It sets these environment variables:

| Variable | What it holds |
| --- | --- |
| `CONUCO_HOME` | the folder above |
| `CONUCO_AGENT_ID`, `CONUCO_AGENT_DIR` | this agent's name and folder |
| `CONUCO_RUN_ID` | this run's id (also the name of its file under `runs/`) |
| `CONUCO_MAY` | what the admin allows, comma separated, from: read files, write files, network, run commands, spend money |
| `CONUCO_KILL` | the path of `KILL.json` |
| `CONUCO_GUARDRAILS` | the path of `guardrails.json` |

The run's output (stdout and stderr, the last 20,000 characters) is kept in its run file. The last line printed is its summary. Exit code 0 is a success. Anything else is a failure.
The runner enforces: an agent that is off never runs; nothing new starts while the kill switch is on, and running ones are stopped when it is turned on; a run past `timeout_s` is stopped. It cannot see inside your program, so `CONUCO_MAY` and the guardrails are yours to keep to.

## RULES FOR THE AGENT

1. **Check the kill switch before every action.** Read `CONUCO_KILL`. If it holds `"active": true`, stop.
2. **Keep to `CONUCO_MAY`.** If an action is not allowed, skip it and log that you skipped it.
3. **Read the guardrails** from `CONUCO_GUARDRAILS` (`effective` holds each one as true or false). For example, with `approve_outbound` on, ask before sending anything out. With `local_model_only` on, use a local model.
4. **Ask before anything irreversible.** Write `approvals/<id>.json`:
   ```json
   {"title": "Delete 40 old log files?", "detail": "Files older than 90 days in ./logs", "risk": "low", "asked": "2026-11-20T18:00:00Z"}
   ```
   `risk` is low, normal or high. Then wait. On a later run, read `approvals/<id>.decision.json`, which holds `{"decision": "approved" | "rejected", "by": "...", "at": "...", "note": "..."}`. Act only on approved. Never write the decision file yourself. It is written once, by the admin.
5. **Log what you do.** Append one line per action to `activity.jsonl`: `{"at": "2026-11-20T18:00:05Z", "action": "tidied notes", "detail": "3 files"}`.
6. **Propose lessons** you learn as `lessons/<id>.json`: `{"title": "...", "body": "...", "at": "..."}`. The admin adopts or rejects each one under Workbench, Lessons queue. Adopted ones are listed in `~/.conuco/lessons/decisions.json`.
7. **Track your work** as `work/<id>.json`: `{"title": "...", "status": "backlog" | "blocked" | "waiting" | "active" | "review" | "done", "next": "you" (when it waits on the admin), "note": "...", "result": "...", "check": "PASS" | "FAIL", "updated": "..."}`. It shows on Workbench, Backlog, Active or Done by its status.
8. **Never put a key or password in any of these files.** Read keys from environment variables.

## RUNS YOU START YOURSELF
An agent the dashboard does not start (one you run from your own scheduler, say) may write its own run files: `runs/<run>.json` with `{"id", "status": "running" | "ok" | "failed", "started", "finished", "summary", "output"}`.
They show on the Runs page and in the Home counts like any other run.
The kill switch cannot stop such a program. It has to check `KILL.json` itself.
Times are UTC, written as `YYYY-MM-DDTHH:MM:SSZ`.
