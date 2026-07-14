#!/bin/bash
if [ -z "$1" ]; then
    echo "Usage: $0 <tag>"
    echo "Example: $0 15"
    exit 1
fi

TAG=$1
echo "Triggering Jenkins Rollback for Tag: $TAG"

# Assuming Jenkins is accessible locally and configured to accept builds via this URL
curl -X POST "http://192.168.56.15:8080/job/infrastructure-pipeline/buildWithParameters?token=secret_token&ROLLBACK_TAG=$TAG"

echo ""
echo "Rollback trigger request sent for tag $TAG. Check Jenkins UI (http://192.168.56.15:8080) for status."
