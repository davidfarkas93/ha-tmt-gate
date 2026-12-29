# Gate transport and state

## Architecture

The integration decodes Bluetooth frames into movement state and exposes it through Home Assistant entities.

- [custom_components](custom_components)
- [tests](tests)
- [pyproject.toml](pyproject.toml)

## Decision 001 · Verification boundary

Preserve unknown movement rather than guessing direction. Test transport failures and frame transitions with mocks. No physical gate movement is part of verification.

## Developer checks

Run **Verify** in [Zed tasks](.zed/tasks.json) from this directory. The catalog is the command source. Review the [project constraints](AGENTS.md) before edits. Review changes and context through the Workflow tasks.
