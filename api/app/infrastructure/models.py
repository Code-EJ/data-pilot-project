"""Declarative persistence models; mirrors the initial Alembic migration."""

from datetime import date, datetime
from decimal import Decimal

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


timestamp = postgresql.TIMESTAMP(timezone=True)


class UserModel(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(
        sa.BigInteger(), primary_key=True, autoincrement=True
    )
    name: Mapped[str] = mapped_column(sa.Text(), nullable=False)
    email: Mapped[str] = mapped_column(sa.Text(), nullable=False)
    password_hash: Mapped[str] = mapped_column(sa.Text(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        timestamp, nullable=False, server_default=sa.text("now()")
    )

    __table_args__ = (sa.UniqueConstraint("email", name="uq_users_email"),)


class OrganizationModel(Base):
    __tablename__ = "organizations"
    id: Mapped[int] = mapped_column(
        sa.BigInteger(), primary_key=True, autoincrement=True
    )
    name: Mapped[str] = mapped_column(sa.Text(), nullable=False)
    tax_id: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    active: Mapped[bool] = mapped_column(
        sa.Boolean(), nullable=False, server_default=sa.text("true")
    )
    created_by: Mapped[int] = mapped_column(sa.BigInteger(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        timestamp, nullable=False, server_default=sa.text("now()")
    )

    __table_args__ = (
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], name="fk_organizations_created_by_users"
        ),
    )


class MembershipModel(Base):
    __tablename__ = "memberships"
    id: Mapped[int] = mapped_column(
        sa.BigInteger(), primary_key=True, autoincrement=True
    )
    organization_id: Mapped[int] = mapped_column(sa.BigInteger(), nullable=False)
    user_id: Mapped[int] = mapped_column(sa.BigInteger(), nullable=False)
    role: Mapped[str] = mapped_column(sa.Text(), nullable=False)
    created_by: Mapped[int] = mapped_column(sa.BigInteger(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        timestamp, nullable=False, server_default=sa.text("now()")
    )

    __table_args__ = (
        sa.CheckConstraint("role IN ('admin', 'usuario')", name="ck_memberships_role"),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_memberships_organization",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_memberships_user"),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], name="fk_memberships_created_by_users"
        ),
        sa.UniqueConstraint(
            "organization_id", "user_id", name="uq_memberships_organization_user"
        ),
        sa.Index("ix_memberships_user_id", "user_id"),
    )


class BusinessUnitModel(Base):
    __tablename__ = "business_units"
    id: Mapped[int] = mapped_column(
        sa.BigInteger(), primary_key=True, autoincrement=True
    )
    organization_id: Mapped[int] = mapped_column(sa.BigInteger(), nullable=False)
    name: Mapped[str] = mapped_column(sa.Text(), nullable=False)
    active: Mapped[bool] = mapped_column(
        sa.Boolean(), nullable=False, server_default=sa.text("true")
    )

    __table_args__ = (
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_business_units_organization",
        ),
        sa.UniqueConstraint(
            "organization_id", "name", name="uq_business_units_organization_name"
        ),
    )


class ProductCategoryModel(Base):
    __tablename__ = "product_categories"
    id: Mapped[int] = mapped_column(
        sa.BigInteger(), primary_key=True, autoincrement=True
    )
    organization_id: Mapped[int] = mapped_column(sa.BigInteger(), nullable=False)
    name: Mapped[str] = mapped_column(sa.Text(), nullable=False)

    __table_args__ = (
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_product_categories_organization",
        ),
        sa.UniqueConstraint(
            "organization_id", "name", name="uq_product_categories_organization_name"
        ),
    )


class ImportBatchModel(Base):
    __tablename__ = "import_batches"
    id: Mapped[int] = mapped_column(
        sa.BigInteger(), primary_key=True, autoincrement=True
    )
    organization_id: Mapped[int] = mapped_column(sa.BigInteger(), nullable=False)
    file_name: Mapped[str] = mapped_column(sa.Text(), nullable=False)
    uploaded_by: Mapped[int] = mapped_column(sa.BigInteger(), nullable=False)
    uploaded_at: Mapped[datetime] = mapped_column(
        timestamp, nullable=False, server_default=sa.text("now()")
    )
    status: Mapped[str] = mapped_column(sa.Text(), nullable=False)
    total_records: Mapped[int] = mapped_column(sa.Integer(), nullable=False)
    valid_records: Mapped[int] = mapped_column(sa.Integer(), nullable=False)
    error_records: Mapped[int] = mapped_column(
        sa.Integer(), nullable=False, server_default=sa.text("0")
    )
    duplicate_records: Mapped[int] = mapped_column(
        sa.Integer(), nullable=False, server_default=sa.text("0")
    )

    __table_args__ = (
        sa.CheckConstraint(
            "status IN ('processing', 'completed', 'completed_with_errors', 'failed')",
            name="ck_import_batches_status",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_import_batches_organization",
        ),
        sa.ForeignKeyConstraint(
            ["uploaded_by"], ["users.id"], name="fk_import_batches_uploaded_by_users"
        ),
        sa.Index(
            "ix_import_batches_organization_uploaded_at",
            "organization_id",
            sa.text("uploaded_at DESC"),
        ),
    )


class ImportErrorModel(Base):
    __tablename__ = "import_errors"
    id: Mapped[int] = mapped_column(
        sa.BigInteger(), primary_key=True, autoincrement=True
    )
    organization_id: Mapped[int] = mapped_column(sa.BigInteger(), nullable=False)
    import_batch_id: Mapped[int] = mapped_column(sa.BigInteger(), nullable=False)
    kind: Mapped[str] = mapped_column(sa.Text(), nullable=False)
    row_number: Mapped[int] = mapped_column(sa.Integer(), nullable=False)
    column_name: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    error_message: Mapped[str] = mapped_column(sa.Text(), nullable=False)
    raw_value: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)

    __table_args__ = (
        sa.CheckConstraint(
            "kind IN ('error', 'duplicate')", name="ck_import_errors_kind"
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_import_errors_organization",
        ),
        sa.ForeignKeyConstraint(
            ["import_batch_id"],
            ["import_batches.id"],
            name="fk_import_errors_import_batch",
            ondelete="CASCADE",
        ),
    )


class SalesRecordModel(Base):
    __tablename__ = "sales_records"
    id: Mapped[int] = mapped_column(
        sa.BigInteger(), primary_key=True, autoincrement=True
    )
    organization_id: Mapped[int] = mapped_column(sa.BigInteger(), nullable=False)
    sale_date: Mapped[date] = mapped_column(sa.Date(), nullable=False)
    value: Mapped[Decimal] = mapped_column(sa.Numeric(12, 2), nullable=False)
    category_id: Mapped[int] = mapped_column(sa.BigInteger(), nullable=False)
    business_unit_id: Mapped[int] = mapped_column(sa.BigInteger(), nullable=False)
    client_name: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    notes: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    origin: Mapped[str] = mapped_column(sa.Text(), nullable=False)
    import_batch_id: Mapped[int | None] = mapped_column(sa.BigInteger(), nullable=True)
    created_by: Mapped[int] = mapped_column(sa.BigInteger(), nullable=False)
    updated_by: Mapped[int | None] = mapped_column(sa.BigInteger(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        timestamp, nullable=False, server_default=sa.text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        timestamp, nullable=False, server_default=sa.text("now()")
    )
    deleted_at: Mapped[datetime | None] = mapped_column(timestamp, nullable=True)

    __table_args__ = (
        sa.CheckConstraint(
            "origin IN ('import', 'manual')", name="ck_sales_records_origin"
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_sales_records_organization",
        ),
        sa.ForeignKeyConstraint(
            ["category_id"], ["product_categories.id"], name="fk_sales_records_category"
        ),
        sa.ForeignKeyConstraint(
            ["business_unit_id"],
            ["business_units.id"],
            name="fk_sales_records_business_unit",
        ),
        sa.ForeignKeyConstraint(
            ["import_batch_id"],
            ["import_batches.id"],
            name="fk_sales_records_import_batch",
        ),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], name="fk_sales_records_created_by_users"
        ),
        sa.ForeignKeyConstraint(
            ["updated_by"], ["users.id"], name="fk_sales_records_updated_by_users"
        ),
        sa.Index(
            "ix_sales_records_organization_sale_date_active",
            "organization_id",
            "sale_date",
            postgresql_where=sa.text("deleted_at IS NULL"),
        ),
        sa.Index(
            "ix_sales_records_organization_unit_category_active",
            "organization_id",
            "business_unit_id",
            "category_id",
            postgresql_where=sa.text("deleted_at IS NULL"),
        ),
    )


class SalesGoalModel(Base):
    __tablename__ = "sales_goals"
    id: Mapped[int] = mapped_column(
        sa.BigInteger(), primary_key=True, autoincrement=True
    )
    organization_id: Mapped[int] = mapped_column(sa.BigInteger(), nullable=False)
    business_unit_id: Mapped[int] = mapped_column(sa.BigInteger(), nullable=False)
    category_id: Mapped[int] = mapped_column(sa.BigInteger(), nullable=False)
    year: Mapped[int] = mapped_column(sa.Integer(), nullable=False)
    month: Mapped[int] = mapped_column(sa.Integer(), nullable=False)
    target_value: Mapped[Decimal] = mapped_column(sa.Numeric(12, 2), nullable=False)
    updated_by: Mapped[int] = mapped_column(sa.BigInteger(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        timestamp, nullable=False, server_default=sa.text("now()")
    )

    __table_args__ = (
        sa.CheckConstraint("month BETWEEN 1 AND 12", name="ck_sales_goals_month"),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_sales_goals_organization",
        ),
        sa.ForeignKeyConstraint(
            ["business_unit_id"],
            ["business_units.id"],
            name="fk_sales_goals_business_unit",
        ),
        sa.ForeignKeyConstraint(
            ["category_id"], ["product_categories.id"], name="fk_sales_goals_category"
        ),
        sa.ForeignKeyConstraint(
            ["updated_by"], ["users.id"], name="fk_sales_goals_updated_by_users"
        ),
        sa.UniqueConstraint(
            "organization_id",
            "business_unit_id",
            "category_id",
            "year",
            "month",
            name="uq_sales_goals_organization_unit_category_period",
        ),
    )
