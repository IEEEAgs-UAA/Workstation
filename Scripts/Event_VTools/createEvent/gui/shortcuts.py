"""Atajos de teclado: edición de texto (Ctrl+Supr, Ctrl+A, Ctrl+Shift+flechas) y Ctrl+Enter.

Se registran por *clase* de widget (Text, Entry, TEntry, TCombobox), así valen para todos los
campos de la app —incluidos los que se crean después, como los bloques de co-hosts—
sin tocar cada pestaña.
"""

from __future__ import annotations

import tkinter as tk
from typing import Callable

_TEXT_CLASSES = ("Text", "Entry", "TEntry", "TCombobox")


# ----------------------------------------------------------------------------
# Límites de palabra (funciones puras, sin Tk)
# ----------------------------------------------------------------------------
def _char_class(ch: str) -> str:
    if ch.isspace():
        return "s"
    if ch.isalnum() or ch == "_":
        return "w"
    return "p"


def word_forward(text: str, pos: int) -> int:
    """Posición del inicio de la siguiente palabra (salta la palabra actual y los espacios que la siguen)."""
    n, j = len(text), pos
    if j < n and not text[j].isspace():
        cls = _char_class(text[j])
        while j < n and _char_class(text[j]) == cls:
            j += 1
    while j < n and text[j].isspace():
        j += 1
    return j


def word_backward(text: str, pos: int) -> int:
    """Posición del inicio de la palabra anterior (salta los espacios previos y la palabra)."""
    j = pos
    while j > 0 and text[j - 1].isspace():
        j -= 1
    if j > 0:
        cls = _char_class(text[j - 1])
        while j > 0 and _char_class(text[j - 1]) == cls:
            j -= 1
    return j


# ----------------------------------------------------------------------------
# Adaptador: Text y Entry/Combobox con la misma interfaz, en posiciones (nº de caracteres)
# ----------------------------------------------------------------------------
class _Field:
    def __init__(self, widget):
        self.w = widget
        self.is_text = isinstance(widget, tk.Text)

    def text(self) -> str:
        return self.w.get("1.0", "end-1c") if self.is_text else self.w.get()

    def _index(self, offset: int):
        return self.w.index(f"1.0+{offset}c") if self.is_text else offset

    def _offset(self, index) -> int:
        return len(self.w.get("1.0", str(index))) if self.is_text else int(self.w.index(index))

    def cursor(self) -> int:
        return self._offset("insert")

    def set_cursor(self, offset: int) -> None:
        if self.is_text:
            self.w.mark_set("insert", self._index(offset))
            self.w.see("insert")
        else:
            self.w.icursor(offset)

    def selection(self) -> tuple[int, int] | None:
        if self.is_text:
            ranges = self.w.tag_ranges("sel")
            return (self._offset(ranges[0]), self._offset(ranges[1])) if ranges else None
        if not self.w.selection_present():
            return None
        return int(self.w.index("sel.first")), int(self.w.index("sel.last"))

    def set_selection(self, lo: int, hi: int) -> None:
        if self.is_text:
            self.w.tag_remove("sel", "1.0", "end")
            if lo != hi:
                self.w.tag_add("sel", self._index(lo), self._index(hi))
        elif lo == hi:
            self.w.selection_clear()
        else:
            self.w.selection_range(lo, hi)

    def delete(self, lo: int, hi: int) -> None:
        self.w.delete(self._index(lo), self._index(hi))

    def editable(self) -> bool:
        if hasattr(self.w, "instate"):  # widgets ttk
            return not (self.w.instate(["disabled"]) or self.w.instate(["readonly"]))
        return str(self.w.cget("state")) == "normal"


# ----------------------------------------------------------------------------
# Manejadores
# ----------------------------------------------------------------------------
def _select_all(event):
    field = _Field(event.widget)
    length = len(field.text())
    field.set_selection(0, length)
    field.set_cursor(length)
    return "break"


def _delete_word(direction: int):
    def handler(event):
        field = _Field(event.widget)
        if not field.editable():
            return "break"
        selection = field.selection()
        if selection:  # con algo seleccionado, borra la selección (como Supr/Retroceso)
            field.delete(*selection)
            return "break"
        text, cursor = field.text(), field.cursor()
        target = word_forward(text, cursor) if direction > 0 else word_backward(text, cursor)
        lo, hi = sorted((cursor, target))
        if lo != hi:
            field.delete(lo, hi)
        return "break"
    return handler


def _move_by_word(direction: int, extend: bool):
    def handler(event):
        field = _Field(event.widget)
        text, cursor = field.text(), field.cursor()
        target = word_forward(text, cursor) if direction > 0 else word_backward(text, cursor)
        if extend:
            selection = field.selection()
            # El ancla es el extremo de la selección opuesto al cursor.
            anchor = (selection[1] if cursor == selection[0] else selection[0]) if selection else cursor
            field.set_selection(*sorted((anchor, target)))
        else:
            field.set_selection(0, 0)
        field.set_cursor(target)
        return "break"
    return handler


def install_text_shortcuts(root: tk.Misc) -> None:
    """Ctrl+A, Ctrl+Supr, Ctrl+Retroceso, Ctrl+←/→ y Ctrl+Shift+←/→ en todos los campos de texto."""
    prev_word, next_word = _move_by_word(-1, extend=False), _move_by_word(+1, extend=False)
    select_prev_word, select_next_word = _move_by_word(-1, extend=True), _move_by_word(+1, extend=True)
    bindings = {
        "<Control-a>": _select_all,
        "<Control-A>": _select_all,
        "<Control-Delete>": _delete_word(+1),
        "<Control-BackSpace>": _delete_word(-1),
        "<Control-Left>": prev_word,
        "<Control-Right>": next_word,
        "<Control-Shift-Left>": select_prev_word,
        "<Control-Shift-Right>": select_next_word,
        # Tk da prioridad a sus eventos virtuales sobre la combinación física: se reemplazan también
        # (en macOS esos virtuales corresponden a Option+flechas).
        "<<PrevWord>>": prev_word,
        "<<NextWord>>": next_word,
        "<<SelectPrevWord>>": select_prev_word,
        "<<SelectNextWord>>": select_next_word,
    }
    for widget_class in _TEXT_CLASSES:
        for sequence, handler in bindings.items():
            root.bind_class(widget_class, sequence, handler)


def install_run_shortcut(root: tk.Misc, callback: Callable[[], None]) -> None:
    """Ctrl+Enter (también el Enter del teclado numérico) ejecuta `callback` desde cualquier campo."""
    def handler(_event):
        callback()
        return "break"

    for sequence in ("<Control-Return>", "<Control-KP_Enter>"):
        root.bind_all(sequence, handler)
        # Text inserta un salto de línea con Return aunque lleve Ctrl: hay que interceptarlo en su clase.
        root.bind_class("Text", sequence, handler)
