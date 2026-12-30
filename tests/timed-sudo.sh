#!/usr/bin/env bash
# For tests/fingerprint.nix. usage: timed-sudo TAG PASSWORD [--no-tty]
# Runs `sudo true` in a terminal of its own and types PASSWORD at each password prompt, like a person; with
# --no-tty, pipes PASSWORD into `sudo -S` with no terminal at all. Writes what sudo said to /tmp/TAG.out, then
# "<exit code> <milliseconds>" to /tmp/TAG.rc
sudo -K
out=/tmp/$1.out
start=$(date +%s%N)
if [[ $3 == --no-tty ]]; then
  # shellcheck disable=SC2024 # Reason: the file is meant to be written as the caller, not as root
  echo "$2" | sudo -S true > "$out" 2>&1
  rc=$?
else
  keys=$(mktemp -u)
  mkfifo "$keys"
  script -qec "sudo true" /dev/null < "$keys" > "$out" 2>&1 &
  pid=$!
  exec 3> "$keys"
  # Reason: sudo throws away whatever was typed before its prompt (tgetpass flushes as it turns echo off),
  # so each prompt gets the password only once it shows
  answered=0
  while kill -0 "$pid" 2> /dev/null; do
    asked=$(grep -c "password for" "$out")
    if ((asked > answered)); then
      echo "$2" >&3
      answered=$asked
    fi
    sleep 0.1
  done
  wait "$pid"
  rc=$?
  exec 3>&-
  rm -f "$keys"
fi
echo "$rc $((($(date +%s%N) - start) / 1000000))" > "/tmp/$1.part"
mv "/tmp/$1.part" "/tmp/$1.rc"
