#!/bin/bash
# Conuco phone app access: the optional installer step (dashboard 1.41.0).
# Owner 2026-11-23: "mobile access for the Conuco dashboard as a DEPLOY OPTION in the installer, so any phone or tablet
# enrolled in the instance's own Headscale can run the dashboard like an app. No App Store or Play Store."
#
#   bash dashboard/mobile/phone-setup.sh [plan]   dry run (the default): print every step, change nothing
#   bash dashboard/mobile/phone-setup.sh apply    make or reuse the instance CA and the dashboard certificate, save the
#                                                 phone settings; then restart the dashboard (Install-Dashboard)
#   bash dashboard/mobile/phone-setup.sh smoke    the 3 smoke tests against the running dashboard
#   bash dashboard/mobile/phone-setup.sh status   what is set up now
#   bash dashboard/mobile/phone-setup.sh undo [--remove-ca]
#                                                 turn the phone view off (settings moved aside, not deleted); with
#                                                 --remove-ca the CA folder is moved aside too and phones must re-enrol
# Options: --addr 100.x.y.z and --name host.tailnet override what is read from the tailnet client.
#
# What it guarantees: one private root CA per instance (never shared between instances), name-constrained to this
# instance's tailnet names and the tailnet address range, so even a stolen CA key cannot vouch for any other site;
# the phone view binds to the tailnet address only; nothing is written in plan mode; re-running apply changes nothing
# that is still valid. Needs: bash, openssl (LibreSSL on macOS is fine), curl, python3, the tailscale command.
set -euo pipefail
umask 077
MODE="${1:-plan}"; [ $# -gt 0 ] && shift || true
ADDR_IN=""; NAME_IN=""; REMOVE_CA=0
while [ $# -gt 0 ]; do
  case "$1" in
    --addr) ADDR_IN="${2:-}"; shift 2;;
    --name) NAME_IN="${2:-}"; shift 2;;
    --remove-ca) REMOVE_CA=1; shift;;
    *) echo "REFUSED: unknown option $1"; exit 2;;
  esac
done
case "$MODE" in plan|apply|smoke|status|undo) ;; *) echo "usage: phone-setup.sh plan|apply|smoke|status|undo"; exit 2;; esac

MH="${CONUCO_MOBILE_HOME:-$HOME/.conuco/mobile}"
CA_DIR="$MH/ca"; TLS_DIR="$MH/tls"; ENV_FILE="$MH/dashboard-mobile.env"; STATE="$MH/state.json"
PORT=8773; ENROL_PORT=8778; GRAFANA_PORT=8779
CA_DAYS=1826          # five years for the root
LEAF_DAYS=397         # phones refuse server certificates valid for longer than this
RENEW_DAYS=30         # apply renews the dashboard certificate when fewer days are left
PY=/usr/bin/python3; [ -x "$PY" ] || PY=$(command -v python3)
DRY=1; [ "$MODE" = apply ] && DRY=0

say() { printf '%s\n' "$*"; }
step() { if [ "$DRY" = 1 ]; then say "  [dry run] would $*"; else say "  $*"; fi; }

tailscale_bin() {
  local c
  for c in "$(command -v tailscale 2>/dev/null || true)" /usr/local/bin/tailscale /opt/homebrew/bin/tailscale \
           /Applications/Tailscale.app/Contents/MacOS/Tailscale; do
    [ -n "$c" ] && [ -x "$c" ] && { printf '%s' "$c"; return 0; }
  done
  return 1
}

# ---------- discovery: the instance's own tailnet address, name and control server ----------
discover() {
  TS=$(tailscale_bin || true)
  ADDR="$ADDR_IN"; NAME="$NAME_IN"; CONTROL=""
  if [ -n "$TS" ]; then
    [ -n "$ADDR" ] || ADDR=$("$TS" ip -4 2>/dev/null | head -1 || true)
    if [ -z "$NAME" ]; then
      NAME=$("$TS" status --json 2>/dev/null | "$PY" -I -c 'import json,sys
try: print((json.load(sys.stdin).get("Self") or {}).get("DNSName","").rstrip(".").lower())
except Exception: print("")' || true)
    fi
    CONTROL=$("$TS" debug prefs 2>/dev/null | "$PY" -I -c 'import json,sys
try: print(json.load(sys.stdin).get("ControlURL",""))
except Exception: print("")' || true)
  fi
  "$PY" -I -c 'import ipaddress,sys
a=ipaddress.ip_address(sys.argv[1]); sys.exit(0 if a in ipaddress.ip_network("100.64.0.0/10") else 1)' "${ADDR:-x}" 2>/dev/null \
    || { say "REFUSED: no tailnet address (100.64.0.0/10) found${ADDR:+: got $ADDR}. Is the VPN client connected to this instance's Headscale? (--addr overrides)"; exit 3; }
  [[ "$NAME" =~ ^[a-z0-9]([a-z0-9-]{0,62})(\.[a-z0-9]([a-z0-9-]{0,62}))+$ ]] \
    || { say "REFUSED: no tailnet name (MagicDNS) found${NAME:+: got $NAME}. Turn on MagicDNS in Headscale or pass --name host.your-tailnet"; exit 3; }
  DOMAIN="${NAME#*.}"
  case "$CONTROL" in
    *tailscale.com*|*tailscale.io*)
      say "REFUSED: this machine's VPN client is signed in to Tailscale's own service ($CONTROL), not to this instance's Headscale."
      say "Every Conuco instance keeps its own Headscale; the phone view is never offered through a shared service."; exit 3;;
    "") CONTROL_NOTE="control server not readable from the tailscale command; check it is this instance's Headscale";;
    *) CONTROL_NOTE="control server $CONTROL (this instance's own Headscale)";;
  esac
}

lan_addresses() {   # this machine's other IPv4 addresses (home network), to prove the view is not there
  { if command -v ifconfig >/dev/null 2>&1; then ifconfig 2>/dev/null | awk '/inet /{print $2}' | sed 's/^addr://'
    elif command -v hostname >/dev/null 2>&1; then hostname -I 2>/dev/null | tr ' ' '\n'; fi; } \
    | grep -E '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$' | grep -E -v '^(127\.|100\.(6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\.)' || true
}

ca_ok() {   # the CA exists, is a CA, is not near its end and its constraints still cover this name and domain
  [ -f "$CA_DIR/root.key" ] && [ -f "$CA_DIR/root.crt" ] || return 1
  openssl x509 -in "$CA_DIR/root.crt" -noout -checkend $((60*86400)) >/dev/null 2>&1 || return 1
  local t; t=$(openssl x509 -in "$CA_DIR/root.crt" -noout -text 2>/dev/null) || return 1
  grep -q "DNS:$DOMAIN" <<<"$t" || return 1
  [ "$(openssl x509 -in "$CA_DIR/root.crt" -noout -pubkey | openssl sha256)" = "$(openssl pkey -in "$CA_DIR/root.key" -pubout | openssl sha256)" ]
}

leaf_ok() {   # the dashboard certificate exists, chains to this CA, covers this name and address, and is not near its end
  [ -f "$TLS_DIR/dashboard.key" ] && [ -f "$TLS_DIR/dashboard.crt" ] || return 1
  openssl verify -CAfile "$CA_DIR/root.crt" -purpose sslserver "$TLS_DIR/dashboard.crt" >/dev/null 2>&1 || return 1
  openssl x509 -in "$TLS_DIR/dashboard.crt" -noout -checkend $((RENEW_DAYS*86400)) >/dev/null 2>&1 || return 1
  local t; t=$(openssl x509 -in "$TLS_DIR/dashboard.crt" -noout -text 2>/dev/null)
  grep -q "DNS:$NAME" <<<"$t" && grep -q "IP Address:$ADDR" <<<"$t" || return 1
  [ "$(openssl x509 -in "$TLS_DIR/dashboard.crt" -noout -pubkey | openssl sha256)" = "$(openssl pkey -in "$TLS_DIR/dashboard.key" -pubout | openssl sha256)" ]
}

fingerprint() { openssl x509 -in "$1" -noout -fingerprint -sha256 | sed 's/^.*=//; s/:/ /g'; }

make_ca() {
  local tmp; tmp=$(mktemp -d "$MH/.ca.XXXXXX")
  cat > "$tmp/ca.cnf" <<CNF
[req]
distinguished_name = dn
prompt = no
[dn]
CN = Conuco private CA ($DOMAIN)
O = Conuco instance
[v3_ca]
basicConstraints = critical,CA:TRUE,pathlen:0
keyUsage = critical,keyCertSign,cRLSign
subjectKeyIdentifier = hash
nameConstraints = critical,permitted;DNS:$DOMAIN,permitted;IP:100.64.0.0/255.192.0.0
CNF
  openssl ecparam -name prime256v1 -genkey -noout -out "$tmp/root.key"
  openssl req -x509 -new -sha256 -key "$tmp/root.key" -days "$CA_DAYS" -config "$tmp/ca.cnf" -extensions v3_ca -out "$tmp/root.crt"
  chmod 600 "$tmp/root.key"; chmod 644 "$tmp/root.crt"
  if [ -d "$CA_DIR" ]; then mv "$CA_DIR" "$MH/ca.replaced-$(date +%Y%m%d-%H%M%S)"; fi
  mv "$tmp" "$CA_DIR"
}

make_leaf() {
  local tmp; tmp=$(mktemp -d "$MH/.tls.XXXXXX")
  cat > "$tmp/leaf.cnf" <<CNF
[req]
distinguished_name = dn
prompt = no
[dn]
CN = $NAME
[v3_leaf]
basicConstraints = critical,CA:FALSE
keyUsage = critical,digitalSignature,keyEncipherment
extendedKeyUsage = serverAuth
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid
subjectAltName = DNS:$NAME,IP:$ADDR
CNF
  openssl ecparam -name prime256v1 -genkey -noout -out "$tmp/dashboard.key"
  openssl req -new -sha256 -key "$tmp/dashboard.key" -config "$tmp/leaf.cnf" -out "$tmp/dashboard.csr"
  openssl x509 -req -sha256 -in "$tmp/dashboard.csr" -CA "$CA_DIR/root.crt" -CAkey "$CA_DIR/root.key" \
    -set_serial "0x$(openssl rand -hex 16)" -days "$LEAF_DAYS" -extfile "$tmp/leaf.cnf" -extensions v3_leaf -out "$tmp/dashboard.crt"
  openssl verify -CAfile "$CA_DIR/root.crt" -purpose sslserver "$tmp/dashboard.crt" >/dev/null
  chmod 600 "$tmp/dashboard.key"; chmod 644 "$tmp/dashboard.crt"; rm -f "$tmp/dashboard.csr"
  if [ -d "$TLS_DIR" ]; then mv "$TLS_DIR" "$MH/tls.replaced-$(date +%Y%m%d-%H%M%S)"; fi
  mv "$tmp" "$TLS_DIR"
}

env_text() {
  printf '%s\n' "# Conuco phone app access, saved by dashboard/mobile/phone-setup.sh $(date -u +%Y-%m-%dT%H:%M:%SZ)." \
    "# Read by the dashboard at start (prod only). Only these keys are allowed; undo moves this file aside." \
    "CONUCO_DASHBOARD_MOBILE_ADDR=$ADDR" \
    "CONUCO_DASHBOARD_MOBILE_HOSTS=$NAME,$ADDR" \
    "CONUCO_DASHBOARD_MOBILE_CLIENTS=100.64.0.0/10" \
    "CONUCO_DASHBOARD_MOBILE_TLS_CERT=$TLS_DIR/dashboard.crt" \
    "CONUCO_DASHBOARD_MOBILE_TLS_KEY=$TLS_DIR/dashboard.key" \
    "CONUCO_DASHBOARD_MOBILE_CA=$CA_DIR/root.crt" \
    "CONUCO_DASHBOARD_MOBILE_ENROL=1"
}

write_state() {   # write_state ON [SMOKE_JSON]: the record the Settings > Phone app widget reads
  local on="$1" smoke="${2:-}"
  "$PY" -I - "$STATE" "$on" "${ADDR:-}" "${NAME:-}" "$PORT" "$ENROL_PORT" "${FP:-}" "$smoke" <<'PY'
import json, os, sys, datetime, tempfile
path, on, addr, name, port, enrol, fp, smoke = sys.argv[1:9]
try:
    old = json.load(open(path))
    if not isinstance(old, dict):
        old = {}
except Exception:
    old = {}
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
st = dict(old)
if on in ("1", "0"):
    st.update({"on": on == "1", "applied_at": now})
    if on == "1":
        st.update({"addr": addr, "names": [name, addr], "port": int(port), "enrol_port": int(enrol), "ca_fingerprint": fp})
if smoke:
    st["smoke"] = json.loads(smoke)
fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".state.")
with os.fdopen(fd, "w") as f:
    json.dump(st, f, indent=1)
os.chmod(tmp, 0o644)
os.replace(tmp, path)
PY
}

# ---------- modes ----------
if [ "$MODE" = status ]; then
  if [ -f "$ENV_FILE" ]; then say "Phone view: ON (settings $ENV_FILE)"; grep -E '^CONUCO_DASHBOARD_MOBILE_(ADDR|HOSTS)=' "$ENV_FILE" | sed 's/^/  /'
  else say "Phone view: OFF (no $ENV_FILE)"; fi
  [ -f "$CA_DIR/root.crt" ] && say "CA: $(openssl x509 -in "$CA_DIR/root.crt" -noout -subject -enddate | tr '\n' ' ')" && say "CA fingerprint (SHA-256): $(fingerprint "$CA_DIR/root.crt")"
  [ -f "$TLS_DIR/dashboard.crt" ] && say "Dashboard certificate: $(openssl x509 -in "$TLS_DIR/dashboard.crt" -noout -enddate)"
  [ -f "$STATE" ] && say "Last smoke: $("$PY" -I -c 'import json,sys;s=json.load(open(sys.argv[1])).get("smoke") or {};print("%s/%s at %s" % (s.get("passed"),s.get("total"),s.get("at")) if s else "never run")' "$STATE")"
  exit 0
fi

if [ "$MODE" = undo ]; then
  TS_=$(date +%Y%m%d-%H%M%S)
  say "== Conuco phone app access: undo"
  if [ -f "$ENV_FILE" ]; then mv "$ENV_FILE" "$ENV_FILE.off-$TS_"; say "  phone settings moved to $ENV_FILE.off-$TS_"; else say "  phone settings already off"; fi
  if [ "$REMOVE_CA" = 1 ] && [ -d "$CA_DIR" ]; then
    mkdir -p "$MH/removed-$TS_"; mv "$CA_DIR" "$MH/removed-$TS_/ca"; [ ! -d "$TLS_DIR" ] || mv "$TLS_DIR" "$MH/removed-$TS_/tls"
    say "  CA and certificate moved to $MH/removed-$TS_ (delete that folder yourself when sure). Phones must remove the"
    say "  Conuco profile/certificate; a new apply makes a new CA and every phone enrols again."
  else say "  CA kept in $CA_DIR (enrolled phones keep working if you turn it on again)"; fi
  [ -d "$MH" ] && write_state 0 ""
  say "Next: restart the dashboard (double-click Install-Dashboard.command) so the phone view stops listening."
  exit 0
fi

discover

if [ "$MODE" = smoke ]; then
  [ -f "$CA_DIR/root.crt" ] || { say "REFUSED: no CA yet; run apply first"; exit 3; }
  PASS=0; TOTAL=3; W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
  add() {   # add NAME true|false DETAIL: print it and keep it for the state record (one tab-separated line each)
    printf '%s\t%s\t%s\n' "$1" "$2" "$(printf '%s' "$3" | tr -d '\000-\037' | head -c 300)" >> "$W/results.tsv"
    [ "$2" = true ] && PASS=$((PASS+1))
    say "  $( [ "$2" = true ] && echo PASS || echo FAIL ) $1: $3"
  }
  cc() { curl -sS --noproxy '*' --max-time 10 --cacert "$CA_DIR/root.crt" --resolve "$NAME:$PORT:$ADDR" "$@"; }
  say "== Conuco phone app access: smoke tests against https://$NAME:$PORT/"
  # 1. Certificate trusted: the chain verifies for TLS servers and a live TLS connection to the phone name verifies with
  #    the instance CA only (no -k, no system store), as a phone with the profile trusted does.
  d1=""; ok1=true
  openssl verify -CAfile "$CA_DIR/root.crt" -purpose sslserver "$TLS_DIR/dashboard.crt" >/dev/null 2>&1 || { ok1=false; d1="chain does not verify; "; }
  code=$(cc -o "$W/h" -w '%{http_code}' "https://$NAME:$PORT/healthz" 2>"$W/e" || true)
  if [ "$code" = 200 ] && grep -q '"ok": true' "$W/h"; then d1="${d1}TLS to $NAME verified with the instance CA, healthz 200"; else ok1=false; d1="${d1}TLS or healthz failed (HTTP $code) $(head -c 160 "$W/e")"; fi
  add "certificate trusted" $ok1 "$d1"
  # 2. App installs: the page links the manifest; the manifest is standalone with 192 and 512 PNG icons that load;
  #    the service worker loads as JavaScript from the site root; all over the trusted HTTPS above.
  ok2=true; d2=""
  cc -o "$W/i" "https://$NAME:$PORT/" 2>/dev/null && grep -q 'rel="manifest" href="/manifest.webmanifest"' "$W/i" || { ok2=false; d2="page has no manifest link; "; }
  mt=$(cc -o "$W/m" -w '%{content_type}' "https://$NAME:$PORT/manifest.webmanifest" 2>/dev/null || true)
  icons=$("$PY" -I -c 'import json,sys
m=json.load(open(sys.argv[1]))
assert m.get("display")=="standalone" and m.get("start_url","/").startswith(m.get("scope","/"))
print(" ".join(i["src"]+"="+i["sizes"] for i in m["icons"]))' "$W/m" 2>/dev/null || true)
  case "$mt" in application/manifest+json*) ;; *) ok2=false; d2="${d2}manifest type $mt; ";; esac
  [ -n "$icons" ] || { ok2=false; d2="${d2}manifest not standalone or unreadable; "; }
  seen=""
  for ic in $icons; do
    src="${ic%%=*}"; sz="${ic#*=}"
    cc -o "$W/png" "https://$NAME:$PORT$src" 2>/dev/null || { ok2=false; d2="${d2}icon $src did not load; "; continue; }
    got=$("$PY" -I -c 'import sys;b=open(sys.argv[1],"rb").read(24);print("%dx%d"%(int.from_bytes(b[16:20],"big"),int.from_bytes(b[20:24],"big")) if b[:8]==b"\x89PNG\r\n\x1a\n" else "not-png")' "$W/png")
    [ "$got" = "$sz" ] || { ok2=false; d2="${d2}icon $src is $got not $sz; "; }
    seen="$seen $sz"
  done
  case "$seen" in *192x192*) ;; *) ok2=false; d2="${d2}no 192 icon; ";; esac
  case "$seen" in *512x512*) ;; *) ok2=false; d2="${d2}no 512 icon; ";; esac
  st=$(cc -o "$W/sw" -w '%{http_code} %{content_type}' "https://$NAME:$PORT/sw.js" 2>/dev/null || true)
  case "$st" in "200 text/javascript"*|"200 application/javascript"*) grep -q 'addEventListener("fetch"' "$W/sw" || { ok2=false; d2="${d2}service worker has no fetch handler; "; };;
    *) ok2=false; d2="${d2}service worker: $st; ";; esac
  [ "$ok2" = true ] && d2="manifest standalone, icons$seen load as PNG, service worker served from / over trusted HTTPS"
  add "app installs" $ok2 "$d2"
  # 3. Loads over Headscale only: the data feed answers on the tailnet address; the same port is closed on loopback and
  #    on every home-network address of this machine; the enrolment page answers on the tailnet address only.
  ok3=true; d3=""
  code=$(cc -o "$W/d" -w '%{http_code}' "https://$NAME:$PORT/api/data/freeze" 2>/dev/null || true)
  [ "$code" = 200 ] && grep -q '"ok": true' "$W/d" && d3="dashboard data over the tailnet: 200; " || { ok3=false; d3="dashboard data over the tailnet: HTTP $code; "; }
  # All three phone ports (view, enrolment, Grafana) must be closed off the tailnet (Gemini review r1, M-07).
  for other in 127.0.0.1 $(lan_addresses); do
    open_ports=""
    for p in $PORT $ENROL_PORT $GRAFANA_PORT; do
      if "$PY" -I -c 'import socket,sys
try: socket.create_connection((sys.argv[1], int(sys.argv[2])), timeout=3).close()
except OSError: sys.exit(1)' "$other" "$p"; then open_ports="$open_ports $p"; fi
    done
    if [ -n "$open_ports" ]; then ok3=false; d3="${d3}port(s)$open_ports ALSO open on $other; "
    else d3="${d3}closed on $other; "; fi
  done
  ecode=$(curl -sS --noproxy "*" --max-time 6 -o "$W/en" -w '%{http_code}' -H "Host: $NAME" "http://$ADDR:$ENROL_PORT/" 2>/dev/null || true)
  FP=$(fingerprint "$CA_DIR/root.crt")
  if [ "$ecode" = 200 ] && grep -q "$FP" "$W/en"; then d3="${d3}enrolment page on the tailnet shows the CA fingerprint"; else ok3=false; d3="${d3}enrolment page: HTTP $ecode"; fi
  add "loads over Headscale only" $ok3 "$d3"
  SMOKE_JSON=$("$PY" -I -c 'import json,sys,datetime
rows=[l.rstrip("\n").split("\t",2) for l in open(sys.argv[1], encoding="utf-8", errors="replace") if l.strip()]
print(json.dumps({"at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "passed": int(sys.argv[2]),
  "total": int(sys.argv[3]), "results": [{"test": r[0], "ok": r[1] == "true", "detail": r[2] if len(r) > 2 else ""} for r in rows]}))' "$W/results.tsv" "$PASS" "$TOTAL")
  rm -rf "$W"
  write_state "" "$SMOKE_JSON"
  say "SMOKE $PASS/$TOTAL passed"
  [ "$PASS" = "$TOTAL" ] || exit 5
  exit 0
fi

# plan / apply
say "== Conuco phone app access: $( [ "$DRY" = 1 ] && echo 'plan (dry run: nothing is changed)' || echo apply )"
say "  tailnet address $ADDR, phone name $NAME, MagicDNS domain $DOMAIN"
say "  $CONTROL_NOTE"
command -v openssl >/dev/null || { say "REFUSED: openssl not found"; exit 3; }
command -v curl >/dev/null || { say "REFUSED: curl not found"; exit 3; }
if command -v lsof >/dev/null 2>&1; then
  for p in $PORT $ENROL_PORT $GRAFANA_PORT; do
    who=$( { lsof -nP -iTCP:$p -sTCP:LISTEN 2>/dev/null || true; } | awk 'NR>1{print $1}' | sort -u | tr '\n' ' ')
    case "$who" in ""|*[Pp]ython*) ;; *) say "REFUSED: port $p is already used by $who"; exit 3;; esac
  done
fi
[ "$DRY" = 1 ] || { mkdir -p "$MH"; chmod 700 "$MH"; }
if [ -d "$MH" ] && ca_ok; then say "  CA: keep $CA_DIR (valid, constrained to $DOMAIN and 100.64.0.0/10)"
else
  step "make the instance's private root CA in $CA_DIR (ECDSA P-256, $CA_DAYS days, only for *.$DOMAIN and 100.64.0.0/10)"
  [ "$DRY" = 1 ] || make_ca
fi
if [ "$DRY" = 0 ] || [ -f "$CA_DIR/root.crt" ]; then
  if [ "$DRY" = 0 ] && leaf_ok; then say "  dashboard certificate: keep $TLS_DIR/dashboard.crt (valid for $NAME and $ADDR)"
  elif [ "$DRY" = 1 ] && leaf_ok 2>/dev/null; then say "  dashboard certificate: keep (valid for $NAME and $ADDR)"
  else step "issue the dashboard certificate for $NAME and $ADDR ($LEAF_DAYS days) in $TLS_DIR"; [ "$DRY" = 1 ] || make_leaf; fi
else step "issue the dashboard certificate for $NAME and $ADDR ($LEAF_DAYS days) in $TLS_DIR"; fi
NEW_ENV=$(env_text | grep -v '^#')
OLD_ENV=$([ -f "$ENV_FILE" ] && grep -v '^#' "$ENV_FILE" || true)
if [ "$NEW_ENV" = "$OLD_ENV" ]; then say "  phone settings: unchanged ($ENV_FILE)"
else
  step "save the phone settings to $ENV_FILE (the dashboard reads them at start)"
  [ "$DRY" = 1 ] && printf '%s\n' "$NEW_ENV" | sed 's/^/      /'
  if [ "$DRY" = 0 ]; then t=$(mktemp "$MH/.env.XXXXXX"); env_text > "$t"; chmod 600 "$t"; mv "$t" "$ENV_FILE"; fi
fi
if [ "$DRY" = 1 ]; then
  say "  [dry run] would record the state for Settings > Phone app in $STATE"
  say "Nothing was changed. Run: bash dashboard/mobile/phone-setup.sh apply"
  exit 0
fi
FP=$(fingerprint "$CA_DIR/root.crt")
write_state 1 ""
say "APPLIED. CA fingerprint (SHA-256), compare it on the phone:"
say "  $FP"
say "Next: restart the dashboard (Install-Dashboard.command), then: bash dashboard/mobile/phone-setup.sh smoke"
say "Phones: open http://$NAME:$ENROL_PORT/ on the phone (VPN app connected) and follow dashboard/mobile/ENROL.md"
