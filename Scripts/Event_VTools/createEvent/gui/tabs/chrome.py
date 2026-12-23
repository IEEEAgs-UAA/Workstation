"""Pestaña Host / Chrome."""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import messagebox, ttk

from .. import credentials
from ..constants import (
    DEFAULT_HOST_CONTACT_EMAIL,
    DEFAULT_HOST_ORG_NAME,
    DEFAULT_HOST_SPOID,
)

SAVE_DELAY_MS = 700  # espera tras la última tecla antes de escribir en el llavero


class ChromeTabMixin:
    def _build_tab_chrome(self, parent):
        pad = {"padx": 8, "pady": 4}

        host_frame = ttk.LabelFrame(parent, text="Organización anfitriona")
        host_frame.pack(fill="x", padx=8, pady=8)

        ttk.Label(host_frame, text="Nombre:").grid(row=0, column=0, sticky="w", **pad)
        self.host_org_var = tk.StringVar(value=DEFAULT_HOST_ORG_NAME)
        ttk.Entry(host_frame, textvariable=self.host_org_var, width=40).grid(row=0, column=1, sticky="we", **pad)

        ttk.Label(host_frame, text="SPOID:").grid(row=0, column=2, sticky="w", **pad)
        self.host_spoid_var = tk.StringVar(value=DEFAULT_HOST_SPOID)
        ttk.Entry(host_frame, textvariable=self.host_spoid_var, width=15).grid(row=0, column=3, sticky="w", **pad)

        ttk.Label(host_frame, text="Email de contacto:").grid(row=1, column=0, sticky="w", **pad)
        self.host_email_var = tk.StringVar(value=DEFAULT_HOST_CONTACT_EMAIL)
        ttk.Entry(host_frame, textvariable=self.host_email_var, width=40).grid(row=1, column=1, columnspan=3, sticky="we", **pad)
        host_frame.columnconfigure(1, weight=1)

        chrome_frame = ttk.LabelFrame(parent, text="Navegador y credenciales")
        chrome_frame.pack(fill="x", padx=8, pady=8)

        self.launch_chrome_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            chrome_frame,
            text="Iniciar Chrome automáticamente (perfil temporal + login automático)",
            variable=self.launch_chrome_var,
            command=self._on_switch_toggle,
        ).grid(row=0, column=0, columnspan=2, sticky="w", **pad)

        self.switch_help = ttk.Label(chrome_frame, text="", foreground="#555555", wraplength=680, justify="left")
        self.switch_help.grid(row=1, column=0, columnspan=2, sticky="w", padx=8)

        # Prioridad: credenciales guardadas en el llavero > variables del .env
        saved_user, saved_pass = credentials.load_credentials()
        if saved_user:
            initial_user, initial_pass = saved_user, saved_pass
        else:
            initial_user, initial_pass = os.getenv("IEEE_USER", ""), os.getenv("IEEE_PASS", "")

        ttk.Label(chrome_frame, text="Usuario IEEE:").grid(row=2, column=0, sticky="w", **pad)
        self.username_var = tk.StringVar(value=initial_user)
        ttk.Entry(chrome_frame, textvariable=self.username_var, width=35).grid(row=2, column=1, sticky="w", **pad)

        ttk.Label(chrome_frame, text="Contraseña IEEE:").grid(row=3, column=0, sticky="w", **pad)
        self.password_var = tk.StringVar(value=initial_pass)
        password_row = ttk.Frame(chrome_frame)
        password_row.grid(row=3, column=1, sticky="w", **pad)
        self.password_entry = ttk.Entry(password_row, textvariable=self.password_var, width=35, show="*")
        self.password_entry.pack(side="left")

        # Los iconos se dibujan como imagen (no con emoji) para no depender de la fuente del sistema.
        self._eye_open_img, self._eye_closed_img = self._make_eye_icons()
        self.eye_btn = ttk.Button(
            password_row, image=self._eye_open_img, style="Toolbutton",
            command=self._toggle_password_visibility,
        )
        self.eye_btn.pack(side="left", padx=(4, 0))

        self.remember_var = tk.BooleanVar(value=bool(saved_user))
        self.remember_check = ttk.Checkbutton(
            chrome_frame,
            text="Recordar usuario y contraseña en este equipo (llavero del sistema)",
            variable=self.remember_var,
            command=self._on_remember_toggle,
            state="normal" if credentials.is_available() else "disabled",
        )
        self.remember_check.grid(row=4, column=0, columnspan=2, sticky="w", **pad)

        if not credentials.is_available():
            ttk.Label(
                chrome_frame,
                text="Para poder recordar la contraseña instala la dependencia: pip install keyring",
                foreground="#555555",
            ).grid(row=5, column=0, columnspan=2, sticky="w", padx=8)

        # Los traces se registran DESPUÉS de cargar los valores iniciales para no guardar al arrancar.
        self._save_job = None
        self.username_var.trace_add("write", self._schedule_credentials_save)
        self.password_var.trace_add("write", self._schedule_credentials_save)

        self._on_switch_toggle()

    def _on_switch_toggle(self):
        if self.launch_chrome_var.get():
            self.switch_help.config(
                text="Se abrirá Chrome con un perfil temporal y se iniciará sesión automáticamente con las "
                     "credenciales de abajo."
            )
        else:
            self.switch_help.config(
                text="Se usará una instancia de Chrome que TÚ debes tener abierta con:\n"
                     "google-chrome-stable --user-data-dir=/tmp/chrome-playwright --remote-debugging-port=9222\n"
                     "(en Windows: chrome.exe --remote-debugging-port=9222 --user-data-dir=C:\\chrome-playwright)"
            )

    # ------------------------------------------------------------------
    # Mostrar / ocultar contraseña
    # ------------------------------------------------------------------
    def _make_eye_icons(self):
        """Devuelve (ojo abierto, ojo tachado) como PhotoImage de 16x11 px."""
        eye = [
            "................",
            ".....######.....",
            "...##......##...",
            "..#...####...#..",
            ".#...######...#.",
            "#....######....#",
            ".#...######...#.",
            "..#...####...#..",
            "...##......##...",
            ".....######.....",
            "................",
        ]
        color = "#444444"
        width, height = len(eye[0]), len(eye)

        def build(crossed: bool) -> tk.PhotoImage:
            img = tk.PhotoImage(master=self, width=width, height=height)
            for y, row in enumerate(eye):
                for x, ch in enumerate(row):
                    if ch == "#":
                        img.put(color, (x, y))
            if crossed:  # diagonal de abajo-izquierda a arriba-derecha
                for x in range(width):
                    y = round((height - 1) - x * (height - 1) / (width - 1))
                    img.put(color, (x, y))
                    if y + 1 < height:
                        img.put(color, (x, y + 1))
            return img

        return build(False), build(True)

    def _toggle_password_visibility(self):
        currently_visible = self.password_entry.cget("show") == ""
        self.password_entry.config(show="*" if currently_visible else "")
        self.eye_btn.config(image=self._eye_open_img if currently_visible else self._eye_closed_img)

    # ------------------------------------------------------------------
    # Recordar credenciales
    # ------------------------------------------------------------------
    def _on_remember_toggle(self):
        if self.remember_var.get():
            self._save_credentials_now(announce=True)
            return

        self._cancel_pending_save()
        try:
            credentials.forget_credentials()
            self._log("Credenciales guardadas eliminadas de este equipo.")
        except Exception as exc:  # noqa: BLE001 - cualquier fallo del llavero se informa
            self._log(f"ERROR al borrar las credenciales guardadas: {exc}")

    def _cancel_pending_save(self):
        if self._save_job is not None:
            self.after_cancel(self._save_job)
            self._save_job = None

    def _schedule_credentials_save(self, *_args):
        """Guarda con retraso (debounce) para no escribir en el llavero en cada tecla."""
        if not self.remember_var.get():
            return
        self._cancel_pending_save()
        self._save_job = self.after(SAVE_DELAY_MS, self._save_credentials_now)

    def _save_credentials_now(self, announce: bool = False):
        self._save_job = None
        if not self.remember_var.get():
            return

        username = self.username_var.get().strip()
        if not username:
            if announce:
                self._log("Escribe tu usuario y contraseña para poder guardarlos.")
            return

        try:
            credentials.save_credentials(username, self.password_var.get())
        except Exception as exc:  # noqa: BLE001
            self.remember_var.set(False)
            self._log(f"ERROR al guardar las credenciales: {exc}")
            messagebox.showerror(
                "No se pudieron guardar las credenciales",
                f"{exc}\n\nTendrás que escribirlas en cada sesión.",
            )
            return

        if announce:
            self._log("Credenciales guardadas en el llavero del sistema.")