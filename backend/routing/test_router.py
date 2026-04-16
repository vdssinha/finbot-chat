"""
Unit tests for semantic router + role intersection logic.

The SemanticRouter (_router) is patched in every test so no model
download or network call is needed.

Usage:
    python -m pytest backend/routing/test_router.py -v
"""
from unittest.mock import MagicMock, patch

import pytest


def _mock_router(route_name: str | None):
    """Return a context manager that patches _router to return route_name."""
    mock = MagicMock()
    result = MagicMock()
    result.name = route_name
    mock.return_value = result
    return patch("backend.routing.router._router", mock)


class TestRouteQuery:
    def test_finance_user_finance_route_allowed(self):
        from backend.routing.router import route_query
        with _mock_router("finance_route"):
            r = route_query("What is our Q3 revenue?", "finance")
        assert r["allowed"] is True
        assert "finance" in r["collections"]
        assert r["route"] == "finance_route"

    def test_finance_user_gets_general_alongside_finance(self):
        from backend.routing.router import route_query
        with _mock_router("finance_route"):
            r = route_query("What is our budget allocation?", "finance")
        assert "general" in r["collections"]
        assert "finance" in r["collections"]

    def test_engineering_user_finance_route_denied(self):
        from backend.routing.router import route_query
        with _mock_router("finance_route"):
            r = route_query("What is the Q3 revenue?", "engineering")
        assert r["allowed"] is False
        assert r["collections"] is None
        assert "engineering" in r["message"].lower() or "access" in r["message"].lower()

    def test_c_level_finance_route_allowed(self):
        from backend.routing.router import route_query
        with _mock_router("finance_route"):
            r = route_query("What is our EBITDA?", "c_level")
        assert r["allowed"] is True
        assert "finance" in r["collections"]

    def test_employee_engineering_route_denied(self):
        from backend.routing.router import route_query
        with _mock_router("engineering_route"):
            r = route_query("How does the payment service work?", "employee")
        assert r["allowed"] is False

    def test_marketing_user_marketing_route_allowed(self):
        from backend.routing.router import route_query
        with _mock_router("marketing_route"):
            r = route_query("What campaigns ran in Q2?", "marketing")
        assert r["allowed"] is True
        assert "marketing" in r["collections"]

    def test_hr_user_hr_route_allowed(self):
        from backend.routing.router import route_query
        with _mock_router("hr_general_route"):
            r = route_query("What are employee salary ranges?", "hr")
        assert r["allowed"] is True
        assert "hr" in r["collections"]

    def test_employee_hr_route_allowed_but_no_hr_collection(self):
        """Employee hits hr_general_route but RBAC blocks hr collection at retrieval."""
        from backend.routing.router import route_query
        with _mock_router("hr_general_route"):
            r = route_query("What is the leave policy?", "employee")
        assert r["allowed"] is True
        assert "hr" not in r["collections"]
        assert "general" in r["collections"]

    def test_no_route_falls_back_to_accessible_collections(self):
        from backend.routing.router import route_query
        with _mock_router(None):
            r = route_query("Tell me about FinSolve", "employee")
        assert r["allowed"] is True
        assert r["collections"] == ["general"]

    def test_cross_department_returns_all_accessible(self):
        from backend.routing.router import route_query
        with _mock_router("cross_department_route"):
            r = route_query("Give me an overview of all departments", "finance")
        assert r["allowed"] is True
        assert "general" in r["collections"]
        assert "finance" in r["collections"]

    def test_c_level_cross_department_gets_all(self):
        from backend.routing.router import route_query
        with _mock_router("cross_department_route"):
            r = route_query("Summary of all departments", "c_level")
        assert r["allowed"] is True
        expected = {"general", "finance", "engineering", "marketing", "hr"}
        assert expected.issubset(set(r["collections"]))

    def test_denied_message_contains_role(self):
        from backend.routing.router import route_query
        with _mock_router("engineering_route"):
            r = route_query("What is the system architecture?", "marketing")
        assert r["allowed"] is False
        assert "marketing" in r["message"].lower()
