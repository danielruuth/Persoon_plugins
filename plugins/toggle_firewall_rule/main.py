import os
import asyncio
from fabric import Connection


async def execute(function_name: str, arguments: dict, config: dict) -> str:
    if function_name != "toggle_firewall_rule":
        return f"Unknown function: {function_name}"

    enabled = arguments.get("enabled")
    if not isinstance(enabled, bool):
        return "Error: 'enabled' must be a boolean"

    rule_name = arguments.get("firewall_rule") or config.get("FIREWALL_RULE", "")
    if not rule_name:
        return "Error: no firewall rule specified"

    state = int(enabled)
    router_host = config.get("ROUTER_HOST", "")
    if not router_host:
        return "Error: ROUTER_HOST is not configured"

    router_user = config.get("ROUTER_USER", "root")
    ssh_port = int(config.get("SSH_PORT", 22))
    key_path = config.get("ROUTER_KEY_PATH", "")
    password = config.get("SSH_PASSWORD", "") or os.environ.get("SSH_PASSWORD", "")

    remote = (
        f"uci set firewall.{rule_name}.enabled={state} && "
        f"uci commit firewall && "
        f"/etc/init.d/firewall reload"
    )

    connect_kwargs = {}
    if key_path:
        connect_kwargs["key_filename"] = key_path
    if password:
        connect_kwargs["password"] = password

    def _run():
        with Connection(
            host=router_host,
            user=router_user,
            port=ssh_port,
            connect_kwargs=connect_kwargs,
        ) as c:
            result = c.run(remote, hide=True, timeout=15)
            return result

    try:
        result = await asyncio.to_thread(_run)
        if result.exited != 0:
            return f"Failed to toggle firewall rule: {result.stderr.strip() or 'unknown error'}"
        state_label = "enabled" if enabled else "disabled"
        return f"Firewall rule has been {state_label} successfully."
    except Exception as e:
        return f"Failed to toggle firewall rule: {e}"
