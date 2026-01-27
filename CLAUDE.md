# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview
Scalable authentication service for multi-microservices architecture using **Layered Hexagonal Architecture** with strict OOP principles. This service handles authentication, authorization, user balance, payment, service access management, and service registry for a multi-tenant platform.

The company operates 10+ microservices (examples: 3dbinpacking, cvmaker, jobportal, media_information) and does NOT build monolithic systems. Admin can manage services (add/modify) through this authentication service.

**Stack**: FastAPI (async), Python 3.13.11, PostgreSQL, Redis, SQLAlchemy 2.0, Pydantic v2 (strict), Alembic
**Payment Gateway**: Undefined (not yet determined)

## Essential Commands

### Environment Setup
```bash
# Install dependencies
poetry install

# Start infrastructure (PostgreSQL + Redis)
docker-compose up -d

# Initialize database and seed data
./scripts/quickstart.sh

# Run database migrations
poetry run alembic upgrade head

# Create new migration
poetry run alembic revision --autogenerate -m "description"
```

### Development
```bash
# Run development server (with reload)
poetry run uvicorn app.main:app --reload
# OR
./scripts/run_development_mode.sh

# Run production server
./scripts/run_production_mode.sh
```

### Testing
```bash
# Run all tests with coverage
poetry run pytest

# Run specific test file
poetry run pytest app/tests/unit/domain/TestPayment.py

# Run with markers
poetry run pytest -m unit           # Unit tests only
poetry run pytest -m integration    # Integration tests only
poetry run pytest -m "not slow"     # Skip slow tests

# Run single test function
poetry run pytest app/tests/unit/domain/TestPayment.py::TestPayment::test_specific_function
```

### Code Quality
```bash
# Lint and format
poetry run ruff check .
poetry run ruff check --fix .
poetry run ruff format .

# Type checking
poetry run mypy app/

# Generate project structure tree
tree -I '__pycache__|*.py[cod]|*$py.class|.venv|venv|env|.env*|app/env|.mypy_cache|.ruff_cache|.pytest_cache|.coverage|htmlcov|dist|build|*.egg-info|.claude|.vscode|.idea|.DS_Store|Thumbs.db|md|CLAUDE.md|ProjectStructures*.md|history' --dirsfirst -o ProjectStructures.md
```

## Architecture Principles (Company Rules - STRICTLY ENFORCED)

### 1. Layered Hexagonal Architecture
**Flow**: Domain → Application/DTO → Application Ports (Input/Output) → Infrastructure (HTTP/Database)

```
domain/           # Pure business logic (POPO - Plain Old Python Objects)
├── authentication/
├── authorization/
├── balance/
├── payment/
├── service/
└── factory/
    ├── exception/   # Custom exceptions (ONLY place for exceptions)
    ├── log/
    └── object/      # ValueObjects, Enums

application/      # Use cases, DTOs, Service interfaces
├── user/
│   ├── register/
│   │   ├── IRegisterUser.py        # Port (Interface)
│   │   ├── UserRegistrationService.py  # Application service
│   │   └── RegisterDTO.py          # Input/Output DTOs
│   ├── login/
│   ├── otp/
│   └── session/
└── utils/        # Application-level utilities

infrastructure/   # Adapters (HTTP, Database, External)
├── adapter/
│   ├── http/           # Controllers
│   └── repository/     # Database implementations
├── orm/models/         # SQLAlchemy models (separate from domain)
└── notification/

shared/           # Cross-cutting concerns (custom company modules)
├── Exceptions.py
├── TokenGenerator.py
└── ContactValidator.py
```

### 2. Domain Rules (CRITICAL)
- Domain entities are **dataclasses** (POPO - no Pydantic, no SQLAlchemy)
- ALL business logic lives in domain layer
- Domain NEVER imports from: application, infrastructure, shared (except domain/factory)
- Validation happens in DTOs (Pydantic), domain receives clean data
- Domain exceptions live in `domain/factory/exception/`
- **Infrastructure layer must create its own models** (e.g., SQLAlchemy models in `infrastructure/orm/models/`)
  - NEVER use domain entities directly in infrastructure
  - Map between infrastructure models and domain entities using `_to_domain()` methods

### 3. Naming Conventions
- **Files**: CamelCase (e.g., `UserRegistrationService.py`, `PaymentGateway.py`)
- **Functions/Variables**: snake_case (e.g., `validate_user`, `payment_amount`)
- **No docstrings** in code (company standard)
- **No emojis** in code or commits

### 4. Type Hints
- Use modern syntax: `dict`, `list`, `str | None` (NOT `Dict`, `List`, `Optional`)
- Strict typing everywhere (mypy strict mode enabled)
- Never use `Any` type

### 5. Dependency Injection
- Strictly use DI pattern
- Dependencies configured in `infrastructure/dependencies/Dependencies.py`
- Controllers receive dependencies via FastAPI `Depends()`

### 6. Pydantic Usage
- Use Pydantic v2 for all validation
- DTOs live in `application/*/` folders
- Maximize Pydantic features instead of manual validation
- **NEVER use nested 'if' statements** - prefer Pydantic validators and field constraints
- Read Pydantic docs when uncertain (or check `framework-reference/llms-pydantic.md`)

### 7. Configuration
- ALL config via environment variables (`.env` file)
- Never hardcode credentials, URLs, or secrets
- Settings loaded via `app/config/SettingsLoader.py`
- Use `.env.example` as template

### 8. Custom Exceptions
- Create custom exceptions in `domain/factory/exception/` ONLY
- Never create exceptions in service, infrastructure, or HTTP layers
- HTTP layer catches domain exceptions and maps to HTTP status codes

### 9. Testing Philosophy
- Tests written ONLY when code is final or explicitly requested
- Test markers: `@pytest.mark.unit`, `@pytest.mark.integration`, `@pytest.mark.e2e`
- Coverage threshold: 80% minimum

### 10. Shared Modules (IMPORTANT)
- **ALWAYS check `shared/` directory first** before creating new utility code
- Custom company modules live in `shared/` (Exceptions, UUID, TokenGenerator, etc.)
- If a utility doesn't exist in `shared/`, create it there (NOT in application or infrastructure)

## Critical DO's and DON'Ts

### DO:
1. **Always check `shared/` modules first** before writing utility code
2. Use modern Python syntax: `dict`, `list`, `str | None` (NOT `Dict`, `List`, `Optional`)
3. Maximize Pydantic modules - prefer Pydantic validators over manual validation
4. Check domain and shared folders for existing logic before creating new code
5. Read `framework-reference/llms-*.md` when confused about Pydantic/FastAPI patterns
6. Follow strict file placement: domain logic in `domain/`, DTOs in `application/`, adapters in `infrastructure/`

### DON'T:
1. **NEVER use deprecated types**: `Dict`, `List`, `Optional`, `Tuple`
2. **NEVER use nested 'if' statements** - use Pydantic validation instead
3. **NEVER write business logic outside domain layer**
4. **NEVER create custom interfaces inline** - interfaces belong in designated port files (e.g., `IUserRepository.py`)
5. **NEVER inject Pydantic, SQLAlchemy, or shared modules into domain entities**
6. **NEVER create exceptions outside `domain/factory/exception/`**
7. **NEVER hardcode configuration** - always use environment variables

## Common Patterns

### Repository Pattern
```python
# Interface (application layer - e.g., application/user/repository/IUserRepository.py)
class IUserRepository(Protocol):
    async def save(self, user: User) -> User: ...
    async def find_by_email(self, email: str) -> User | None: ...

# Implementation (infrastructure layer - e.g., infrastructure/adapter/repository/DatabaseUserRepository.py)
class DatabaseUserRepository(IUserRepository):
    def __init__(self, session: AsyncSession):
        self._session = session

    def _to_domain(self, model: UserModel) -> User:
        # Map SQLAlchemy ORM model to domain entity
        return User(
            id=model.id,
            username=model.username,
            email=model.email,
            # ... map all fields
        )

    def _to_model(self, user: User) -> UserModel:
        # Map domain entity to SQLAlchemy ORM model
        return UserModel(
            id=user.id,
            username=user.username,
            # ... map all fields
        )
```

### Service Pattern
```python
# Service uses ports (interfaces) for dependencies
class UserRegistrationService(IRegisterUser):
    def __init__(
        self,
        user_repo: IUserRepository,
        otp_service: IOtpManagement,
        hasher: ISalter,
        uuid_gen: UuidGeneratorProtocol,
        uow: IUnitOfWork
    ):
        self._user_repo = user_repo
        self._otp_service = otp_service
        # ...

    async def register(self, dto: RegisterUserRequestDTO) -> User:
        # Business logic orchestration
        ...
```

### Controller Pattern
```python
@router.post("/register")
async def register_user(
    request: RegisterUserRequestDTO,
    deps: Dependencies = Depends(get_global_deps)
) -> dict:
    result = await deps.user_registration_service.register(request)
    return {"user_id": str(result.id)}
```

## Key Files

- `app/main.py` - FastAPI application entry point
- `app/config/SettingsLoader.py` - Environment configuration loader
- `app/infrastructure/dependencies/Dependencies.py` - DI container
- `alembic/env.py` - Database migration configuration
- `pyproject.toml` - Poetry dependencies and tool configuration

## User Plan Types
1. **Anonym** (unregistered): 1 request/day per service
2. **Free**: 50 requests/day (global across all services)
3. **Pro**: 1000 requests/day
4. **Enterprise**: Custom quotas (private contract)

## Important Notes

- Database uses async SQLAlchemy (asyncpg driver)
- Redis used for: sessions, OTP storage, rate limiting, notifications
- JWT tokens: 15min access token, 30-day refresh token
- OTP verification required for registration and login
- Background tasks use FastAPI `BackgroundTasks`
- Structlog for structured logging
- Company gathers anonymous metrics on Free/Anonym plans

## Documentation Location
- Technical docs: `md/` directory (NOT in `app/`)
- Architecture: `architecture.md`
- Project structure: `ProjectStructures.md`
- API spec: `openapi.json`

## Reference Materials
- Pydantic patterns: `framework-reference/llms-pydantic.md`
- FastAPI patterns: `framework-reference/llms-fastapi.md`
- When confused, WebFetch official documentation or read framework-reference files

## Architecture Flow Example
```
User Registration Request
    ↓
1. HTTP Layer (AuthenticationController.py)
   - Receives RegisterUserRequestDTO (Pydantic validation)
   - Injects Dependencies via FastAPI Depends()
    ↓
2. Application Layer (UserRegistrationService.py)
   - Orchestrates business logic
   - Uses domain entities (User dataclass)
   - Calls repositories via interfaces (IUserRepository)
    ↓
3. Domain Layer (User.py, domain/factory/exception/)
   - Pure business logic in POPO dataclasses
   - Domain validation methods
   - Custom exceptions defined here
    ↓
4. Infrastructure Layer (DatabaseUserRepository.py, UserModel.py)
   - SQLAlchemy models (separate from domain)
   - Maps between ORM models and domain entities
   - Persists to PostgreSQL/Redis
```
