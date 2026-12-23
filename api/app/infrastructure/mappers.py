"""Explicit conversion from domain entities to persisted rows and back."""

from app.domain.entities.organization import Organization
from app.domain.entities.user import User
from app.infrastructure.models import OrganizationModel, UserModel


def user_to_model(user: User) -> UserModel:
    return UserModel(
        id=user.id,
        name=user.name,
        email=user.email,
        password_hash=user.password_hash,
        created_at=user.created_at,
    )


def user_to_entity(model: UserModel) -> User:
    return User(
        id=model.id,
        name=model.name,
        email=model.email,
        password_hash=model.password_hash,
        created_at=model.created_at,
    )


def organization_to_model(organization: Organization) -> OrganizationModel:
    return OrganizationModel(
        id=organization.id,
        name=organization.name,
        tax_id=organization.tax_id,
        active=organization.active,
        created_by=organization.created_by,
        created_at=organization.created_at,
    )


def organization_to_entity(model: OrganizationModel) -> Organization:
    return Organization(
        id=model.id,
        name=model.name,
        tax_id=model.tax_id,
        active=model.active,
        created_by=model.created_by,
        created_at=model.created_at,
    )
