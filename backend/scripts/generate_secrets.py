#!/usr/bin/env python3
"""
Generate secure secrets for MediChain AI deployment.

Usage:
    python scripts/generate_secrets.py

This script generates:
- SECRET_KEY: 256-bit (32-byte) hex string for JWT signing
- DATABASE_PASSWORD: Secure password for PostgreSQL
- REDIS_PASSWORD: Secure password for Redis (optional)
"""
import secrets
import sys
import os


def generate_secret_key() -> str:
    """Generate a 256-bit (32-byte) secret key for JWT signing."""
    return secrets.token_hex(32)


def generate_password(length: int = 32) -> str:
    """Generate a secure random password."""
    # Use URL-safe alphabet to avoid special character issues in connection strings
    alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    return "".join(secrets.choice(alphabet) for _ in range(length))


def generate_postgres_password() -> str:
    """Generate a secure PostgreSQL password (avoids problematic characters)."""
    # Avoid characters that need escaping in connection strings: @ : / # ?
    alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!%-_=+"
    return "".join(secrets.choice(alphabet) for _ in range(24))


def main():
    print("=" * 60)
    print("MediChain AI - Secret Generator")
    print("=" * 60)
    print()
    print("IMPORTANT: Save these values securely! They will not be shown again.")
    print("Add them to your .env file or secret manager.")
    print()

    # Generate secrets
    secret_key = generate_secret_key()
    db_password = generate_postgres_password()
    redis_password = generate_password(32)

    print(f"SECRET_KEY={secret_key}")
    print()
    print(f"# PostgreSQL password (for DATABASE_URL)")
    print(f"POSTGRES_PASSWORD={db_password}")
    print()
    print(f"# Redis password (optional, for REDIS_URL)")
    print(f"REDIS_PASSWORD={redis_password}")
    print()
    print("-" * 60)
    print()
    print("Example .env entries:")
    print(f"SECRET_KEY={secret_key}")
    print(f"DATABASE_URL=postgresql+asyncpg://medichain:{db_password}@localhost:5432/medichain")
    print(f"REDIS_URL=redis://:{redis_password}@localhost:6379/0")
    print()
    print("For Docker Compose, use environment variables:")
    print(f"POSTGRES_PASSWORD={db_password}")
    print(f"REDIS_PASSWORD={redis_password}")
    print()
    print("=" * 60)
    print("SECURITY REMINDERS:")
    print("- NEVER commit .env files to version control")
    print("- Use a secret manager (AWS Secrets Manager, HashiCorp Vault, etc.) in production")
    print("- Rotate secrets periodically")
    print("- Use different secrets for each environment (dev/staging/prod)")
    print("=" * 60)


if __name__ == "__main__":
    main()