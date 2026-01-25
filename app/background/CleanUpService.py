# app/background/CleanupService.py
import asyncio
from datetime import datetime, timedelta
from sqlalchemy import select, and_

class CleanupService:
    def __init__(self, db_connection, cleanup_interval_minutes=60):
        self.db_connection = db_connection
        self.cleanup_interval = cleanup_interval_minutes * 60
        self.is_running = False
        
    async def start(self):
        """Start background cleanup service"""
        self.is_running = True
        while self.is_running:
            await self.cleanup_expired_data()
            await asyncio.sleep(self.cleanup_interval)
    
    async def stop(self):
        """Stop background cleanup service"""
        self.is_running = False
    
    async def cleanup_expired_data(self):
        """Cleanup expired sessions and OTPs from database"""
        async with self.db_connection.get_session() as session:
            # Cleanup expired sessions
            from app.infrastructure.database.models import SessionModel
            stmt = select(SessionModel).where(
                SessionModel.expired_at < datetime.utcnow(),
                SessionModel.deleted_at.is_(None)
            )
            result = await session.execute(stmt)
            expired_sessions = result.scalars().all()
            
            for expired_session in expired_sessions:
                expired_session.deleted_at = datetime.utcnow()
            
            # Cleanup used OTPs older than 7 days
            from app.infrastructure.database.models import OtpCodeModel
            stmt = select(OtpCodeModel).where(
                and_(
                    OtpCodeModel.is_used == True,
                    OtpCodeModel.used_at < datetime.utcnow() - timedelta(days=7)
                )
            )
            result = await session.execute(stmt)
            old_otps = result.scalars().all()
            
            for old_otp in old_otps:
                old_otp.deleted_at = datetime.utcnow()
            
            await session.commit()
            
            return len(expired_sessions) + len(old_otps)
    
    async def cleanup_orphaned_data(self):
        """Cleanup orphaned data (optional)"""
        # Implement based on your business logic
        pass