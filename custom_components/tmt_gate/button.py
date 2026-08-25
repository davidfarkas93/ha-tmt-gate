from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import TmtGateCoordinator
from .entity import TmtGateEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: TmtGateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([TmtGatePedOpenButton(coordinator, entry)])


class TmtGatePedOpenButton(TmtGateEntity, ButtonEntity):
    def __init__(self, coordinator: TmtGateCoordinator, entry: ConfigEntry) -> None:
        self.coordinator = coordinator
        self._attr_unique_id = f"{entry.entry_id}_ped_open"
        self._attr_name = f"{entry.title} Pedestrian Open"

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            self.coordinator.async_add_listener(self.async_write_ha_state)
        )

    @property
    def available(self) -> bool:
        return self.coordinator.available

    async def async_press(self) -> None:
        await self.coordinator.async_ped_open()
