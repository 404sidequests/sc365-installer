"""Installer SC365: installa e aggiorna l'integrazione SC365 dal repository privato.

L'accesso alle release avviene con il codice d'accesso personale del tester
(token GitHub in sola lettura). Alla prima configurazione l'integrazione SC365
viene installata subito; poi ogni ora (e a richiesta, dalla card o con
homeassistant.update_entity) si controlla se c'è una nuova release, installata in
automatico (opzione) o dall'entità di aggiornamento.
"""
from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import CHECK_MINUTES, CONF_AUTO_UPDATE, CONF_TOKEN, DEFAULT_AUTO_UPDATE, DOMAIN, TARGET_DOMAIN
from .github import AccessDenied, NotModified, ReleaseError, download_asset, latest_release
from .installer import InstallError, install_zip, installed_release

_LOGGER = logging.getLogger(__name__)
PLATFORMS = ["update"]


class InstallerCoordinator(DataUpdateCoordinator):
    """Controlla l'ultima release e la versione installata."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=timedelta(minutes=CHECK_MINUTES),
                         config_entry=entry)
        self.entry = entry
        self.installed: str | None = None
        self.pending_restart = False
        self.checked_at = None

    @property
    def token(self) -> str:
        return self.entry.data[CONF_TOKEN]

    async def _async_update_data(self) -> dict:
        self.installed = await self.hass.async_add_executor_job(installed_release, self.hass.config.config_dir)
        etag = (self.data or {}).get("etag")
        try:
            rel = await latest_release(async_get_clientsession(self.hass), self.token, etag)
        except NotModified:
            rel = self.data
        except AccessDenied as err:
            raise ConfigEntryAuthFailed("codice d'accesso non valido o scaduto") from err
        except ReleaseError as err:
            raise UpdateFailed(str(err)) from err
        self.checked_at = dt_util.utcnow()
        return rel

    def update_available(self) -> bool:
        rel = self.data or {}
        return bool(rel.get("tag")) and rel.get("tag") != self.installed

    async def async_install(self) -> None:
        rel = self.data or {}
        if not rel.get("asset_url"):
            raise InstallError("nessuna release disponibile")
        try:
            blob = await download_asset(async_get_clientsession(self.hass), self.token, rel["asset_url"])
        except AccessDenied as err:
            raise ConfigEntryAuthFailed("codice d'accesso non valido o scaduto") from err
        except ReleaseError as err:
            raise InstallError(f"download non riuscito: {err}") from err
        first = self.installed is None
        await self.hass.async_add_executor_job(install_zip, self.hass.config.config_dir, blob, rel["tag"])
        self.installed = rel["tag"]
        self.pending_restart = True
        _LOGGER.info("SC365 %s installata, serve il riavvio di Home Assistant", rel["tag"])
        ir.async_create_issue(
            self.hass, DOMAIN, "restart_required", is_fixable=True, is_persistent=False,
            severity=ir.IssueSeverity.WARNING, translation_key="restart_required",
            translation_placeholders={"version": str(rel.get("name") or rel["tag"])},
        )
        if first:
            persistent_notification.async_create(
                self.hass,
                "L'integrazione **SC365** è stata scaricata.\n\n"
                "1. Riavvia Home Assistant (Impostazioni → Riparazioni → *Riavvia per completare*).\n"
                "2. Dopo il riavvio aggiungi l'integrazione: "
                f"[Aggiungi SC365](/config/integrations/dashboard/add?domain={TARGET_DOMAIN}).",
                title="SC365 installata", notification_id=f"{DOMAIN}_installed",
            )
        self.async_update_listeners()


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    coord = InstallerCoordinator(hass, entry)
    await coord.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coord

    async def _maybe_install() -> None:
        auto = entry.options.get(CONF_AUTO_UPDATE, DEFAULT_AUTO_UPDATE)
        if coord.pending_restart or not coord.update_available():
            return
        if coord.installed is None or auto:  # prima installazione sempre, poi se automatico
            try:
                await coord.async_install()
            except (InstallError, ConfigEntryAuthFailed) as err:
                _LOGGER.warning("SC365: installazione non riuscita (%s)", err)

    entry.async_on_unload(coord.async_add_listener(lambda: hass.async_create_task(_maybe_install())))
    await _maybe_install()

    # dopo il riavvio: se SC365 è installata ma non ancora configurata, ricordalo
    if coord.installed and not coord.pending_restart and not hass.config_entries.async_entries(TARGET_DOMAIN):
        persistent_notification.async_create(
            hass,
            f"SC365 è installata. [Aggiungi l'integrazione SC365](/config/integrations/dashboard/add?domain={TARGET_DOMAIN}) "
            "e inserisci le credenziali dell'app del tuo impianto.",
            title="Configura SC365", notification_id=f"{DOMAIN}_configure",
        )

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def _async_reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return ok
