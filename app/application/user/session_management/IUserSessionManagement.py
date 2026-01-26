from abc import ABC, abstractmethod
from uuid import UUID

class IUserSessionManagement(ABC):
    @abstractmethod
    async def revoke_session(self, session_id: UUID, user_id: UUID) -> None:
        """
        Revokes a user session.
        """
        pass

    @abstractmethod
    async def revoke_all_user_sessions(self, user_id: UUID) -> int:
        """
        Revokes all active sessions for a user.
        Returns the number of sessions revoked.
        """
        pass
