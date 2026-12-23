"""Pestaña Categoría (categoría y subcategoría de vTools)."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..constants import EVENT_CATEGORIES


class CategoriaTabMixin:
    def _build_tab_categoria(self, parent):
        pad = {"padx": 8, "pady": 8}

        ttk.Label(parent, text="Categoría:").grid(row=0, column=0, sticky="w", **pad)
        self.category_var = tk.StringVar()
        self.category_combo = ttk.Combobox(
            parent, textvariable=self.category_var, values=list(EVENT_CATEGORIES),
            state="readonly", width=30,
        )
        self.category_combo.grid(row=0, column=1, sticky="w", **pad)
        self.category_combo.bind("<<ComboboxSelected>>", lambda _evt: self._update_subcategory_options())

        ttk.Label(parent, text="Subcategoría:").grid(row=1, column=0, sticky="w", **pad)
        self.subcategory_var = tk.StringVar()
        self.subcategory_combo = ttk.Combobox(
            parent, textvariable=self.subcategory_var, values=[], state="disabled", width=30,
        )
        self.subcategory_combo.grid(row=1, column=1, sticky="w", **pad)

        ttk.Label(
            parent,
            text="Las opciones son las oficiales de vTools. «Technical» no tiene subcategorías.",
            foreground="#555555",
        ).grid(row=2, column=0, columnspan=2, sticky="w", padx=8, pady=(8, 0))

    def _update_subcategory_options(self, selected: str = ""):
        """Rellena la subcategoría según la categoría; la limpia si ya no corresponde."""
        subs = EVENT_CATEGORIES.get(self.category_var.get(), [])
        self.subcategory_combo.configure(values=subs, state="readonly" if subs else "disabled")
        self.subcategory_var.set(selected if selected in subs else "")
