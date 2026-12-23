from unittest.mock import Mock

import pytest

from scripts.migrate_document_catalog import verify


@pytest.fixture
def catalog_results():
    columns = [
        ("document_id", "character varying(36)", False, None),
        ("filename", "character varying(255)", False, None),
        ("object_key", "character varying(512)", False, None),
        ("department_id", "integer", True, None),
        ("department_name", "character varying(255)", True, None),
        ("access_scope", "character varying(20)", False, None),
        ("document_metadata", "json", False, "'{}'::json"),
        ("status", "character varying(20)", False, "'processing'::character varying"),
        ("created_at", "timestamp with time zone", False, "CURRENT_TIMESTAMP"),
        ("updated_at", "timestamp with time zone", False, "CURRENT_TIMESTAMP"),
    ]
    indexes = [
        ("documents_pkey", True, True, True, True, True, 1, 1, "document_id", "p", "btree"),
        ("documents_object_key_key", False, True, True, True, True, 1, 1, "object_key", "u", "btree"),
    ]
    function = ("BEGIN\n NEW.updated_at = CURRENT_TIMESTAMP;\n RETURN NEW;\nEND;", "plpgsql", True, 0)
    return [columns, indexes, (1,), function]


def check_results(results):
    conn = Mock()
    cursors = []
    for i, result in enumerate(results):
        cursor = Mock()
        if i < 2:
            cursor.fetchall.return_value = result
        else:
            cursor.fetchone.return_value = result
        cursors.append(cursor)
    conn.execute.side_effect = cursors
    return verify(conn)


def test_expected_catalog_passes(catalog_results):
    assert check_results(catalog_results)


@pytest.mark.parametrize("change", ["type", "nullability", "default", "index", "trigger", "function"])
def test_catalog_mismatch_fails(catalog_results, change):
    if change == "type":
        catalog_results[0][0] = ("document_id", "text", False, None)
    elif change == "nullability":
        catalog_results[0][0] = ("document_id", "character varying(36)", True, None)
    elif change == "default":
        catalog_results[0][7] = ("status", "character varying(20)", False, None)
    elif change == "index":
        catalog_results[1][0] = (*catalog_results[1][0][:8], "filename", "p", "btree")
    elif change == "trigger":
        catalog_results[2] = None
    else:
        catalog_results[3] = ("BEGIN RETURN NEW; END;", "plpgsql", True, 0)
    assert not check_results(catalog_results)
