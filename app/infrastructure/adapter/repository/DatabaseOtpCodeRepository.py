from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone
from app.domain.authentication.Otp import OtpCode
from app.application.user.otp.IOtpCodeRepository import IOtpCodeRepository
from app.domain.factory.object.ValueObject import OtpPurpose, OtpDeliveryMethod
from app.infrastructure.orm.models.OtpCodeModel import OtpCodeModel

class DatabaseOtpCodeRepository(IOtpCodeRepository):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def find_by_id(self, otp_id: UUID) -> OtpCode | None:
        stmt = select(OtpCodeModel).where(
            OtpCodeModel.id == otp_id
        )
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        
        if not model:
            return None
            
        return OtpCode(
            id=model.id,
            user_id=model.user_id,
            original_code=model.original_code if model.original_code else "",
            code_hash=model.code_hash,
            delivery_target=model.delivery_target,
            delivery_method=OtpDeliveryMethod(model.delivery_method),
            purpose=OtpPurpose(model.purpose),
            expired_at=model.expired_at,
            created_at=model.created_at,
            updated_at=model.updated_at,
            is_used=model.is_used,
            used_at=model.used_at,
            identifier=model.identifier
        )

    async def find_valid_by_target(self, delivery_target: str, purpose: OtpPurpose) -> OtpCode | None:
        stmt = select(OtpCodeModel).where(
            OtpCodeModel.delivery_target == delivery_target,
            OtpCodeModel.purpose == purpose.value,
            OtpCodeModel.is_used == False,
            OtpCodeModel.expired_at > datetime.now(timezone.utc)
        ).order_by(OtpCodeModel.created_at.desc())
        
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        
        if not model:
            return None
            
        return OtpCode(
            id=model.id,
            user_id=model.user_id,
            original_code=model.original_code if model.original_code else "",
            code_hash=model.code_hash,
            delivery_target=model.delivery_target,
            delivery_method=OtpDeliveryMethod(model.delivery_method),
            purpose=OtpPurpose(model.purpose),
            expired_at=model.expired_at,
            created_at=model.created_at,
            updated_at=model.updated_at,
            is_used=model.is_used,
            used_at=model.used_at,
            identifier=model.identifier
        )

    async def save(self, otp: OtpCode) -> OtpCode:
        # Check if exists
        stmt = select(OtpCodeModel).where(OtpCodeModel.id == otp.id)
        result = await self._session.execute(stmt)
        existing = result.scalar_one_or_none()
        
        if existing:
            # Update existing
            existing.code_hash = otp.code_hash
            existing.updated_at = datetime.now(timezone.utc)
            existing.is_used = otp.is_used
            existing.used_at = otp.used_at
        else:
            # Create new
            model = OtpCodeModel(
                id=otp.id,
                user_id=otp.user_id,
                original_code=None, # Don't persist plain text OTP
                code_hash=otp.code_hash,
                delivery_target=otp.delivery_target,
                delivery_method=otp.delivery_method.value,
                purpose=otp.purpose.value,
                expired_at=otp.expired_at,
                created_at=otp.created_at,
                updated_at=otp.updated_at,
                is_used=otp.is_used,
                used_at=otp.used_at,
                identifier=otp.identifier
            )
            self._session.add(model)
        
        return otp

    async def mark_used(self, otp_id: UUID) -> None:
        stmt = select(OtpCodeModel).where(OtpCodeModel.id == otp_id)
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        
        if model:
            model.is_used = True
            model.used_at = datetime.now(timezone.utc)
