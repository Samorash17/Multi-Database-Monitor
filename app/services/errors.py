import re


def explain_error(exc):
    text = " ".join(str(exc).split())
    lower = text.lower()

    if "pg_password is not set" in lower:
        return "PG_PASSWORD is not set. Add PG_USER and PG_PASSWORD to .env."

    if "oracle_password is not set" in lower:
        return "ORACLE_PASSWORD is not set. Add ORACLE_USER and ORACLE_PASSWORD to .env."

    if "mysql_password is not set" in lower:
        return "MYSQL_PASSWORD is not set. Add MYSQL_USER and MYSQL_PASSWORD to .env."


    login_user = None
    match = re.search(r"login failed for user '([^']+)'", text, flags=re.I)
    if match:
        login_user = match.group(1)

    if any(s in lower for s in (
        "login failed",
        "password authentication failed",
        "ora-01017",
        "28p01",
        "18456",
        "cannot generate sspi",
        "sspi",
        "integrated authentication",
        "trusted_connection",
    )):
        if login_user:
            return (
                f"Windows sign-in was rejected for '{login_user}'. "
                "Trusted Connection uses the account running this app — "
                "confirm that Windows login (or a group containing it) exists on this SQL host."
            )
        return (
            "Windows sign-in was rejected for the account running this app. "
            "Confirm that Windows login exists on this SQL host."
        )

    if any(s in lower for s in (
        "timeout",
        "timed out",
        "08001",
        "10060",
        "10061",
        "could not connect",
        "connection refused",
        "could not translate",
        "name or service not known",
        "getaddrinfo",
        "no such host",
        "ora-12170",
        "ora-12541",
        "ora-12514",
        "ora-12545",
        "dpy-600",
        "hy000",
        "tcp provider",
        "could not open trusted connection",
    )):
        return (
            "Could not reach this server. "
            "Check host/DNS/firewall (remote hosts may need FQDN,1433)."
        )

    if any(s in lower for s in (
        "certificate",
        "ssl",
        "tls",
        "encrypt",
    )):
        return "TLS/encryption handshake failed. TrustServerCertificate is enabled; verify SQL network settings."

    if any(s in lower for s in (
        "permission denied",
        "ora-01031",
        "42501",
        "not authorized",
        "access is denied",
        "access denied",
        "1045",
    )):
        return "This account cannot read that metric."

    if "driver" in lower and ("not found" in lower or "can't open" in lower):
        return "ODBC Driver 17 for SQL Server is not installed on this host."

    return "This metric could not be loaded. Refresh and try again."


def _demo():
    assert "DOMAIN\\user" in explain_error(
        Exception("Login failed for user 'DOMAIN\\user'")
    )
    assert "reach" in explain_error(Exception("Login timeout expired")).lower() or "Could not reach" in explain_error(
        Exception("Login timeout expired")
    )
    assert "secret" not in explain_error(Exception("PWD=secret; timeout"))
    assert "Refresh" in explain_error(Exception("something odd"))


if __name__ == "__main__":
    _demo()
