# Configuration Guide
## Authentication Services - Environment Configuration

---

## Configuration Architecture

### Layer Structure

```
Domain Settings (POPO)
       ↑
Pydantic Settings (Validation)
       ↑
Environment Variables (.env files)
```

**1. Domain Layer** (`app/domain/settings/ServerConfig.py`)
- Pure @dataclass configuration
- No external dependencies
- Business logic methods (is_production(), is_development())

**2. Env Layer** (`app/env/Settings.py`)
- Pydantic-settings for validation
- Loads from .env files
- Converts to domain ServerConfig via `to_server_config()`

**3. Config Layer** (`app/config/SettingsLoader.py`)
- Loads appropriate .env file based on ENVIRONMENT
- Provides Settings and ServerConfig instances

---

## Environment Files

### Location
```
app/env/
├── .env.development     # Development configuration
├── .env.production      # Production configuration (with placeholders)
└── Settings.py          # Pydantic settings classes
```

### File Selection

Environment is determined by `ENVIRONMENT` variable:
```bash
export ENVIRONMENT=development  # Loads app/env/.env.development
export ENVIRONMENT=production   # Loads app/env/.env.production
```

If no match, falls back to `.env` in project root.

---

## Configuration Structure

### Nested Configuration with `__` Delimiter

All settings use double underscore (`__`) for nesting:

```env
# Pattern: SECTION__KEY=value

DATABASE__DATABASE_URL=postgresql+asyncpg://...
DATABASE__POOL_SIZE=10

REDIS__REDIS_URL=redis://localhost:6379/0

JWT__SECRET_KEY=your-secret
JWT__ALGORITHM=HS256

CRYPTO__PASSWORD_SALT=your-salt
CRYPTO__ENCRYPTION_KEY=your-key

SERVER__ENVIRONMENT=development
SERVER__DEBUG=true
```

### Settings Sections

**1. Database Settings**
```env
DATABASE__DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db
DATABASE__POOL_SIZE=10
DATABASE__MAX_OVERFLOW=20
DATABASE__POOL_TIMEOUT=30
DATABASE__ECHO=false
```

**2. Redis Settings**
```env
REDIS__REDIS_URL=redis://host:6379/0
REDIS__MAX_CONNECTIONS=50
REDIS__DECODE_RESPONSES=true
```

**3. JWT Settings**
```env
JWT__SECRET_KEY=minimum-32-characters-secret-key
JWT__ALGORITHM=HS256
JWT__ACCESS_TOKEN_EXPIRE_MINUTES=15
JWT__REFRESH_TOKEN_EXPIRE_DAYS=30
```

**4. Crypto Settings**
```env
CRYPTO__PASSWORD_SALT=your-password-salt
CRYPTO__ENCRYPTION_KEY=base64-encoded-fernet-key
```

**5. Server Settings**
```env
SERVER__ENVIRONMENT=development  # or production
SERVER__DEBUG=true
SERVER__HOST=0.0.0.0
SERVER__PORT=8000
SERVER__ALLOWED_ORIGINS=["http://localhost:3000"]
SERVER__LOG_LEVEL=INFO
```

---

## Usage in Code

### Load Settings (Pydantic)
```python
from app.config.SettingsLoader import SettingsLoader

# Load full Pydantic settings
settings = SettingsLoader.load()

# Access nested config
db_url = settings.database.database_url
jwt_secret = settings.jwt.secret_key.get_secret_value()
```

### Load Domain ServerConfig
```python
from app.config.SettingsLoader import SettingsLoader

# Load domain configuration (POPO)
server_config = SettingsLoader.load_server_config()

# Use domain methods
if server_config.is_production():
    # Production logic
    pass

salter_key = server_config.get_salter_key()
```

### In DI Container
```python
# app/infrastructure/dependencies/Container.py
from app.config.SettingsLoader import SettingsLoader

class Container:
    def __init__(self):
        self._settings = SettingsLoader.load()
        self._server_config = self._settings.to_server_config()

    def initialize(self):
        # Use Pydantic settings for infrastructure
        db_connection = AsyncPostgresConnection(self._settings.database)

        # Use domain config for business logic
        salter = Salter(self._server_config.get_salter_key())
```

---

## Setup Instructions

### Development Setup

1. **Copy example file:**
```bash
cp .env.example .env
# OR use the development file directly
export ENVIRONMENT=development
```

2. **Start infrastructure:**
```bash
docker-compose up -d
```

3. **Verify configuration:**
```bash
poetry run python -c "from app.config.SettingsLoader import SettingsLoader; print(SettingsLoader.load())"
```

### Production Setup

1. **Set environment:**
```bash
export ENVIRONMENT=production
```

2. **Configure secrets (CRITICAL):**
```bash
# Use secrets manager (AWS Secrets Manager, HashiCorp Vault, etc.)
# OR set environment variables directly:

export DATABASE__DATABASE_URL="postgresql+asyncpg://prod_user:SECRET@prod-host:5432/db"
export JWT__SECRET_KEY="STRONG-SECRET-FROM-SECRETS-MANAGER"
export CRYPTO__PASSWORD_SALT="STRONG-SALT-FROM-SECRETS-MANAGER"
export CRYPTO__ENCRYPTION_KEY="FERNET-KEY-FROM-SECRETS-MANAGER"
```

3. **Never use `.env.production` with real secrets**
   - Template file only
   - Real secrets from environment or secrets manager

---

## Security Best Practices

### ✅ DO
1. **Use SecretStr for sensitive values**
   - Access via `.get_secret_value()`
   - Prevents accidental logging

2. **Use secrets manager in production**
   - AWS Secrets Manager
   - HashiCorp Vault
   - Azure Key Vault

3. **Set strong secrets**
   - JWT: minimum 32 characters
   - Passwords: bcrypt-compatible
   - Encryption: Fernet 32-byte keys

4. **Rotate secrets regularly**
   - JWT keys: every 90 days
   - Database passwords: every 30-60 days

### ❌ DON'T
1. **Never commit real secrets to git**
   - Use `.env.example` with placeholders
   - Add `.env*` to `.gitignore`

2. **Never hardcode secrets in code**
   - Always use environment variables
   - Always use settings objects

3. **Never log secrets**
   - SecretStr prevents this
   - Be careful with debug logging

4. **Never share production `.env` files**
   - Use secrets manager instead
   - Each developer gets their own dev secrets

---

## Validation

### Pydantic Automatic Validation

Settings are validated on load:

```python
# Valid PostgreSQL URL
DATABASE__DATABASE_URL=postgresql+asyncpg://user:pass@host/db  # ✅

# Invalid URL
DATABASE__DATABASE_URL=invalid-url  # ❌ Raises ValidationError

# Valid Redis URL
REDIS__REDIS_URL=redis://localhost:6379/0  # ✅

# Invalid Redis URL
REDIS__REDIS_URL=http://invalid  # ❌ Raises ValidationError
```

### Type Validation

```python
DATABASE__POOL_SIZE=10  # ✅ int
DATABASE__POOL_SIZE=ten  # ❌ ValidationError

SERVER__DEBUG=true   # ✅ bool
SERVER__DEBUG=yes    # ❌ ValidationError (must be true/false)

SERVER__ALLOWED_ORIGINS=["http://localhost:3000"]  # ✅ list[str]
SERVER__ALLOWED_ORIGINS=http://localhost:3000       # ❌ ValidationError
```

---

## Troubleshooting

### Issue: Settings not loading

**Check:**
1. `ENVIRONMENT` variable is set correctly
2. `.env` file exists in correct location
3. File permissions are readable

```bash
echo $ENVIRONMENT
ls -la app/env/.env.development
```

### Issue: ValidationError on startup

**Check:**
1. All required variables are set
2. URLs are properly formatted (postgresql+asyncpg://, redis://)
3. Nested delimiter `__` is used correctly

```bash
# Correct
DATABASE__DATABASE_URL=...

# Wrong
DATABASE_DATABASE_URL=...  # Single underscore
```

### Issue: SecretStr shows hidden value

**Check:**
```python
# Wrong
print(settings.jwt.secret_key)  # Shows SecretStr('**********')

# Correct
print(settings.jwt.secret_key.get_secret_value())  # Shows actual value
```

---

## Environment-Specific Behavior

### Development
- `DATABASE__ECHO=true` - SQL queries logged
- `SERVER__DEBUG=true` - Detailed error messages
- `SERVER__LOG_LEVEL=DEBUG` - Verbose logging
- Smaller connection pools

### Production
- `DATABASE__ECHO=false` - No SQL logging
- `SERVER__DEBUG=false` - Generic error messages
- `SERVER__LOG_LEVEL=INFO` - Standard logging
- Larger connection pools
- Secrets from secrets manager

---

## Domain ServerConfig Mapping

### Conversion Flow

```python
# Pydantic Settings (env layer)
settings = Settings(
    server=ServerSettings(
        environment=EnvironmentType.DEVELOPMENT,
        debug=True,
    ),
    jwt=JWTSettings(secret_key="..."),
    crypto=CryptoSettings(
        password_salt="...",
        encryption_key="...",
    )
)

# Convert to Domain Config (domain layer)
server_config = settings.to_server_config()
# ServerConfig(
#     environtment=EnvironmentType.DEVELOPMENT,
#     debug=True,
#     salter_key="...",      # from crypto.password_salt
#     jwt_key="...",         # from jwt.secret_key
#     hash_key="...",        # from crypto.encryption_key
# )
```

### Why Two Layers?

**Pydantic Settings (Infrastructure):**
- Validates environment variables
- Provides type safety
- Handles file loading
- Infrastructure concerns

**Domain ServerConfig (Business Logic):**
- Pure Python (no dependencies)
- Business logic methods
- Domain concerns
- Testable without environment

---

## Quick Reference

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `DATABASE__DATABASE_URL` | PostgresDsn | Required | Async PostgreSQL connection URL |
| `DATABASE__POOL_SIZE` | int | 10 | Connection pool size |
| `REDIS__REDIS_URL` | RedisDsn | Required | Redis connection URL |
| `JWT__SECRET_KEY` | SecretStr | Required | JWT signing key (min 32 chars) |
| `JWT__ACCESS_TOKEN_EXPIRE_MINUTES` | int | 15 | Access token lifetime |
| `CRYPTO__PASSWORD_SALT` | SecretStr | Required | Password hashing salt |
| `CRYPTO__ENCRYPTION_KEY` | SecretStr | Required | Fernet encryption key |
| `SERVER__ENVIRONMENT` | Enum | development | development or production |
| `SERVER__DEBUG` | bool | false | Debug mode flag |
| `SERVER__PORT` | int | 8000 | Server port |

---

## Example: Complete Development Setup

```bash
# 1. Set environment
export ENVIRONMENT=development

# 2. Verify configuration file exists
cat app/env/.env.development

# 3. Start infrastructure
docker-compose up -d

# 4. Test settings load
poetry run python -c "
from app.config.SettingsLoader import SettingsLoader
settings = SettingsLoader.load()
print(f'Environment: {settings.server.environment.value}')
print(f'Database: {settings.database.database_url}')
"

# 5. Run application
poetry run uvicorn app.main:app --reload
```

✅ Configuration complete and ready for use!
