#!/bin/bash

# Configuration
BACKUP_DIR="/var/backups/infrastructure"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
TARGET_SERVERS=("192.168.56.10" "192.168.56.11" "192.168.56.12" "192.168.56.13" "192.168.56.15")

mkdir -p "$BACKUP_DIR"

echo "------------ Starting Weekly Backup Sequence ($TIMESTAMP) ------------"

SSH_OPTIONS="-i /home/devops/.ssh/id_ed25519 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null"

for SERVER in "${TARGET_SERVERS[@]}"; do
    echo "Processing target: $SERVER..."
    
    # Create an archive directly over SSH and save it locally
    ssh $SSH_OPTIONS devops@"$SERVER" \
      "sudo tar -czf - /home/devops /etc 2>/dev/null" \
      > "$BACKUP_DIR/${SERVER}_backup_${TIMESTAMP}.tar.gz"
      
    if [ $? -eq 0 ]; then
        echo "✓ Successfully backed up data from $SERVER"
    else
        echo "✗ Failed to back up $SERVER"
    fi
done

echo "------------ Backup Sequence Complete ------------"
