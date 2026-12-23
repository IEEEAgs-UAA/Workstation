"""Lista de eventos guardados y sus acciones: nuevo, guardar, guardar como, eliminar."""

from __future__ import annotations

from tkinter import messagebox, simpledialog

from . import events_store

NEW_EVENT_LABEL = "— Nuevo evento (sin guardar) —"


class EventsMixin:
    # ------------------------------------------------------------------
    # Lista
    # ------------------------------------------------------------------
    def _load_events(self) -> None:
        self.events = []
        try:
            self.events = events_store.load_events()
        except (events_store.EventsFileError, OSError) as exc:
            message = (
                f"{exc}\n\nNo se cargaron tus eventos y no se modificará el archivo. "
                "Corrígelo o renómbralo y reinicia la app."
            )
            self.after(200, lambda: messagebox.showwarning("Eventos no disponibles", message))

    def _event_labels(self) -> list[str]:
        return [e["name"] for e in self.events]

    def _set_combo_selection(self, name: str | None) -> None:
        """Muestra `name` en la lista; None = entrada «Nuevo evento»."""
        labels = self._event_labels()
        self.event_combo.configure(values=labels)
        if name is not None and name in labels:
            self.event_combo.current(labels.index(name))
        else:
            self.event_combo.set(NEW_EVENT_LABEL)
        self._update_event_buttons()

    def _update_event_buttons(self) -> None:
        saved_selected = self.event_combo.current() >= 0
        self.delete_event_btn.config(state="normal" if saved_selected else "disabled")

    def _select_initial_event(self) -> None:
        if self.events:
            self._set_combo_selection(self.events[0]["name"])
            self._populate_form(self.events[0])
        else:
            self._start_new_event()

    def _start_new_event(self) -> None:
        self._set_combo_selection(None)
        self._populate_form(self._blank_event())

    # ------------------------------------------------------------------
    # Cambios sin guardar
    # ------------------------------------------------------------------
    def _confirm_unsaved(self, action: str, no_means: str) -> bool:
        """True si se puede continuar. Con cambios sin guardar, pregunta qué hacer con ellos."""
        if not self._is_dirty():
            return True
        answer = messagebox.askyesnocancel(
            "Cambios sin guardar",
            f"El evento tiene cambios sin guardar.\n\n¿Quieres guardarlos antes de {action}?\n\n"
            f"Sí: guardar\nNo: {no_means}\nCancelar: volver al formulario",
        )
        if answer is None:
            return False
        if answer:
            return self._save_current()
        return True

    # ------------------------------------------------------------------
    # Acciones de la barra superior
    # ------------------------------------------------------------------
    def _on_event_combo_selected(self, _evt=None) -> None:
        idx = self.event_combo.current()
        if idx < 0:
            return
        target_name = self.events[idx]["name"]
        if not self._confirm_unsaved("cambiar de evento", "descartar los cambios"):
            self._set_combo_selection(self._selected_name)  # vuelve a lo que se estaba editando
            return
        target = next((e for e in self.events if e["name"] == target_name), None)
        if target is None:
            return
        self._set_combo_selection(target_name)
        self._populate_form(target)

    def _on_new_event_clicked(self) -> None:
        if self._confirm_unsaved("crear un evento nuevo", "descartar los cambios"):
            self._start_new_event()

    def _on_save_event_clicked(self) -> None:
        self._save_current()

    def _on_save_event_as_clicked(self) -> None:
        self._save_current(ask_name=True)

    def _save_current(self, ask_name: bool = False) -> bool:
        """Guarda el formulario. True si quedó guardado; False si se canceló o falló."""
        event = self._current_event()
        name = self._selected_name

        if ask_name or name is None:
            proposed = simpledialog.askstring(
                "Guardar evento",
                "Nombre del evento (así aparecerá en la lista):",
                initialvalue=name or event["title"],
                parent=self,
            )
            if proposed is None:
                return False
            proposed = proposed.strip()
            if not proposed:
                messagebox.showwarning("Nombre vacío", "El evento necesita un nombre.")
                return False
            if proposed != name and any(e["name"] == proposed for e in self.events) and not messagebox.askyesno(
                "Reemplazar evento", f"Ya existe un evento llamado «{proposed}». ¿Deseas reemplazarlo?"
            ):
                return False
            name = proposed

        event["name"] = name
        try:
            events_store.save_event(event)
        except (OSError, events_store.EventsFileError) as exc:
            messagebox.showerror("No se pudo guardar el evento", str(exc))
            return False

        self._load_events()
        self._set_combo_selection(name)
        self._mark_clean(event)
        self._log(f"Evento «{name}» guardado en {events_store.events_file_path()}")
        return True

    def _on_delete_event_clicked(self) -> None:
        name = self._selected_name
        if name is None:
            return
        if not messagebox.askyesno(
            "Eliminar evento",
            f"¿Eliminar el evento «{name}»?\n\nEl archivo anterior queda como events.json.bak, "
            "pero la app no puede deshacerlo.",
        ):
            return
        try:
            events_store.delete_event(name)
        except (OSError, events_store.EventsFileError) as exc:
            messagebox.showerror("No se pudo eliminar el evento", str(exc))
            return

        self._load_events()
        self._select_initial_event()
        self._log(f"Evento «{name}» eliminado.")
