"""
Unit tests for auth: user CRUD, token lifecycle, access guards.

Usage:
    pytest backend/tests/test_auth.py -v
"""
import sqlite3
import pytest
from fastapi import HTTPException

import backend.api.auth as auth


def _token_exists(token: str) -> bool:
    with auth._db() as conn:
        row = conn.execute("SELECT 1 FROM tokens WHERE token = ?", (token,)).fetchone()
    return row is not None


@pytest.fixture(autouse=True)
def restore_user_store():
    """Snapshot and restore the SQLite users/tokens tables after each test."""
    with auth._db() as conn:
        users_snapshot  = conn.execute("SELECT username, password, role FROM users").fetchall()
        tokens_snapshot = conn.execute("SELECT token, username, role, session_id FROM tokens").fetchall()

    yield

    with auth._db() as conn:
        conn.execute("DELETE FROM tokens")
        conn.execute("DELETE FROM users")
        conn.executemany(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            [(r["username"], r["password"], r["role"]) for r in users_snapshot],
        )
        conn.executemany(
            "INSERT INTO tokens (token, username, role, session_id) VALUES (?, ?, ?, ?)",
            [(r["token"], r["username"], r["role"], r["session_id"]) for r in tokens_snapshot],
        )


# ---------------------------------------------------------------------------
# list_users
# ---------------------------------------------------------------------------
class TestListUsers:
    def test_returns_all_six_demo_users(self):
        names = {u["username"] for u in auth.list_users()}
        assert {"alice", "bob", "carol", "dave", "frank", "eve"}.issubset(names)

    def test_each_user_has_required_fields(self):
        for user in auth.list_users():
            assert "username" in user
            assert "role" in user
            assert "accessible_collections" in user

    def test_accessible_collections_is_list(self):
        for user in auth.list_users():
            assert isinstance(user["accessible_collections"], list)

    def test_employee_has_only_general(self):
        alice = next(u for u in auth.list_users() if u["username"] == "alice")
        assert alice["accessible_collections"] == ["general"]

    def test_hr_user_has_general_and_hr(self):
        frank = next(u for u in auth.list_users() if u["username"] == "frank")
        assert set(frank["accessible_collections"]) == {"general", "hr"}

    def test_c_level_has_all_collections(self):
        eve = next(u for u in auth.list_users() if u["username"] == "eve")
        assert set(eve["accessible_collections"]) == {"general", "finance", "engineering", "marketing", "hr"}


# ---------------------------------------------------------------------------
# create_user
# ---------------------------------------------------------------------------
class TestCreateUser:
    def test_creates_user_with_valid_role(self):
        user = auth.create_user("newuser", "pass123", "finance")
        assert user["username"] == "newuser"
        assert user["role"] == "finance"

    def test_created_user_has_correct_collections(self):
        user = auth.create_user("finuser", "pass", "finance")
        assert set(user["accessible_collections"]) == {"general", "finance"}

    def test_hr_role_creation(self):
        user = auth.create_user("hruser", "pass", "hr")
        assert set(user["accessible_collections"]) == {"general", "hr"}

    def test_duplicate_username_raises_409(self):
        with pytest.raises(HTTPException) as exc:
            auth.create_user("alice", "newpass", "employee")
        assert exc.value.status_code == 409

    def test_invalid_role_raises_400(self):
        with pytest.raises(HTTPException) as exc:
            auth.create_user("ghost", "pass", "superadmin")
        assert exc.value.status_code == 400

    def test_created_user_persisted_in_store(self):
        auth.create_user("newpersist", "pass", "marketing")
        names = {u["username"] for u in auth.list_users()}
        assert "newpersist" in names


# ---------------------------------------------------------------------------
# delete_user
# ---------------------------------------------------------------------------
class TestDeleteUser:
    def test_deletes_existing_user(self):
        auth.create_user("tempuser", "pass", "employee")
        auth.delete_user("tempuser")
        names = {u["username"] for u in auth.list_users()}
        assert "tempuser" not in names

    def test_nonexistent_user_raises_404(self):
        with pytest.raises(HTTPException) as exc:
            auth.delete_user("ghost_user_xyz")
        assert exc.value.status_code == 404

    def test_deleting_user_invalidates_token(self):
        auth.create_user("tokuser", "pass", "employee")
        token, _ = auth.authenticate("tokuser", "pass")
        assert _token_exists(token)
        auth.delete_user("tokuser")
        assert not _token_exists(token)

    def test_other_tokens_unaffected_by_delete(self):
        alice_token, _ = auth.authenticate("alice", "password123")
        auth.create_user("tempuser2", "pass", "employee")
        auth.delete_user("tempuser2")
        assert _token_exists(alice_token)


# ---------------------------------------------------------------------------
# authenticate
# ---------------------------------------------------------------------------
class TestAuthenticate:
    def test_valid_credentials_return_token_and_data(self):
        token, data = auth.authenticate("alice", "password123")
        assert isinstance(token, str) and len(token) > 0
        assert data["username"] == "alice"
        assert data["role"] == "employee"

    def test_token_stored_after_login(self):
        token, _ = auth.authenticate("bob", "password123")
        assert _token_exists(token)

    def test_session_id_assigned(self):
        token, data = auth.authenticate("carol", "password123")
        assert "session_id" in data and data["session_id"]

    def test_wrong_password_raises_401(self):
        with pytest.raises(HTTPException) as exc:
            auth.authenticate("alice", "wrongpassword")
        assert exc.value.status_code == 401

    def test_unknown_user_raises_401(self):
        with pytest.raises(HTTPException) as exc:
            auth.authenticate("nobody", "password123")
        assert exc.value.status_code == 401

    def test_multiple_logins_generate_distinct_tokens(self):
        token1, _ = auth.authenticate("alice", "password123")
        token2, _ = auth.authenticate("alice", "password123")
        assert token1 != token2


# ---------------------------------------------------------------------------
# VALID_ROLES
# ---------------------------------------------------------------------------
class TestValidRoles:
    def test_all_six_roles_present(self):
        assert {"employee", "finance", "engineering", "marketing", "hr", "c_level"}.issubset(auth.VALID_ROLES)

    def test_spurious_role_not_present(self):
        assert "superadmin" not in auth.VALID_ROLES
