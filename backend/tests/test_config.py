"""
Unit tests for the centralized config module.

Validates that role/collection mappings are consistent and that
all config values are present.

Usage:
    python -m pytest backend/ingestion/test_config.py -v
"""
import pytest

from backend.ingestion.config import (
    COLLECTION_ACCESS_ROLES,
    DIR_TO_COLLECTION,
    EMBED_BATCH_SIZE,
    EMBEDDING_DIM,
    EMBEDDING_MODEL,
    LLM_PROVIDER,
    QDRANT_COLLECTION,
    ROLE_ACCESSIBLE_COLLECTIONS,
)

ALL_COLLECTIONS = {"general", "finance", "engineering", "marketing", "hr"}
ALL_ROLES       = {"employee", "finance", "engineering", "marketing", "hr", "c_level"}


# ---------------------------------------------------------------------------
# COLLECTION_ACCESS_ROLES
# ---------------------------------------------------------------------------
class TestCollectionAccessRoles:
    def test_all_five_collections_defined(self):
        assert set(COLLECTION_ACCESS_ROLES.keys()) == ALL_COLLECTIONS

    def test_general_accessible_by_all_roles(self):
        assert set(COLLECTION_ACCESS_ROLES["general"]) == ALL_ROLES

    def test_finance_only_finance_and_clevel(self):
        assert set(COLLECTION_ACCESS_ROLES["finance"]) == {"finance", "c_level"}

    def test_engineering_only_engineering_and_clevel(self):
        assert set(COLLECTION_ACCESS_ROLES["engineering"]) == {"engineering", "c_level"}

    def test_marketing_only_marketing_and_clevel(self):
        assert set(COLLECTION_ACCESS_ROLES["marketing"]) == {"marketing", "c_level"}

    def test_hr_only_hr_and_clevel(self):
        assert set(COLLECTION_ACCESS_ROLES["hr"]) == {"hr", "c_level"}

    def test_employee_cannot_access_hr(self):
        assert "employee" not in COLLECTION_ACCESS_ROLES["hr"]

    def test_employee_cannot_access_finance(self):
        assert "employee" not in COLLECTION_ACCESS_ROLES["finance"]


# ---------------------------------------------------------------------------
# ROLE_ACCESSIBLE_COLLECTIONS
# ---------------------------------------------------------------------------
class TestRoleAccessibleCollections:
    def test_all_six_roles_defined(self):
        assert set(ROLE_ACCESSIBLE_COLLECTIONS.keys()) == ALL_ROLES

    def test_employee_only_general(self):
        assert ROLE_ACCESSIBLE_COLLECTIONS["employee"] == ["general"]

    def test_finance_has_general_and_finance(self):
        assert set(ROLE_ACCESSIBLE_COLLECTIONS["finance"]) == {"general", "finance"}

    def test_engineering_has_general_and_engineering(self):
        assert set(ROLE_ACCESSIBLE_COLLECTIONS["engineering"]) == {"general", "engineering"}

    def test_marketing_has_general_and_marketing(self):
        assert set(ROLE_ACCESSIBLE_COLLECTIONS["marketing"]) == {"general", "marketing"}

    def test_hr_has_general_and_hr(self):
        assert set(ROLE_ACCESSIBLE_COLLECTIONS["hr"]) == {"general", "hr"}

    def test_clevel_has_all_collections(self):
        assert set(ROLE_ACCESSIBLE_COLLECTIONS["c_level"]) == ALL_COLLECTIONS

    def test_employee_no_hr_access(self):
        assert "hr" not in ROLE_ACCESSIBLE_COLLECTIONS["employee"]

    def test_finance_no_engineering_access(self):
        assert "engineering" not in ROLE_ACCESSIBLE_COLLECTIONS["finance"]

    def test_hr_no_finance_access(self):
        assert "finance" not in ROLE_ACCESSIBLE_COLLECTIONS["hr"]


# ---------------------------------------------------------------------------
# Bidirectional consistency
# ---------------------------------------------------------------------------
class TestConsistency:
    def test_every_role_collection_exists_in_access_roles(self):
        for role, colls in ROLE_ACCESSIBLE_COLLECTIONS.items():
            for coll in colls:
                assert coll in COLLECTION_ACCESS_ROLES, \
                    f"Collection '{coll}' for role '{role}' missing from COLLECTION_ACCESS_ROLES"

    def test_every_role_can_access_its_collections(self):
        for role, colls in ROLE_ACCESSIBLE_COLLECTIONS.items():
            for coll in colls:
                assert role in COLLECTION_ACCESS_ROLES[coll], \
                    f"Role '{role}' not listed in COLLECTION_ACCESS_ROLES['{coll}']"

    def test_dir_to_collection_covers_all_collections(self):
        assert set(DIR_TO_COLLECTION.values()) == ALL_COLLECTIONS

    def test_dir_names_match_collection_names(self):
        for dir_name, coll_name in DIR_TO_COLLECTION.items():
            assert dir_name == coll_name, \
                f"Directory '{dir_name}' mapped to different collection '{coll_name}'"


# ---------------------------------------------------------------------------
# Config values
# ---------------------------------------------------------------------------
class TestConfigValues:
    def test_llm_provider_is_valid(self):
        assert LLM_PROVIDER in ("groq", "openai")

    def test_embedding_model_set(self):
        assert EMBEDDING_MODEL and isinstance(EMBEDDING_MODEL, str)

    def test_embedding_dim_is_384(self):
        assert EMBEDDING_DIM == 384

    def test_embed_batch_size_positive(self):
        assert EMBED_BATCH_SIZE > 0

    def test_qdrant_collection_name_set(self):
        assert QDRANT_COLLECTION == "finbot_documents"
