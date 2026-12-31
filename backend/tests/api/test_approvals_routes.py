from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.main import app
from app.api.dependencies import get_current_user
from app.api.routes import approvals as approvals_routes


@pytest.fixture
def authenticated_approval_client(client, fake_db):
    user = SimpleNamespace(id=uuid4())

    def override_current_user():
        return user

    app.dependency_overrides[get_current_user] = override_current_user

    yield client, fake_db, user

    app.dependency_overrides.pop(get_current_user, None)


def test_approval_list_requires_authentication(client):
    response = client.get("/api/v1/approvals")

    assert response.status_code == 401


def test_approval_list_returns_empty_list_for_authenticated_user(
    authenticated_approval_client,
):
    client, fake_db, _ = authenticated_approval_client

    fake_db.scalars = lambda statement: SimpleNamespace(all=lambda: [])

    response = client.get("/api/v1/approvals")

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("action", ["detail", "approve", "reject"])
def test_user_cannot_access_another_users_approval(
    authenticated_approval_client,
    action,
):
    client, fake_db, _ = authenticated_approval_client
    fake_db.scalar = lambda statement: None

    approval_id = uuid4()

    if action == "detail":
        response = client.get(f"/api/v1/approvals/{approval_id}")
    elif action == "approve":
        response = client.post(
            f"/api/v1/approvals/{approval_id}/approve",
            json={},
        )
    else:
        response = client.post(
            f"/api/v1/approvals/{approval_id}/reject",
            json={},
        )

    assert response.status_code == 404


def test_user_cannot_resume_another_users_checkpoint(
    authenticated_approval_client,
    monkeypatch,
):
    client, fake_db, _ = authenticated_approval_client
    fake_db.scalar = lambda statement: None

    def fail_if_resume_called(*args, **kwargs):
        pytest.fail("Resume service must not run for an unowned checkpoint")

    monkeypatch.setattr(
        approvals_routes,
        "resume_approved_investigation",
        fail_if_resume_called,
    )

    checkpoint_id = uuid4()

    response = client.post(
        f"/api/v1/approvals/checkpoints/{checkpoint_id}/resume"
    )

    assert response.status_code == 404