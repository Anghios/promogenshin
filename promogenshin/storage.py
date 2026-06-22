"""Almacenamiento cifrado de la cuenta (cookies) en local.

La clave de cifrado Fernet se guarda en el Administrador de credenciales de
Windows (vía `keyring`), NO junto a los datos. Si keyring falla por algún
motivo, caemos a un fichero de clave local (menos seguro, pero funcional).

Nunca se almacena la contraseña del usuario: solo las cookies/token que
devuelve el login, que además caducan y son revocables.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Optional

from cryptography.fernet import Fernet, InvalidToken

SERVICE = "Promogenshin"
_KEY_NAME = "fernet-key"

APP_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Promogenshin"
ACCOUNT_FILE = APP_DIR / "account.dat"
_KEY_FILE = APP_DIR / "key.bin"  # solo fallback si no hay keyring


def _get_or_create_key() -> bytes:
    # Preferimos el almacén seguro del SO.
    try:
        import keyring

        existing = keyring.get_password(SERVICE, _KEY_NAME)
        if existing:
            return existing.encode()
        key = Fernet.generate_key()
        keyring.set_password(SERVICE, _KEY_NAME, key.decode())
        return key
    except Exception:
        # Fallback a fichero local.
        APP_DIR.mkdir(parents=True, exist_ok=True)
        if _KEY_FILE.exists():
            return _KEY_FILE.read_bytes()
        key = Fernet.generate_key()
        _KEY_FILE.write_bytes(key)
        return key


def save_account(data: dict[str, Any]) -> None:
    """Cifra y guarda los datos de la cuenta (cookies + uid + nickname)."""
    APP_DIR.mkdir(parents=True, exist_ok=True)
    token = Fernet(_get_or_create_key()).encrypt(json.dumps(data).encode("utf-8"))
    ACCOUNT_FILE.write_bytes(token)


def load_account() -> Optional[dict[str, Any]]:
    """Devuelve los datos de la cuenta guardada, o None si no hay/está corrupta."""
    if not ACCOUNT_FILE.exists():
        return None
    try:
        raw = Fernet(_get_or_create_key()).decrypt(ACCOUNT_FILE.read_bytes())
        return json.loads(raw)
    except (InvalidToken, json.JSONDecodeError, ValueError):
        return None


def clear_account() -> None:
    """Elimina la cuenta guardada (logout)."""
    ACCOUNT_FILE.unlink(missing_ok=True)


def has_account() -> bool:
    return ACCOUNT_FILE.exists()
