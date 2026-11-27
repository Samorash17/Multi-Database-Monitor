from app.services.connections import STATUS_CONNECT_TIMEOUT, format_hms, get_pg_connection
from app.services.errors import explain_error


def _rows(cursor):
    cols = [d[0] for d in cursor.description]
    return [dict(zip(cols, row)) for row in cursor.fetchall()]


def get_pg_server_info(server_cfg, *, fast=False):
    timeout = STATUS_CONNECT_TIMEOUT if fast else None
    try:
        conn = get_pg_connection(server_cfg, timeout=timeout)
    except Exception as exc:
        return {"status": "OFFLINE", "edition": "-", "version": "-", "error": explain_error(exc)}

    edition, version = "-", "-"
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                current_setting('server_version') AS version,
                EXISTS (
                    SELECT 1 FROM pg_settings WHERE name = 'azure.extensions'
                ) AS azure
        """)
        version, azure = cursor.fetchone()
        edition = "Azure PostgreSQL" if azure else "PostgreSQL"
        version = version or "-"
    except Exception:
        pass
    finally:
        conn.close()

    return {"status": "ONLINE", "edition": edition, "version": version}


def get_pg_sessions(server_cfg):
    try:
        conn = get_pg_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                pid,
                usename,
                application_name,
                client_addr::text,
                state,
                 now()-query_start AS duration,
                wait_event,
                LEFT(query,4000) AS sql_text
            FROM pg_stat_activity
            WHERE state = 'active'
            ORDER BY pid
            LIMIT 20
        """)
        rows = _rows(cursor)
        conn.close()
        for row in rows:
            row["duration"] = format_hms(row.get("duration"))
        return rows
    except Exception as e:
        return [{
            "pid": "ERROR",
            "usename": explain_error(e),
            "application_name": "",
            "client_addr": "",
            "state": "",
        }]


def get_pg_bloat(server_cfg):
    try:
        conn = get_pg_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT datname
            FROM pg_database
            WHERE datistemplate = false
              AND datallowconn
              AND datname NOT IN ('azure_maintenance', 'azure_sys', 'rdsadmin')
            ORDER BY datname
        """)
        databases = [row[0] for row in cursor.fetchall()]
        conn.close()
    except Exception as e:
        return [{"Error": explain_error(e)}]

    rows = []
    last_error = None
    for name in databases:
        cfg = dict(server_cfg)
        cfg["database"] = name
        db_conn = None
        try:
            db_conn = get_pg_connection(cfg)
            cursor = db_conn.cursor()
            cursor.execute("""
                SELECT
                    current_database() AS database_name,
                    schemaname,
                    relname,
                    n_live_tup,
                    n_dead_tup,
                    ROUND(
                        CASE
                            WHEN (n_live_tup + n_dead_tup) = 0 THEN 0
                            ELSE (n_dead_tup::numeric / (n_live_tup + n_dead_tup)) * 100
                        END, 2
                    ) AS bloat_percent
                FROM pg_stat_user_tables
                WHERE schemaname NOT IN (
                        'information_schema',
                        'pg_catalog',
                        'pg_toast',
                        'cron',
                        'pglogical',
                        'citus',
                        'columnar',
                        'columnar_internal',
                        'pgbouncer',
                        'azure_maintenance',
                        'azure_sys'
                    )
                  AND schemaname NOT LIKE 'pg!_%' ESCAPE '!'
                  AND schemaname NOT LIKE '!_timescaledb%' ESCAPE '!'
            """)
            rows.extend(_rows(cursor))
        except Exception as exc:
            last_error = exc
        finally:
            if db_conn is not None:
                db_conn.close()

    if not rows and last_error is not None:
        return [{"Error": explain_error(last_error)}]
    rows.sort(key=lambda row: float(row.get("bloat_percent") or 0), reverse=True)
    return rows[:20]


def get_pg_autovacuum(server_cfg):
    try:
        conn = get_pg_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT datname
            FROM pg_database
            WHERE datistemplate = false
              AND datallowconn
              AND datname NOT IN ('azure_maintenance', 'azure_sys', 'rdsadmin')
            ORDER BY datname
        """)
        databases = [row[0] for row in cursor.fetchall()]
        conn.close()
    except Exception as e:
        return [{"Error": explain_error(e)}]

    rows = []
    last_error = None
    for name in databases:
        cfg = dict(server_cfg)
        cfg["database"] = name
        db_conn = None
        try:
            db_conn = get_pg_connection(cfg)
            cursor = db_conn.cursor()
            cursor.execute("""
                SELECT
                    current_database() AS database_name,
                    schemaname,
                    relname,
                    last_vacuum,
                    last_autovacuum,
                    vacuum_count,
                    autovacuum_count
                FROM pg_stat_user_tables
                WHERE schemaname NOT IN (
                        'information_schema',
                        'pg_catalog',
                        'pg_toast',
                        'cron',
                        'pglogical',
                        'citus',
                        'columnar',
                        'columnar_internal',
                        'pgbouncer',
                        'azure_maintenance',
                        'azure_sys'
                    )
                  AND schemaname NOT LIKE 'pg!_%' ESCAPE '!'
                  AND schemaname NOT LIKE '!_timescaledb%' ESCAPE '!'
            """)
            rows.extend(_rows(cursor))
        except Exception as exc:
            last_error = exc
        finally:
            if db_conn is not None:
                db_conn.close()

    if not rows and last_error is not None:
        return [{"Error": explain_error(last_error)}]
    rows.sort(
        key=lambda row: (row.get("last_autovacuum") is not None, row.get("last_autovacuum") or ""),
        reverse=True,
    )
    return rows[:20]


def get_pg_long_queries(server_cfg):
    try:
        conn = get_pg_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                pid,
                usename,
                state,
                ROUND((EXTRACT(EPOCH FROM (now() - query_start)) / 60.0)::numeric, 1) AS duration_min,
                LEFT(query, 100) AS query_snippet
            FROM pg_stat_activity
            WHERE state != 'idle'
              AND query_start IS NOT NULL
              AND now() - query_start > interval '10 minutes'
            ORDER BY duration_min DESC
            LIMIT 20
        """)
        rows = _rows(cursor)
        conn.close()
        for row in rows:
            row["duration_min"] = format_hms((row.get("duration_min") or 0) * 60)
        return rows
    except Exception as e:
        return [{"Error": explain_error(e)}]


def get_pg_db_size(server_cfg):
    try:
        conn = get_pg_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                datname,
                ROUND((pg_database_size(datname) / 1024.0 / 1024.0 / 1024.0)::numeric, 2) AS size_gb
            FROM pg_database
            WHERE datistemplate = false
            ORDER BY pg_database_size(datname) DESC
        """)
        rows = _rows(cursor)
        conn.close()
        return rows
    except Exception as e:
        return [{"Error": explain_error(e)}]


def get_pg_connection_count(server_cfg):
    try:
        conn = get_pg_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                datname,
                COUNT(*) FILTER (WHERE lower(state) = 'active'),
                COUNT(*) FILTER (WHERE lower(state) IS DISTINCT FROM 'active')
            FROM pg_stat_activity
            WHERE datname IS NOT NULL
            GROUP BY datname
            ORDER BY COUNT(*) DESC
        """)
        rows = cursor.fetchall()
        conn.close()
        return [
            {
                "Database": name,
                "Active Connection": int(active or 0),
                "Inactive Connection": int(inactive or 0),
            }
            for name, active, inactive in rows
        ]
    except Exception as e:
        return [{"Error": explain_error(e)}]


def get_pg_blocking(server_cfg):
    try:
        conn = get_pg_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute("""
        SELECT
            psa.pid,
            psa.usename,
            psa.state,
            pg_blocking_pids(psa.pid) AS blocking_pid,
            LEFT(psa.query,100) AS query
        FROM pg_stat_activity psa
        WHERE cardinality(pg_blocking_pids(psa.pid))>0;
        """)
        rows = _rows(cursor)
        conn.close()
        return rows
    except Exception as e:
        return [{"Error": explain_error(e)}]
