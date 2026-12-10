# Phone app access: enrolment guide

Conuco dashboard 1.41.0. This guide puts the dashboard on a phone or tablet as an app, over the instance's own
private network (Headscale). There is no App Store or Play Store step.

## How it works

- Every Conuco instance is isolated: its own Headscale, its own private certificate authority (CA) and its own
  dashboard. Instances never talk to each other; only the brain repo is shared.
- The phone joins the instance's Headscale with the Tailscale app. That is what puts it in the trust group: the
  dashboard's phone view answers only on the instance's tailnet address and only to tailnet devices.
- On first visit the phone loads the instance's root certificate from the enrolment page (plain HTTP inside the
  encrypted tailnet), and you compare its fingerprint with the one the installer printed on the machine.
- The CA can only vouch for this instance's tailnet names and the tailnet address range (name constraints), so
  trusting it on a phone does not let it vouch for any other website.
- Without a phone account the phone view is read-only (plus the Upscaler, 1.41.1). With one (section 7, 1.42.0) it
  is the full dashboard behind a sign-in: approvals, settings, the console and every other change.
- The app keeps only its shell (page, styles, icons) on the phone, never dashboard data. The risk of a lost device
  sits with the owner who enrolled it: remove a lost phone from Headscale (step 6).

## Before you start (owner, once per instance)

1. The phone access step has run on the machine: `bash dashboard/mobile/phone-setup.sh apply`, then the dashboard was
   restarted, then `bash dashboard/mobile/phone-setup.sh smoke` showed `SMOKE 3/3 passed`.
2. Note the CA fingerprint it printed (also under Settings > Phone app, and `phone-setup.sh status`).
3. Access rules: the phone's Headscale user must be allowed to reach the machine on ports 8773 (dashboard),
   8778 (enrolment page) and 8779 (charts). A user whose rules already allow every port needs nothing new. For
   anyone else, add a rule like this to the Headscale policy and reload it:
   `{"action": "accept", "src": ["<user>@"], "dst": ["<machine tag or address>:8773,8778,8779"]}`

## 1. Put the phone on the instance's Headscale

iPhone or iPad:
1. Install the Tailscale app from the App Store (the VPN client; Conuco itself never comes from a store).
2. Open the iOS Settings app, scroll to the apps list, tap **Tailscale**, and enter your Headscale URL under
   **Alternate Coordination Server URL**.
3. Close Tailscale from the app switcher, open it again and tap **Log in**.
4. A Headscale page opens with a `headscale nodes register ...` command. The owner runs that command on the
   Headscale server with the right user. Never send the key through a bot or a chat.
5. Back on the phone, Tailscale shows **Connected**.

Android:
1. Install the Tailscale app from Google Play.
2. Open it, open the menu (three dots, top right) > **Accounts** > menu > **Use an alternate server**, enter your
   Headscale URL.
3. Log in; the owner runs the `headscale nodes register ...` command shown, as above.
4. Tailscale shows **Connected**.

## 2. Load the certificate

With Tailscale connected, open `http://<machine name>:8778/` in Safari (iPhone/iPad) or Chrome (Android). The
machine name is the one under Settings > Phone app, for example `mini.<your tailnet domain>`. Check that the
fingerprint on the page matches the one the installer printed. If it does not match, stop.

iPhone or iPad:
1. Tap **Download the profile**, then **Allow**, then **Close**.
2. Settings > **Profile Downloaded** > **Install**, enter the passcode, Install again. The profile shows "Not
   Verified": it is your own CA, not one from a public company.
3. Settings > General > About > **Certificate Trust Settings**: turn on full trust for **Conuco private CA**.

Android:
1. Tap **Download the certificate** (conuco-ca.crt lands in Downloads).
2. Settings > Security and privacy > More security settings > Encryption and credentials > **Install a certificate**
   > **CA certificate** > Install anyway, then pick conuco-ca.crt. (Menu names differ a little between makers;
   search Settings for "CA certificate".)

## 3. Open the dashboard

Tap **Open Conuco** on the enrolment page, or open `https://<machine name>:8773/`. It must open with no warning.
A warning means step 2 is not finished (on iPhone usually the Certificate Trust Settings switch).

## 4. Add it to the home screen

- iPhone or iPad (Safari): Share > **Add to Home Screen** > Add.
- Android (Chrome): menu (three dots) > **Install app** (or **Add to Home screen**).

The Conuco tree icon appears. It opens full screen, like an app. When the private network is down it shows a short
"not reachable" page; connect Tailscale and pull down to retry.

## 5. Check list

- [ ] Tailscale shows Connected to the instance's Headscale
- [ ] Fingerprint on the enrolment page matches the installer's
- [ ] iPhone/iPad: profile installed AND full trust turned on; Android: CA certificate installed
- [ ] `https://<machine name>:8773/` opens with no warning
- [ ] Added to the home screen; opens full screen
- [ ] With Tailscale off, the app does not reach the dashboard (it is private-network only)

## 6. Lost phone, or turning it off

- Lost or retired phone: on the Headscale server, `headscale nodes list`, then `headscale nodes delete -i <id>`. The
  phone then cannot reach the dashboard, and the app holds no dashboard data.
- Remove trust on a phone: iPhone/iPad Settings > General > VPN and Device Management > Conuco dashboard certificate
  > Remove Profile. Android: Settings > Encryption and credentials > Trusted credentials > User > remove it.
- Turn phone access off for the instance: `bash dashboard/mobile/phone-setup.sh undo`, then restart the dashboard.
  The CA is kept so enrolled phones work again if you turn it back on. `undo --remove-ca` moves the CA aside too;
  every phone must then enrol again.

## 7. Full dashboard on the phone and other devices (1.42.0)

The phone view becomes the whole dashboard, with every change, once a phone sign-in account exists. A MacBook or any
other device on the tailnet uses the same address and the same sign-in. Run these on the machine itself (the
password is typed at the prompt, never on the command line):

```
cd dashboard && /usr/bin/python3 server.py --phone-account add <name> --dry-run   # says what would change
cd dashboard && /usr/bin/python3 server.py --phone-account add <name>             # asks for the password twice
```

- Sign in at `https://<machine name>:8773/` with that name. A session lasts 12 hours at most and ends after 2 idle
  hours; a dashboard restart signs everyone out. Five wrong passwords lock a name for 15 minutes.
- `--phone-account list` shows the accounts and the mode; `--phone-account password <name>` changes a password.
- `--phone-account off` moves the account file aside: the phone view is read-only plus the Upscaler again at once.
- The account file is owner-only (0600) in the phone settings folder; a file others can read never turns full mode on.

