from abc import ABC, abstractmethod
from app.application.user.login.LoginDTO import LoginRequestDTO, LoginResponseDTO, ValidateLoginOtpDTO


class ILoginUser(ABC):
    @abstractmethod
    async def initiate_login(self, request: LoginRequestDTO) -> LoginResponseDTO:
        pass

    @abstractmethod
    async def verify_login(self, request: ValidateLoginOtpDTO) -> LoginResponseDTO:
        pass
