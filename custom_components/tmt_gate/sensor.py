from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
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

    async_add_entities(
        [
            TmtGateWifiSensor(coordinator, entry, "ssid", "WiFi SSID", "I"),
            TmtGateWifiSensor(coordinator, entry, "ip", "IP Address", "A"),
            TmtGateWifiSensor(coordinator, entry, "firmware", "Firmware", "F"),
            TmtGateWifiSensor(coordinator, entry, "device_info", "Device Info", "V"),
        ]
    )


class TmtGateWifiSensor(TmtGateEntity, SensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self,
        coordinator: TmtGateCoordinator,
        entry: ConfigEntry,
        key: str,
        label: str,
        source_key: str,
    ) -> None:
        self.coordinator = coordinator
        self.source_key = source_key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_name = f"{entry.title} {label}"

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            self.coordinator.async_add_listener(self.async_write_ha_state)
        )

    @property
    def available(self) -> bool:
        return self.coordinator.available

    @property
    def native_value(self):
        return self.coordinator.wifi_info.get(self.source_key)

    @property
    def extra_state_attributes(self):
        return {
            "raw_wifi": self.coordinator.raw_wifi,
            "parsed": self.coordinator.wifi_info,
        }
