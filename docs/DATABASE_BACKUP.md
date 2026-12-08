# Database Backup and Restore Procedures

This document describes how to backup and restore the MediChain AI PostgreSQL database.

## Overview

MediChain AI uses PostgreSQL as its primary database. Regular backups are essential for disaster recovery and should be scheduled automatically in production.

## Backup Strategy

### Backup Types

1. **Full Backup** - Complete database dump using `pg_dump`
   - Includes all schemas, tables, data, and sequences
   - Run daily in production
   - Compressed with gzip to save space

2. **Incremental Backup** (Optional) - WAL archiving
   - For point-in-time recovery (PITR)
   - Requires additional PostgreSQL configuration

### Retention Policy

| Backup Type | Retention | Frequency |
|-------------|-----------|-----------|
| Daily       | 30 days   | Daily at 2:00 AM UTC |
| Weekly      | 12 weeks  | Sunday at 3:00 AM UTC |
| Monthly     | 12 months | 1st of month at 4:00 AM UTC |

### Storage

- **Primary**: Local disk (mounted volume)
- **Secondary**: Object storage (S3, GCS, Azure Blob) - recommended for production
- **Off-site**: Cross-region replication for disaster recovery

## Automated Backups (Production)

### Using Cron (Traditional)

Add to crontab on the database server:

```bash
# Daily backup at 2:00 AM
0 2 * * * /usr/local/bin/medichain-backup.sh backup >> /var/log/medichain-backup.log 2>&1

# Weekly backup at 3:00 AM on Sunday
0 3 * * 0 /usr/local/bin/medichain-backup.sh backup --weekly >> /var/log/medichain-backup.log 2>&1
```

### Using Docker Compose (Recommended)

The backup script is included in the backend container:

```bash
# Create a backup
docker-compose -f docker-compose.prod.yml exec backend /app/scripts/backup.sh backup

# List backups
docker-compose -f docker-compose.prod.yml exec backend /app/scripts/backup.sh list

# Restore from backup
docker-compose -f docker-compose.prod.yml exec backend /app/scripts/backup.sh restore --file /backups/medichain_20241207_020000.sql.gz
```

### Using Kubernetes CronJob

```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: medichain-db-backup
  namespace: medichain
spec:
  schedule: "0 2 * * *"  # Daily at 2:00 AM
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: backup
            image: medichain-backend:latest
            command: ["/app/scripts/backup.sh", "backup"]
            env:
            - name: DATABASE_URL
              valueFrom:
                secretKeyRef:
                  name: medichain-secrets
                  key: database-url
            - name: BACKUP_DIR
              value: "/backups"
            volumeMounts:
            - name: backup-storage
              mountPath: /backups
          volumes:
          - name: backup-storage
            persistentVolumeClaim:
              claimName: medichain-backup-pvc
          restartPolicy: OnFailure
```

## Manual Backup

### Create a Backup

```bash
# Using the Python script directly
python3 scripts/backup_db.py backup \
    --database-url "postgresql://user:pass@host:5432/medichain" \
    --output-dir ./backups \
    --compress

# Using the shell wrapper
./scripts/backup.sh backup
```

### List Available Backups

```bash
./scripts/backup.sh list
```

Output:
```
Backups in ./backups:
Filename                                            Size      Modified
--------------------------------------------------------------------------------
medichain_20241207_020000.sql.gz                    45.23 MB  2024-12-07 02:00:01
medichain_20241206_020000.sql.gz                    44.87 MB  2024-12-06 02:00:01
medichain_20241205_020000.sql.gz                    44.51 MB  2024-12-05 02:00:01
```

## Restore Procedures

### Full Restore (Disaster Recovery)

⚠️ **WARNING**: This will REPLACE all data in the target database!

```bash
# 1. Stop the application to prevent new connections
docker-compose -f docker-compose.prod.yml stop backend

# 2. Restore from backup
docker-compose -f docker-compose.prod.yml exec backend \
    /app/scripts/backup.sh restore \
    --file /backups/medichain_20241207_020000.sql.gz

# 3. Run migrations (in case backup is from older version)
docker-compose -f docker-compose.prod.yml exec backend \
    alembic upgrade head

# 4. Restart the application
docker-compose -f docker-compose.prod.yml start backend
```

### Point-in-Time Recovery (PITR)

If WAL archiving is configured:

```bash
# 1. Stop PostgreSQL
systemctl stop postgresql

# 2. Restore base backup
pg_basebackup -D /var/lib/postgresql/16/main -Fp -Xs -P -R

# 3. Create recovery.signal file
touch /var/lib/postgresql/16/main/recovery.signal

# 4. Configure restore_command in postgresql.auto.conf
# restore_command = 'cp /path/to/wal_archive/%f %p'

# 5. Set recovery_target_time
# recovery_target_time = '2024-12-07 14:30:00 UTC'

# 6. Start PostgreSQL
systemctl start postgresql
```

### Partial Restore (Single Table)

```bash
# Extract single table from backup
zcat backup.sql.gz | pg_restore --data-only --table=hospitals -d medichain
```

## Verification

### Test Restore Procedure

Test restores should be performed regularly (at least monthly):

1. Create a test database
2. Restore latest backup
3. Verify data integrity
4. Run application smoke tests
5. Document results

```bash
# Automated test restore script
#!/bin/bash
TEST_DB="medichain_test_restore_$(date +%s)"
createdb "$TEST_DB"
zcat /backups/latest.sql.gz | psql -d "$TEST_DB" -q
# Run verification queries
psql -d "$TEST_DB" -c "SELECT COUNT(*) FROM hospitals;"
psql -d "$TEST_DB" -c "SELECT COUNT(*) FROM inventory_batches;"
dropdb "$TEST_DB"
```

### Verify Backup Integrity

```bash
# Check backup file is valid
zcat backup.sql.gz | head -20
# Should show PostgreSQL dump header

# Verify checksums
sha256sum backup.sql.gz > backup.sha256
# Store checksums separately for verification
```

## Monitoring and Alerting

### Backup Success Metrics

Monitor these metrics:
- Backup duration (should be < 30 minutes)
- Backup file size (alert if > 2x normal size or < 50% normal size)
- Backup completion status

### Alerting Rules

```yaml
# Prometheus alerting rules
groups:
- name: database-backup
  rules:
  - alert: BackupFailed
    expr: medichain_backup_success == 0
    for: 5m
    labels:
      severity: critical
    annotations:
      summary: "Database backup failed"

  - alert: BackupTooOld
    expr: time() - medichain_backup_timestamp > 86400
    for: 1h
    labels:
      severity: warning
    annotations:
      summary: "No backup in last 24 hours"

  - alert: BackupSizeAnomaly
    expr: |
      medichain_backup_size_bytes > medichain_backup_size_bytes_avg * 2
      or
      medichain_backup_size_bytes < medichain_backup_size_bytes_avg * 0.5
    for: 1h
    labels:
      severity: warning
    annotations:
      summary: "Backup size anomaly detected"
```

## Security

### Encryption at Rest

Backups should be encrypted:

```bash
# Encrypt backup with GPG
gpg --cipher-algo AES256 --compress-algo 1 --symmetric \
    --output backup.sql.gz.gpg \
    backup.sql.gz

# Decrypt for restore
gpg --decrypt backup.sql.gz.gpg | zcat | psql -d medichain
```

### Access Control

- Backup files: `600` permissions, owned by postgres user
- Backup directory: `700` permissions
- Encryption keys: Stored in secret manager (not in backup location)

## Disaster Recovery Checklist

In case of complete data center loss:

1. [ ] Provision new PostgreSQL instance
2. [ ] Configure network access
3. [ ] Retrieve latest backup from off-site storage
4. [ ] Decrypt backup (if encrypted)
5. [ ] Restore database
6. [ ] Run migrations
7. [ ] Verify data integrity
8. [ ] Update DNS/load balancer
9. [ ] Start application services
10. [ ] Verify application functionality
11. [ ] Notify stakeholders

## Quick Reference

| Command | Description |
|---------|-------------|
| `./scripts/backup.sh backup` | Create new backup |
| `./scripts/backup.sh list` | List available backups |
| `./scripts/backup.sh restore --file <path>` | Restore from backup |
| `docker-compose exec backend /app/scripts/backup.sh backup` | Backup in Docker |
| `alembic upgrade head` | Run migrations after restore |

## Support

For backup/restore issues:
1. Check logs: `/var/log/medichain-backup.log`
2. Verify pg_dump/psql versions match PostgreSQL version
3. Ensure sufficient disk space
4. Check network connectivity to database
5. Verify credentials and permissions