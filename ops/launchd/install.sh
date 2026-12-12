#!/bin/zsh
# Install the iexf jobs as launchd agents on the Mac mini. UNTESTED: written for the
# day the job runner moves from GitHub Actions (docs/KNOWN-GAPS.md).
# Usage: ops/launchd/install.sh            (run from the repository root)
set -euo pipefail
home="$(pwd)"
[[ -f "$home/pyproject.toml" && -f "$home/.env" ]] || { echo "run from the repository root, with a .env file"; exit 1; }
[[ "$(readlink /etc/localtime)" == *Asia/Kolkata ]] || echo "WARNING: system time zone is not Asia/Kolkata; the schedules assume IST"
mkdir -p "$home/var" "$HOME/Library/LaunchAgents"
for plist in "$home"/ops/launchd/*.plist; do
  target="$HOME/Library/LaunchAgents/$(basename "$plist")"
  sed "s|__IEXF_HOME__|$home|g" "$plist" > "$target"
  launchctl bootout "gui/$(id -u)" "$target" 2>/dev/null || true
  launchctl bootstrap "gui/$(id -u)" "$target"
  echo "installed $(basename "$plist")"
done
echo "Disable the GitHub Actions schedules before relying on these, or both runners will issue."
