"""Ventana principal (ensambla las pestañas y acciones)."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from tkinter import ttk, scrolledtext

try:
    from dotenv import load_dotenv
except ImportError:  # dotenv es opcional; sin él simplemente no se autocargan credenciales
    load_dotenv = None

from .. import automation as event_filler
from .actions import ActionsMixin
from .constants import APP_TITLE
from .event_actions import EventsMixin
from .event_binding import EventBindingMixin
from .helpers import _env_file_path
from .shortcuts import install_run_shortcut, install_text_shortcuts
from .tabs.categoria import CategoriaTabMixin
from .tabs.chrome import ChromeTabMixin
from .tabs.cohosts import CohostsTabMixin
from .tabs.fecha import FechaTabMixin
from .tabs.general import GeneralTabMixin
from .tabs.ubicacion import UbicacionTabMixin


class App(
    GeneralTabMixin, FechaTabMixin, UbicacionTabMixin, ChromeTabMixin, CohostsTabMixin,
    CategoriaTabMixin, EventBindingMixin, EventsMixin, ActionsMixin, tk.Tk,
):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("820x780")
        self.minsize(760, 680)

        self.log_queue: queue.Queue[str] = queue.Queue()
        self.controller = event_filler.AutomationController()
        self.worker_thread: threading.Thread | None = None

        if load_dotenv is not None:
            load_dotenv(_env_file_path())

        self._build_ui()
        self._poll_log_queue()

    def _build_ui(self):
        pad = {"padx": 8, "pady": 4}

        top = ttk.Frame(self)
        top.pack(fill="x", **pad)
        top.columnconfigure(1, weight=1)
        ttk.Label(top, text="Evento:").grid(row=0, column=0, sticky="w")
        self._load_events()
        self.event_combo = ttk.Combobox(top, values=self._event_labels(), state="readonly")
        self.event_combo.grid(row=0, column=1, sticky="we", padx=8)
        self.event_combo.bind("<<ComboboxSelected>>", self._on_event_combo_selected)

        event_buttons = ttk.Frame(top)
        event_buttons.grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 0))
        ttk.Button(event_buttons, text="Nuevo evento", command=self._on_new_event_clicked).pack(side="left", padx=(0, 4))
        ttk.Button(event_buttons, text="Guardar", command=self._on_save_event_clicked).pack(side="left", padx=4)
        ttk.Button(event_buttons, text="Guardar como…", command=self._on_save_event_as_clicked).pack(side="left", padx=4)
        self.delete_event_btn = ttk.Button(
            event_buttons, text="Eliminar", command=self._on_delete_event_clicked, state="disabled",
        )
        self.delete_event_btn.pack(side="left", padx=4)

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, **pad)

        self.tab_general = ttk.Frame(notebook)
        self.tab_fecha = ttk.Frame(notebook)
        self.tab_ubicacion = ttk.Frame(notebook)
        self.tab_chrome = ttk.Frame(notebook)
        self.tab_cohosts = ttk.Frame(notebook)
        self.tab_categoria = ttk.Frame(notebook)

        notebook.add(self.tab_chrome, text="Host / Chrome")
        notebook.add(self.tab_cohosts, text="Co-hosts")
        notebook.add(self.tab_ubicacion, text="Ubicación")
        notebook.add(self.tab_fecha, text="Fecha y hora")
        notebook.add(self.tab_categoria, text="Categoría")
        notebook.add(self.tab_general, text="Contenido")
        
        self._build_tab_chrome(self.tab_chrome)
        self._build_tab_cohosts(self.tab_cohosts)
        self._build_tab_ubicacion(self.tab_ubicacion)
        self._build_tab_general(self.tab_general)
        self._build_tab_fecha(self.tab_fecha)
        self._build_tab_categoria(self.tab_categoria)

        # --- Botones de acción (siempre visibles) ---
        action_frame = ttk.Frame(self)
        action_frame.pack(fill="x", **pad)

        self.run_btn = ttk.Button(action_frame, text="Ejecutar automatización", command=self._on_run_clicked)
        self.run_btn.pack(side="left", padx=4)

        self.save_btn = ttk.Button(action_frame, text="Guardar como borrador", command=self._on_save_clicked, state="disabled")
        self.save_btn.pack(side="left", padx=4)

        self.close_btn = ttk.Button(action_frame, text="Cerrar navegador", command=self._on_close_clicked, state="disabled")
        self.close_btn.pack(side="left", padx=4)

        # --- Log (siempre visible) ---
        log_frame = ttk.LabelFrame(self, text="Registro")
        log_frame.pack(fill="both", expand=True, **pad)
        self.log_widget = scrolledtext.ScrolledText(log_frame, height=10, state="disabled", wrap="word")
        self.log_widget.pack(fill="both", expand=True, padx=4, pady=4)

        self._select_initial_event()

        install_text_shortcuts(self)
        install_run_shortcut(self, self._on_run_shortcut)
        self.protocol("WM_DELETE_WINDOW", self._on_window_close)


def main():
    app = App()
    app.mainloop()
