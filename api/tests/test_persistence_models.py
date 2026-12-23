import subprocess
import sys
from datetime import datetime, timezone

from app.domain.entities.organization import Organization
from app.domain.entities.user import User
from app.infrastructure.mappers import (
    organization_to_entity,
    organization_to_model,
    user_to_entity,
    user_to_model,
)
from app.infrastructure.models import Base


def test_models_cover_all_initial_migration_tables():
    assert set(Base.metadata.tables) == {
        "users",
        "organizations",
        "memberships",
        "business_units",
        "product_categories",
        "import_batches",
        "import_errors",
        "sales_records",
        "sales_goals",
    }


def test_user_entity_mapping_roundtrip():
    entity = User(1, "Rafa", "rafa@example.com", "hash", datetime.now(timezone.utc))
    assert user_to_entity(user_to_model(entity)) == entity


def test_organization_entity_mapping_roundtrip():
    entity = Organization(1, "Empresa", None, True, 1, datetime.now(timezone.utc))
    assert organization_to_entity(organization_to_model(entity)) == entity


def test_domain_modules_do_not_load_sqlalchemy_fastapi_or_infrastructure():
    code = """
import importlib, pkgutil, sys
import app.domain
for mod in pkgutil.walk_packages(app.domain.__path__, 'app.domain.'):
    importlib.import_module(mod.name)
for name in sys.modules:
    assert not name.startswith(('sqlalchemy', 'fastapi', 'app.infrastructure')), name
"""
    subprocess.run([sys.executable, "-c", code], check=True)
