#!/usr/bin/env bash
# Run as root by `install.sh fingerprint`: sudo takes a finger on the reader before the password, but only in a
# terminal and with the lid open (finger-gate). The password always works: a missed finger falls through after 5 s.
set -euo pipefail
SUDO=${PAM_SUDO:-/etc/pam.d/sudo}
GATE=${FINGER_GATE:-/usr/local/lib/otium/finger-gate}
# Reason: Arch finds bare module names; NixOS (the VM test) needs the store path
FPRINTD=${PAM_FPRINTD:-pam_fprintd.so}

install -D -m 755 "$(dirname "$0")/finger-gate" "$GATE"
grep -q pam_fprintd "$SUDO" && exit 0
# Reason: a backup inside pam.d would itself be read as a PAM service
cp -n "$SUDO" "$(dirname "$GATE")/sudo.pre-otium"
rules="# A finger instead of the password (dotfiles fingerprint/), only in a terminal and with the lid open
auth		[success=ignore default=1]	pam_exec.so quiet $GATE
auth		sufficient	$FPRINTD max-tries=1 timeout=5"
new=$(mktemp "$SUDO.XXXXXX")
if [[ $(head -n 1 "$SUDO") == "#%PAM-1.0" ]]; then
  { head -n 1 "$SUDO"; echo "$rules"; tail -n +2 "$SUDO"; } > "$new"
else
  { echo "$rules"; cat "$SUDO"; } > "$new"
fi
chmod 644 "$new"
mv "$new" "$SUDO"
