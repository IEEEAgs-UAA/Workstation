"""Constantes de la interfaz."""

APP_TITLE = "IEEE vTools - Llenado automático de eventos"

DEFAULT_HOST_ORG_NAME = "Universidad Autonoma de Aguascalientes"
DEFAULT_HOST_SPOID = "STB60021134"
DEFAULT_HOST_CONTACT_EMAIL = "ieeeagsuaa@gmail.com"

COMMON_TIMEZONES = [
    "America/Mexico_City",
    "America/Los_Angeles",
    "America/Denver",
    "America/Chicago",
    "America/New_York",
    "America/Bogota",
    "Etc/UTC",
]

LOCATION_TYPES = [("physical", "Física"), ("virtual", "Virtual"), ("hybrid", "Híbrida")]

# Categorías y subcategorías de vTools (lista oficial, confirmada contra
# https://events.vtools.ieee.org/RST/events/api/public/v8/categories/list).
# La automatización selecciona por texto exacto: no cambiar mayúsculas ni guiones
# ("Nontechnical" va sin guion). Technical no tiene subcategorías.
EVENT_CATEGORIES = {
    "Professional": ["Continuing Education", "Professional Development", "Industry Relations", "Professional (Other)"],
    "Technical": [],
    "Nontechnical": ["Social", "Awards Dinner", "Pre-University Activities", "Nontechnical (Other)"],
    "Administrative": ["ExCom", "Officer Training"],
    "Humanitarian": ["SIGHT", "Other"],
    "Pre-U STEM Program": [
        "Camp", "Career Day", "Competition/STEM Fairs", "Girls in STEM", "Industry/Company Tour",
        "Mentoring", "Parent Program", "Student Workshop", "Teacher Workshop",
    ],
}
