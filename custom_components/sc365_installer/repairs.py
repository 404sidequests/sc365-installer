"""Riparazione "riavvio richiesto": conferma e riavvia Home Assistant."""
from __future__ import annotations

import voluptuous as vol

from homeassistant.components.repairs import RepairsFlow


class RestartFlow(RepairsFlow):
    async def async_step_init(self, user_input=None):
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input=None):
        if user_input is not None:
            await self.hass.services.async_call("homeassistant", "restart")
            return self.async_create_entry(data={})
        return self.async_show_form(step_id="confirm", data_schema=vol.Schema({}))


async def async_create_fix_flow(hass, issue_id, data):
    return RestartFlow()
