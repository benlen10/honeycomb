#!/bin/bash
# Database backup script for Honeycomb spelling practice app
# Creates timestamped backups of the user database

TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="spelling.db.backup_${TIMESTAMP}"

if [ -f "spelling.db" ]; then
    cp spelling.db "$BACKUP_FILE"
    echo "✓ Backup created: $BACKUP_FILE"

    # Show current stats
    echo ""
    echo "Current database stats:"
    sqlite3 spelling.db "SELECT 'Words: ' || COUNT(*) FROM words UNION ALL SELECT 'Sessions: ' || COUNT(*) FROM sessions UNION ALL SELECT 'Attempts: ' || COUNT(*) FROM attempts;"

    # Keep only last 5 backups
    ls -t spelling.db.backup_* 2>/dev/null | tail -n +6 | xargs rm -f 2>/dev/null
    echo ""
    echo "Backup files:"
    ls -lh spelling.db.backup_* 2>/dev/null | awk '{print $9, $5}' || echo "No backups found"
else
    echo "✗ Error: spelling.db not found"
    exit 1
fi
