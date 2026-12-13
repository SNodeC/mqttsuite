"""SNode.C returns 2 when bootstrap prints help instead of starting the loop."""
from pathlib import Path
import subprocess
import sys

result = subprocess.run([sys.argv[1], "--help"], capture_output=True, text=True, timeout=5)
print(result.stdout, end="")
print(result.stderr, end="", file=sys.stderr)
assert result.returncode == 2, f"unexpected help exit code: {result.returncode}"
assert "Usage:" in result.stdout and "powered by SNode.C" in result.stdout
assert "[FileError]" not in result.stdout and "[ParseError]" not in result.stdout

if Path(sys.argv[1]).name == "mqttmcp":
    assert "MQTT and MCP endpoints, consumer permissions" in " ".join(result.stdout.split())
    help_mcp = subprocess.run([sys.argv[1], "mcp", "--help"], capture_output=True, text=True, timeout=5)
    assert help_mcp.returncode == 2
    options = " ".join(help_mcp.stdout.split())
    assert "Select mqtt or mqtts (instances in-mqtt or in-mqtts)" in options
    assert "Select stdio, http or https (instances mcp-stdio, mcp-http or mcp-https)" in options
    assert "--claude-channel" in options and "--claude-min-interval-ms" in options
    assert "--max-incoming-payload-bytes" in options and "--max-outgoing-payload-bytes" in options
