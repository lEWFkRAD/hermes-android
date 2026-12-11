---
summary: "Full install: hermes-agent plugin + bridge APK + Python dev setup."
read_when:
  - "Installing from scratch"
  - "Debugging a failed install"
  - "Setting up local Python development"
---

# Install

## Plugin (Hermes Agent 1.0+)

Recommended (Hermes PM installs the plugin's declared `python_dependencies` automatically into the managed environment — no manual `pip install` required):

```bash
hermes plugins install https://github.com/lEWFkRAD/hermes-android --subdir hermes-android-plugin --enable
```

Helper script (`install.sh`, delegates to `hermes plugins install` when `hermes` is on `PATH`):

```bash
curl -sSL https://raw.githubusercontent.com/lEWFkRAD/hermes-android/main/install.sh | bash
```

Then restart `hermes-gateway` and run `/plugins` (or `hermes plugins list`) to verify — should show `✓ hermes-android v0.5.2 (50 tools)`.

Manual alternative (then run `hermes plugins enable hermes-android` so Hermes PM provisions declared dependencies):
```bash
mkdir -p "${HERMES_HOME:-$HOME/.hermes}/plugins"
cp -r hermes-android-plugin "${HERMES_HOME:-$HOME/.hermes}/plugins/hermes-android"
hermes plugins enable hermes-android
```

## Bridge APK

**Option A — prebuilt:** download `hermes-android-<version>.apk` from the [Latest Build release](https://github.com/lEWFkRAD/hermes-android/releases/tag/latest-build); install on-device or `adb install hermes-android-*.apk`.

**Option B — build from source:**
```bash
cd hermes-android-bridge
./gradlew assembleDebug
adb install app/build/outputs/apk/debug/hermes-android-*.apk
```

It is an unsigned **debug** build (not on Play Store / F-Droid yet).

## Grant permissions on the phone

Full mapping of permission → tools is in the README "Permissions" table. Checklist (Settings paths vary by OEM):

1. Open Hermes Bridge → **Enable Accessibility Service** → toggle Hermes Bridge ON (required by all tools)
2. **Enable Status Overlay** → grant
3. **Grant Screen Recording** → approve the system dialog (`android_screen_record`)
4. Settings > Apps > Hermes Bridge > Permissions: **Location**, **Contacts**, **SMS**, **Phone**
5. Settings > Apps > Special app access > Notification access → enable Hermes Bridge (`android_notifications`/`android_events`)
6. USB peripherals: connect through USB-C OTG, tap **Authorize USB Device**, and approve Android's per-device prompt (`android_usb_*`)

Missing grants show up as per-tool failures — see [troubleshooting.md](troubleshooting.md) "Permissions" for the failed-tool → missing-grant mapping.

## Android Automotive (AAOS) head units

Sideload the same APK via `adb install` (USB to the head unit, or `adb connect <ip>:5555`). Grant Accessibility + overlay; skip phone-only perms. For network: `adb forward tcp:8766 tcp:8766` then enter `http://localhost:8766`, or use the relay's `http://<ip>:8766` on the same WiFi. SMS/calls/contacts return errors gracefully.

## Persistent relay (systemd)

`contrib/` ships a standalone relay daemon + unit file so the relay survives gateway restarts:

```bash
sudo mkdir -p /opt/hermes-android
sudo cp -r contrib tools /opt/hermes-android/          # unit hardcodes /opt/hermes-android paths
# ANDROID_BRIDGE_TOKEN (pairing code) + optional ANDROID_RELAY_PORT (default 8766) in ~/.hermes/.env
sudo cp contrib/hermes-android-relay.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now hermes-android-relay
```

Verify: `systemctl status hermes-android-relay` and `journalctl -u hermes-android-relay -n 20`. The daemon exits at startup if `ANDROID_BRIDGE_TOKEN` is unset.

## Python dev setup

```bash
pip install -e ".[dev]"
python -m pytest tests/
```

Requires Python >=3.11. See [configuration.md](configuration.md) for env vars.
