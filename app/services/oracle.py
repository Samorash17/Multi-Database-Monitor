from app.services.connections import STATUS_CONNECT_TIMEOUT, format_hms, get_oracle_connection
from app.services.errors import explain_error


def _rows(cursor):
    cols = [d[0].lower() for d in cursor.description]
    return [dict(zip(cols, row)) for row in cursor.fetchall()]


def get_oracle_server_info(server_cfg, *, fast=False):
    timeout = STATUS_CONNECT_TIMEOUT if fast else None
    try:
        conn = get_oracle_connection(server_cfg, timeout=timeout)
    except Exception as exc:
        return {"status": "OFFLINE", "edition": "-", "version": "-", "error": explain_error(exc)}

    edition, version = "-", "-"
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                (SELECT version FROM v$instance) AS version,
                (
                    SELECT banner
                    FROM v$version
                    WHERE banner LIKE 'Oracle Database%'
                      AND ROWNUM = 1
                ) AS banner
            FROM dual
        """)
        version, banner = cursor.fetchone()
        version = version or "-"
        edition = "Oracle"
        if banner:
            for name in (
                "Enterprise Edition",
                "Standard Edition 2",
                "Standard Edition",
                "Express Edition",
                "Personal Edition",
            ):
                if name in banner:
                    edition = name
                    break
    except Exception:
        pass
    finally:
        conn.close()

    return {"status": "ONLINE", "edition": edition, "version": version}


def get_oracle_sessions(server_cfg):
    try:
        conn = get_oracle_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                s.sid,
                s.serial#,
                s.username,
                s.status,
                s.machine,
                s.blocking_session,
                s.last_call_et AS duration,
                SUBSTR(q.sql_text,1,4000) AS sql_text
            FROM v$session s
            LEFT JOIN v$sql q
                   ON s.sql_id = q.sql_id
                  AND s.sql_child_number = q.child_number
            WHERE s.type='USER'
              AND s.status='ACTIVE'
            ORDER BY s.last_call_et DESC
        """)
        rows = _rows(cursor)
        conn.close()
        for row in rows:
            row["duration"] = format_hms(row.get("duration"))
        return rows
    except Exception as e:
        return [{
            "sid": "ERROR",
            "serial#": "",
            "username": explain_error(e),
            "status": "",
            "machine": "",
            "blocking_session": "",
            "duration": "",
            "sql_text": "",
        }]


def get_oracle_long_queries(server_cfg):
    try:
        conn = get_oracle_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                s.sid,
                s.serial#,
                s.username,
                ROUND((SYSDATE - s.sql_exec_start) * 86400) AS duration_min,
                q.sql_text
            FROM v$session s
            JOIN v$sql q
              ON s.sql_id = q.sql_id
             AND s.sql_child_number = q.child_number
            WHERE s.status='ACTIVE'
              AND s.username IS NOT NULL
              AND s.sql_exec_start IS NOT NULL
              AND (SYSDATE - s.sql_exec_start) * 86400 > 600
            ORDER BY s.sql_exec_start
        """)
        rows = _rows(cursor)
        conn.close()
        for row in rows:
            row["duration_min"] = format_hms(row.get("duration_min"))
        return rows
    except Exception as e:
        return [{"Error": explain_error(e)}]


def get_oracle_blocking(server_cfg):
    try:
        conn = get_oracle_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                sid,
                serial#,
                username,
                blocking_session,
                status
            FROM v$session
            WHERE blocking_session IS NOT NULL
        """)
        rows = _rows(cursor)
        conn.close()
        return rows
    except Exception as e:
        return [{"Error": explain_error(e)}]


def get_oracle_failed_jobs(server_cfg):
    try:
        conn = get_oracle_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                job_name,
                status,
                actual_start_date
            FROM dba_scheduler_job_run_details
            WHERE status = 'FAILED'
              AND log_date >= TRUNC(SYSTIMESTAMP)
              AND log_date < TRUNC(SYSTIMESTAMP) + 1
            ORDER BY log_date DESC
        """)
        rows = _rows(cursor)
        conn.close()
        return rows
    except Exception as e:
        return [{"Error": explain_error(e)}]


def get_oracle_running_jobs(server_cfg):
    try:
        conn = get_oracle_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                job_name,
                session_id,
                running_instance,
                elapsed_time
            FROM dba_scheduler_running_jobs
            ORDER BY elapsed_time DESC
        """)
        rows = _rows(cursor)
        conn.close()
        for row in rows:
            row["elapsed_time"] = format_hms(row.get("elapsed_time"))
        return rows
    except Exception as e:
        return [{"Error": explain_error(e)}]


def get_oracle_errors(server_cfg):
    try:
        conn = get_oracle_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                TO_CHAR(originating_timestamp, 'YYYY-MM-DD HH24:MI:SS') AS error_time,
                SUBSTR(message_text, 1, 4000) AS message_text
            FROM v$diag_alert_ext
            WHERE message_text LIKE '%ORA-%'
            ORDER BY originating_timestamp DESC
        """)
        rows = _rows(cursor)
        conn.close()
        return rows
    except Exception as e:
        return [{"Error": explain_error(e)}]


def get_oracle_database_size(server_cfg):
    try:
        conn = get_oracle_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                SYS_CONTEXT('USERENV', 'CON_NAME') AS database_name,
                ROUND((NVL(a.allocated_bytes, 0) - NVL(f.free_bytes, 0)) / 1024 / 1024 / 1024, 2) AS size_gb,
                ROUND(NVL(a.allocated_bytes, 0) / 1024 / 1024 / 1024, 2) AS allocated_gb,
                ROUND(NVL(f.free_bytes, 0) / 1024 / 1024 / 1024, 2) AS free_gb
            FROM (SELECT SUM(bytes) AS allocated_bytes FROM dba_data_files) a,
                 (SELECT SUM(bytes) AS free_bytes FROM dba_free_space) f
        """)
        rows = _rows(cursor)
        conn.close()
        return rows
    except Exception as e:
        return [{"Error": explain_error(e)}]


def get_oracle_connection_count(server_cfg):
    try:
        conn = get_oracle_connection(server_cfg)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                NVL(c.name, 'UNKNOWN'),
                SUM(CASE WHEN UPPER(s.status) = 'ACTIVE' THEN 1 ELSE 0 END),
                SUM(CASE WHEN UPPER(s.status) = 'ACTIVE' THEN 0 ELSE 1 END)
            FROM v$session s
            LEFT JOIN v$containers c ON c.con_id = s.con_id
            GROUP BY c.name
            ORDER BY c.name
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
