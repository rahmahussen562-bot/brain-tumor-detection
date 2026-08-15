"""braintumor/auth.py - Role-based access control for the AdaptiveScan clinical app.

=============================================================================
HONEST SCOPE - READ BEFORE CLAIMING COMPLIANCE
=============================================================================
This module implements *demonstration-grade access control* for a research
prototype: salted PBKDF2-SHA256 password hashing (no plaintext at rest),
two roles, and an append-only audit trail.

It is **NOT a HIPAA-compliant authentication system**. HIPAA additionally
requires, at minimum: encryption of PHI at rest and in transit (TLS + disk),
tamper-evident immutable audit logs, enforced session timeout and re-auth,
key management, least-privilege infrastructure, signed Business Associate
Agreements with every processor (including any external LLM API), documented
breach-notification procedures, and physical/administrative safeguards. None
of those can be delivered by a single-file Streamlit application.

Describe this layer as "role-based access control with an audit trail",
never as "HIPAA compliant".
=============================================================================

Roles
-----
* ``manager``  - Clinical Director. Full oversight: learning dashboard,
                 retraining queue moderation, audit log, raw inspectors.
* ``doctor``   - Radiologist. Clinical scanner workspace and reports only;
                 no access to system logs or retraining mechanics.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from . import config

ROLES = ("manager", "doctor")

AUTH_DIR = config.OUT_DIR / "auth"
AUTH_DIR.mkdir(parents=True, exist_ok=True)
USERS_FILE = AUTH_DIR / "users.json"
AUDIT_LOG = AUTH_DIR / "audit_log.jsonl"

_PBKDF2_ROUNDS = 240_000

# Demo accounts, seeded on first run. Passwords are hashed immediately; the
# plaintext below exists only so a defense/demo can log in out of the box.
# In any real deployment, delete users.json and provision real accounts.
_DEMO_ACCOUNTS = [
    ("director", "MindScan#2026", "manager", "Dr. Clinical Director"),
    ("radiologist", "Radiology#2026", "doctor", "Dr. Attending Radiologist"),
]


# ---------------------------------------------------------------------------
# Password hashing (salted PBKDF2-SHA256; constant-time comparison)
# ---------------------------------------------------------------------------
def hash_password(password: str, salt: Optional[str] = None):
    """Return (salt_hex, hash_hex). A fresh random salt is generated if absent."""
    salt = salt or os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                             bytes.fromhex(salt), _PBKDF2_ROUNDS)
    return salt, dk.hex()


def _verify_password(password: str, salt: str, expected_hash: str) -> bool:
    _, candidate = hash_password(password, salt)
    return hmac.compare_digest(candidate, expected_hash)


# ---------------------------------------------------------------------------
# User store
# ---------------------------------------------------------------------------
def _seed_users() -> Dict[str, Dict]:
    users: Dict[str, Dict] = {}
    for username, password, role, display in _DEMO_ACCOUNTS:
        salt, digest = hash_password(password)
        users[username] = {"role": role, "display_name": display,
                           "salt": salt, "hash": digest,
                           "created": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    USERS_FILE.write_text(json.dumps({"users": users}, indent=2), encoding="utf-8")
    return users


def load_users() -> Dict[str, Dict]:
    """Load the user store, seeding demo accounts on first run."""
    if not USERS_FILE.exists():
        return _seed_users()
    try:
        return json.loads(USERS_FILE.read_text(encoding="utf-8")).get("users", {})
    except Exception:
        return _seed_users()


def add_user(username: str, password: str, role: str, display_name: str = "") -> Dict:
    """Provision a new account (password stored only as a salted hash)."""
    if role not in ROLES:
        raise ValueError(f"role must be one of {ROLES}")
    users = load_users()
    salt, digest = hash_password(password)
    users[username] = {"role": role, "display_name": display_name or username,
                       "salt": salt, "hash": digest,
                       "created": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    USERS_FILE.write_text(json.dumps({"users": users}, indent=2), encoding="utf-8")
    return {"username": username, "role": role, "display_name": users[username]["display_name"]}


# ---------------------------------------------------------------------------
# Authentication + audit trail
# ---------------------------------------------------------------------------
def authenticate(username: str, password: str) -> Optional[Dict]:
    """Return the user record on success, else None. Every attempt is audited."""
    users = load_users()
    rec = users.get((username or "").strip())
    if not rec or not _verify_password(password or "", rec["salt"], rec["hash"]):
        log_event(username or "<unknown>", "login_failed", "invalid credentials")
        return None
    log_event(username, "login_success", f"role={rec['role']}")
    return {"username": username, "role": rec["role"],
            "display_name": rec.get("display_name", username)}


def log_event(username: str, action: str, detail: str = "") -> None:
    """Append one entry to the access/action audit trail."""
    entry = {"timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "user": username, "action": action, "detail": detail}
    with open(AUDIT_LOG, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")


def read_audit(limit: int = 200) -> List[Dict]:
    """Most-recent-first audit entries."""
    if not AUDIT_LOG.exists():
        return []
    out: List[Dict] = []
    for line in AUDIT_LOG.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except Exception:
                pass
    return list(reversed(out))[:max(0, int(limit))]
