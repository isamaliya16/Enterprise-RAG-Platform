"""Apply the document catalog migration once, with interactive confirmation."""

import os
from pathlib import Path
import sys

import psycopg
from sqlalchemy.engine import make_url


MIGRATION = Path(__file__).resolve().parents[1] / "migrations" / "001_document_catalog.sql"
RELATIONS = ("documents", "documents_pkey", "documents_object_key_key")


def connection_url():
    value = os.environ.get("DATABASE_URL")
    if not value:
        raise ValueError("DATABASE_URL is missing.")
    url = make_url(value)
    if url.drivername not in {"postgres", "postgresql", "postgresql+psycopg"}:
        raise ValueError("DATABASE_URL must use PostgreSQL.")
    if not url.host or not url.database:
        raise ValueError("DATABASE_URL must include a host and database name.")
    if set(url.query) & {"host", "hostaddr", "dbname", "service", "user"}:
        raise ValueError("Connection overrides in DATABASE_URL are not supported.")
    return url.set(drivername="postgresql")


def conflicts(conn):
    relations = conn.execute(
        """SELECT c.relname FROM pg_class c
           JOIN pg_namespace n ON n.oid = c.relnamespace
           WHERE n.nspname = 'public' AND c.relname = ANY(%s)""",
        (list(RELATIONS),),
    ).fetchall()
    functions = conn.execute(
        """SELECT p.proname FROM pg_proc p
           JOIN pg_namespace n ON n.oid = p.pronamespace
           WHERE n.nspname = 'public' AND p.proname = 'update_document_timestamp'"""
    ).fetchall()
    triggers = conn.execute(
        """SELECT t.tgname FROM pg_trigger t
           JOIN pg_class c ON c.oid = t.tgrelid
           JOIN pg_namespace n ON n.oid = c.relnamespace
           WHERE n.nspname = 'public' AND t.tgname = 'documents_updated_at'
             AND NOT t.tgisinternal"""
    ).fetchall()
    return [row[0] for row in relations + functions + triggers]


def verify(conn):
    columns = conn.execute(
        """SELECT a.attname, format_type(a.atttypid, a.atttypmod),
                  NOT a.attnotnull, pg_get_expr(d.adbin, d.adrelid)
           FROM pg_attribute a
           LEFT JOIN pg_attrdef d ON d.adrelid = a.attrelid AND d.adnum = a.attnum
           WHERE a.attrelid = 'public.documents'::regclass
             AND a.attnum > 0 AND NOT a.attisdropped
           ORDER BY a.attnum"""
    ).fetchall()
    indexes = conn.execute(
        """SELECT c.relname, i.indisprimary, i.indisunique, i.indisvalid,
                  i.indpred IS NULL, i.indexprs IS NULL, i.indnkeyatts, i.indnatts,
                  pg_get_indexdef(i.indexrelid, 1, true), con.contype, am.amname
           FROM pg_index i
           JOIN pg_class c ON c.oid = i.indexrelid
           JOIN pg_class tab ON tab.oid = i.indrelid
           JOIN pg_namespace n ON n.oid = tab.relnamespace
           JOIN pg_am am ON am.oid = c.relam
           LEFT JOIN pg_constraint con ON con.conindid = i.indexrelid
             AND con.contype IN ('p', 'u')
           WHERE n.nspname = 'public' AND tab.relname = 'documents'
             AND c.relname IN ('documents_pkey', 'documents_object_key_key')"""
    ).fetchall()
    trigger = conn.execute(
        """SELECT 1 FROM pg_trigger t
           WHERE t.tgrelid = 'public.documents'::regclass
             AND t.tgname = 'documents_updated_at' AND NOT t.tgisinternal
             AND t.tgenabled = 'O' AND t.tgtype = 19
             AND t.tgqual IS NULL AND t.tgnargs = 0 AND t.tgattr::text = ''
             AND t.tgfoid = 'public.update_document_timestamp()'::regprocedure"""
    ).fetchone()
    function = conn.execute(
        """SELECT p.prosrc, l.lanname, p.prorettype = 'trigger'::regtype, p.pronargs
           FROM pg_proc p JOIN pg_language l ON l.oid = p.prolang
           WHERE p.oid = 'public.update_document_timestamp()'::regprocedure"""
    ).fetchone()
    expected_columns = [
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
    expected_indexes = {
        ("documents_pkey", True, True, True, True, True, 1, 1, "document_id", "p", "btree"),
        ("documents_object_key_key", False, True, True, True, True, 1, 1, "object_key", "u", "btree"),
    }
    expected_body = "BEGIN NEW.updated_at = CURRENT_TIMESTAMP; RETURN NEW; END;"
    return (
        columns == expected_columns
        and set(indexes) == expected_indexes
        and trigger is not None
        and function is not None
        and (" ".join(function[0].split()), *function[1:]) == (expected_body, "plpgsql", True, 0)
    )


def main():
    try:
        url = connection_url()
        sql = MIGRATION.read_text(encoding="utf-8")
    except (ValueError, OSError):
        print("Cannot read the migration or use DATABASE_URL. Check the setup instructions.")
        return 1
    except Exception:
        print("DATABASE_URL could not be parsed.")
        return 1

    try:
        with psycopg.connect(
            url.render_as_string(hide_password=False), connect_timeout=10
        ) as conn:
            with conn.transaction():
                database, username, address = conn.execute(
                    "SELECT current_database(), current_user, inet_server_addr()::text"
                ).fetchone()
                if database != url.database or conn.info.host.lower() != url.host.lower():
                    print("Connected database or host does not match DATABASE_URL. Stopped.")
                    return 1
                print(f"Host: {conn.info.host}")
                print(f"Server address: {address or 'unavailable'}")
                print(f"Database: {database}")
                print(f"Username: {username}")
                conn.execute("SET LOCAL search_path TO public, pg_catalog")
                if not conn.execute("SELECT to_regnamespace('public')").fetchone()[0]:
                    print("The public schema does not exist. Stopped.")
                    return 1
                # Coordinate concurrent runs of this script.
                locked = conn.execute(
                    "SELECT pg_try_advisory_xact_lock(190731, 1)"
                ).fetchone()[0]
                if not locked:
                    print("Another migration run is active. Stopped.")
                    return 1
                existing = conflicts(conn)
                if existing:
                    print("Existing objects found: " + ", ".join(existing))
                    print("Stopped without changing the database. Review before proceeding.")
                    return 1
                phrase = f"APPLY {database}"
                print("Check the host and database above before continuing.")
                if input(f"Type {phrase} to apply the migration: ").strip() != phrase:
                    print("Cancelled. No migration applied.")
                    return 1
                conn.execute(sql, prepare=False)
                if not verify(conn):
                    raise RuntimeError("Migration verification failed")
            # The transaction has committed only after verification succeeds.
        print("Migration applied and verified.")
        return 0
    except (EOFError, KeyboardInterrupt):
        print("\nCancelled. Check the database state before retrying.")
    except psycopg.Error as exc:
        print(f"Database operation failed (SQLSTATE {exc.sqlstate or 'unavailable'}).")
        print("Check connectivity and existing objects before retrying.")
    except RuntimeError:
        print("Verification failed. The migration transaction was rolled back.")
    except Exception:
        print("Migration stopped unexpectedly. Check the database state before retrying.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
