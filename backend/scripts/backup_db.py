#!/usr/bin/env python3
"""
Database backup script for MediChain AI.

Usage:
    python scripts/backup_db.py [--output-dir ./backups] [--compress]

This script creates a PostgreSQL database backup using pg_dump.
"""

import argparse
import gzip
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse


def parse_database_url(url: str) -> dict:
    """Parse a PostgreSQL connection URL into components."""
    parsed = urlparse(url)

    # Handle postgresql+asyncpg:// URLs
    if parsed.scheme.startswith("postgresql"):
        scheme = "postgresql"
    else:
        scheme = parsed.scheme

    return {
        "host": parsed.hostname or "localhost",
        "port": parsed.port or 5432,
        "username": parsed.username or "postgres",
        "password": parsed.password or "",
        "database": parsed.path.lstrip("/") if parsed.path else "postgres",
        "scheme": scheme,
    }


def create_backup(
    database_url: str,
    output_dir: Path,
    compress: bool = True,
    verbose: bool = False,
) -> Path:
    """
    Create a database backup using pg_dump.

    Args:
        database_url: PostgreSQL connection URL
        output_dir: Directory to save backup file
        compress: Whether to compress the backup with gzip
        verbose: Whether to print verbose output

    Returns:
        Path to the created backup file
    """
    # Parse database URL
    db = parse_database_url(database_url)

    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate backup filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    db_name = db["database"]
    filename = f"{db_name}_{timestamp}.sql"
    if compress:
        filename += ".gz"
    backup_path = output_dir / filename

    # Build pg_dump command
    cmd = [
        "pg_dump",
        "-h", db["host"],
        "-p", str(db["port"]),
        "-U", db["username"],
        "-d", db["database"],
        "--verbose" if verbose else "--quiet",
        "--no-owner",  # Don't output commands to set ownership
        "--no-privileges",  # Don't output privileges
        "--no-comments",  # Don't output comments
        "--format=plain",  # Plain text format
    ]

    if verbose:
        print(f"Running backup command: {' '.join(cmd)}")
        print(f"Output file: {backup_path}")

    # Set password via environment variable
    env = os.environ.copy()
    if db["password"]:
        env["PGPASSWORD"] = db["password"]

    try:
        if compress:
            # Pipe pg_dump output through gzip
            with open(backup_path, "wb") as f:
                pg_dump = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    env=env,
                )
                gzip_proc = subprocess.Popen(
                    ["gzip", "-c"],
                    stdin=pg_dump.stdout,
                    stdout=f,
                    stderr=subprocess.PIPE,
                )
                pg_dump.stdout.close()  # Allow pg_dump to receive SIGPIPE
                _, pg_stderr = pg_dump.communicate()
                _, gz_stderr = gzip_proc.communicate()

                if pg_dump.returncode != 0:
                    raise subprocess.CalledProcessError(pg_dump.returncode, cmd, pg_stderr)
                if gzip_proc.returncode != 0:
                    raise subprocess.CalledProcessError(gzip_proc.returncode, ["gzip", "-c"], gz_stderr)
        else:
            # Write directly to file
            with open(backup_path, "w") as f:
                result = subprocess.run(
                    cmd,
                    stdout=f,
                    stderr=subprocess.PIPE,
                    env=env,
                    check=True,
                    text=True,
                )

        # Get file size
        file_size = backup_path.stat().st_size
        size_mb = file_size / (1024 * 1024)

        print(f"✓ Backup created successfully: {backup_path}")
        print(f"  Size: {size_mb:.2f} MB")

        return backup_path

    except subprocess.CalledProcessError as e:
        error_msg = e.stderr.decode() if e.stderr else str(e)
        print(f"✗ Backup failed: {error_msg}", file=sys.stderr)
        # Clean up partial file
        if backup_path.exists():
            backup_path.unlink()
        raise
    except FileNotFoundError:
        print("✗ pg_dump not found. Please install PostgreSQL client tools.", file=sys.stderr)
        raise


def restore_backup(
    database_url: str,
    backup_file: Path,
    verbose: bool = False,
) -> None:
    """
    Restore a database backup using psql.

    Args:
        database_url: PostgreSQL connection URL
        backup_file: Path to backup file (.sql or .sql.gz)
        verbose: Whether to print verbose output
    """
    # Parse database URL
    db = parse_database_url(database_url)

    if not backup_file.exists():
        raise FileNotFoundError(f"Backup file not found: {backup_file}")

    # Build psql command
    cmd = [
        "psql",
        "-h", db["host"],
        "-p", str(db["port"]),
        "-U", db["username"],
        "-d", db["database"],
        "--quiet" if not verbose else "",
        "--no-psqlrc",
        "-v", "ON_ERROR_STOP=1",
    ]

    # Remove empty strings
    cmd = [c for c in cmd if c]

    # Set password via environment variable
    env = os.environ.copy()
    if db["password"]:
        env["PGPASSWORD"] = db["password"]

    try:
        if backup_file.suffix == ".gz":
            # Decompress and pipe to psql
            if verbose:
                print(f"Restoring from compressed backup: {backup_file}")

            with gzip.open(backup_file, "rt") as f:
                result = subprocess.run(
                    cmd,
                    stdin=f,
                    stdout=subprocess.PIPE if not verbose else None,
                    stderr=subprocess.PIPE,
                    env=env,
                    check=True,
                    text=True,
                )
        else:
            # Read directly from file
            if verbose:
                print(f"Restoring from backup: {backup_file}")

            with open(backup_file, "r") as f:
                result = subprocess.run(
                    cmd,
                    stdin=f,
                    stdout=subprocess.PIPE if not verbose else None,
                    stderr=subprocess.PIPE,
                    env=env,
                    check=True,
                    text=True,
                )

        print(f"✓ Database restored successfully from: {backup_file}")

    except subprocess.CalledProcessError as e:
        error_msg = e.stderr.decode() if e.stderr else str(e)
        print(f"✗ Restore failed: {error_msg}", file=sys.stderr)
        raise
    except FileNotFoundError:
        print("✗ psql not found. Please install PostgreSQL client tools.", file=sys.stderr)
        raise


def list_backups(output_dir: Path) -> list:
    """List available backup files."""
    if not output_dir.exists():
        return []

    backups = []
    for f in output_dir.glob("*.sql*"):
        stat = f.stat()
        backups.append({
            "file": f,
            "size": stat.st_size,
            "size_mb": stat.st_size / (1024 * 1024),
            "modified": datetime.fromtimestamp(stat.st_mtime),
        })

    # Sort by modification time (newest first)
    backups.sort(key=lambda x: x["modified"], reverse=True)
    return backups


def main():
    parser = argparse.ArgumentParser(description="Database backup/restore for MediChain AI")
    parser.add_argument(
        "action",
        choices=["backup", "restore", "list"],
        help="Action to perform",
    )
    parser.add_argument(
        "--database-url",
        default=os.getenv("DATABASE_URL"),
        help="Database URL (defaults to DATABASE_URL env var)",
    )
    parser.add_argument(
        "--output-dir",
        default=os.getenv("BACKUP_DIR", "./backups"),
        help="Backup directory (defaults to ./backups or BACKUP_DIR env var)",
    )
    parser.add_argument(
        "--file",
        help="Backup file to restore (for restore action)",
    )
    parser.add_argument(
        "--compress",
        action="store_true",
        default=True,
        help="Compress backup with gzip (default: True)",
    )
    parser.add_argument(
        "--no-compress",
        action="store_false",
        dest="compress",
        help="Don't compress backup",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Verbose output",
    )

    args = parser.parse_args()

    if not args.database_url:
        print("Error: DATABASE_URL environment variable not set and --database-url not provided", file=sys.stderr)
        sys.exit(1)

    output_dir = Path(args.output_dir)

    try:
        if args.action == "backup":
            create_backup(args.database_url, output_dir, args.compress, args.verbose)

        elif args.action == "restore":
            if not args.file:
                print("Error: --file required for restore action", file=sys.stderr)
                sys.exit(1)
            backup_file = Path(args.file)
            restore_backup(args.database_url, backup_file, args.verbose)

        elif args.action == "list":
            backups = list_backups(output_dir)
            if not backups:
                print(f"No backups found in {output_dir}")
            else:
                print(f"Backups in {output_dir}:")
                print(f"{'Filename':<50} {'Size':>10}  {'Modified'}")
                print("-" * 80)
                for b in backups:
                    print(f"{b['file'].name:<50} {b['size_mb']:>9.2f} MB  {b['modified'].strftime('%Y-%m-%d %H:%M:%S')}")

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()