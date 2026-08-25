# TMT Gate for Home Assistant

A backend-only Home Assistant custom integration for monitoring and controlling
TMT gate automation systems locally over Bluetooth Low Energy.

## Features

- Native gate cover with open, close, and stop controls.
- Separate pedestrian-opening button.
- Estimated gate position with endpoint correction from controller state.
- Local push state updates plus resilient BLE reconnection.
- Diagnostic Wi-Fi, IP address, firmware, and device information sensors.
- UI setup and reconfiguration; no YAML configuration required.
- No cloud service and no frontend bundle.

## Requirements

- Home Assistant 2026.8 or newer.
- A connectable Home Assistant Bluetooth adapter or Bluetooth proxy in range.
- A compatible TMT WBT01 controller and its PIN.

## Installation with HACS

1. Add `davidfarkas93/ha-tmt-gate` as a custom **Integration** repository.
2. Install **TMT Gate** and restart Home Assistant.
3. Open **Settings → Devices & services → Add integration → TMT Gate**.
4. Enter the advertised BLE device name and controller PIN.

The PIN is stored in the Home Assistant config entry and is never exposed as an
entity state or attribute.

## Entities

- `cover`: gate state, estimated position, and open/close/stop actions.
- `button`: pedestrian opening.
- diagnostic `sensor` entities: SSID, IP, firmware, and controller information.

The integration keeps stable unique IDs across upgrades. Existing entity IDs and
dashboard references are retained when replacing a manual installation with HACS.

## Development

```bash
python -m pip install -e '.[test]'
ruff check .
pytest
```

## License

MIT
