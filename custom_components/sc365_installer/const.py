"""Costanti dell'installer SC365."""

DOMAIN = "sc365_installer"
TARGET_DOMAIN = "sc365"

# Repository privato con le release dell'integrazione SC365 (proprietario/nome).
REPO = "404sidequests/sc365"

API = "https://api.github.com"
CONF_TOKEN = "access_code"
CONF_AUTO_UPDATE = "auto_update"
DEFAULT_AUTO_UPDATE = True

CHECK_HOURS = 6
MARKER = ".sc365_release"  # file con la release installata, dentro custom_components/sc365
