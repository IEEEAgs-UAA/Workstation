"""Selector compuesto de fecha (día/mes/año) + hora/minuto en formato de 24 horas."""

from __future__ import annotations

import calendar
import tkinter as tk
from datetime import date
from tkinter import ttk

from .. import automation as event_filler
from .typeahead import TypeAhead

MONTHS_ES = [
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
]


class DateTimePicker(ttk.Frame):
    """
    Selector compuesto: día / mes / año + hora (0-23) : minuto, todo en listas
    desplegables de solo lectura. Nunca produce texto libre, así que el formato
    que exige vTools queda garantizado por construcción.

    La hora se muestra en 24 h, pero `get_vtools_string()` la convierte al formato
    que pide vTools (`hh:mm AM/PM`). También se puede teclear sobre cada lista
    (ver TypeAhead): "2" salta al día 02, "N" al mes Noviembre, "23" a la hora 23.
    """

    def __init__(self, parent):
        super().__init__(parent)

        today = date.today()
        self._years = list(range(today.year - 1, today.year + 6))
        self._day_values: list[str] = []

        self.day_var = tk.StringVar(value=f"{today.day:02d}")
        self.day_combo = ttk.Combobox(self, textvariable=self.day_var, width=3, state="readonly")
        self.day_combo.grid(row=0, column=0, padx=(0, 4))

        self.month_var = tk.StringVar(value=MONTHS_ES[today.month - 1])
        self.month_combo = ttk.Combobox(
            self, textvariable=self.month_var, values=MONTHS_ES, width=11, state="readonly",
        )
        self.month_combo.grid(row=0, column=1, padx=(0, 4))

        self.year_var = tk.StringVar(value=str(today.year))
        self.year_combo = ttk.Combobox(
            self, textvariable=self.year_var, values=[str(y) for y in self._years],
            width=5, state="readonly",
        )
        self.year_combo.grid(row=0, column=2, padx=(0, 10))

        self.month_combo.bind("<<ComboboxSelected>>", self._on_month_or_year_changed)
        self.year_combo.bind("<<ComboboxSelected>>", self._on_month_or_year_changed)

        self.hour_values = [f"{h:02d}" for h in range(0, 24)]
        self.hour_var = tk.StringVar(value="12")
        self.hour_combo = ttk.Combobox(
            self, textvariable=self.hour_var, values=self.hour_values, width=3, state="readonly",
        )
        self.hour_combo.grid(row=0, column=3)

        ttk.Label(self, text=":").grid(row=0, column=4, padx=2)

        self.minute_values = [f"{m:02d}" for m in range(0, 60)]
        self.minute_var = tk.StringVar(value="00")
        self.minute_combo = ttk.Combobox(
            self, textvariable=self.minute_var, values=self.minute_values, width=3, state="readonly",
        )
        self.minute_combo.grid(row=0, column=5)

        ttk.Label(self, text="24 h", foreground="#555555").grid(row=0, column=6, padx=(6, 0))

        # Escribir para saltar al valor (cada TypeAhead se engancha a su lista).
        TypeAhead(self.day_combo, self.day_var, lambda: self._day_values, "number")
        TypeAhead(self.month_combo, self.month_var, lambda: MONTHS_ES, "text", on_change=self._refresh_days)
        TypeAhead(self.year_combo, self.year_var, lambda: [str(y) for y in self._years], "prefix",
                  on_change=self._refresh_days)
        TypeAhead(self.hour_combo, self.hour_var, lambda: self.hour_values, "number")
        TypeAhead(self.minute_combo, self.minute_var, lambda: self.minute_values, "number")

        self._refresh_days()

    def _month_number(self) -> int:
        return MONTHS_ES.index(self.month_var.get()) + 1

    def _refresh_days(self) -> None:
        """Ajusta los días disponibles al mes/año elegidos (28-31) y corrige el día si se pasa."""
        last_day = calendar.monthrange(int(self.year_var.get()), self._month_number())[1]
        self._day_values = [f"{d:02d}" for d in range(1, last_day + 1)]
        self.day_combo.configure(values=self._day_values)
        if int(self.day_var.get()) > last_day:
            self.day_var.set(f"{last_day:02d}")

    def _on_month_or_year_changed(self, _evt=None) -> None:
        self._refresh_days()

    def get_vtools_string(self) -> str:
        month_str = event_filler.MONTHS_EN[self._month_number() - 1]
        hour24 = int(self.hour_var.get())
        hour12 = hour24 % 12 or 12  # 0 -> 12 AM, 12 -> 12 PM
        ampm = "AM" if hour24 < 12 else "PM"
        return (
            f"{self.day_var.get()} {month_str} {self.year_var.get()} "
            f"{hour12:02d}:{self.minute_var.get()} {ampm}"
        )

    def set_from_string(self, value: str) -> None:
        try:
            dt = event_filler.validate_datetime_str(value)
        except ValueError:
            return

        # Si el evento cae fuera del rango de años mostrado, se amplía la lista.
        if dt.year < self._years[0] or dt.year > self._years[-1]:
            self._years = list(range(min(self._years[0], dt.year), max(self._years[-1], dt.year) + 1))
            self.year_combo.configure(values=[str(y) for y in self._years])

        self.year_var.set(str(dt.year))
        self.month_var.set(MONTHS_ES[dt.month - 1])
        self._refresh_days()
        self.day_var.set(f"{dt.day:02d}")

        self.hour_var.set(f"{dt.hour:02d}")
        self.minute_var.set(f"{dt.minute:02d}")
