#!/usr/bin/env bash
# One-liner install for the hermes-android plugin into Hermes Agent.
#
# Preferred on Hermes Agent 1.0+ (PM installs python_dependencies automatically):
#   hermes plugins install https://github.com/lEWFkRAD/hermes-android --subdir hermes-android-plugin --enable
#
# Usage:
#   curl -sSL https://raw.githubusercontent.com/lEWFkRAD/hermes-android/main/install.sh | bash
#
set -euo pipefail

REPO_URL="${HERMES_ANDROID_REPO:-https://github.com/lEWFkRAD/hermes-android}"
HERMES_HOME_DIR="${HERMES_HOME:-$HOME/.hermes}"
PLUGIN_DIR="$HERMES_HOME_DIR/plugins/hermes-android"

echo "Installing hermes-android plugin..."

if command -v hermes >/dev/null 2>&1; then
    hermes plugins install "$REPO_URL" --subdir hermes-android-plugin --enable
    echo "✓ hermes-android plugin installed and enabled via Hermes PM."
    echo "  Restart hermes-gateway, then run /plugins to verify."
    exit 0
fi

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

# Clone just the plugin directory (shallow, single-branch)
git clone --depth 1 --single-branch "${REPO_URL}.git" "$TMP_DIR" 2>/dev/null

# Copy plugin into place
mkdir -p "$HERMES_HOME_DIR/plugins"
rm -rf "$PLUGIN_DIR"
cp -r "$TMP_DIR/hermes-android-plugin" "$PLUGIN_DIR"

echo "✓ hermes-android plugin copied to $PLUGIN_DIR"
echo "  Run 'hermes plugins enable hermes-android' (Hermes PM installs declared Python dependencies automatically)."
echo "  Then restart hermes-gateway and run /plugins to verify."
