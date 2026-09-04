from __future__ import annotations

from homeassistant.components.cover import (
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
)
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
    async_add_entities([TmtGateCover(coordinator, entry)])


class TmtGateCover(TmtGateEntity, CoverEntity):
    _attr_device_class = CoverDeviceClass.GATE
    _attr_supported_features = (
        CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE | CoverEntityFeature.STOP
    )
    _attr_should_poll = False

    def __init__(self, coordinator: TmtGateCoordinator, entry: ConfigEntry) -> None:
        self.coordinator = coordinator
        self._attr_unique_id = f"{entry.entry_id}_gate"
        self._attr_name = entry.title

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            self.coordinator.async_add_listener(self.async_write_ha_state)
        )

    @property
    def available(self) -> bool:
        return self.coordinator.available

    @property
    def current_cover_position(self) -> int | None:
        return self.coordinator.position

    @property
    def is_closed(self) -> bool | None:
        state = (self.coordinator.state or "").strip()

        if state.startswith("Closed"):
            return True

        if state.startswith(
            ("Opened", "PedOpened", "Opening", "Closing", "Stopped", "PedOpening")
        ):
            return False

        if self.coordinator.position is not None:
            return self.coordinator.position == 0

        return None

    @property
    def is_opening(self) -> bool | None:
        state = (self.coordinator.state or "").strip()
        return state.startswith(("Opening", "PedOpening"))

    @property
    def is_closing(self) -> bool | None:
        state = (self.coordinator.state or "").strip()
        return state.startswith("Closing")

    @property
    def extra_state_attributes(self) -> dict:
        state = (self.coordinator.state or "").strip()
        return {
            "raw_state": self.coordinator.raw_state,
            "effective_state": state or None,
            "raw_rs": self.coordinator.raw_rs,
            "pedestrian_mode": state.startswith(("PedOpening", "PedOpened")),
            "position_estimated": True,
        }

    async def async_open_cover(self, **kwargs) -> None:
        await self.coordinator.async_open()

    async def async_close_cover(self, **kwargs) -> None:
        await self.coordinator.async_close()

    async def async_stop_cover(self, **kwargs) -> None:
        await self.coordinator.async_stop()

    async def async_set_cover_position(self, **kwargs) -> None:
        raise NotImplementedError
