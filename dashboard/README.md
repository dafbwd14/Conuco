# Conuco Dashboard

## SUMMARY
Conuco is one dashboard for the AI agents you run on your own machine. It shows what waits on you, what ran, what happened, and the settings that keep it safe.
This is open-source software under the Apache License 2.0 (see LICENSE). You may run it, change it, and share it under that license. It is early software: try it on a machine where a mistake costs little, and keep backups.
You need Linux or macOS, Python 3.9 or newer, and about 50 MB of disk. Windows is not supported.

## WHAT YOU NEED
- Linux (any recent distribution) or macOS. Windows is not supported.
- Python 3.9 or newer (standard library only, nothing to `pip install`).
- About 50 MB of disk.

## CHECK THE PACKAGE
`SHA256SUMS.txt` lists every other file. The sums show a damaged or changed copy, not who made it. This release carries no signature. When the package comes with `SHA256SUMS.sig.txt` and `allowed_signers.txt`, `run-tester.sh` also checks the release signature with `ssh-keygen` (OpenSSH 8.1 or newer) and refuses a package whose signature does not match or can't be checked. To check it by hand:

```
ssh-keygen -Y verify -f allowed_signers.txt -I release-signer -n dashboard-release -s SHA256SUMS.sig.txt < SHA256SUMS.txt
```

## RUN IT
```
bash run-tester.sh            # checks the files, runs the self-test, starts on http://127.0.0.1:8770
```

Open http://127.0.0.1:8770 in a browser on the same machine. The first visit asks you to create the **admin account** (a name and a password of at least 12 characters). You can only do this on the machine where the dashboard runs, and there is one admin account. Change its password or sign out of every browser under **Settings, Users and sign-in**. Passwords are stored only in scrambled form (a salted hash) in `~/.conuco/accounts.json` (readable by you alone).
The dashboard runs in your terminal. Press Ctrl+C to stop it. `bash run-tester.sh --check` checks the files and runs the self-test; the first time, it also sets up `~/.conuco` with the starter files and the sample agent. `bash run-tester.sh --remove` tells you which folders to delete to remove it.

## WHAT IS IN IT
- **Home:** models up or down, agents on and failing, runs that failed in the last 24 hours, approvals waiting, lessons to review and the last backup. Each tile opens its page.
- **Workbench:** the Approval queue (approve or reject what an agent asks), your work board (Backlog, Active, Done), Runs (every run, Run now) and the Lessons queue (adopt or reject what agents propose).
- **Health:** every model, agent, connector and schedule with its last check and last error, the agents' heartbeats, scheduled tasks, runs and usage, this machine (disk, memory, backup age), deployments and the activity log.
- **Library:** adopted lessons, your docs (notes you drop in ~/.conuco/docs), research notes, release notes, the runbook and How it works.
- **Settings:** Users and sign-in (one admin), Models (a local model or any compatible endpoint), Agents (on or off, what each may do), Connectors (a local program or a URL), Schedules, Guardrails, the Kill switch, Branding, Customer intake, Backups and updates, and Report a bug.

## YOUR AGENTS
Everything lives in one folder, `~/.conuco` (set `CONUCO_HOME` to an absolute path to move all of it; the pages still call it `~/.conuco`). Single parts can live elsewhere: `CONUCO_ACCOUNTS`, `CONUCO_APPS`, `CONUCO_MOBILE_HOME`, `CONUCO_BRAIN_SHARE`, `CONUCO_DB_SHARE`, `CONUCO_ERROR_LOG` and `CONUCO_REQUEST_LOG` (the start script sets the last two). An agent is a folder under `~/.conuco/agents/`. There are two kinds:
- **Managed agents** have an `agent.json` that says how the dashboard runs them (the sample `hello` is one). They follow the guardrails in `~/.conuco/guardrails.json`. Format: `docs/AGENT-CONTRACT.md`.
- **Self-run agents** run on their own schedule and only publish their runs, questions, activity and lessons as small JSON files the dashboard reads. They follow the guardrails in `~/.conuco/core/guardrails.json`. Format: `docs/AGENT-DATA-CONTRACT.md` (version 1).
The installer adds one sample agent, `hello`, and leaves it turned off. Turn it on under **Settings, Agents**, then press **Run now** on **Workbench, Runs**. It asks one question on the Approval queue and proposes one lesson. Copy `examples/agents/hello` to start your own.

## KEYS AND SECRETS
Settings never stores a key. Where a model or connector needs one, you give the name of an environment variable (like `MODEL_API_KEY`) and set the variable in the terminal where you start the dashboard.

## WHAT LEAVES THIS MACHINE
The dashboard sends no usage data. Once a day it reads one small public file, `releases/latest.json` in the Conuco repository, to tell you when a newer version is out. The request carries nothing about your install; like any download, it shows GitHub your internet address, and starting the dashboard with `CONUCO_LATEST_URL=` (empty) turns it off. Everything else that reaches the internet is something you turn on: a remote model gets the prompts you send it, and stock quotes (off unless you start the dashboard with `CONUCO_QUOTES=1`) send stock symbols to a public quote service. An HTTP connector you add in Settings contacts its address when you click Test and when a widget uses it.

## KEEP IT ON THIS MACHINE
Run it as it ships: it accepts connections only from this machine (127.0.0.1) and asks for the admin sign-in. Do not set `CONUCO_BIND`, turn sign-in off, or open it to other machines on your local network; the dashboard is built for one person on their own computer, not for a shared network.

## GUARDRAILS
Pick Low, Medium or High under **Settings, Guardrails**. Each guardrail says plainly whether the dashboard enforces it (the kill switch, agents that are off, run timeouts, key references only) or whether it is advisory: written for your agents to follow, to `~/.conuco/guardrails.json` for managed agents and `~/.conuco/core/guardrails.json` for self-run agents (see **Your agents**).

## BACKUPS
**Settings, Backups and updates, Make a backup now** saves `~/.conuco` (settings, agents, runs, lessons; not the backups themselves or the logs) to `~/.conuco/backups/`. To restore, stop the dashboard and run `bash run-tester.sh --restore ~/.conuco/backups/<file>`. The folder it replaces is kept beside it.

## FOUND A BUG?
**Settings, Report a bug.** Write what happened, build the report and read all of it. Save it as a file and attach it to a new issue on the GitHub repository you downloaded the dashboard from (you need a GitHub account). Issues there are public: the report has emails, addresses, and keys removed, but that removal is not perfect, so read it and remove anything private before you post it. To get a **Copy the report** button and a link to that repository's empty New issue form, start the dashboard with `CONUCO_BUG_REPO=owner/repo` set. The dashboard never sends a report by itself. Only the latest version is supported, so update first if the report says you are behind.

## UPDATES
Nothing installs by itself. When a new version is out, download it into a new folder, run `bash run-tester.sh --check` there, then start it. Your `~/.conuco` folder is kept. The release notes are under **Settings, Backups and updates**.
