"""Almacén de eventos del usuario (archivo JSON local).

El archivo `events.json` vive en la carpeta de datos del usuario:
  Windows: %APPDATA%\\IEEE_vTools_Filler
  macOS:   ~/Library/Application Support/IEEE_vTools_Filler
  Linux:   ~/.config/IEEE_vTools_Filler   (o $XDG_CONFIG_HOME)

La primera vez se crea a partir de `data/events_seed.json` (los eventos que antes
vivían en EventsVtools.py) más las plantillas del antiguo `templates.json`, si existe.
Cada evento lleva una clave `name`, única, que es lo que se muestra en la lista.
Antes de cada escritura se conserva una copia en `events.json.bak`.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

from .helpers import _env_file_path

APP_DIR_NAME = "IEEE_vTools_Filler"
FILE_NAME = "events.json"
LEGACY_TEMPLATES_NAME = "templates.json"
FORMAT_VERSION = 1


class EventsFileError(Exception):
    """El archivo existe pero no se puede leer (p. ej. JSON dañado). Nunca se sobrescribe."""


def user_data_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / APP_DIR_NAME


def events_file_path() -> Path:
    return user_data_dir() / FILE_NAME


def seed_file_path() -> Path:
    return Path(__file__).resolve().parent.parent / "data" / "events_seed.json"


def _read_events_file(path: Path) -> list[dict]:
    try:
        events = json.loads(path.read_text(encoding="utf-8"))["events"]
        if not isinstance(events, list):
            raise ValueError("'events' no es una lista")
        names = []
        for event in events:
            if not isinstance(event, dict) or not isinstance(event.get("name"), str) or not event["name"].strip():
                raise ValueError("hay un evento sin 'name'")
            names.append(event["name"])
        if len(set(names)) != len(names):
            raise ValueError("hay nombres de evento repetidos")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise EventsFileError(f"No se pudo leer {path}: {exc!r}") from exc
    return events


def _legacy_templates() -> list[dict]:
    """Plantillas del antiguo templates.json (junto al .env), convertidas al formato nuevo."""
    path = _env_file_path().parent / LEGACY_TEMPLATES_NAME
    if not path.exists():
        return []
    try:
        converted = []
        for template in json.loads(path.read_text(encoding="utf-8"))["templates"]:
            template = dict(template)
            template["name"] = template.pop("template_name")
            converted.append(template)
        return converted
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []  # ilegibles: se ignoran; el archivo original no se toca


def _initial_events() -> list[dict]:
    seed_path = seed_file_path()
    if not seed_path.exists():
        raise EventsFileError(
            f"Falta {seed_path}. Si empaquetaste la app, agrega ese archivo con --add-data."
        )
    events = _read_events_file(seed_path)
    names = {e["name"] for e in events}
    for template in _legacy_templates():
        base_name, name, n = template["name"], template["name"], 2
        while name in names:
            name = f"{base_name} ({n})"
            n += 1
        template["name"] = name
        names.add(name)
        events.append(template)
    return events


def _write(events: list[dict]) -> None:
    """Copia .bak + escritura atómica: si algo falla a medias, el archivo anterior queda intacto."""
    path = events_file_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        try:
            shutil.copy2(path, path.with_name(path.name + ".bak"))
        except OSError:
            pass
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".events-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump({"version": FORMAT_VERSION, "events": events}, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _read_or_empty() -> list[dict]:
    path = events_file_path()
    return _read_events_file(path) if path.exists() else []


def load_events() -> list[dict]:
    """Eventos guardados. En el primer arranque crea el archivo con los eventos iniciales."""
    path = events_file_path()
    if path.exists():
        return _read_events_file(path)
    events = _initial_events()
    _write(events)
    return events


def save_event(event: dict) -> None:
    """Guarda `event` (con `name`). Si ya existe uno con ese nombre, lo reemplaza."""
    events = _read_or_empty()  # si el archivo está dañado, falla aquí y NO se sobrescribe
    for i, existing in enumerate(events):
        if existing["name"] == event["name"]:
            events[i] = event
            break
    else:
        events.append(event)
    _write(events)


def delete_event(name: str) -> None:
    _write([e for e in _read_or_empty() if e["name"] != name])
