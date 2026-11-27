from app.services.connections import (
    get_mysql_connection,
    get_oracle_connection,
    get_pg_connection,
    get_sql_connection,
)


def pending_metrics():
    return {"cpu": None, "memory": None, "uptime": None, "offline": False, "pending": True}


def get_server_metrics(server):
    try:
        kind = server.get("type")
        if kind == "postgres":
            return _postgres(server)
        if kind == "oracle":
            return _oracle(server)
        if kind == "mysql":
            return _mysql(server)
        return _sqlserver(server)
    except Exception:
        return _empty()


def _offline():
    return {"cpu": None, "memory": None, "uptime": None, "offline": True, "pending": False}


def _empty():
    return {"cpu": None, "memory": None, "uptime": None, "offline": False, "pending": False}


def _pct(value):
    if value is None:
        return None
    number = round(float(value), 1)
    if number < 0:
        return 0
    if number > 100:
        return 100
    return number


def _uptime(seconds):
    if seconds is None:
        return None
    total = int(float(seconds))
    if total < 0:
        total = 0
    days, rem = divmod(total, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)
    clock = f"{hours}:{minutes:02d}:{secs:02d}"
    if days == 1:
        return f"1 day, {clock}"
    if days:
        return f"{days} days, {clock}"
    return clock


def _sqlserver(server):
    try:
        conn = get_sql_connection(server)
    except Exception:
        return _offline()
    metrics = _empty()
    try:
        cursor = conn.cursor()
        metrics["cpu"] = _pct(_one(cursor, """
            SELECT TOP (1)
                100 - y.SystemIdle
            FROM (
                SELECT
                    x.record.value('(./Record/@id)[1]', 'int') AS record_id,
                    x.record.value('(./Record/SchedulerMonitorEvent/SystemHealth/SystemIdle)[1]', 'int') AS SystemIdle
                FROM (
                    SELECT CONVERT(xml, record) AS record
                    FROM sys.dm_os_ring_buffers
                    WHERE ring_buffer_type = N'RING_BUFFER_SCHEDULER_MONITOR'
                      AND record LIKE N'%<SystemHealth>%'
                ) AS x
            ) AS y
            ORDER BY y.record_id DESC
        """))
        metrics["memory"] = _pct(_one(cursor, """
            SELECT
                (total_physical_memory_kb - available_physical_memory_kb) * 100.0
                / NULLIF(total_physical_memory_kb, 0)
            FROM sys.dm_os_sys_memory
        """))
        metrics["uptime"] = _uptime(_one(cursor, """
            SELECT DATEDIFF(SECOND, sqlserver_start_time, SYSDATETIME())
            FROM sys.dm_os_sys_info
        """))
    finally:
        conn.close()
    return metrics


def _postgres(server):
    try:
        conn = get_pg_connection(server)
    except Exception:
        return _offline()
    metrics = _empty()
    try:
        cursor = conn.cursor()
        metrics["uptime"] = _uptime(_one(cursor, """
            SELECT EXTRACT(EPOCH FROM (now() - pg_postmaster_start_time()))
        """))
    finally:
        conn.close()
    return metrics


def _mysql(server):
    try:
        conn = get_mysql_connection(server)
    except Exception:
        return _offline()
    metrics = _empty()
    try:
        cursor = conn.cursor()
        cursor.execute("SHOW GLOBAL STATUS LIKE 'Uptime'")
        row = cursor.fetchone()
        metrics["uptime"] = _uptime(row[1] if row else None)
    finally:
        conn.close()
    return metrics


def _oracle(server):
    try:
        conn = get_oracle_connection(server)
    except Exception:
        return _offline()
    metrics = _empty()
    try:
        cursor = conn.cursor()
        metrics["cpu"] = _pct(_one(cursor, """
            SELECT value
            FROM v$sysmetric
            WHERE metric_name = 'Host CPU Utilization (%)'
              AND group_id = 2
              AND ROWNUM = 1
        """))
        metrics["memory"] = _pct(_one(cursor, """
            SELECT (1 - free_bytes / NULLIF(total_bytes, 0)) * 100
            FROM (
                SELECT
                    MAX(CASE WHEN stat_name = 'PHYSICAL_MEMORY_BYTES' THEN value END) AS total_bytes,
                    MAX(CASE WHEN stat_name = 'FREE_MEMORY_BYTES' THEN value END) AS free_bytes
                FROM v$osstat
                WHERE stat_name IN ('PHYSICAL_MEMORY_BYTES', 'FREE_MEMORY_BYTES')
            )
        """))
        metrics["uptime"] = _uptime(_one(cursor, """
            SELECT (SYSDATE - startup_time) * 86400 FROM v$instance
        """))
    finally:
        conn.close()
    return metrics


def _one(cursor, sql):
    try:
        cursor.execute(sql)
        row = cursor.fetchone()
    except Exception:
        return None
    if not row:
        return None
    return row[0]


def _demo():
    assert _pct(None) is None
    assert _pct(-4) == 0
    assert _pct(140) == 100
    assert _pct(12.26) == 12.3
    assert _uptime(None) is None
    assert _uptime(3661) == "1:01:01"
    assert _uptime(90061) == "1 day, 1:01:01"
    assert _uptime(176461) == "2 days, 1:01:01"
    assert _offline()["offline"] is True
    assert pending_metrics()["pending"] is True


if __name__ == "__main__":
    _demo()
