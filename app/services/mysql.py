from app.services.connections import STATUS_CONNECT_TIMEOUT, format_hms, get_mysql_connection
from app.services.errors import explain_error

_USER_SCHEMAS = """
    table_schema NOT IN ('mysql', 'information_schema', 'performance_schema', 'sys')
"""


def _rows(cursor):
    cols = [d[0] for d in cursor.description]
    return [dict(zip(cols, row)) for row in cursor.fetchall()]


def get_mysql_server_info(server_cfg, *, fast=False):
    timeout = STATUS_CONNECT_TIMEOUT if fast else None
    try:
        conn = get_mysql_connection(server_cfg, timeout=timeout)
    except Exception as exc:
        return {"status": "OFFLINE", "edition": "-", "version": "-", "error": explain_error(exc)}

    edition, version = "MySQL", "-"
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT VERSION()")
        version = cursor.fetchone()[0] or "-"
        edition = "MariaDB" if "mariadb" in str(version).lower() else "MySQL"
    except Exception:
        pass
    finally:
        conn.close()

    return {"status": "ONLINE", "edition": edition, "version": version}


def get_mysql_sessions(server_cfg):
    try:
        conn = get_mysql_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                ID AS pid,
                USER AS user_name,
                DB AS database_name,
                COMMAND AS state,
                TIME AS duration,
                LEFT(INFO, 4000) AS sql_text
            FROM information_schema.PROCESSLIST
            WHERE COMMAND NOT IN ('Sleep', 'Daemon')
              AND ID <> CONNECTION_ID()
            ORDER BY TIME DESC
            LIMIT 20
        """)
        rows = _rows(cursor)
        conn.close()
        for row in rows:
            row["duration"] = format_hms(row.get("duration"))
        return rows
    except Exception as e:
        return [{"Error": explain_error(e)}]


def get_mysql_long_queries(server_cfg):
    try:
        conn = get_mysql_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                ID AS pid,
                USER AS user_name,
                DB AS database_name,
                TIME AS duration,
                LEFT(INFO, 4000) AS sql_text
            FROM information_schema.PROCESSLIST
            WHERE COMMAND NOT IN ('Sleep', 'Daemon')
              AND INFO IS NOT NULL
              AND TIME > 600
              AND ID <> CONNECTION_ID()
            ORDER BY TIME DESC
        """)
        rows = _rows(cursor)
        conn.close()
        for row in rows:
            row["duration"] = format_hms(row.get("duration"))
        return rows
    except Exception as e:
        return [{"Error": explain_error(e)}]


def get_mysql_blocking(server_cfg):
    conn = None
    try:
        conn = get_mysql_connection(server_cfg)
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT
                    waiting_thd.PROCESSLIST_ID AS waiting_id,
                    waiting_thd.PROCESSLIST_USER AS waiting_user,
                    blocking_thd.PROCESSLIST_ID AS blocking_id,
                    blocking_thd.PROCESSLIST_USER AS blocking_user,
                    LEFT(waiting_thd.PROCESSLIST_INFO, 4000) AS waiting_query
                FROM performance_schema.data_lock_waits w
                JOIN performance_schema.threads waiting_thd
                  ON waiting_thd.THREAD_ID = w.REQUESTING_THREAD_ID
                JOIN performance_schema.threads blocking_thd
                  ON blocking_thd.THREAD_ID = w.BLOCKING_THREAD_ID
            """)
        except Exception as first:
            text = str(first).lower()
            if "data_lock_waits" not in text and "1146" not in text and "doesn't exist" not in text:
                raise
            cursor.execute("""
                SELECT
                    r.trx_mysql_thread_id AS waiting_id,
                    rw.USER AS waiting_user,
                    b.trx_mysql_thread_id AS blocking_id,
                    bw.USER AS blocking_user,
                    LEFT(r.trx_query, 4000) AS waiting_query
                FROM information_schema.innodb_lock_waits w
                JOIN information_schema.innodb_trx r
                  ON r.trx_id = w.requesting_trx_id
                JOIN information_schema.innodb_trx b
                  ON b.trx_id = w.blocking_trx_id
                LEFT JOIN information_schema.PROCESSLIST rw
                  ON rw.ID = r.trx_mysql_thread_id
                LEFT JOIN information_schema.PROCESSLIST bw
                  ON bw.ID = b.trx_mysql_thread_id
            """)
        rows = _rows(cursor)
        conn.close()
        return rows
    except Exception as e:
        if conn is not None:
            conn.close()
        return [{"Error": explain_error(e)}]


def get_mysql_database_size(server_cfg):
    try:
        conn = get_mysql_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute(f"""
            SELECT
                table_schema AS database_name,
                ROUND(SUM(data_length + index_length) / 1024 / 1024 / 1024, 2) AS size_gb,
                ROUND(SUM(data_length + index_length + data_free) / 1024 / 1024 / 1024, 2) AS allocated_gb,
                ROUND(SUM(data_free) / 1024 / 1024 / 1024, 2) AS free_gb
            FROM information_schema.tables
            WHERE {_USER_SCHEMAS}
            GROUP BY table_schema
            ORDER BY table_schema
        """)
        rows = _rows(cursor)
        conn.close()
        return rows
    except Exception as e:
        return [{"Error": explain_error(e)}]


def get_mysql_connection_count(server_cfg):
    try:
        conn = get_mysql_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                IFNULL(DB, '(none)'),
                SUM(COMMAND NOT IN ('Sleep', 'Daemon')),
                SUM(COMMAND IN ('Sleep', 'Daemon'))
            FROM information_schema.PROCESSLIST
            GROUP BY DB
            ORDER BY DB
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


def get_mysql_errors(server_cfg):
    try:
        conn = get_mysql_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                DATE_FORMAT(LOGGED, '%Y-%m-%d %H:%i:%s') AS error_time,
                LEFT(DATA, 4000) AS message_text
            FROM performance_schema.error_log
            WHERE PRIO = 'Error'
            ORDER BY LOGGED DESC
            LIMIT 100
        """)
        rows = _rows(cursor)
        conn.close()
        return rows
    except Exception as e:
        return [{"Error": explain_error(e)}]
