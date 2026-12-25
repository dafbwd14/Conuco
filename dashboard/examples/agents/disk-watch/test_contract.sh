#!/usr/bin/env bash
# End-to-end test of the sample agent against the contract. Uses a throwaway CONUCO_HOME.
set -u
here="$(cd "$(dirname "$0")" && pwd)"
CONUCO_HOME="$(mktemp -d)" || exit 1
export CONUCO_HOME
n_ok=0; n_bad=0
ok() { if eval "$2"; then echo "PASS $1"; n_ok=$((n_ok+1)); else echo "FAIL $1"; n_bad=$((n_bad+1)); fi; }
A="$CONUCO_HOME/agents/disk-watch"
py() { python3 -I "$here/sample_agent.py" "$@" >/dev/null 2>&1; }
rev() { python3 -I -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest()[:16])' "$A/approvals/pending/$1.json"; }
end_status() { tail -1 "$A/runs.jsonl" | python3 -c 'import json,sys;print(json.load(sys.stdin)["status"])'; }

py --once
ok "t1 normal run ends ok" '[ "$(end_status)" = ok ]'
ok "t2 agent.json and heartbeat written" '[ -f "$A/agent.json" ] && [ -f "$A/heartbeat.json" ]'
ok "t3 checker clean" 'python3 -I "$here/contract_check.py" "$CONUCO_HOME" >/dev/null'

py --once --low 101
ok "t4 low space asks for approval" '[ "$(ls "$A/approvals/pending" | wc -l)" -eq 1 ]'
ok "t5 no report before approval" '[ ! -f "$A/report.txt" ]'
aid="$(ls "$A/approvals/pending" | head -1)"; aid="${aid%.json}"
mkdir -p "$A/approvals/decided"
printf '{"v": 1, "id": "%s", "decision": "approve", "by": "admin", "at": "%s", "note": "", "rev": "%s"}\n' "$aid" "$(TZ=UTC0 date +%Y-%m-%dT%H:%M:%SZ)" "$(rev "$aid")" > "$A/approvals/decided/$aid.json"
py --once --low 101
ok "t6 approved report written next run" '[ -f "$A/report.txt" ]'
ok "t7 no second approval asked" '[ "$(ls "$A/approvals/pending" | wc -l)" -eq 1 ]'

rm -f "$A/report.txt"
py --once --low 101
aid2="$(ls -t "$A/approvals/pending" | head -1)"; aid2="${aid2%.json}"
printf '{"v": 1, "id": "%s", "decision": "reject", "by": "admin", "at": "%s", "rev": "%s"}\n' "$aid2" "$(TZ=UTC0 date +%Y-%m-%dT%H:%M:%SZ)" "$(rev "$aid2")" > "$A/approvals/decided/$aid2.json"
py --once --low 101
ok "t8 rejected: run skipped, no report" '[ "$(end_status)" = skipped ] && [ ! -f "$A/report.txt" ]'

mkdir -p "$CONUCO_HOME/control"
echo '{"v": 1, "stopped": true, "at": "2026-11-20T23:45:00Z", "by": "admin"}' > "$CONUCO_HOME/control/KILL.json"
n_act="$(wc -l < "$A/activity.jsonl")"
py --once
ok "t9 kill switch: run ends skipped" '[ "$(end_status)" = skipped ]'
ok "t10 kill switch: no new action taken" "[ \"\$(wc -l < \"\$A/activity.jsonl\")\" -eq $((n_act)) ]"
ok "t11 kill switch: heartbeat degraded" 'grep -q "\"degraded\"" "$A/heartbeat.json"'
rm "$CONUCO_HOME/control/KILL.json"

echo '{"v": 1, "free": 99.9, "at": "2026-11-20T00:00:00Z", "pending": null}' > "$A/state.json"
py --once
ok "t12 fast drop proposes a lesson" '[ "$(ls "$A/lessons/pending" | wc -l)" -ge 1 ]'

ok "t13 secret refused" '! python3 -I -c "import sys; sys.path.insert(0, \"$here\"); import conuco_agent as c; c.write_json(\"$CONUCO_HOME/x.json\", {\"api\": \"s\" + \"k-\" + \"a\" * 22})" 2>/dev/null && [ ! -f "$CONUCO_HOME/x.json" ]'

python3 -I - "$here" <<'P'
import sys, os, json, tempfile
sys.path.insert(0, sys.argv[1]); import conuco_agent as c
root = tempfile.mkdtemp(); a = c.Agent("pol", root=root)
def setg(d):
    os.makedirs(os.path.join(root, "core"), exist_ok=True); json.dump(d, open(os.path.join(root, "core", "guardrails.json"), "w"))
res = [a.policy("cloud_model") == "block"]                       # no file means High
setg({"preset": "low", "custom": {}}); res += [a.policy("public_post") == "ask", a.policy("new_automation") == "allow", a.policy("irreversible") == "ask"]
setg({"preset": "low", "custom": {"local_model_only": True}}); res += [a.policy("cloud_model") == "block"]
setg({"preset": "medium", "custom": {"approve_irreversible": False}}); res += [a.policy("irreversible") == "ask"]   # cannot loosen
setg({"preset": "medium", "custom": {}}); res += [a.policy("public_post") == "block", a.policy("read") == "allow"]
print("PASS t14 guardrail policy (8 cases)" if all(res) else "FAIL t14 guardrail policy %s" % res)
P

rm -rf "$A/approvals" "$A/state.json"
( sleep 2; echo '{"v": 1, "stopped": true, "at": "2026-11-20T23:45:00Z", "by": "admin"}' > "$CONUCO_HOME/control/KILL.json" ) &
python3 -I "$here/sample_agent.py" --once --low 101 --wait 8 >/dev/null 2>&1; wait
ok "t16 kill switch during a wait: run ends stopped, no report" '[ "$(end_status)" = stopped ] && [ ! -f "$A/report.txt" ]'
rm -f "$CONUCO_HOME/control/KILL.json"

bad="$CONUCO_HOME/agents/disk-watch/runs.jsonl"; echo '{"v": 2, "event": "end", "status": "great"}' >> "$bad"
ok "t15 checker catches a bad line" '! python3 -I "$here/contract_check.py" "$CONUCO_HOME" >/dev/null'

python3 -I - "$here" <<'P'
import sys, os, json, tempfile
sys.path.insert(0, sys.argv[1]); import conuco_agent as c
root = tempfile.mkdtemp(); a = c.Agent("rec", root=root); r = a.run("j")
def put(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(d, open(p, "w"))
kill = os.path.join(root, "control", "KILL.json")
res = [a.stopped() is False]
put(kill, {"v": 1}); res += [a.stopped() is True]                       # no stopped field: counts as stopped
put(kill, {"v": 1, "stopped": "no"}); res += [a.stopped() is True]      # not true/false: counts as stopped
put(kill, {"v": 1, "stopped": False}); res += [a.stopped() is False]
put(os.path.join(root, "core", "guardrails.json"), [1, 2]); res += [a.policy("cloud_model") == "block"]   # wrong shape: High
pend = os.path.join(a.dir, "approvals", "pending"); dec = os.path.join(a.dir, "approvals", "decided")
put(os.path.join(pend, "a-1.json"), {"v": 1, "id": "a-1", "created": c.now(), "title": "t"})           # no expires
import hashlib
rv = lambda n: hashlib.sha256(open(os.path.join(pend, n), "rb").read()).hexdigest()[:16]
res += [r.wait("a-1") == "expired"]
exp = c.now(c.datetime.now(c.timezone.utc) + c.timedelta(hours=1))
put(os.path.join(pend, "a-2.json"), {"v": 1, "id": "a-2", "created": c.now(), "expires": exp, "title": "t"})
put(os.path.join(dec, "a-2.json"), {"decision": "approve"})                                             # no v, id or at
res += [r.wait("a-2") == "waiting"]
put(os.path.join(dec, "a-2.json"), {"v": 1, "id": "a-2", "decision": "approve", "at": c.now(), "rev": "0" * 16})
res += [r.wait("a-2") == "waiting"]                                                                      # answer to another revision
put(os.path.join(dec, "a-2.json"), {"v": 1, "id": "a-2", "decision": "approve", "at": c.now(), "rev": rv("a-2.json")})
res += [r.wait("a-2") == "approve"]
put(os.path.join(pend, "a-3.json"), {"v": 1, "id": "a-3", "expires": exp, "title": "t"})                # no created
res += [r.wait("a-3") == "expired"]
put(os.path.join(root, "core", "guardrails.json"), {"preset": ["low"]}); res += [a.policy("cloud_model") == "block"]   # odd preset: High
put(os.path.join(root, "core", "guardrails.json"), {"preset": {"x": 1}}); res += [a.policy("cloud_model") == "block"]
print("PASS t17 records: kill, guardrails, approvals (12 cases)" if all(res) else "FAIL t17 records %s" % res)
P
echo "passed $n_ok, failed $n_bad (t14 and t17 printed above)"
rm -rf "$CONUCO_HOME"
[ "$n_bad" -eq 0 ]
