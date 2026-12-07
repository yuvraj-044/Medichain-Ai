# MediChain AI - Security Documentation

## Security Overview
MediChain AI handles sensitive healthcare inventory data. Security is implemented at multiple layers: application, database, network, and operational.

## Authentication & Authorization

### JWT Token Security
```python
# Configuration
SECRET_KEY: str = settings.SECRET_KEY  # 256-bit, from env
ALGORITHM: str = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES: int = 480  # 8 hours
REFRESH_TOKEN_EXPIRE_DAYS: int = 30

# Token payload
{
  "sub": "user_uuid",
  "email": "user@hospital.com",
  "role": "HOSPITAL_MANAGER",
  "hospital_id": "hospital_uuid",  # Null for network admin
  "permissions": ["inventory:read", "inventory:write", "transfers:create"],
  "exp": 1234567890,
  "iat": 1234567890,
  "type": "access"  # or "refresh"
}
```

### Password Security
- **Hashing**: bcrypt with cost factor 12
- **Min Length**: 12 characters
- **Requirements**: Uppercase, lowercase, number, special char
- **Breach Check**: Check against HaveIBeenPwned API (optional)
- **Rotation**: Force change every 90 days (configurable)

### Session Management
- Access tokens: In memory only (not localStorage)
- Refresh tokens: httpOnly, Secure, SameSite=Strict cookies
- Automatic refresh: 5 minutes before expiry
- Concurrent sessions: Max 5 per user
- Revocation: On password change, role change, logout

### Role-Based Access Control (RBAC)
```python
# Permission format: "resource:action"
PERMISSIONS = {
    "SUPER_ADMIN": ["*"],  # All permissions
    "NETWORK_ADMIN": [
        "hospitals:*", "medicines:*", "users:*",
        "inventory:read", "inventory:write",
        "consumption:*", "forecasting:read",
        "expiry:read", "transfers:*",
        "procurement:*", "simulator:*",
        "analytics:*", "imports:*", "exports:*",
        "alerts:*", "settings:*"
    ],
    "HOSPITAL_MANAGER": [
        "hospitals:read_own", "medicines:read",
        "inventory:read_own", "inventory:write_own",
        "consumption:read_own", "consumption:write_own",
        "forecasting:read_own", "expiry:read_own",
        "transfers:create_own", "transfers:read_own",
        "transfers:dispatch_own", "transfers:receive_own",
        "procurement:create_own", "procurement:read_own",
        "analytics:read_own", "imports:create_own",
        "exports:create_own", "alerts:read_own"
    ],
    "PHARMACY_STAFF": [
        "medicines:read",
        "inventory:read_own", "inventory:write_own",
        "consumption:write_own",
        "transfers:dispatch_own", "transfers:receive_own",
        "alerts:read_own"
    ],
    "VIEWER": [
        "hospitals:read", "medicines:read",
        "inventory:read", "consumption:read",
        "forecasting:read", "expiry:read",
        "transfers:read", "procurement:read",
        "analytics:read", "alerts:read"
    ]
}

# Resource scoping
def check_permission(user, permission, resource_id=None):
    if "*" in user.permissions:
        return True
    if permission not in user.permissions:
        return False
    if resource_id and "_own" in permission:
        return resource_id == user.hospital_id
    return True
```

## Data Protection

### Encryption
- **In Transit**: TLS 1.3 for all API communication
- **At Rest**: 
  - Database: Transparent Data Encryption (TDE) / pgcrypto for sensitive fields
  - Passwords: bcrypt (not encryption)
  - PII: None stored (simulated data only)
- **Secrets**: Environment variables, never in code/repo

### Data Classification
| Data Type | Classification | Protection |
|-----------|----------------|------------|
| User credentials | RESTRICTED | bcrypt, HTTPS only |
| Hospital inventory | CONFIDENTIAL | RBAC, audit log |
| Consumption data | CONFIDENTIAL | RBAC, hospital-scoped |
| Transfer records | CONFIDENTIAL | RBAC, audit log |
| Simulation configs | INTERNAL | RBAC |
| System logs | INTERNAL | Access controlled |

### Data Retention
- Inventory movements: 7 years (regulatory)
- Consumption records: 5 years
- Transfer records: 7 years
- Audit logs: 3 years
- Simulation data: 24 hours (auto-cleanup)
- Access logs: 90 days

## Input Validation & Sanitization

### API Validation (Pydantic)
```python
# All inputs validated via Pydantic schemas
class TransferCreate(BaseModel):
    from_hospital_id: UUID
    to_hospital_id: UUID
    items: List[TransferItemCreate]
    priority: Literal["LOW", "NORMAL", "HIGH", "CRITICAL", "EMERGENCY"] = "NORMAL"
    notes: Optional[str] = Field(None, max_length=1000)
    
    @field_validator("items")
    @classmethod
    def validate_items(cls, v):
        if not v:
            raise ValueError("At least one item required")
        if len(v) > 50:
            raise ValueError("Max 50 items per transfer")
        return v

class TransferItemCreate(BaseModel):
    medicine_id: UUID
    batch_id: Optional[UUID] = None
    proposed_quantity: int = Field(gt=0, le=100000)
```

### SQL Injection Prevention
- **ORM Only**: SQLAlchemy ORM for all queries
- **No Raw SQL**: Parameterized queries only
- **Type Safety**: Pydantic + SQLAlchemy types

### XSS Prevention
- **React Auto-escaping**: Default in JSX
- **Content Security Policy**: Strict CSP headers
- **Sanitization**: DOMPurify for any dangerouslySetInnerHTML

### File Upload Security
```python
# CSV Import validation
ALLOWED_EXTENSIONS = {".csv"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_MIME_TYPES = {"text/csv", "application/csv"}

# Column validation
REQUIRED_COLUMNS = {"hospital_name", "medicine_generic_name", "strength", "form", "batch_number", "quantity", "expiry_date"}
ALLOWED_COLUMNS = REQUIRED_COLUMNS | {"unit_cost", "manufacture_date", "storage_location"}

def validate_csv(file: UploadFile) -> ValidationResult:
    # Check size
    if file.size > MAX_FILE_SIZE:
        return ValidationResult(valid=False, errors=["File too large"])
    
    # Check extension
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        return ValidationResult(valid=False, errors=["Invalid file type"])
    
    # Parse and validate columns
    df = pd.read_csv(file.file)
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        return ValidationResult(valid=False, errors=[f"Missing columns: {missing}"])
    
    extra = set(df.columns) - ALLOWED_COLUMNS
    if extra:
        return ValidationResult(valid=False, errors=[f"Unexpected columns: {extra}"])
    
    return ValidationResult(valid=True)
```

## API Security

### Rate Limiting
```python
# Per-user limits
RATE_LIMITS = {
    "authenticated": "1000/minute",
    "unauthenticated": "100/minute",
    "auth_endpoints": "10/minute",  # Login, register
    "import_export": "10/minute",
    "simulation": "5/minute"
}

# Headers returned
# X-RateLimit-Limit: 1000
# X-RateLimit-Remaining: 999
# X-RateLimit-Reset: 1234567890
```

### CORS Configuration
```python
CORS_ORIGINS = [
    "http://localhost:5173",  # Dev
    "https://app.medichain.ai",  # Prod
]
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
CORS_ALLOW_HEADERS = ["*"]
CORS_EXPOSE_HEADERS = ["X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset"]
```

### Security Headers
```python
# Applied via middleware
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "X-XSS-Protection": "1; mode=block",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
    "Content-Security-Policy": (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: https:; "
        "font-src 'self' data:; "
        "connect-src 'self' wss: https:; "
        "frame-ancestors 'none';"
    ),
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains"  # Prod only
}
```

## Audit Logging

### Events Logged
```python
AUDIT_EVENTS = {
    # Auth
    "user.login", "user.logout", "user.login_failed",
    "user.password_changed", "user.mfa_enabled",
    
    # User management
    "user.created", "user.updated", "user.deleted", "user.role_changed",
    
    # Hospital management
    "hospital.created", "hospital.updated", "hospital.deleted",
    
    # Inventory
    "inventory.adjusted", "inventory.reserved", "inventory.released",
    "inventory.transferred_out", "inventory.transferred_in",
    "inventory.disposed", "inventory.expired",
    
    # Consumption
    "consumption.recorded", "consumption.updated", "consumption.deleted",
    
    # Transfers
    "transfer.proposed", "transfer.approved", "transfer.rejected",
    "transfer.dispatched", "transfer.received", "transfer.cancelled",
    
    # Procurement
    "procurement.planned", "procurement.approved", "procurement.ordered",
    "procurement.received", "procurement.cancelled",
    
    # Simulations
    "simulation.created", "simulation.started", "simulation.completed",
    
    # Settings
    "settings.updated", "settings.permissions_changed"
}
```

### Audit Log Structure
```python
class AuditLog(Base):
    id: UUID
    event_type: str
    user_id: UUID
    user_email: str
    user_role: str
    hospital_id: Optional[UUID]
    resource_type: str
    resource_id: Optional[UUID]
    action: str
    old_values: Optional[Dict]
    new_values: Optional[Dict]
    ip_address: str
    user_agent: str
    request_id: str
    success: bool
    error_message: Optional[str]
    created_at: DateTime
```

### Log Retention & Access
- **Storage**: Separate audit table (append-only)
- **Access**: SUPER_ADMIN only
- **Export**: Encrypted, time-limited links
- **Alerting**: Failed logins > 5/min, permission changes, bulk operations

## Network Security

### Infrastructure (Production)
```
Internet → WAF → Load Balancer → API Gateway → Application Servers
                                    ↓
                              Private Subnet
                              ├── PostgreSQL (encrypted)
                              ├── Redis (auth, no persistence)
                              └── Internal Services
```

### Database Security
- **Network**: Private subnet, no public access
- **Authentication**: SCRAM-SHA-256
- **SSL**: Required for all connections
- **Users**: Separate users for app, migrations, read-only
- **Row Level Security**: Hospital-scoped policies for multi-tenant

### Secrets Management
```bash
# .env.example (committed)
SECRET_KEY=  # Generate: openssl rand -hex 32
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db
REDIS_URL=redis://host:6379/0

# Production: Use secret manager (AWS Secrets Manager, HashiCorp Vault, etc.)
# Never commit actual secrets
```

## Vulnerability Management

### Dependency Scanning
```bash
# Backend
pip-audit --desc --format=json
safety check --json

# Frontend
npm audit --json
npm audit fix

# CI Integration
- Run on every PR
- Fail on HIGH/CRITICAL
- Auto-create Dependabot PRs
```

### SAST/DAST
- **SAST**: Semgrep / CodeQL in CI
- **DAST**: OWASP ZAP against staging
- **Container**: Trivy scan for Docker images

### Penetration Testing
- Annual third-party pen test
- Bug bounty program (optional)
- Internal red team exercises quarterly

## Incident Response

### Security Incident Classification
| Severity | Examples | Response Time |
|----------|----------|---------------|
| CRITICAL | Data breach, RCE, auth bypass | 1 hour |
| HIGH | SQLi, XSS stored, privilege escalation | 4 hours |
| MEDIUM | Reflected XSS, info disclosure | 24 hours |
| LOW | Minor config issues | 1 week |

### Response Procedures
1. **Detect**: Alert from monitoring, user report, pen test
2. **Triage**: Assess severity, impact, scope
3. **Contain**: Isolate affected systems, revoke tokens
4. **Eradicate**: Patch vulnerability, rotate secrets
5. **Recover**: Restore service, verify fix
6. **Postmortem**: Document, improve, share learnings

## Compliance Considerations

### HIPAA Alignment (Simulated Data)
- No real PHI stored
- But architecture supports HIPAA if real data added:
  - Encryption at rest/in transit
  - Access controls + audit logs
  - Business Associate Agreements for vendors
  - Breach notification procedures

### GDPR Considerations
- No personal data (simulated)
- Right to erasure: User deletion cascades
- Data portability: Export APIs
- Privacy by design: Minimal data collection

## Security Checklist for Developers

### Before Merging
- [ ] No secrets in code (run `trufflehog` or `git-secrets`)
- [ ] All inputs validated via Pydantic
- [ ] SQLAlchemy ORM used (no raw SQL)
- [ ] Permissions checked in endpoint
- [ ] Audit log entry for state changes
- [ ] Error messages don't leak internals
- [ ] Dependencies scanned (no new HIGH/CRITICAL)

### Code Review Security Focus
- Authentication/authorization logic
- Input validation boundaries
- Data flow across trust boundaries
- Cryptographic implementations
- Logging of sensitive data

### Deployment Security
- [ ] TLS certificates valid, auto-renew
- [ ] Security headers configured
- [ ] WAF rules updated
- [ ] Database backups encrypted
- [ ] Secrets rotated per schedule
- [ ] Monitoring alerts tested