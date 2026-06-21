from dataclasses import dataclass, field
from app.domain.factory.object.ValueObject import EnvirontmentType


@dataclass
class ServerConfig:
    environtment: EnvirontmentType
    debug: bool
    salter_key: str
    jwt_key: str
    hash_key: str
    allowed_origins: list[str] = field(default_factory=list)

    def is_production(self) -> bool:
        return self.environtment == EnvirontmentType.PRODUCTION

    def is_development(self) -> bool:
        return self.environtment == EnvirontmentType.DEVELOPMENT

    def is_debug_mode(self) -> bool:
        return self.debug

    def get_salter_key(self) -> str:
        return self.salter_key

    def get_allowed_origins(self) -> list[str]:
        return self.allowed_origins
