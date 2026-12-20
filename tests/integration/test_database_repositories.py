
"""Integration tests for database repositories."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from sqlalchemy import event
from src.database.base import Base
from src.database.repositories import TenantRepository, UserRepository


@pytest.fixture
def db_session():
    """Provide an isolated database session."""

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


def test_create_and_retrieve_tenant(db_session):
    repository = TenantRepository(db_session)

    tenant = repository.create(
        name="ABC Technologies",
        slug="ABC-Technologies",
    )

    db_session.commit()

    result = repository.get_by_slug("abc-technologies")

    assert result is not None
    assert result.id == tenant.id


def test_get_tenant_by_id(db_session):
    repository = TenantRepository(db_session)

    tenant = repository.create(
        name="Test Organization",
        slug="test-org",
    )

    db_session.commit()

    result = repository.get_by_id(tenant.id)

    assert result is not None
    assert result.name == "Test Organization"


def test_list_tenants(db_session):
    repository = TenantRepository(db_session)

    repository.create("Organization One", "org-one")
    repository.create("Organization Two", "org-two")

    db_session.commit()

    results = repository.list_all(limit=10)

    assert len(results) == 2


def test_tenant_pagination(db_session):
    repository = TenantRepository(db_session)

    repository.create("Organization One", "org-one")
    repository.create("Organization Two", "org-two")

    db_session.commit()

    results = repository.list_all(limit=1, offset=0)

    assert len(results) == 1


def test_update_tenant_status(db_session):
    repository = TenantRepository(db_session)

    tenant = repository.create("Organization", "organization")
    db_session.commit()

    updated = repository.update_status(tenant, False)

    assert updated.is_active is False


def test_create_user(db_session):
    tenant_repository = TenantRepository(db_session)
    user_repository = UserRepository(db_session)

    tenant = tenant_repository.create(
        "ABC Technologies",
        "abc",
    )

    user = user_repository.create(
        tenant_id=tenant.id,
        email="EMPLOYEE@ABC.COM",
        full_name="Test Employee",
    )

    db_session.commit()

    assert user.email == "employee@abc.com"
    assert user.tenant_id == tenant.id


def test_retrieve_user_by_email(db_session):
    tenant_repository = TenantRepository(db_session)
    user_repository = UserRepository(db_session)

    tenant = tenant_repository.create("ABC", "abc")

    user_repository.create(
        tenant_id=tenant.id,
        email="employee@abc.com",
        full_name="Employee",
    )

    db_session.commit()

    result = user_repository.get_by_email(
        tenant.id,
        "EMPLOYEE@ABC.COM",
    )

    assert result is not None
    assert result.full_name == "Employee"


def test_user_lookup_is_tenant_scoped(db_session):
    tenant_repository = TenantRepository(db_session)
    user_repository = UserRepository(db_session)

    tenant_one = tenant_repository.create("One", "one")
    tenant_two = tenant_repository.create("Two", "two")

    user_repository.create(
        tenant_id=tenant_one.id,
        email="employee@example.com",
        full_name="Employee",
    )

    db_session.commit()

    result = user_repository.get_by_email(
        tenant_two.id,
        "employee@example.com",
    )

    assert result is None


def test_list_users_by_tenant(db_session):
    tenant_repository = TenantRepository(db_session)
    user_repository = UserRepository(db_session)

    tenant = tenant_repository.create("ABC", "abc")

    user_repository.create(
        tenant_id=tenant.id,
        email="one@example.com",
        full_name="One",
    )

    user_repository.create(
        tenant_id=tenant.id,
        email="two@example.com",
        full_name="Two",
    )

    db_session.commit()

    results = user_repository.list_by_tenant(tenant.id)

    assert len(results) == 2


def test_delete_user(db_session):
    tenant_repository = TenantRepository(db_session)
    user_repository = UserRepository(db_session)

    tenant = tenant_repository.create("ABC", "abc")

    user = user_repository.create(
        tenant_id=tenant.id,
        email="employee@example.com",
        full_name="Employee",
    )

    user_id = user.id
    db_session.commit()

    user_repository.delete(user)
    db_session.commit()

    assert user_repository.get_by_id(user_id) is None

def test_invalid_pagination(db_session):
    repository = TenantRepository(db_session)

    with pytest.raises(ValueError):
        repository.list_all(limit=0)

    with pytest.raises(ValueError):
        repository.list_all(offset=-1)
