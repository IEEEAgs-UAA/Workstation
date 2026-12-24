"""Búsqueda por teclado en listas desplegables de solo lectura (ttk.Combobox).

Un ttk.Combobox en modo "readonly" ignora el teclado. `TypeAhead` le permite saltar al
valor tecleado: la tecla se acumula en un búfer que se reinicia tras una pausa corta.

  mode="number"  días/horas/minutos: "2" -> 02, "2" y "1" seguidos -> 21, "3" y "5" -> 05
  mode="text"    meses: "N" -> Noviembre, "Ju" -> Junio, "Jul" -> Julio, "M","M" -> Marzo, Mayo;
                 también acepta el número del mes ("1","1" -> Noviembre)
  mode="prefix"  años: lo tecleado se compara con el inicio de cada valor ("2028")
"""

from __future__ import annotations

import time
from typing import Callable

_CONTROL_MASK = 0x4


class TypeAhead:
    TIMEOUT = 0.9  # segundos sin teclear antes de empezar una búsqueda nueva

    def __init__(self, combo, var, values_fn: Callable[[], list[str]], mode: str,
                 on_change: Callable[[], None] | None = None):
        self.var = var
        self.values_fn = values_fn
        self.mode = mode
        self.on_change = on_change
        self._buffer = ""
        self._last = 0.0
        combo.bind("<KeyPress>", self._on_key, add="+")

    def _on_key(self, event):
        ch = event.char
        # Teclas de control, Tab, espacio y combinaciones con Ctrl (Ctrl+A, Ctrl+Enter...) no se tocan.
        if not ch or len(ch) != 1 or not ch.isprintable() or ch.isspace() or (event.state & _CONTROL_MASK):
            return None

        now = time.monotonic()
        if now - self._last > self.TIMEOUT:
            self._buffer = ""
        self._last = now

        choice = self._match(ch, list(self.values_fn()))
        if choice is not None and choice != self.var.get():
            self.var.set(choice)
            if self.on_change:
                self.on_change()
        return "break"

    def _match(self, ch: str, values: list[str]) -> str | None:
        if self.mode == "number":
            return self._match_number(ch, values, [int(v) for v in values])
        if self.mode == "prefix":
            return self._match_prefix(ch, values)
        if ch.isdigit():  # mode == "text": el número del mes (1-12)
            return self._match_number(ch, values, list(range(1, len(values) + 1)))
        return self._match_text(ch, values)

    def _match_number(self, ch: str, values: list[str], numbers: list[int]) -> str | None:
        if not ch.isdigit():
            return None
        # Si lo acumulado ya no cabe (p. ej. "3" y "5" en días), se empieza de nuevo con la última tecla.
        for candidate in (self._buffer + ch, ch):
            n = int(candidate)
            if n in numbers:
                self._buffer = candidate
                return values[numbers.index(n)]
            if n == 0:  # "0" inicial: esperar el siguiente dígito ("0","5" -> 05)
                self._buffer = candidate
                return None
        self._buffer = ""
        return None

    def _match_prefix(self, ch: str, values: list[str]) -> str | None:
        for candidate in (self._buffer + ch, ch):
            for value in values:
                if value.startswith(candidate):
                    self._buffer = candidate
                    return value
        self._buffer = ""
        return None

    def _match_text(self, ch: str, values: list[str]) -> str | None:
        lowered = [v.lower() for v in values]
        ch = ch.lower()
        buf = self._buffer + ch

        # Misma letra repetida ("M","M"): rotar entre los valores que empiezan con ella.
        if len(buf) > 1 and set(buf) == {ch}:
            hits = [i for i, v in enumerate(lowered) if v.startswith(ch)]
            if len(hits) > 1:
                current = values.index(self.var.get()) if self.var.get() in values else -1
                later = [i for i in hits if i > current]
                self._buffer = buf
                return values[later[0] if later else hits[0]]

        for candidate in (buf, ch):
            hits = [i for i, v in enumerate(lowered) if v.startswith(candidate)]
            if hits:
                self._buffer = candidate
                return values[hits[0]]
        self._buffer = ""
        return None
