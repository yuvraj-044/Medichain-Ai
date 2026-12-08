#!/bin/bash
# Database backup script for MediChain AI (Docker wrapper)
# Usage: ./backup.sh [backup|restore|list] [options]

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Default values
ACTION="${1:-backup}"
BACKUP_DIR="${BACKUP_DIR:-/backups}"
DATABASE_URL="${DATABASE_URL:-postgresql://medichain:medichain@postgres:5432/medichain}"

# Help function
show_help() {
    cat << EOF
MediChain AI Database Backup Script

Usage: $0 [ACTION] [OPTIONS]

Actions:
    backup          Create a new database backup (default)
    restore         Restore from a backup file
    list            List available backups

Environment Variables:
    DATABASE_URL    PostgreSQL connection URL (required)
    BACKUP_DIR      Backup directory (default: /backups)
    COMPRESS        Compress backup with gzip (default: true)

Examples:
    # Create backup
    $0 backup

    # List backups
    $0 list

    # Restore from specific backup
    $0 restore --file /backups/medichain_20241207_120000.sql.gz

    # Using Docker Compose
    docker-compose exec backend /app/scripts/backup.sh backup
    docker-compose exec backend /app/scripts/backup.sh list
    docker-compose exec backend /app/scripts/backup.sh restore --file /backups/medichain_20241207_120000.sql.gz

EOF
}

# Run Python backup script
run_backup_script() {
    python3 /app/scripts/backup_db.py "$@"
}

# Main logic
case "$ACTION" in
    backup)
        echo -e "${GREEN}Creating database backup...${NC}"
        run_backup_script backup --database-url "$DATABASE_URL" --output-dir "$BACKUP_DIR" "${@:2}"
        ;;
    restore)
        echo -e "${GREEN}Restoring database from backup...${NC}"
        run_backup_script restore --database-url "$DATABASE_URL" --output-dir "$BACKUP_DIR" "${@:2}"
        ;;
    list)
        echo -e "${GREEN}Listing available backups...${NC}"
        run_backup_script list --database-url "$DATABASE_URL" --output-dir "$BACKUP_DIR" "${@:2}"
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        echo -e "${RED}Unknown action: $ACTION${NC}"
        show_help
        exit 1
        ;;
esac