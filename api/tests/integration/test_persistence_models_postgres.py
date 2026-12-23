import os
import subprocess
import sys
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from sqlalchemy.schema import CreateSchema, DropSchema

from app.domain.entities.organization import Organization
from app.domain.entities.user import User
from app.infrastructure.mappers import (
    organization_to_entity,
    organization_to_model,
    user_to_entity,
    user_to_model,
)
from app.infrastructure.models import (
    BusinessUnitModel,
    OrganizationModel,
    ProductCategoryModel,
    SalesRecordModel,
    UserModel,
)
from app.infrastructure.repositories.sqlalchemy_user_repository import (
    SqlAlchemyUserRepository,
)


URL_TEST = "postgresql+psycopg://usuario_teste:senha_secreta@localhost:5433/uow_db"


@pytest.fixture
def migrated_factory():
    engine = create_engine(URL_TEST, connect_args={"connect_timeout": 5})
    schema = f"test_models_{uuid4().hex}"
    isolated = None
    try:
        with engine.begin() as conn:
            conn.execute(CreateSchema(schema))
        try:
            isolated_url = make_url(URL_TEST).update_query_dict(
                {"options": f"-csearch_path={schema}"}
            )
            env = dict(
                os.environ,
                DATABASE_URL=isolated_url.render_as_string(hide_password=False),
            )
            subprocess.run(
                [sys.executable, "-m", "alembic", "upgrade", "head"],
                env=env,
                check=True,
            )
            subprocess.run(
                [sys.executable, "-m", "alembic", "check"], env=env, check=True
            )
            isolated = create_engine(isolated_url, connect_args={"connect_timeout": 5})
            yield sessionmaker(bind=isolated)
        finally:
            if isolated is not None:
                isolated.dispose()
            with engine.begin() as conn:
                conn.execute(DropSchema(schema, cascade=True))
    finally:
        engine.dispose()


def test_migrated_user_organization_and_sale_preserve_types(migrated_factory):
    stamp = datetime(2026, 8, 21, 12, 30, 0, tzinfo=timezone.utc)
    user = User(101, "Rafa", "rafa@example.com", "hash", stamp)
    org = Organization(201, "Empresa", None, True, user.id, stamp)
    with migrated_factory() as session:
        session.add(user_to_model(user))
        session.flush()
        session.add(organization_to_model(org))
        session.flush()
        unit = BusinessUnitModel(organization_id=org.id, name="Unidade")
        category = ProductCategoryModel(organization_id=org.id, name="Serviço")
        session.add_all([unit, category])
        session.flush()
        sale = SalesRecordModel(
            organization_id=org.id,
            sale_date=date(2026, 8, 22),
            value=Decimal("1234567890.12"),
            category_id=category.id,
            business_unit_id=unit.id,
            origin="manual",
            created_by=user.id,
        )
        session.add(sale)
        session.commit()
    # Fresh Session proves persistence and not identity map/cache.
    with migrated_factory() as session:
        assert user_to_entity(session.get(UserModel, user.id)) == user
        assert (
            SqlAlchemyUserRepository(session).get_by_email(" RAFA@EXAMPLE.COM ") == user
        )
        assert organization_to_entity(session.get(OrganizationModel, org.id)) == org
        sale = session.scalar(
            select(SalesRecordModel).where(
                SalesRecordModel.organization_id == org.id,
                SalesRecordModel.deleted_at.is_(None),
            )
        )
        assert sale.value == Decimal("1234567890.12") and isinstance(
            sale.value, Decimal
        )
        assert sale.sale_date == date(2026, 8, 22)
        assert sale.created_at.tzinfo is not None and sale.updated_at.tzinfo is not None
