
"""Unit tests for tenant and user models."""

import uuid
from sqlalchemy import event
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from src.database.base import Base
from src.database.models import Tenant, User


@pytest.fixture
def db_session():
    """Create an isolated in-memory database."""

    test_engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(test_engine, "connect")
    def enable_foreign_keys(connection, record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
        
        
    Base.metadata.create_all(test_engine)

    with Session(test_engine) as session:
        yield session

    test_engine.dispose()


def test_tenant_creation(db_session):
    tenant = Tenant(
        name="ABC Technologies",
        slug="abc-technologies",
    )

    db_session.add(tenant)
    db_session.commit()

    result = db_session.get(Tenant, tenant.id)

    assert result is not None
    assert result.name == "ABC Technologies"
    assert result.slug == "abc-technologies"
    assert result.is_active is True


def test_tenant_uuid_generation(db_session):
    tenant = Tenant(
        name="Test Organization",
        slug="test-org",
    )

    db_session.add(tenant)
    db_session.flush()

    assert isinstance(tenant.id, uuid.UUID)


def test_duplicate_tenant_slug_rejected(db_session):
    first = Tenant(name="Organization One", slug="org-one")
    second = Tenant(name="Organization Two", slug="org-one")

    db_session.add(first)
    db_session.commit()

    db_session.add(second)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()


def test_user_creation(db_session):
    tenant = Tenant(
        name="ABC Technologies",
        slug="abc",
    )

    db_session.add(tenant)
    db_session.flush()

    user = User(
        tenant_id=tenant.id,
        email="employee@abc.com",
        full_name="Test Employee",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()

    result = db_session.get(User, user.id)

    assert result is not None
    assert result.email == "employee@abc.com"
    assert result.tenant_id == tenant.id


def test_user_requires_tenant(db_session):
    user = User(
        tenant_id=uuid.uuid4(),
        email="employee@example.com",
        full_name="Employee",
    )

    db_session.add(user)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()


def test_same_email_allowed_in_different_tenants(db_session):
    tenant_one = Tenant(name="Organization One", slug="org-one")
    tenant_two = Tenant(name="Organization Two", slug="org-two")

    db_session.add_all([tenant_one, tenant_two])
    db_session.flush()

    user_one = User(
        tenant_id=tenant_one.id,
        email="employee@example.com",
        full_name="Employee One",
    )

    user_two = User(
        tenant_id=tenant_two.id,
        email="employee@example.com",
        full_name="Employee Two",
    )

    db_session.add_all([user_one, user_two])
    db_session.commit()

    assert user_one.id != user_two.id


def test_duplicate_email_rejected_within_tenant(db_session):
    tenant = Tenant(name="Organization", slug="organization")
    db_session.add(tenant)
    db_session.flush()

    first = User(
        tenant_id=tenant.id,
        email="employee@example.com",
        full_name="Employee One",
    )

    second = User(
        tenant_id=tenant.id,
        email="employee@example.com",
        full_name="Employee Two",
    )

    db_session.add(first)
    db_session.commit()

    db_session.add(second)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()


def test_tenant_user_relationship(db_session):
    tenant = Tenant(name="ABC Technologies", slug="abc")
    db_session.add(tenant)
    db_session.flush()

    user = User(
        tenant_id=tenant.id,
        email="user@abc.com",
        full_name="Test User",
    )

    db_session.add(user)
    db_session.commit()

    db_session.expire_all()

    result = db_session.get(Tenant, tenant.id)

    assert result is not None
    assert len(result.users) == 1
    assert result.users[0].email == "user@abc.com"


def test_timestamp_fields(db_session):
    tenant = Tenant(name="ABC", slug="abc")
    db_session.add(tenant)
    db_session.commit()

    assert tenant.created_at is not None
    assert tenant.updated_at is not None


def test_tenant_uuid_is_unique(db_session):
    first = Tenant(name="Organization One", slug="one")
    second = Tenant(name="Organization Two", slug="two")

    db_session.add_all([first, second])
    db_session.commit()

    assert first.id != second.id


def test_models_registered():
    assert "tenants" in Base.metadata.tables
    assert "users" in Base.metadata.tables

    assert User.__table__.c.tenant_id.foreign_keys
