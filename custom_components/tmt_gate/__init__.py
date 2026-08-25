from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP, Platform
from homeassistant.core import Event, HomeAssistant

from .const import CONF_SRC, DEFAULT_SRC, DOMAIN
from .coordinator import TmtGateCoordinator

PLATFORMS = [Platform.COVER, Platform.BUTTON, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    data = dict(entry.data)

    changed = False
    if CONF_SRC not in data:
        data[CONF_SRC] = DEFAULT_SRC
        changed = True

    if changed:
        hass.config_entries.async_update_entry(entry, data=data)

    coordinator = TmtGateCoordinator(hass, entry)
    await coordinator.async_setup()

    async def _async_stop(_event: Event) -> None:
        """Disconnect before Bluetooth adapters begin shutting down."""
        await coordinator.async_shutdown()

    entry.async_on_unload(
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _async_stop)
    )

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    coordinator: TmtGateCoordinator = hass.data[DOMAIN][entry.entry_id]
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
        await coordinator.async_shutdown()

    return unload_ok
