# Disk watch, a sample agent

## SUMMARY
Disk watch is a working sample agent. It follows the agent folder contract in `docs/AGENT-DATA-CONTRACT.md`. It needs nothing but Python 3. It checks free disk space. When space is low, it asks you on the Approvals page before it writes a report. When space drops fast, it proposes a lesson on the Lessons page.

## WHAT IT DOES
It checks free disk space. When space is low it asks you on the Approvals page before it writes a report of the largest folders, and it proposes a lesson on the Lessons page when space drops fast. It honours the kill switch and the guardrails you set in Settings.

## TRY IT
```
python3 sample_agent.py --once              one run; it shows up on Home, Runs, Activity and Settings, Agents
python3 sample_agent.py --once --low 101    pretend space is low, so it asks on the Approvals page
python3 sample_agent.py --every 3600        run every hour until you press Ctrl+C
python3 contract_check.py                   check every agent folder against the contract
bash test_contract.sh                       the contract tests, in a throwaway folder
```

## FOR YOUR OWN AGENT
`conuco_agent.py` is the small helper the sample uses. Copy it into your own agent to get the heartbeat, runs, activity, approvals, lessons, kill switch and guardrail checks for free. Agents in other languages write the same files by hand.
