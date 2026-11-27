import sys

from app import create_app
from app.services.windows_identity import accounts_match, current_windows_account
from app.settings import MSSQL_WINDOWS_USER

app = create_app()


if __name__ == "__main__":
    actual = current_windows_account()
    if not accounts_match(MSSQL_WINDOWS_USER, actual):
        print(
            f"WARNING: running as {actual}. "
            f"MSSQL Trusted Connection needs {MSSQL_WINDOWS_USER}. "
            f"SQL logins may exist on the servers, but probes will fail until "
            f"you start this process as {MSSQL_WINDOWS_USER}.",
            file=sys.stderr,
        )
    else:
        print(f"MSSQL Windows auth identity OK: {actual}")

    app.run(host="0.0.0.0", port=80, debug=True, threaded=True)
