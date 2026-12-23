"""Guardado local de credenciales en el llavero del sistema (paquete `keyring`).

Usa Credential Manager en Windows, Keychain en macOS y Secret Service
(GNOME Keyring / KWallet) en Linux. Nada se escribe en texto plano en disco.
"""

from __future__ import annotations

try:
    import keyring
    from keyring.errors import KeyringError
except ImportError:  # keyring es opcional: sin él simplemente no se puede recordar la contraseña
    keyring = None

    class KeyringError(Exception):
        pass

SERVICE_NAME = "IEEE_vTools_Filler"
_USERNAME_KEY = "__last_username__"  # entrada auxiliar: recuerda qué usuario fue el último guardado


def is_available() -> bool:
    """True si el paquete `keyring` está instalado (no garantiza que haya un backend funcional)."""
    return keyring is not None


def load_credentials() -> tuple[str, str]:
    """Devuelve (usuario, contraseña) guardados, o ("", "") si no hay o el llavero no responde."""
    if keyring is None:
        return "", ""
    try:
        username = keyring.get_password(SERVICE_NAME, _USERNAME_KEY) or ""
        password = (keyring.get_password(SERVICE_NAME, username) or "") if username else ""
    except KeyringError:
        return "", ""
    return username, password


def save_credentials(username: str, password: str) -> None:
    """Guarda usuario y contraseña. Lanza RuntimeError/KeyringError si el llavero no está disponible."""
    if keyring is None:
        raise RuntimeError("Falta la dependencia 'keyring'. Instálala con: pip install keyring")

    previous = keyring.get_password(SERVICE_NAME, _USERNAME_KEY)
    if previous and previous != username:
        try:  # el usuario cambió: no dejar la contraseña anterior huérfana
            keyring.delete_password(SERVICE_NAME, previous)
        except KeyringError:
            pass

    keyring.set_password(SERVICE_NAME, _USERNAME_KEY, username)
    keyring.set_password(SERVICE_NAME, username, password)


def forget_credentials() -> None:
    """Borra del llavero lo que se haya guardado. Lanza KeyringError si el llavero no está disponible."""
    if keyring is None:
        return
    username = keyring.get_password(SERVICE_NAME, _USERNAME_KEY)
    for key in (username, _USERNAME_KEY):
        if not key:
            continue
        try:
            keyring.delete_password(SERVICE_NAME, key)
        except KeyringError:
            pass