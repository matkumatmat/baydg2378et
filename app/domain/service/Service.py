from dataclasses import dataclass
from datetime import datetime
from uuid import UUID
from app.domain.factory.object.ValueObject import ServiceTier, ServiceStatus


@dataclass
class ServiceDetails:
    id: UUID
    description: str
    features: list[str]
    support_contact: str
    terms_of_service_url: str
    privacy_policy_url: str
    created_at: datetime
    updated_at: datetime

    def has_feature(self, feature: str) -> bool:
        return feature in self.features

    def is_premium_service(self) -> bool:
        return ServiceTier.PREMIUM.value in self.features

    def is_enterprise_service(self) -> bool:
        return ServiceTier.ENTERPRISE.value in self.features

    def is_standard_service(self) -> bool:
        return ServiceTier.STANDARD.value in self.features


@dataclass
class Service:
    id: UUID
    name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    service_status: ServiceStatus
    service_tier: ServiceTier
    service_details: ServiceDetails | None

    def is_active_service(self) -> bool:
        return self.is_active and self.service_status == ServiceStatus.ACTIVE
