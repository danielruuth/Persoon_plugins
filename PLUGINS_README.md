# Persoon Plugin System

Plugins let you extend the Persoon AI assistant with custom tools that the LLM can invoke. Each plugin is a directory inside `plugins/` with a manifest and a Python module, loaded dynamically via `importlib` at runtime — no server restart needed.

---

## Directory Structure

```
plugins/your_plugin_id/
├── manifest.json        # Required: metadata, config schema, tool definition
├── main.py              # Required: must export async def execute(...)
└── requirements.txt     # Optional: pip dependencies, auto-installed
```

The folder name inside `plugins/` should match the plugin `id` for consistency. Plugins placed directly on disk (not installed via zip) are automatically discovered on server start and seeded into `storage.json` with default config values.

---

## `manifest.json` Reference

```json
{
  "id": "my_org.my_plugin",
  "name": "My Plugin",
  "version": "1.0.0",
  "description": "What this plugin does",
  "author": "Your Name",

  "required_config": [
    {
      "key": "API_KEY",
      "type": "string",
      "required": true,
      "secret": true,
      "default": "",
      "description": "API key for the external service"
    }
  ],

  "ollama_tool": {
    "type": "function",
    "function": {
      "name": "my_tool",
      "description": "What the tool does, shown to the LLM",
      "parameters": {
        "type": "object",
        "properties": {
          "param_name": {
            "type": "string",
            "description": "Description of this parameter"
          }
        },
        "required": ["param_name"]
      }
    }
  }
}
```

### Top-level fields

| Field | Description |
|---|---|
| `id` | Unique identifier. Dotted notation recommended (e.g. `my_org.my_plugin`). |
| `name` | Human-readable display name. |
| `version` | Semver string. |
| `description` | Summary shown in the plugin admin UI. |
| `author` | Creator name. |
| `timeout` | Optional. Maximum seconds the plugin's `execute()` is allowed to run before being killed with a timeout error. Defaults to 30 if not set. |

### `required_config[]`

Each entry defines a configuration field displayed in the plugin admin UI's config modal.

| Field | Description |
|---|---|
| `key` | Config key passed into `execute()` as `config[key]`. |
| `type` | UI type hint (`string`, `boolean`, `number`). |
| `required` | If `true`, the admin UI shows a validation hint (not enforced server-side). |
| `secret` | If `true`, the value is masked in the UI with a password field. |
| `default` | Default value; used when the plugin is first seeded or installed. |
| `description` | Help text displayed in the UI. |

### `ollama_tool`

This is the standard OpenAI function-calling definition that gets sent to Ollama's tools API. It must match the function signature you handle in `execute()`.

| Field | Description |
|---|---|
| `type` | Always `"function"`. |
| `function.name` | The tool name the LLM will use. Must match the `function_name` parameter your `execute()` checks against. |
| `function.description` | Describes the tool to the LLM. Be explicit so the model picks the right tool. |
| `function.parameters` | JSON Schema describing the arguments the LLM will generate. The `required` array must list all mandatory properties. |

> The `ollama_tool.function.name` must be unique across all active plugins. If two plugins register tools with the same name, only one will be dispatched.

---

## The `execute()` Contract

```python
async def execute(function_name: str, arguments: dict, config: dict) -> str:
```

Your `main.py` must export this exact async function.

| Parameter | Description |
|---|---|
| `function_name` | The tool name the LLM invoked (matches `ollama_tool.function.name`). Useful if your plugin exposes multiple tools. |
| `arguments` | The parsed arguments from the LLM, matching `ollama_tool.function.parameters`. |
| `config` | The user's saved configuration from `storage.json`, merged from manifest defaults and any user overrides. |

The return value **must** be a plain `str`. This string is sent back to the LLM as the tool result (`{"role": "tool", "content": <your string>}`). Never raise an exception — always return a string.

---

## Config Handling

The `config` dict is built from the plugin's `storage.json` entry. Config values come from:

1. **Manifest defaults** — the `default` field in each `required_config` entry
2. **User overrides** — values set via the plugin admin UI's config modal
3. **Environment variables** — not injected automatically, but your plugin can fall back to them:

```python
password = config.get("SSH_PASSWORD") or os.environ.get("SSH_PASSWORD", "")
```

This pattern is recommended for secrets: set them as env vars on the server rather than storing them in `storage.json`.

### Accessing config in execute()

```python
async def execute(function_name: str, arguments: dict, config: dict) -> str:
    host = config.get("HOST", "")
    if not host:
        return "Error: HOST is not configured"

    port = int(config.get("PORT", 22))
    # ...
```

---

## Error Handling Best Practices

- **Validate arguments early** — return descriptive error strings so the LLM self-corrects:
  ```python
  if not isinstance(enabled, bool):
      return "Error: 'enabled' must be a boolean"
  ```

- **Validate config early** — guide the user to configure the plugin:
  ```python
  if not config.get("API_KEY"):
      return "Error: API_KEY is not configured. Set it in the plugin config."
  ```

- **List available options on error** — helps the LLM try a valid value next time:
  ```python
  return f"Error: Unknown script '{name}'. Available scripts: {available}"
  ```

- **Wrap external calls in try/except** — always return a string, never raise:
  ```python
  try:
      result = await asyncio.to_thread(_run)
      return "Operation completed successfully."
  except Exception as e:
      return f"Operation failed: {e}"
  ```

- **Never raise an exception from execute()** — it will propagate up and crash the WebSocket handler. Every code path must return a string.

---

## Return Values

Your return string becomes the LLM's tool result. The LLM reads this and decides what to tell the user.

| Scenario | Example return |
|---|---|
| Success | `"Firewall rule has been enabled successfully."` |
| Failure with detail | `"Failed to toggle firewall rule: Connection refused"` |
| Bad input (LLM can retry) | `"Error: Unknown region 'eu-west-2'. Available regions: 'us-east-1', 'eu-west-1'"` |
| Missing config | `"Error: SSH_HOST is not configured"` |

---

## Dependencies

If your plugin needs pip packages, add a `requirements.txt` inside the plugin directory:

```
requests==2.31.0
paramiko>=3.0
```

When a plugin is installed via zip download, `_install_deps()` runs `pip install -r requirements.txt` automatically. For plugins placed directly on disk, you need to install dependencies manually.

---

## Testing Your Plugin Locally

1. Create `plugins/your_id/manifest.json` and `plugins/your_id/main.py`
2. Add `requirements.txt` if needed, then `pip install -r plugins/your_id/requirements.txt`
3. Restart the server (or if your plugin is already in `storage.json` as active, just ensure it's set to active)
4. The plugin appears in the admin UI at `/plugins/ui` — configure and activate it
5. Check the server logs for import errors

### Quick verification checklist

- [ ] `plugins/<id>/manifest.json` exists with valid JSON
- [ ] `plugins/<id>/main.py` exists and exports `async def execute(function_name, arguments, config) -> str`
- [ ] `ollama_tool.function.name` is unique across all active plugins
- [ ] `ollama_tool.function.parameters.required` lists every mandatory argument
- [ ] `execute()` returns a string on every code path (success, error, exception)
- [ ] Config values are read with `.get(key, default)` for safety
- [ ] Secrets support fallback: `config.get("KEY") or os.environ.get("KEY", "")`

---

## Local Repo Pattern

To make a plugin available for installation via the admin UI, add it to `static/plugins.json`. Each entry includes:

```json
{
  "id": "my_org.my_plugin",
  "name": "My Plugin",
  "version": "1.0.0",
  "description": "...",
  "author": "...",
  "download_url": "https://example.com/plugins/my_plugin-v1.0.0.zip",
  "keywords": ["network", "ssh"],
  "required_config": [...],
  "ollama_tool": {...}
}
```

The zip must extract to a single directory containing `manifest.json` and `main.py` at the root. The `PLUGIN_REPO_URL` environment variable points the admin UI at `static/plugins.json`.

---

## Reference: Existing Plugins

- **`microstudion.toggle_firewall_rule`** — `plugins/toggle_firewall_rule/` — toggles an OpenWRT firewall rule via Fabric SSH. Example of: multi-field config, SSH connection, boolean + string arguments.
- **`remote_script_executor`** — `plugins/remote_script_executor/` — runs predefined commands on a remote server via Fabric SSH. Example of: JSON config parsing, dynamic script listing, error feedback for LLM self-correction.
