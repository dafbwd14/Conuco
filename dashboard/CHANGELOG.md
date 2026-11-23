# Conuco Dashboard (tester package) changelog

## SUMMARY
Version 1.40.3, dated 2026-11-21, is the current version. Version 1.39.1, dated 2026-11-20, was the first tester package.

## 1.40.3 (2026-11-21)
- The Library tree and knowledge panels no longer hang: each is built once in the background and shared. Right after a start they may say "not available" for a moment; they fill in on a later refresh once the library index is ready.
- Help says plainly what leaves the machine. Stock quotes stay off unless you start with CONUCO_QUOTES=1.
- Report a bug: read the report, then save it as a file or copy it into a GitHub issue. The dashboard sends nothing itself.

## 1.40.0 (2026-11-20)
The adopter edition: one dashboard for the agents on your own machine.
- Home: models up or down, agents on and failing, failed runs in the last 24 hours, approvals waiting, lessons to review and the last backup, counts first.
- Prod: Approvals (approve or reject), Runs (Run now, each run's output), the Activity log and Lessons (adopt or reject).
- Settings: Models (Ollama or OpenAI-compatible, test, default; key references only), Agents (on or off, what each may do), Connectors (MCP stdio or http), Schedules (Conuco's own scheduler), Guardrails (enforced or advisory, each one labeled), Kill switch, Backups and updates (backup in one click, restore with run-tester.sh --restore), Account.
- One admin account: change the password, sign out of every browser.
- The agent contract (docs/AGENT-CONTRACT.md) and a sample agent (examples/agents/hello).
- run-tester.sh checks the release signature when the package carries one.

## 1.39.1 (2026-11-20)
Pilot 1, the first tester package.
- Local sign-in: the first run creates the owner account; owners add admin and viewer accounts under Settings, Sign-in accounts. Viewers can read only.
- The Library summary loads at once: the library index is kept warm in the background and no panel waits on a rebuild.
- Report a bug: Settings, Report a bug builds a scrubbed report you read before saving. Nothing is sent.
- Starter layout and empty starter data: no machines, no shares and no local model until you add your own.
