#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<EOF
Usage: $0 <archive-path> <target-ip> [--dry-run]

Copies <archive-path> from the current machine (backup01) to the target VM
and extracts it on the target (using sudo). The script expects the target
to be reachable as the `devops` user and that `devops` has passwordless sudo
for tar extraction (as configured in this project).

Examples:
  $0 /var/backups/infrastructure/20260527_backup.tar.gz 192.168.56.13
  $0 /var/backups/infrastructure/20260527_backup.tar.gz 192.168.56.13 --dry-run
EOF
}

if [ "$#" -lt 2 ]; then
  usage
  exit 2
fi

ARCHIVE="$1"
TARGET="$2"
DRY_RUN=false
if [ "${3:-}" = "--dry-run" ]; then
  DRY_RUN=true
fi

if [ ! -f "$ARCHIVE" ]; then
  echo "Error: archive not found: $ARCHIVE"
  exit 3
fi

BASE=$(basename "$ARCHIVE")

SSH_OPTIONS="-i /home/devops/.ssh/id_ed25519 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null"

echo "Copying $ARCHIVE -> devops@${TARGET}:/tmp/$BASE"
scp $SSH_OPTIONS "$ARCHIVE" "devops@${TARGET}:/tmp/$BASE"

echo "Listing archive contents (first 50 lines) on target"
ssh $SSH_OPTIONS devops@"${TARGET}" "tar -tzf /tmp/$BASE | sed -n '1,50p'" || true

if [ "$DRY_RUN" = true ]; then
  echo "Dry-run enabled; skipping extract. To perform the restore, re-run without --dry-run."
  exit 0
fi

echo "Extracting archive on ${TARGET} (requires sudo)"
ssh $SSH_OPTIONS devops@"${TARGET}" "sudo -n tar -xzf /tmp/$BASE -C / && rm -f /tmp/$BASE"

if [ $? -eq 0 ]; then
  echo "Restore completed successfully to ${TARGET}"
  exit 0
else
  echo "Restore failed on ${TARGET}" >&2
  exit 4
fi
