# AGENTS.md

Guía para agentes de código (y personas) que trabajen en **IEEE vTools Event Filler**:
una app de escritorio (Tkinter) que llena automáticamente el formulario de creación
de eventos de IEEE vTools usando Playwright sobre un Chrome real.

Idioma del proyecto: **español** (interfaz, mensajes, comentarios y docstrings).
Los identificadores de código están en inglés.

## Qué hace

1. El usuario elige o crea un evento en la interfaz y lo edita.
2. La app abre Chrome (perfil temporal, depuración remota en el puerto 9222) o se
   conecta a uno ya abierto, inicia sesión en vTools si hace falta y llena el formulario.
3. El usuario revisa el formulario en el navegador y, si quiere, lo guarda como borrador.

La app **nunca publica** el evento: solo llena y, a petición, guarda como borrador.

## Estructura

```
Event_VTools/
├── run_gui.py                  # launcher fuera del paquete (PyInstaller / doble clic)
└── createEvent/
    ├── __main__.py             # python -m createEvent
    ├── data/
    │   └── events_seed.json    # eventos iniciales (se copian a events.json la 1ª vez)
    ├── automation/             # TODA la lógica de Playwright; sin Tkinter
    │   ├── __init__.py         # reexporta todo: automation.<nombre> funciona
    │   ├── constants.py        # URL, puerto, meses, _noop
    │   ├── dates.py            # validación/formateo de fechas
    │   ├── chrome.py           # detectar y lanzar Chrome
    │   ├── login.py, tinymce.py
    │   ├── form.py             # fill_event_form (orquesta el orden de llenado)
    │   ├── controller.py       # AutomationController (mantiene vivo browser/page)
    │   └── sections/           # host, details, location, registration,
    │                           # speakers, reporting, navigation
    └── gui/                    # interfaz Tkinter; sin Playwright directo
        ├── app.py              # ventana principal + main()
        ├── actions.py          # ejecutar / guardar borrador / cerrar / log
        ├── event_binding.py    # formulario <-> evento, cambios sin guardar, validación
        ├── event_actions.py    # lista de eventos: nuevo, guardar, guardar como, eliminar
        ├── events_store.py     # persistencia en events.json
        ├── credentials.py      # contraseña en el llavero del sistema (keyring)
        ├── datetime_picker.py  # día/mes/año + hora 24 h (convierte a AM/PM para vTools)
        ├── typeahead.py        # teclear sobre listas de solo lectura (2 -> día 02, N -> Noviembre)
        ├── shortcuts.py        # atajos de edición (por clase de widget) y Ctrl+Enter
        ├── helpers.py, constants.py
        └── tabs/               # general, fecha, ubicacion, chrome, cohosts, categoria
```

Regla de capas: `gui/` usa `automation/` (importado como `from .. import automation as event_filler`);
`automation/` **no importa nada de `gui/`**.

## Ejecutar

```bash
pip install playwright python-dotenv keyring   # tkinter viene con Python / python3-tk en Linux
python -m createEvent                          # desde Event_VTools/
# o: python run_gui.py
```

No hace falta `playwright install`: se usa el Chrome ya instalado vía CDP.
Credenciales opcionales en `createEvent/.env` (`IEEE_USER`, `IEEE_PASS`); nunca se versiona.

Empaquetado (PyInstaller) con el launcher, no con `__main__.py`:

```bash
pyinstaller --onefile --windowed --name IEEE_vTools_Filler \
  --collect-all playwright --collect-all keyring \
  --add-data "createEvent/data/events_seed.json;createEvent/data" run_gui.py   # en Linux: usar ":" en vez de ";"
```

## Convenciones de código

- **Imports relativos siempre** dentro del paquete (`from ..data...`, `from .. import automation`).
  Nada de rutas absolutas tipo `Doc.IEEE.scripts...`. La única excepción es `run_gui.py`.
- Todo módulo empieza con `from __future__ import annotations`.
- La GUI se arma con **mixins**: cada pestaña/área es una clase `XxxMixin` con sus métodos,
  y `App` las combina (`app.py`). Un método nuevo va en el mixin de su área, no en `App`.
  Los mixins comparten estado vía `self` (p. ej. `self.title_var`, `self.cohost_rows`).
- Módulos pequeños y de una sola responsabilidad (se editan y revisan por separado).
- Mensajes al usuario en español; el registro se escribe con `self._log(...)`.
- No registrar nunca usuario/contraseña en el log ni escribirlos en el código.

## Invariantes críticos (no romper)

**Fechas.** El datepicker de vTools no avisa si el formato es incorrecto: deja el campo vacío.
El formato exacto es `DD Mon YYYY hh:mm AM/PM` (p. ej. `09 Jul 2026 02:03 PM`), con meses
**en inglés** tomados de la tabla fija `MONTHS_EN` (no usar `strftime("%b")`: depende del idioma del SO).
`DateTimePicker` solo ofrece listas desplegables de solo lectura; no introducir texto libre.
La interfaz muestra la hora en **24 h**, pero `get_vtools_string()` la convierte a `hh:mm AM/PM` (0 -> 12 AM, 12 -> 12 PM) y `set_from_string()` hace el camino inverso. Los eventos guardados en `events.json` conservan el formato de vTools (AM/PM): no migrarlos a 24 h.
Las listas aceptan teclado vía `TypeAhead` (modos `number`, `text`, `prefix`); si se agrega otra lista de fecha/hora, enlazarle su `TypeAhead`.
`validate_event_dates` se ejecuta antes de tocar el navegador.

**Categorías.** La automatización selecciona con `select_option(label=...)`, es decir, por **texto exacto**.
La lista oficial vive en `gui/constants.py::EVENT_CATEGORIES` (confirmada contra el endpoint público
`events.vtools.ieee.org/RST/events/api/public/v8/categories/list`). `Technical` no tiene subcategorías;
`Nontechnical` va sin guion. No renombrar ni "arreglar" estos textos.

**Teclado.** Los atajos de edición (Ctrl+A, Ctrl+Supr, Ctrl+Retroceso, Ctrl+←/→, Ctrl+Shift+←/→) se registran **por clase** (`Text`, `Entry`, `TEntry`, `TCombobox`) con `bind_class` en `shortcuts.install_text_shortcuts`, no en cada widget: valen para campos futuros sin tocar las pestañas. Tk da prioridad a sus eventos virtuales (`<<NextWord>>`, `<<SelectNextWord>>`...) sobre la combinación física, por eso se reemplazan ambos. Los manejadores no modifican widgets deshabilitados ni de solo lectura. Ctrl+Enter (`install_run_shortcut`) llama a `_on_run_shortcut`, que ignora la pulsación si el botón «Ejecutar» está deshabilitado (ya hay una ejecución en curso); en `Text` hay que interceptarlo en la clase porque `<Return>` insertaría un salto de línea.

**Concurrencia.** La automatización corre en un hilo aparte. Desde ese hilo solo se puede llamar a
`self._log` (encola) y programar cambios de UI con `self.after(0, ...)`. Nunca tocar widgets directamente.

**Evento = diccionario.** Un evento es un `dict` con las claves que consume `fill_event_form`
(`title`, `category`, `subcategory`, `start_time`, `end_time`, `timezone`, `description`, `header`,
`footer`, `agenda`, `keywords`, `survey_url`, `location`, `cohosts`, `speakers`...).
La clave `name` es **solo** de la lista de la GUI (identificador único) y no debe llegar a `automation`;
`_current_event()` la elimina.

**Cambios sin guardar.** `_mark_clean(event)` guarda un `_baseline` = `_current_event()` justo tras cargar
el formulario; `_is_dirty()` compara contra él. Cualquier campo nuevo del formulario debe:
cargarse en `_populate_form`, leerse en `_current_event`, y por tanto entra solo en la detección de cambios.
`_current_event()` parte de `_base_event_data`, que conserva lo que la GUI no edita (speakers, asistencia).

**Persistencia.** Los eventos viven en `events.json` dentro de la carpeta de datos del usuario
(`%APPDATA%\IEEE_vTools_Filler`, `~/.config/IEEE_vTools_Filler`, etc.), no junto al código.
Escritura atómica + copia `.bak`; si el JSON está dañado se avisa y **no se sobrescribe**.
`data/events_seed.json` solo se usa en el primer arranque. `EventsVtools.py` ya no existe.

**Credenciales.** Se guardan solo en el llavero del sistema (`keyring`), con guardado diferido (debounce)
y solo si el usuario marca "Recordar". Si `keyring` falla se avisa y se desmarca; la app sigue funcionando.
No guardar contraseñas en archivos de texto.

**Chrome.** Con el switch activado se lanza con perfil temporal y `--remote-debugging-port=9222`;
desactivado, se asume un Chrome ya abierto con ese puerto. En ambos casos `login_if_needed` revisa `#username`.

## Cosas conocidas

- La asistencia (`ieee_attendance`, `guests_attendance`) está **comentada** en `fill_event_form`
  ("solo funciona con el evento publicado"). Los datos se conservan en los eventos, pero la GUI no tiene
  campos para ella.
- Los **speakers** se llenan si el evento los trae en el JSON, pero la GUI aún no permite editarlos.
- Eventos de ejemplo en el seed (p. ej. "Otro evento", URLs `ejemplo.com`) se conservan a propósito:
  no "corregir" ni limpiar eventos existentes sin que se pida.
- Selectores de vTools (`#meeting_category_id`, `#start_time_in_zone`, ...) pueden cambiar si IEEE
  modifica el sitio; ante un fallo, un `TimeoutError` de Playwright suele indicar un selector obsoleto.

## Pruebas

No hay suite formal en el repo. Lo que se ha usado para validar:

- **GUI con Tk real sin pantalla:** `xvfb-run -a python3 prueba.py`, con `playwright` sustituido por un
  módulo falso (`sys.modules["playwright"]`, `["playwright.sync_api"]`) y `XDG_CONFIG_HOME` apuntando a una
  carpeta temporal para aislar `events.json`.
- `messagebox` y `simpledialog` se parchean con `unittest.mock.patch("tkinter.messagebox.askyesnocancel", ...)`;
  `threading.Thread` se parchea para no lanzar la automatización real.
- `keyring` se prueba con un backend en memoria (`KeyringBackend` propio).
- Teclado real: `widget.focus_force()` + `widget.event_generate("<Control-Delete>")`. El widget debe estar visible (seleccionar su pestaña del `Notebook` antes) o no recibe eventos.
- Comprobaciones útiles: formato de fecha de salida, ida y vuelta formulario <-> evento, que lo
  descartado no se guarde, y que un JSON dañado no se sobrescriba.

No se puede probar el llenado real sin credenciales de IEEE: revisar siempre el formulario a mano.

## Hoja de ruta acordada

1. ~~Menú de mes, contraseñas locales, botón de ojo, plantillas / eventos en JSON, categorías~~ (hecho).
2. Migrar la interfaz a **CustomTkinter** (primero sin cambiar el comportamiento; el botón de ojo dibuja
   sus iconos como imagen y habrá que adaptarlo).
3. ~~Atajos de teclado, Ctrl+Enter, hora en 24 h y teclear en las listas de fecha~~ (hecho, en Tkinter).
   Al migrar a CustomTkinter hay que revisar que `bind_class` siga alcanzando a los widgets: `CTkEntry` y `CTkTextbox` envuelven un `Entry`/`Text` interno y los eventos de teclado llegan a ese widget.
4. Más adelante: lista de co-hosts frecuentes (p. ej. Young Professionals), actualizar categorías desde el
   endpoint público, edición de speakers.

## Al proponer cambios

- Cambios pequeños y revisables; no mezclar refactor, migración de librería y funcionalidad nueva en un mismo paso.
- Explicar qué archivos se tocan y cuáles no; no reemplazar archivos del usuario sin avisar si pudieron cambiar.
- No agregar dependencias sin decirlo (y añadirlas a `requirements.txt`, que vive en el repo del usuario).
- Mantener las instrucciones de empaquetado y el README al día cuando cambie la estructura.
