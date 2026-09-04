from __future__ import annotations

import asyncio
import contextlib
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .client import TmtGateClient
from .const import (
    B001_UUID,
    B205_UUID,
    C000_UUID,
    C001_UUID,
    C004_UUID,
    CONF_ADDRESS,
    CONF_DEVICE_NAME,
    CONF_PIN,
    CONF_SRC,
    HANDSHAKE_B205,
)
from .protocol import parse_rs_position, parse_tag_string

_LOGGER = logging.getLogger(__name__)


class TmtGateCoordinator(DataUpdateCoordinator[dict]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name="TMT Gate")

        self.entry = entry

        self.client = TmtGateClient(
            hass=hass,
            address=entry.data[CONF_ADDRESS],
            device_name=entry.data[CONF_DEVICE_NAME],
            pin=entry.data[CONF_PIN],
            src=entry.data[CONF_SRC],
            b001_uuid=B001_UUID,
            b205_uuid=B205_UUID,
            c000_uuid=C000_UUID,
            c001_uuid=C001_UUID,
            c004_uuid=C004_UUID,
            handshake_b205=HANDSHAKE_B205,
        )

        self.state: str | None = None
        self.raw_state: str | None = None
        self.raw_rs: str | None = None
        self.position: int | None = None
        self.available = False
        self.raw_wifi: str | None = None
        self.wifi_info: dict[str, str] = {}

        self._connection_task: asyncio.Task | None = None
        self._command_lock = asyncio.Lock()
        self._connected_event = asyncio.Event()
        self._shutting_down = False

    async def async_setup(self) -> None:
        self._connection_task = self.entry.async_create_background_task(
            self.hass,
            self._connection_loop(),
            name="tmt_gate_connection_loop",
        )

    async def async_shutdown(self) -> None:
        self._shutting_down = True

        if self._connection_task:
            self._connection_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._connection_task
            self._connection_task = None

        await self.client.async_disconnect()
        self.available = False
        self._connected_event.clear()

    async def _connection_loop(self) -> None:
        delay = 5

        while not self._shutting_down:
            try:
                _LOGGER.info("Connecting to gate...")

                await self.client.async_connect(
                    self._handle_state,
                    self._handle_disconnect,
                    self._handle_wifi,
                )

                await self._unlock()

                try:
                    recovered_state = await self.client.async_read_current_state()
                    self._apply_reported_state(recovered_state)
                    _LOGGER.debug("Recovered state from C004: %s", recovered_state)
                except Exception as err:
                    _LOGGER.warning("Failed to read current state from C004: %s", err)

                try:
                    wifi_text = await self.client.async_read_wifi_info()
                    self.raw_wifi = wifi_text
                    self.wifi_info = parse_tag_string(wifi_text)
                except Exception as err:
                    _LOGGER.debug("Failed to read C001 wifi info on connect: %s", err)

                try:
                    rs = await self.client.async_read_rs()
                    self.raw_rs = rs
                    parsed = parse_rs_position(rs)
                    self._apply_position_update(parsed)
                    _LOGGER.debug("Recovered RS: %s", rs)
                    _LOGGER.debug("Recovered position: %s", self.position)
                except Exception as err:
                    _LOGGER.warning("Failed to read RS on connect: %s", err)

                self.available = True
                self._connected_event.set()
                self._push_state()
                delay = 5

                while self.client.is_connected and not self._shutting_down:
                    try:
                        rs = await self.client.async_read_rs()
                        self.raw_rs = rs
                        parsed = parse_rs_position(rs)
                        self._apply_position_update(parsed)
                        self._push_state()
                    except asyncio.CancelledError:
                        raise
                    except Exception as err:
                        _LOGGER.debug("RS polling failed: %s", err)

                    await asyncio.sleep(1.0)

            except asyncio.CancelledError:
                raise
            except Exception as err:
                _LOGGER.warning("Connection loop error: %s", err)

            self.available = False
            self._connected_event.clear()
            self._push_state()
            await asyncio.sleep(delay)
            delay = min(delay * 2, 60)

    @callback
    def _handle_disconnect(self) -> None:
        if self._shutting_down:
            return
        _LOGGER.warning("Gate disconnected")
        self.available = False
        self._connected_event.clear()
        self._push_state()

    @callback
    def _handle_state(self, state: str) -> None:
        self._apply_reported_state(state)
        self._push_state()

    @callback
    def _handle_wifi(self, wifi_text: str) -> None:
        self.raw_wifi = wifi_text
        self.wifi_info = parse_tag_string(wifi_text)
        self._push_state()

    def _push_state(self) -> None:
        self.async_set_updated_data(
            {
                "state": self.state,
                "raw_state": self.raw_state,
                "raw_rs": self.raw_rs,
                "position": self.position,
                "available": self.available,
                "raw_wifi": self.raw_wifi,
                "wifi_info": self.wifi_info,
            }
        )

    def _normalize_state(self, state: str | None) -> str:
        return (state or "").strip()

    def _apply_reported_state(self, state: str | None) -> None:
        """Store telemetry without replacing known truth with a NULL sentinel."""
        normalized = self._normalize_state(state)
        self.raw_state = normalized or None

        if not normalized or normalized.upper() == "NULL":
            _LOGGER.debug(
                "Ignoring unknown C004 state %r; keeping effective state %r",
                normalized,
                self.state,
            )
            return

        self.state = normalized
        self._apply_state_snap(normalized)

    def _apply_state_snap(self, state: str | None) -> None:
        normalized = self._normalize_state(state)

        # Hard endpoint truth from C004
        if normalized.startswith("Closed"):
            self.position = 0
            return

        if normalized.startswith("Opened"):
            self.position = 100
            return

        # PedOpened is time-based, so do NOT force a fixed percentage.
        # Keep RS-derived estimate.
        if normalized.startswith("Stopped"):
            # Keep last estimated position.
            return

    def _apply_position_update(self, parsed: int | None) -> None:
        if parsed is None:
            return

        state = self._normalize_state(self.state)

        # First sample
        if self.position is None:
            self.position = parsed
            return

        current = self.position

        # Hard endpoint truth already wins
        if state.startswith("Closed"):
            self.position = 0
            return

        if state.startswith("Opened"):
            self.position = 100
            return

        # When stopped, hold the last estimate to avoid jitter
        if state.startswith("Stopped"):
            return

        # Opening / PedOpening:
        # - monotonic increase
        # - damp startup jumps
        if state.startswith(("Opening", "PedOpening")):
            if parsed < current:
                return

            delta = parsed - current
            if delta <= 0:
                return

            # Dampen the first bit of travel where motor start skews the estimate
            if current < 15 and delta > 4:
                delta = max(1, delta // 2)

            # Avoid very jumpy UI
            delta = min(delta, 8)

            self.position = min(100, current + delta)
            return

        # Closing:
        # - monotonic decrease
        # - damp startup jumps
        if state.startswith("Closing"):
            if parsed > current:
                return

            delta = current - parsed
            if delta <= 0:
                return

            if current > 85 and delta > 4:
                delta = max(1, delta // 2)

            delta = min(delta, 8)

            self.position = max(0, current - delta)
            return

        # Unknown / transitional fallback:
        # gently follow parsed value
        if abs(parsed - current) <= 2:
            self.position = parsed
            return

        if parsed > current:
            self.position = current + min(parsed - current, 4)
        else:
            self.position = current - min(current - parsed, 4)

    async def _unlock(self) -> None:
        await self.client.async_unlock()

    async def _ensure_ready(self) -> None:
        try:
            await asyncio.wait_for(self._connected_event.wait(), timeout=10)
        except TimeoutError as err:
            raise RuntimeError("Gate not connected") from err

    async def _run_command(self, method_name: str) -> None:
        async with self._command_lock:
            await self._ensure_ready()

            try:
                await self._unlock()
                method = getattr(self.client, method_name)
                await method()

            except Exception as err:
                _LOGGER.warning("Command failed (%s): %s", method_name, err)

                self.available = False
                self._connected_event.clear()
                self._push_state()

                await asyncio.sleep(1)
                await self._ensure_ready()
                await self._unlock()

                method = getattr(self.client, method_name)
                await method()

    async def async_open(self) -> None:
        await self._run_command("async_open")

    async def async_close(self) -> None:
        await self._run_command("async_close")

    async def async_stop(self) -> None:
        await self._run_command("async_stop")

    async def async_ped_open(self) -> None:
        await self._run_command("async_ped_open")
