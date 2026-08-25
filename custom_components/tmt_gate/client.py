from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Callable
from typing import Any

from bleak import BleakClient
from bleak_retry_connector import (
    BleakClientWithServiceCache,
    clear_cache,
    establish_connection,
)
from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant

from .protocol import compute_key, decode_text, extract_challenge


class TmtGateClient:
    def __init__(
        self,
        hass: HomeAssistant,
        address: str,
        device_name: str,
        pin: str,
        src: str,
        b001_uuid: str,
        b205_uuid: str,
        c000_uuid: str,
        c001_uuid: str,
        c004_uuid: str,
        handshake_b205: str,
    ) -> None:
        self.hass = hass
        self.address = address
        self.device_name = device_name
        self.pin = pin
        self.src = src

        self.b001_uuid = b001_uuid
        self.b205_uuid = b205_uuid
        self.c000_uuid = c000_uuid
        self.c001_uuid = c001_uuid
        self.c004_uuid = c004_uuid
        self.handshake_b205 = handshake_b205

        self._client: BleakClient | None = None
        self._state_callback: Callable[[str], None] | None = None
        self._disconnect_callback: Callable[[], None] | None = None
        self._wifi_callback: Callable[[str], None] | None = None
        self._last_state: str | None = None
        self.is_connected = False
        self._connect_lock = asyncio.Lock()

    @property
    def last_state(self) -> str | None:
        return self._last_state

    def _handle_state(self, _sender: Any, data: bytearray) -> None:
        text = decode_text(data)
        self._last_state = text
        if self._state_callback is not None:
            self._state_callback(text)

    def _handle_wifi(self, _sender: Any, data: bytearray) -> None:
        text = decode_text(data)
        if self._wifi_callback is not None:
            self._wifi_callback(text)

    def _handle_disconnect(self, _client: BleakClient) -> None:
        self.is_connected = False
        if self._disconnect_callback is not None:
            self._disconnect_callback()

    def _resolve_ble_device(self):
        return bluetooth.async_ble_device_from_address(
            self.hass,
            self.address,
            connectable=True,
        )

    async def async_connect(
        self,
        state_callback: Callable[[str], None],
        disconnect_callback: Callable[[], None],
        wifi_callback: Callable[[str], None],
    ) -> None:
        async with self._connect_lock:
            self._state_callback = state_callback
            self._disconnect_callback = disconnect_callback
            self._wifi_callback = wifi_callback
            if self._client and self.is_connected:
                return
            ble_device = self._resolve_ble_device()
            if ble_device is None:
                raise RuntimeError(
                    "No connectable Home Assistant Bluetooth adapter can reach "
                    f"{self.address}"
                )
            try:
                self._client = await establish_connection(
                    BleakClientWithServiceCache,
                    ble_device,
                    self.device_name,
                    disconnected_callback=self._handle_disconnect,
                    max_attempts=3,
                )
                if not self._client.is_connected:
                    raise RuntimeError("BLE connect failed")
                self.is_connected = True
                await self._client.start_notify(self.c004_uuid, self._handle_state)
                await self._client.start_notify(self.c001_uuid, self._handle_wifi)
            except Exception:
                # Service cache may be stale (e.g. after a bleak/habluetooth bump
                # changes resolution behavior). Clear it so the next reconnect
                # attempt does a fresh GATT discovery instead of reusing bad handles.
                self.is_connected = False
                with contextlib.suppress(Exception):
                    await clear_cache(self.address)
                raise

    async def async_disconnect(self) -> None:
        if self._client is None:
            self.is_connected = False
            return

        client = self._client
        self._client = None
        self.is_connected = False

        async def _disconnect() -> None:
            with contextlib.suppress(Exception):
                await client.stop_notify(self.c004_uuid)
            with contextlib.suppress(Exception):
                await client.stop_notify(self.c001_uuid)
            with contextlib.suppress(Exception):
                await client.disconnect()

        # A stalled Bluetooth stack must not hold up Home Assistant shutdown.
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(_disconnect(), timeout=5)

    async def _read_text(self, uuid: str) -> str:
        if self._client is None or not self.is_connected:
            raise RuntimeError("Not connected")
        data = await self._client.read_gatt_char(uuid)
        return decode_text(data)

    async def _write_text(self, uuid: str, text: str, response: bool = True) -> None:
        if self._client is None or not self.is_connected:
            raise RuntimeError("Not connected")
        await self._client.write_gatt_char(
            uuid, text.encode("utf-8"), response=response
        )

    async def async_unlock(self) -> None:
        before = await self._read_text(self.b001_uuid)
        challenge = extract_challenge(before)
        key = compute_key(self.device_name, self.pin, challenge)

        await self._write_text(self.b001_uuid, f"M=0;K={key}", response=True)
        await asyncio.sleep(0.2)
        await self._write_text(self.b205_uuid, self.handshake_b205, response=True)

    async def async_read_current_state(self) -> str:
        state = await self._read_text(self.c004_uuid)
        self._last_state = state
        return state

    async def async_read_wifi_info(self) -> str:
        return await self._read_text(self.c001_uuid)

    async def async_read_rs(self) -> str:
        await self._write_text(self.c000_uuid, f"C=RS;src={self.src}", response=True)
        await asyncio.sleep(0.2)
        return await self._read_text(self.c000_uuid)

    async def async_open(self) -> None:
        await self._write_text(
            self.c000_uuid, f"C=FULL OPEN;src={self.src}", response=True
        )

    async def async_close(self) -> None:
        await self._write_text(
            self.c000_uuid, f"C=FULL CLOSE;src={self.src}", response=True
        )

    async def async_stop(self) -> None:
        await self._write_text(self.c000_uuid, f"C=STOP;src={self.src}", response=True)

    async def async_ped_open(self) -> None:
        await self._write_text(
            self.c000_uuid, f"C=PED OPEN;src={self.src}", response=True
        )
