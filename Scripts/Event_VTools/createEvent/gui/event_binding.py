"""Formulario <-> evento: cargar, leer, detectar cambios sin guardar y validar."""

from __future__ import annotations

import tkinter as tk
from datetime import date

from .. import automation as event_filler
from .constants import EVENT_CATEGORIES
from .helpers import _unwrap_html, _wrap_html


class EventBindingMixin:
    def _set_text(self, widget: tk.Text, value: str):
        prev_state = widget.cget("state")
        widget.config(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", _unwrap_html(value))
        widget.config(state=prev_state)

    def _blank_event(self) -> dict:
        today = date.today()
        day = f"{today.day:02d} {event_filler.MONTHS_EN[today.month - 1]} {today.year}"
        return {
            "title": "",
            "category": "",
            "start_time": f"{day} 09:00 AM",
            "end_time": f"{day} 11:00 AM",
            "timezone": "America/Mexico_City",
            "description": "", "header": "", "footer": "", "agenda": "",
            "keywords": "", "survey_url": "",
            "cohosts": [],
            "location": {"type": "physical", "country": "Mexico"},
        }

    def _populate_form(self, event: dict) -> None:
        """Vuelca `event` en el formulario y lo toma como punto de partida (sin cambios)."""
        self.title_var.set(event.get("title", ""))
        self.start_picker.set_from_string(event.get("start_time", ""))
        self.end_picker.set_from_string(event.get("end_time", ""))
        self.timezone_var.set(event.get("timezone", "America/Mexico_City"))

        self.category_var.set(event.get("category", ""))
        self._update_subcategory_options(selected=event.get("subcategory", ""))

        self._set_text(self.description_text, event.get("description", ""))
        self._set_text(self.header_text, event.get("header", ""))
        self._set_text(self.footer_text, event.get("footer", ""))
        self._set_text(self.agenda_text, event.get("agenda", ""))
        self.keywords_var.set(event.get("keywords", ""))
        self.survey_url_var.set(event.get("survey_url", ""))

        loc = event.get("location", {})
        self.location_type_var.set(loc.get("type", "physical"))
        self.address1_var.set(loc.get("address1", ""))
        self.address2_var.set(loc.get("address2", ""))
        self.city_var.set(loc.get("city", ""))
        self.postal_code_var.set(loc.get("postal_code", ""))
        self.building_var.set(loc.get("building", ""))
        self.country_var.set(loc.get("country", ""))
        self.state_var.set(loc.get("state", ""))
        self._update_location_visibility()
        self._set_text(self.virtual_info_text, loc.get("virtual_info_html", ""))
        self._update_location_visibility()

        self._load_cohosts(event.get("cohosts", []))
        self._mark_clean(event)

    def _mark_clean(self, event: dict) -> None:
        """`event` pasa a ser el evento en edición; lo que muestre el formulario ahora no cuenta como cambio."""
        self._base_event_data = dict(event)
        self._selected_name = event.get("name")  # None = evento nuevo sin guardar
        self._baseline = self._current_event()

    def _is_dirty(self) -> bool:
        return self._current_event() != self._baseline

    def _current_event(self) -> dict:
        # La base conserva lo que el formulario no edita (speakers, asistencia, etc.).
        base = dict(self._base_event_data)
        base.pop("name", None)  # el nombre es solo de la lista; no viaja a la automatización

        base["title"] = self.title_var.get().strip()
        base["start_time"] = self.start_picker.get_vtools_string()
        base["end_time"] = self.end_picker.get_vtools_string()
        base["timezone"] = self.timezone_var.get().strip()

        base["category"] = self.category_var.get().strip()
        subcategory = self.subcategory_var.get().strip()
        if subcategory:
            base["subcategory"] = subcategory
        else:
            base.pop("subcategory", None)

        base["description"] = _wrap_html(self.description_text.get("1.0", "end-1c"))
        base["header"] = _wrap_html(self.header_text.get("1.0", "end-1c"))
        base["footer"] = _wrap_html(self.footer_text.get("1.0", "end-1c"))
        base["agenda"] = _wrap_html(self.agenda_text.get("1.0", "end-1c"))
        base["keywords"] = self.keywords_var.get().strip()
        base["survey_url"] = self.survey_url_var.get().strip()

        base["location"] = {
            "type": self.location_type_var.get(),
            "address1": self.address1_var.get().strip(),
            "address2": self.address2_var.get().strip(),
            "city": self.city_var.get().strip(),
            "postal_code": self.postal_code_var.get().strip(),
            "building": self.building_var.get().strip(),
            "country": self.country_var.get().strip(),
            "state": self.state_var.get().strip(),
            "virtual_info_html": _wrap_html(self.virtual_info_text.get("1.0", "end-1c")),
        }
        base["cohosts"] = [
            {
                "organization": row["org_var"].get().strip(),
                "spoid": row["spoid_var"].get().strip(),
                "email": row["email_var"].get().strip(),
            }
            for row in self.cohost_rows
            if any(
                (
                    row["org_var"].get().strip(),
                    row["spoid_var"].get().strip(),
                    row["email_var"].get().strip(),
                )
            )
        ]
        return base

    def _validate_event_fields(self, event: dict) -> str | None:
        """Mensaje de error si falta algo que vTools exige; None si todo está en orden."""
        if not event.get("title"):
            return "El evento necesita un título (pestaña «Contenido»)."
        category = event.get("category", "")
        if not category:
            return "Selecciona una categoría (pestaña «Categoría»)."
        if category not in EVENT_CATEGORIES:
            return f"«{category}» no es una categoría válida de vTools."
        subcategory = event.get("subcategory")
        if subcategory and subcategory not in EVENT_CATEGORIES[category]:
            return f"«{subcategory}» no es una subcategoría válida de «{category}»."
        return None
