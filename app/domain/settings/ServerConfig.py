from dataclasses import dataclass
from app.domain.factory.object.ValueObject import EnvirontmentType

@dataclass
class ServerConfig:
    environtment: EnvirontmentType
    debug: bool
    salter_key: str
    jwt_key: str
    hash_key: str

    def is_production(self) -> bool:
        return self.environtment == EnvirontmentType.PRODUCTION
    def is_development(self) -> bool:
        return self.environtment == EnvirontmentType.DEVELOPMENT
    def is_debug_mode(self) -> bool:
        return self.debug
    def get_salter_key(self) -> str:
        return self.salter_key