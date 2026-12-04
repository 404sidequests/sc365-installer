"""Entità di aggiornamento dell'integrazione SC365."""
from __future__ import annotations

from typing import Any

from homeassistant.components.update import UpdateEntity, UpdateEntityFeature
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_AUTO_UPDATE, DEFAULT_AUTO_UPDATE, DOMAIN
from .installer import InstallError


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Sc365Update(hass.data[DOMAIN][entry.entry_id])])


class Sc365Update(CoordinatorEntity, UpdateEntity):
    _attr_has_entity_name = True
    _attr_name = "Integrazione SC365"
    _attr_title = "SC365"
    _attr_unique_id = f"{DOMAIN}_sc365"
    _attr_supported_features = UpdateEntityFeature.INSTALL | UpdateEntityFeature.RELEASE_NOTES

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(identifiers={(DOMAIN, "installer")}, name="SC365 Installer",
                          manufacturer="SC365", entry_type=DeviceEntryType.SERVICE)

    @property
    def installed_version(self) -> str | None:
        # "non installata" resta una versione: così l'aggiornamento risulta disponibile
        return self.coordinator.installed or "non installata"

    @property
    def latest_version(self) -> str | None:
        return (self.coordinator.data or {}).get("tag")

    @property
    def release_summary(self) -> str | None:
        if self.coordinator.pending_restart:
            return "Installata: riavvia Home Assistant per usarla."
        return None

    def version_is_newer(self, latest_version: str, installed_version: str) -> bool:
        return latest_version != installed_version  # tag di build, non semver

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        c = self.coordinator
        auto = c.entry.options.get(CONF_AUTO_UPDATE, DEFAULT_AUTO_UPDATE)
        return {
            "sc365_installer": True,  # usato dalla card SC365 per trovare questa entità
            "pending_restart": c.pending_restart,
            "release_name": (c.data or {}).get("name"),
            "checked_at": c.checked_at.isoformat() if c.checked_at else None,
            "auto_update": auto,
        }

    async def async_release_notes(self) -> str | None:
        return (self.coordinator.data or {}).get("notes") or None

    async def async_install(self, version: str | None, backup: bool, **kwargs: Any) -> None:
        try:
            await self.coordinator.async_install()
        except InstallError as err:
            raise HomeAssistantError(f"Installazione SC365 non riuscita: {err}") from err
        self.async_write_ha_state()
