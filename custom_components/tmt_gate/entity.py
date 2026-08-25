from __future__ import annotations

from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH

from .const import DOMAIN


class TmtGateEntity:
    @property
    def device_info(self) -> dict:
        coordinator = self.coordinator

        identifiers = {(DOMAIN, self.coordinator.entry.entry_id)}

        info: dict = {
            "identifiers": identifiers,
            "name": self.coordinator.entry.title,
            "manufacturer": "TMT",
            "model": "Boxer 500 / WBT01",
        }

        if coordinator.client.address:
            info["connections"] = {(CONNECTION_BLUETOOTH, coordinator.client.address)}

        fw = coordinator.wifi_info.get("F")
        if fw:
            info["sw_version"] = fw

        model_info = coordinator.wifi_info.get("V")
        if model_info:
            info["model"] = model_info

        return info
