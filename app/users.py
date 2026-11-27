import ctypes
import re
from ctypes import wintypes

from app.settings import ALLOWED_DOMAIN
DEFAULT_ROLE = "User"

# Any normal company mailbox local-part (not Windows SAM / .ext accounts).
_LOCAL_RE = re.compile(r"^[a-z][a-z0-9._-]{0,63}$")

# Type 3 (NETWORK) can accept bogus UPNs on some hosts — do not use it for password checks.
LOGON32_LOGON_INTERACTIVE = 2
LOGON32_LOGON_NETWORK_CLEARTEXT = 8
LOGON32_PROVIDER_DEFAULT = 0

_advapi32 = ctypes.windll.advapi32
_kernel32 = ctypes.windll.kernel32
_advapi32.LogonUserW.argtypes = [
    wintypes.LPCWSTR,
    wintypes.LPCWSTR,
    wintypes.LPCWSTR,
    wintypes.DWORD,
    wintypes.DWORD,
    ctypes.POINTER(wintypes.HANDLE),
]
_advapi32.LogonUserW.restype = wintypes.BOOL
_kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
_kernel32.CloseHandle.restype = wintypes.BOOL


def normalize_user_id(value):
    """Accept any company user id; reject Windows accounts."""
    text = (value or "").strip().lower()
    if not text:
        return None

    if "\\" in text or "/" in text:
        return None
    if text.endswith(".ext") or ".ext@" in text:
        return None
    if "@" not in text:
        return None

    local, _, domain = text.partition("@")
    if domain != ALLOWED_DOMAIN:
        return None
    if not local or not _LOCAL_RE.fullmatch(local):
        return None
    if local.endswith(".ext"):
        return None
    return f"{local}@{ALLOWED_DOMAIN}"


def is_allowed_session_user(username):
    return normalize_user_id(username) is not None


def authenticate(user_id, password):
    """Any user may sign in with their Active Directory password."""
    email = normalize_user_id(user_id)
    if email is None:
        return (
            None,
            f"Use your company user id (example: name@{ALLOWED_DOMAIN}). "
            "External (.ext) accounts are not allowed.",
        )
    if not (password or "").strip():
        return None, "Password is required."

    # Validate against AD for every account — no allowlist, no shared bypass.
    if not _validate_ad_password(email, password):
        return None, "Invalid user id or password."

    return {"username": email, "role": DEFAULT_ROLE}, None


def _validate_ad_password(upn, password):
    """Check UPN + password with Active Directory (works for any user in ALLOWED_DOMAIN)."""
    for logon_type in (LOGON32_LOGON_NETWORK_CLEARTEXT, LOGON32_LOGON_INTERACTIVE):
        handle = wintypes.HANDLE()
        ok = _advapi32.LogonUserW(
            upn,
            None,
            password,
            logon_type,
            LOGON32_PROVIDER_DEFAULT,
            ctypes.byref(handle),
        )
        if ok:
            _kernel32.CloseHandle(handle)
            return True
    return False
