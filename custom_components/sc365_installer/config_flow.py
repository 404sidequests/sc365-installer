"""Configurazione: codice d'accesso personale (e riautenticazione se scade)."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import CONF_AUTO_UPDATE, CONF_TOKEN, DEFAULT_AUTO_UPDATE, DOMAIN
from .github import AccessDenied, ReleaseError, latest_release

SCHEMA = vol.Schema({vol.Required(CONF_TOKEN): str})


class Sc365InstallerFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def _check(self, token: str) -> str | None:
        try:
            await latest_release(async_get_clientsession(self.hass), token)
        except AccessDenied:
            return "invalid_code"
        except ReleaseError:
            return "cannot_connect"
        return None

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        errors = {}
        if user_input is not None:
            token = user_input[CONF_TOKEN].strip()
            err = await self._check(token)
            if not err:
                return self.async_create_entry(title="SC365 Installer", data={CONF_TOKEN: token})
            errors["base"] = err
        return self.async_show_form(step_id="user", data_schema=SCHEMA, errors=errors)

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None):
        errors = {}
        if user_input is not None:
            token = user_input[CONF_TOKEN].strip()
            err = await self._check(token)
            if not err:
                return self.async_update_reload_and_abort(self._get_reauth_entry(), data={CONF_TOKEN: token})
            errors["base"] = err
        return self.async_show_form(step_id="reauth_confirm", data_schema=SCHEMA, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(entry):
        return OptionsFlow()


class OptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        cur = self.config_entry.options.get(CONF_AUTO_UPDATE, DEFAULT_AUTO_UPDATE)
        return self.async_show_form(step_id="init", data_schema=vol.Schema(
            {vol.Required(CONF_AUTO_UPDATE, default=cur): bool}))
