#!/usr/bin/env bash
# Schedule run-daily.sh as a systemd user timer. Safe to rerun.
#   install-timer.sh            install or refresh, enable, start
#   install-timer.sh --remove   stop and remove the units
# The timer fires a few times a day; run-daily.sh reviews each finished day once, so
# the extra firings only retry a day the quota gate skipped or the machine missed.
# Env: RETRO_ON_CALENDAR (default "*-*-* 01,07,13,19:15:00 UTC"), RETRO_CONFIG.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
UNIT_DIR="$HOME/.config/systemd/user"
NAME=retrospective
if [ "${1:-}" = --remove ]; then
  systemctl --user disable --now "$NAME.timer" 2>/dev/null || true
  rm -f "$UNIT_DIR/$NAME.service" "$UNIT_DIR/$NAME.timer"; systemctl --user daemon-reload; exit 0
fi
mkdir -p "$UNIT_DIR"
cat > "$UNIT_DIR/$NAME.service" <<UNIT
[Unit]
Description=Daily retrospective of agent sessions (one report per finished UTC day)

[Service]
Type=oneshot
Environment=PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin
Environment=RETRO_CONFIG=${RETRO_CONFIG:-$HOME/.config/retrospective/config.sh}
ExecStart=$HERE/run-daily.sh
Nice=10
UNIT
cat > "$UNIT_DIR/$NAME.timer" <<UNIT
[Unit]
Description=Run the daily retrospective

[Timer]
OnCalendar=${RETRO_ON_CALENDAR:-*-*-* 01,07,13,19:15:00 UTC}
Persistent=true
RandomizedDelaySec=300

[Install]
WantedBy=timers.target
UNIT
systemctl --user daemon-reload
systemctl --user enable --now "$NAME.timer"
systemctl --user list-timers "$NAME.timer" --no-pager
