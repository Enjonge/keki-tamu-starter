#!/usr/bin/env bash
set -euo pipefail

BACKUP_DIR="/home/femmyann/backups/keki-tamu"
TIMESTAMP=$(date +"%Y-%m-%d_%H%M%S")
BACKUP_FILE="${BACKUP_DIR}/keki_${TIMESTAMP}.sql.gz"

mkdir -p "$BACKUP_DIR"

# Dump database from container and compress it outside the container
docker exec keki-tamu-db-1 pg_dump -U keki -d keki | gzip > "$BACKUP_FILE"

# Verify the backup file is not empty
if [ ! -s "$BACKUP_FILE" ]; then
  echo "ERROR: Backup file $BACKUP_FILE is empty!" >&2
  rm -f "$BACKUP_FILE"
  exit 1
fi

# Keep only the 7 most recent backups and delete older ones
ls -1t "${BACKUP_DIR}"/keki_*.sql.gz | tail -n +8 | xargs -r rm -f

echo "Backup completed successfully: $BACKUP_FILE"
