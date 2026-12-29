# TMT Gate

Edit the backend integration under `custom_components/tmt_gate/`. Test BLE frames and state transitions with mock transports. Treat unknown movement as unknown. Do not pair, transmit, actuate a gate or publish device addresses, keys or captures during tests.

Use Python 3.13 in a fresh virtual environment. Use the Setup, Lint and Test tasks below.

Check HACS and Hassfest results on GitHub. Keep Home Assistant installation, device access and release tags separate from source checks. Verify the manifest version and packaged domain before an approved release.

## Editor tasks

Open Zed’s task picker and run `Verify` for the standard check. The command source is [.zed/tasks.json](.zed/tasks.json). Agents should inspect the selected task and run its command from this directory. Keep command changes in that file. Do not start deployment or hardware tasks as part of verification.

Other tasks include `Setup`, `Lint`, `Test`.

See the [architecture and verification decision](WORKFLOW.md). Use the Workflow tasks in [.zed/tasks.json](.zed/tasks.json) to review context and changes.
