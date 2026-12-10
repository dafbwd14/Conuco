# mobile/: phone app access (optional installer step)

Dashboard 1.41.0. Off unless the owner runs this step. Picked at deployment; changed any time with the same script.
Status is under Settings > Phone app.

| Command | What it does |
|---|---|
| `bash dashboard/mobile/phone-setup.sh` (or `plan`) | Dry run: discovers the tailnet address, name and control server and prints every step. Changes nothing. |
| `bash dashboard/mobile/phone-setup.sh apply` | Makes or reuses the instance CA (`~/.conuco/mobile/ca`), issues or reuses the dashboard certificate (`~/.conuco/mobile/tls`), saves `~/.conuco/mobile/dashboard-mobile.env`. Safe to re-run: keeps what is still valid, renews the certificate when under 30 days are left. |
| restart the dashboard | The dashboard reads the settings at start (prod only). On the owner's home server: Install-Dashboard.command. |
| `bash dashboard/mobile/phone-setup.sh smoke` | The 3 smoke tests: certificate trusted, app installs, loads over Headscale only. Result shows under Settings > Phone app. |
| `bash dashboard/mobile/phone-setup.sh status` | What is set up now, the fingerprint and the last smoke result. |
| `bash dashboard/mobile/phone-setup.sh undo [--remove-ca]` | Turns the phone view off (settings moved aside, not deleted). The CA is kept unless `--remove-ca` (moved aside, not deleted). Restart the dashboard after. |

Ports on the tailnet address only: 8773 dashboard (HTTPS, read-only), 8778 enrolment page (HTTP, certificate only),
8779 chart pass-through (HTTPS). Phone guide: [ENROL.md](ENROL.md).

Rules the code enforces: the dashboard refuses to start the phone view on a non-tailnet address or with a client range
outside 100.64.0.0/10; the setup step refuses a VPN client signed in to Tailscale's own service instead of the
instance's Headscale; the CA is ECDSA P-256, 5 years, name-constrained to the instance's MagicDNS domain and
100.64.0.0/10; the dashboard certificate lasts 397 days; keys are mode 600 in a mode 700 folder.
