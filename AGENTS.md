# TMT Gate

Edit the backend integration under `custom_components/tmt_gate/`. Test BLE frames and state transitions with mock transports. Treat unknown movement as unknown. Do not pair, transmit, actuate a gate or publish device addresses, keys or captures during tests.

Use Python 3.13 in a fresh virtual environment. From the repository root run

```sh
python -m pip install -e '.[test]'
ruff check .
python -m pytest -q
```

Check HACS and Hassfest results on GitHub. Keep Home Assistant installation, device access and release tags separate from source checks. Verify the manifest version and packaged domain before an approved release.
