from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components import bluetooth
from homeassistant.data_entry_flow import FlowResult

from .const import (
    CONF_ADDRESS,
    CONF_DEVICE_NAME,
    CONF_PIN,
    CONF_SRC,
    DEFAULT_SRC,
    DOMAIN,
)


def _find_address_from_name(hass, device_name: str) -> str | None:
    for service_info in bluetooth.async_discovered_service_info(hass, connectable=True):
        if (
            service_info.name == device_name
            or getattr(service_info.device, "name", None) == device_name
        ):
            return service_info.address
    return None


class TmtGateConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict | None = None) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            device_name = user_input[CONF_DEVICE_NAME]
            pin = user_input[CONF_PIN]

            address = _find_address_from_name(self.hass, device_name)
            if address is None:
                errors["base"] = "device_not_found"
            else:
                data = {
                    CONF_DEVICE_NAME: device_name,
                    CONF_PIN: pin,
                    CONF_SRC: DEFAULT_SRC,
                    CONF_ADDRESS: address,
                }

                await self.async_set_unique_id(address)
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title=device_name,
                    data=data,
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_DEVICE_NAME): str,
                vol.Required(CONF_PIN): str,
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict | None = None
    ) -> FlowResult:
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            new_address = user_input[CONF_ADDRESS].strip()
            if not new_address:
                errors["base"] = "invalid_address"
            else:
                new_data = {
                    **entry.data,
                    CONF_DEVICE_NAME: user_input[CONF_DEVICE_NAME],
                    CONF_PIN: user_input[CONF_PIN],
                    CONF_SRC: user_input[CONF_SRC],
                    CONF_ADDRESS: new_address,
                }

                self.hass.config_entries.async_update_entry(
                    entry,
                    title=new_data[CONF_DEVICE_NAME],
                    data=new_data,
                )
                await self.hass.config_entries.async_reload(entry.entry_id)
                return self.async_abort(reason="reconfigure_successful")

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_DEVICE_NAME,
                    default=entry.data.get(CONF_DEVICE_NAME, ""),
                ): str,
                vol.Required(
                    CONF_PIN,
                    default=entry.data.get(CONF_PIN, ""),
                ): str,
                vol.Required(
                    CONF_SRC,
                    default=entry.data.get(CONF_SRC, DEFAULT_SRC),
                ): str,
                vol.Required(
                    CONF_ADDRESS,
                    default=entry.data.get(CONF_ADDRESS, ""),
                ): str,
            }
        )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=schema,
            errors=errors,
        )
