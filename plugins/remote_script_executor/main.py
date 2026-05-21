import os
import json
import asyncio
from fabric import Connection


async def execute(function_name: str, arguments: dict, config: dict) -> str:
    if function_name != "execute_remote_script":
        return f"Unknown function: {function_name}"

    script_name = arguments.get("script_name", "")
    if not script_name:
        return "Error: 'script_name' is required"

    scripts_raw = config.get("SCRIPTS", "{}")
    try:
        scripts = json.loads(scripts_raw)
    except json.JSONDecodeError:
        return "Error: SCRIPTS config is not valid JSON"

    if not isinstance(scripts, dict):
        return "Error: SCRIPTS config must be a JSON object"

    command = scripts.get(script_name)
    if command is None:
        available = ", ".join(f"'{k}'" for k in scripts)
        return f"Error: Unknown script '{script_name}'. Available scripts: {available}"

    ssh_host = config.get("SSH_HOST", "")
    if not ssh_host:
        return "Error: SSH_HOST is not configured"

    ssh_user = config.get("SSH_USER", "root")
    ssh_port = int(config.get("SSH_PORT", 22))
    key_path = config.get("SSH_KEY_PATH", "")
    password = config.get("SSH_PASSWORD", "") or os.environ.get("SSH_PASSWORD", "")

    connect_kwargs = {}
    if key_path:
        connect_kwargs["key_filename"] = key_path
    if password:
        connect_kwargs["password"] = password

    def _run():
        with Connection(
            host=ssh_host,
            user=ssh_user,
            port=ssh_port,
            connect_kwargs=connect_kwargs,
        ) as c:
            result = c.run(command, hide=True, timeout=30)
            return result

    try:
        result = await asyncio.to_thread(_run)
        output = result.stdout.strip()
        error = result.stderr.strip()

        if result.exited != 0:
            msg = f"Exit code: {result.exited}"
            if output:
                msg += f"\n{output}"
            if error:
                msg += f"\nstderr:\n{error}"
            return msg

        if error:
            output += f"\n\nstderr:\n{error}"
        return output
    except Exception as e:
        return f"Failed to execute remote script: {e}"
