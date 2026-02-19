from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.application.user.repository.IUserRepository import IUserRepository
from app.domain.authentication.User import User
from app.infrastructure.orm.models.UserModel import UserModel

class DatabaseUserRepository(IUserRepository):
    def __init__(self, session: AsyncSession):
        self._session = session

    def _to_domain(self, model: UserModel) -> User:
        return User(
            id=model.id,
            username=model.username,
            email=model.email,
            phone=model.phone,
            region=model.region,
            company=model.company,
            password=model.password,
            role=model.role,
            is_active=model.is_active,
            actived_at=model.actived_at,
            inactived_at=model.inactived_at,
            is_verified=model.is_verified,
            verified_at=model.verified_at,
            created_at=model.created_at,
            updated_at=model.updated_at,
            deleted=model.deleted,
            deleted_at=model.deleted_at
        )

    async def find_by_id(self, user_id: UUID) -> User | None:
        stmt = select(UserModel).where(UserModel.id == user_id)
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def find_by_email(self, email: str) -> User | None:
        stmt = select(UserModel).where(UserModel.email == email)
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def find_by_phone(self, phone: str) -> User | None:
        stmt = select(UserModel).where(UserModel.phone == phone)
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def save(self, user: User) -> None:
        model = UserModel(
            id=user.id,
            username=user.username,
            email=user.email,
            phone=user.phone,
            region=user.region,
            company=user.company,
            password=user.password,
            role=user.role,
            is_active=user.is_active,
            actived_at=user.actived_at,
            inactived_at=user.inactived_at,
            is_verified=user.is_verified,
            verified_at=user.verified_at,
            created_at=user.created_at,
            updated_at=user.updated_at,
            deleted=user.deleted,
            deleted_at=user.deleted_at
        )
        self._session.add(model)

    async def update(self, user: User) -> None:
        stmt = select(UserModel).where(UserModel.id == user.id)
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        if model:
            model.username = user.username
            model.email = user.email
            model.phone = user.phone
            model.region = user.region
            model.company = user.company
            model.password = user.password
            model.role = user.role
            model.is_active = user.is_active
            model.actived_at = user.actived_at
            model.inactived_at = user.inactived_at
            model.is_verified = user.is_verified
            model.verified_at = user.verified_at
            model.updated_at = user.updated_at
            model.deleted = user.deleted
            model.deleted_at = user.deleted_at

    async def delete(self, user_id: UUID) -> None:
        stmt = select(UserModel).where(UserModel.id == user_id)
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        if model:
            await self._session.delete(model)
