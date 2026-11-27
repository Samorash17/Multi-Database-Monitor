from app.services.connections import STATUS_CONNECT_TIMEOUT, format_hms, get_sql_connection
from app.services.errors import explain_error
from app.settings import server_by_key


def get_sql_server_info(server, *, fast=False):
    """Return server status. fast=True uses a short timeout for dashboard probes."""
    timeout = STATUS_CONNECT_TIMEOUT if fast else None
    try:
        conn = get_sql_connection(server, timeout=timeout)
        cursor = conn.cursor()
        # Keep the probe light — edition/version only for the dashboard table.
        cursor.execute("""
        SELECT
            CAST(SERVERPROPERTY('Edition') AS nvarchar(128)) AS Edition,
            CAST(SERVERPROPERTY('ProductVersion') AS nvarchar(128)) AS Version
        """)
        row = cursor.fetchone()
        conn.close()
        return {
            "status": "ONLINE",
            "edition": row.Edition,
            "version": row.Version,
            "product_level": "-",
            "machine": "-",
            "server_name": server.get("name", server) if isinstance(server, dict) else server,
        }
    except Exception as exc:
        return {
            "status": "OFFLINE",
            "edition": "-",
            "version": "-",
            "product_level": "-",
            "machine": "-",
            "server_name": server.get("name", server) if isinstance(server, dict) else server,
            "error": explain_error(exc),
        }


def get_sessions(server):
    try:
        conn = get_sql_connection(server)
        cursor = conn.cursor()
        cursor.execute("""
SELECT
    r.session_id,
    s.login_name,
    s.host_name,
    DB_NAME(r.database_id) AS database_name,
    r.status,
    r.command,
    r.blocking_session_id,
    r.wait_type,
    r.wait_time / 1000.0 AS wait_seconds,
    r.cpu_time,
    r.total_elapsed_time / 1000 AS duration_sec,
    LEFT(st.text,4000) AS sql_text
FROM sys.dm_exec_requests r
JOIN sys.dm_exec_sessions s
    ON r.session_id = s.session_id
OUTER APPLY sys.dm_exec_sql_text(r.sql_handle) st
WHERE s.is_user_process = 1
  AND r.session_id <> @@SPID
ORDER BY duration_sec DESC;
        """)
        rows = cursor.fetchall()
        conn.close()

        data = []
        for row in rows:
            data.append({
                "session_id": row.session_id,
                "login": row.login_name,
                "host": row.host_name,
                "status": row.status,
                "blocking_session_id": row.blocking_session_id,
                "duration": format_hms(row.duration_sec),
                "sql_text": row.sql_text or "",
            })
        return data
    except Exception as e:
        return [{
            "session_id": "ERROR",
            "status": explain_error(e),
            "host": "",
            "login": "",
            "duration": "",
            "blocking_session_id": "",
            "sql_text": "",
        }]


def _duration_hms(elapsed_ms):
    return format_hms((float(elapsed_ms or 0)) / 1000.0)


def get_long_queries(server):
    try:
        conn = get_sql_connection(server)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                DB_NAME(r.database_id) AS database_name,
                r.total_elapsed_time AS elapsed_ms,
                r.status,
                SUBSTRING(qt.text, 1, 100) AS query_text
            FROM sys.dm_exec_requests r
            CROSS APPLY sys.dm_exec_sql_text(r.sql_handle) qt
            WHERE r.total_elapsed_time >= 600000  -- more than 10 minutes
              AND r.session_id <> @@SPID
            ORDER BY r.total_elapsed_time DESC
        """)
        rows = cursor.fetchall()
        conn.close()
        return [
            {
                "database": row.database_name,
                "duration_min": _duration_hms(row.elapsed_ms),
                "query": row.query_text or row.status,
            }
            for row in rows
        ]
    except Exception as e:
        return [{"database": "ERROR", "duration_min": "", "query": explain_error(e)}]


# Same columns as Long Running Queries. Threshold is milliseconds.
CUSTOM_LONG_QUERIES_SQL = """
SELECT
    DB_NAME(r.database_id) AS database_name,
    r.total_elapsed_time AS elapsed_ms,
    r.status,
    SUBSTRING(qt.text, 1, 100) AS query_text
FROM sys.dm_exec_requests r
CROSS APPLY sys.dm_exec_sql_text(r.sql_handle) qt
WHERE r.total_elapsed_time >= ?
  AND r.session_id <> @@SPID
ORDER BY r.total_elapsed_time DESC
"""


def _server_name(server):
    if isinstance(server, dict):
        name = server.get("name") or ""
    else:
        name = str(server or "")
    return name.lower()


def has_custom_long_queries(server):
    """True when the server is configured with custom_long_queries=True in settings."""
    cfg = server_by_key(_server_name(server))
    return bool(cfg and cfg.get("custom_long_queries"))


def _custom_long_queries(server, min_ms):
    try:
        conn = get_sql_connection(server)
        cursor = conn.cursor()
        cursor.execute(CUSTOM_LONG_QUERIES_SQL, (min_ms,))
        rows = cursor.fetchall()
        conn.close()
        return [
            {
                "database": row.database_name,
                "duration_min": _duration_hms(row.elapsed_ms),
                "query": row.query_text or row.status,
            }
            for row in rows
        ]
    except Exception as e:
        return [{"database": "ERROR", "duration_min": "", "query": explain_error(e)}]


def get_custom_long_queries(server):
    """Queries running at least 1 hour (servers with custom_long_queries=True)."""
    if not has_custom_long_queries(server):
        return [{"database": "ERROR", "duration_min": "", "query": "Not available on this server."}]
    return _custom_long_queries(server, 3600000)


def get_blocking_sessions(server):
    try:
        conn = get_sql_connection(server)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                session_id,
                blocking_session_id,
                DB_NAME(database_id) AS database_name
            FROM sys.dm_exec_requests
            WHERE blocking_session_id <> 0
        """)
        rows = cursor.fetchall()
        conn.close()
        return [
            {
                "blocked_spid": row.session_id,
                "blocking_spid": row.blocking_session_id,
                "database": row.database_name or "Unknown",
            }
            for row in rows
        ]
    except Exception as e:
        return [{"blocked_spid": "ERROR", "blocking_spid": "", "database": explain_error(e)}]


def get_failed_jobs(server):
    try:
        conn = get_sql_connection(server)
        cursor = conn.cursor()
        cursor.execute("""
        SELECT TOP 20
            j.name,
            msdb.dbo.agent_datetime(h.run_date,h.run_time) AS RunTime
        FROM msdb.dbo.sysjobhistory h
        INNER JOIN msdb.dbo.sysjobs j
            ON j.job_id=h.job_id
        WHERE h.run_status=0
        ORDER BY RunTime DESC
        """)
        rows = cursor.fetchall()
        conn.close()
        return [
            {
                "job_name": row.name,
                "status": "FAILED",
                "time": str(row.RunTime),
            }
            for row in rows
        ]
    except Exception as e:
        return [{
            "job_name": "ERROR",
            "status": explain_error(e),
            "time": "",
        }]


def get_running_jobs(server):
    try:
        conn = get_sql_connection(server)
        cursor = conn.cursor()
        cursor.execute("""
        SELECT
            j.name AS JobName,
            ISNULL(js.step_name,'Starting') AS CurrentStep,
            ja.start_execution_date,
            DATEDIFF(MINUTE, ja.start_execution_date, GETDATE()) AS RunningMinutes
        FROM msdb.dbo.sysjobactivity ja
        INNER JOIN msdb.dbo.sysjobs j
            ON ja.job_id = j.job_id
        LEFT JOIN msdb.dbo.sysjobsteps js
            ON js.job_id = ja.job_id
           AND js.step_id = ISNULL(ja.last_executed_step_id,0) + 1
        WHERE ja.session_id =
        (
            SELECT MAX(session_id)
            FROM msdb.dbo.syssessions
        )
        AND ja.start_execution_date IS NOT NULL
        AND ja.stop_execution_date IS NULL
        ORDER BY ja.start_execution_date
        """)
        rows = cursor.fetchall()
        conn.close()
        return [
            {
                "JobName": row.JobName,
                "CurrentStep": row.CurrentStep,
                "StartTime": row.start_execution_date,
                "RunningMinutes": format_hms((row.RunningMinutes or 0) * 60),
            }
            for row in rows
        ]
    except Exception as e:
        return [{
            "JobName": "ERROR",
            "CurrentStep": explain_error(e),
            "StartTime": "",
            "RunningMinutes": "",
        }]


def get_database_size(server_name):
    conn = get_sql_connection(server_name)
    cursor = conn.cursor()
    cursor.execute("""
        SET NOCOUNT ON;

        IF OBJECT_ID('tempdb..#sizes') IS NOT NULL DROP TABLE #sizes;
        CREATE TABLE #sizes (
            database_name sysname NOT NULL,
            size_gb decimal(18,2) NULL,
            allocated_gb decimal(18,2) NULL,
            free_gb decimal(18,2) NULL
        );

        DECLARE @name sysname;
        DECLARE @sql nvarchar(max);
        DECLARE dbs CURSOR LOCAL FAST_FORWARD FOR
            SELECT name
            FROM sys.databases
            WHERE state = 0
              AND HAS_DBACCESS(name) = 1;

        OPEN dbs;
        FETCH NEXT FROM dbs INTO @name;
        WHILE @@FETCH_STATUS = 0
        BEGIN
            SET @sql = N'USE ' + QUOTENAME(@name) + N';
                INSERT INTO #sizes (database_name, size_gb, allocated_gb, free_gb)
                SELECT
                    DB_NAME(),
                    CAST(ISNULL(SUM(used.pages), 0) * 8.0 / 1024 / 1024 AS decimal(18,2)),
                    CAST(ISNULL(SUM(f.size), 0) * 8.0 / 1024 / 1024 AS decimal(18,2)),
                    CAST(ISNULL(SUM(f.size - used.pages), 0) * 8.0 / 1024 / 1024 AS decimal(18,2))
                FROM sys.database_files AS f
                CROSS APPLY (
                    SELECT CAST(ISNULL(FILEPROPERTY(f.name, ''SpaceUsed''), 0) AS bigint) AS pages
                ) AS used
                WHERE f.type = 0;';
            BEGIN TRY
                EXEC sys.sp_executesql @sql;
            END TRY
            BEGIN CATCH
            END CATCH;
            FETCH NEXT FROM dbs INTO @name;
        END
        CLOSE dbs;
        DEALLOCATE dbs;

        SELECT database_name, size_gb, allocated_gb, free_gb
        FROM #sizes
        ORDER BY database_name;
    """)
    while cursor.description is None and cursor.nextset():
        pass
    columns = [d[0] for d in cursor.description]
    rows = cursor.fetchall()
    conn.close()
    return [dict(zip(columns, row)) for row in rows]


def get_connection_count(server_name):
    try:
        conn = get_sql_connection(server_name)
        cursor = conn.cursor()
        # running is the only active session status; sleeping, dormant, preconnect, background are inactive.
        cursor.execute("""
            SELECT
                DB_NAME(database_id),
                SUM(CASE WHEN LOWER(status) = 'running' THEN 1 ELSE 0 END),
                SUM(CASE WHEN LOWER(status) = 'running' THEN 0 ELSE 1 END)
            FROM sys.dm_exec_sessions
            WHERE database_id > 0
            GROUP BY database_id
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


def get_sql_logs(server_name):
    """Return the most recent entries from the current SQL Server error log."""
    try:
        conn = get_sql_connection(server_name)
        conn.autocommit = True
        cursor = conn.cursor()
        # Archive 0 = current error log. xp_readerrorlog returns oldest-first,
        # so stage rows then select newest first.
        cursor.execute("""
            IF OBJECT_ID('tempdb..#ErrorLog') IS NOT NULL DROP TABLE #ErrorLog;
            CREATE TABLE #ErrorLog (
                LogDate datetime NULL,
                ProcessInfo nvarchar(100) NULL,
                Text nvarchar(max) NULL
            );
        """)
        cursor.execute("""
            INSERT INTO #ErrorLog (LogDate, ProcessInfo, Text)
            EXEC xp_readerrorlog 0;
        """)
        cursor.execute("""
            SELECT TOP 100
                LogDate,
                ProcessInfo,
                Text
            FROM #ErrorLog
            ORDER BY LogDate DESC;
        """)
        columns = [d[0] for d in cursor.description]
        rows = cursor.fetchall()
        conn.close()
        return [dict(zip(columns, row)) for row in rows]
    except Exception as e:
        return [{"Error": explain_error(e)}]

