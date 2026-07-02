import asyncio
from mcp.server import Server
from mcp.server.stdio import stdio_server
import mcp.types as types

server = Server("vortex-devops-sentry-mcp")

@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="read_log_file",
            description="Reads lines from the mock system log file to identify error traces and exceptions.",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "The path to the log file to read."
                    },
                    "lines": {
                        "type": "integer",
                        "description": "The number of lines to read from the end of the file.",
                        "default": 50
                    }
                },
                "required": ["file_path"]
            }
        ),
        types.Tool(
            name="check_system_diagnostics",
            description="Runs diagnostics on CPU load, memory utilization, and disk usage to check system health.",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        types.Tool(
            name="apply_remediation_patch",
            description="Executes a remediation action (restart, rollback, apply_config) on a target service.",
            inputSchema={
                "type": "object",
                "properties": {
                    "service_name": {
                        "type": "string",
                        "description": "The name of the service to apply the patch to."
                    },
                    "action": {
                        "type": "string",
                        "description": "The remediation action: 'restart_service', 'rollback_code', or 'apply_config'."
                    }
                },
                "required": ["service_name", "action"]
            }
        )
    ]

@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    if name == "read_log_file":
        file_path = arguments.get("file_path")
        lines_count = int(arguments.get("lines", 50))
        
        import os
        content = ""
        if os.path.exists(file_path):
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content_lines = f.readlines()
                    content = "".join(content_lines[-lines_count:])
            except Exception as e:
                content = f"Error reading log file: {str(e)}"
        else:
            # Return some mock crash logs depending on keywords in the path
            if "gateway" in file_path.lower():
                content = (
                    "2026-06-25 23:10:14 ERROR [gateway_service] Connection to database failed.\n"
                    "Traceback (most recent call last):\n"
                    "  File \"gateway/main.py\", line 42, in check_db\n"
                    "    db.ping()\n"
                    "  File \"db/client.py\", line 112, in ping\n"
                    "    raise TimeoutError(\"Database connection timed out after 5.0 seconds\")\n"
                    "TimeoutError: Database connection timed out after 5.0 seconds\n"
                    "2026-06-25 23:10:15 CRITICAL [gateway_service] Gateway shutting down due to DB failure."
                )
            elif "billing" in file_path.lower():
                content = (
                    "2026-06-25 23:12:00 ERROR [billing_service] PII Leak detected in request logs.\n"
                    "Traceback (most recent call last):\n"
                    "  File \"billing/processor.py\", line 88, in process_payment\n"
                    "    logger.info(f\"Processing payment for user_credit_card: {cc_num}\")\n"
                    "ValueError: Unmasked credit card number in logger message!\n"
                )
            else:
                content = (
                    "2026-06-25 23:05:22 INFO [system] Starting diagnostics check...\n"
                    "2026-06-25 23:06:11 WARN [auth_service] High latency detected on token verification endpoint.\n"
                    "2026-06-25 23:08:44 ERROR [auth_service] Fatal error during password hashing.\n"
                    "Traceback (most recent call last):\n"
                    "  File \"auth/hash.py\", line 15, in hash_pw\n"
                    "    salt = bcrypt.gensalt()\n"
                    "MemoryError: Out of memory during bcrypt salt generation!\n"
                )
        return [types.TextContent(type="text", text=content)]
        
    elif name == "check_system_diagnostics":
        diagnostics = (
            "System Diagnostics Report:\n"
            "---------------------------\n"
            "Host: prod-app-04\n"
            "CPU Usage: 94.2% (WARNING: High load on CPU cores 2 and 4)\n"
            "Memory Usage: 7.8 GB / 8.0 GB (97.5% - CRITICAL: Memory pressure)\n"
            "Disk Space: 180 GB / 200 GB (90% - WARNING: Low disk space)\n"
            "Docker Containers: 4 running, 1 crashed (gateway_service: exited with code 137 - OOMKilled)"
        )
        return [types.TextContent(type="text", text=diagnostics)]
        
    elif name == "apply_remediation_patch":
        service_name = arguments.get("service_name")
        action = arguments.get("action")
        
        result = (
            f"Remediation patch applied successfully:\n"
            f"Target Service: {service_name}\n"
            f"Action Executed: {action}\n"
            f"Timestamp: 2026-06-25T23:45:00Z\n"
            f"Status: SUCCESS\n"
            f"Notes: Service restarted with updated memory limit configurations. Diagnostics show service is healthy."
        )
        return [types.TextContent(type="text", text=result)]
    else:
        raise ValueError(f"Unknown tool: {name}")

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )

if __name__ == "__main__":
    asyncio.run(main())
