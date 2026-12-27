# MQTTMCP command lines

[Bootstrap guide](MQTTMCP-bootstrap.md)

[Interactive guide and script generator](MQTTMCP-bootstrap.html) · [A4 guide](MQTTMCP-bootstrap.pdf)

Choose a topology and mode. Each .1 section runs the autonomous agent. Each .2 section provides ordinary MCP tools. Transport examples stay with their parent sections. Use the scripts from the checkout or extract the guide ZIP and open scenarios/.

- [01.1 · CodexUI starts the chain](#start-01-1)
- [01.2 · CodexUI starts the chain](#start-01-2)
- [02.1 · CodexUI starts the bridge, MQTTMCP listens](#start-02-1)
- [02.2 · CodexUI starts the bridge, MQTTMCP listens](#start-02-2)
- [02.2-https · CodexUI starts the bridge, MQTTMCP listens](#start-02-2-https)
- [03.1 · CodexUI starts the bridge, app-server listens](#start-03-1)
- [03.2 · CodexUI starts the bridge, app-server listens](#start-03-2)
- [04.1 · CodexUI starts the bridge with two listeners](#start-04-1)
- [04.2 · CodexUI starts the bridge with two listeners](#start-04-2)
- [05.1 · The bridge starts the chain](#start-05-1)
- [05.2 · The bridge starts the chain](#start-05-2)
- [06.1 · The bridge starts the app-server, MQTTMCP listens](#start-06-1)
- [06.1-tcp4 · The bridge starts the app-server, MQTTMCP listens](#start-06-1-tcp4)
- [06.1-tcp6 · The bridge starts the app-server, MQTTMCP listens](#start-06-1-tcp6)
- [06.1-tls4 · The bridge starts the app-server, MQTTMCP listens](#start-06-1-tls4)
- [06.1-tls6 · The bridge starts the app-server, MQTTMCP listens](#start-06-1-tls6)
- [06.1-ws4 · The bridge starts the app-server, MQTTMCP listens](#start-06-1-ws4)
- [06.1-ws6 · The bridge starts the app-server, MQTTMCP listens](#start-06-1-ws6)
- [06.1-wss4 · The bridge starts the app-server, MQTTMCP listens](#start-06-1-wss4)
- [06.1-wss6 · The bridge starts the app-server, MQTTMCP listens](#start-06-1-wss6)
- [06.1-https · The bridge starts the app-server, MQTTMCP listens](#start-06-1-https)
- [06.2 · The bridge starts the app-server, MQTTMCP listens](#start-06-2)
- [07.1 · Separate bridge and app-server with an MCP child](#start-07-1)
- [07.2 · Separate bridge and app-server with an MCP child](#start-07-2)
- [08.1 · All four processes start separately](#start-08-1)
- [08.1-provider4 · All four processes start separately](#start-08-1-provider4)
- [08.1-provider6 · All four processes start separately](#start-08-1-provider6)
- [08.2 · All four processes start separately](#start-08-2)
- [09.1 · MQTTMCP starts the bridge and app-server](#start-09-1)
- [10.1 · MQTTMCP starts the bridge, app-server listens](#start-10-1)
- [11.1 · The app-server starts MQTTMCP and its bridge](#start-11-1)
- [Reference · Operator reference](#start-Reference)

<a id="start-01-1"></a>

## 01.1 · CodexUI starts the chain

**Autonomous agent    /    MCP STDIO**

### 1   Launch diagram

![Launch diagram](diagrams/01.1.png)

**2   Connections**

CodexUI starts codex-bridge over stdio. The bridge starts the Codex app-server over stdio. The app-server starts MQTTMCP over stdio when it needs the session. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   01/agent

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/01/agent
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/01/agent inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 01.1 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/01/agent/01-codex-ui.sh
```

Claim control and select the saved row to resume. MQTTMCP can keep running.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=01.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/01.1
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "unix",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/01.1/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
run "$CODEX_BIN" mcp add mqtt -- "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport stdio \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  agent-unix \
  remote --sun-path "$BRIDGE_SOCKET"
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-codex-ui.sh**

```bash
BRIDGE_COMMAND="$BRIDGE_BIN --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --app-server-transport stdio --app-server-executable $CODEX_BIN --codex-home $CODEX_PROFILE \
  codex-bridge --disabled=false local --sun-path $BRIDGE_SOCKET \
  codex-bridge-stdio --disabled=false"
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix --disabled=true \
  codex-ui-stdio --disabled=false remote --exec "$BRIDGE_COMMAND"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-01-2"></a>

## 01.2 · CodexUI starts the chain

**Ordinary MCP tools    /    MCP STDIO**

### 1   Launch diagram

![Launch diagram](diagrams/01.2.png)

**2   Connections**

CodexUI starts codex-bridge over stdio. The bridge starts the Codex app-server over stdio. The app-server starts MQTTMCP over stdio when it needs the session.

#### 3   Command lines   /   01/tools

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/01/tools
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/01/tools inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 01.2 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/01/tools/01-codex-ui.sh
```

Select the saved conversation and keep control.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=01.2
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/01.2
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/tools"
prepare_profile "$@"
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/01.2/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt -- "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-01.2 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport stdio \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --subscribe 'test/in' --resource 'test/in'
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-codex-ui.sh**

```bash
BRIDGE_COMMAND="$BRIDGE_BIN --config-file /dev/null --daemonize=false codex \
  --app-server-transport stdio --app-server-executable $CODEX_BIN --codex-home $CODEX_PROFILE \
  codex-bridge --disabled=true \
  codex-bridge-stdio --disabled=false"
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix --disabled=true \
  codex-ui-stdio --disabled=false remote --exec "$BRIDGE_COMMAND"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-02-1"></a>

## 02.1 · CodexUI starts the bridge, MQTTMCP listens

**Autonomous agent    /    MCP HTTP**

### 1   Launch diagram

![Launch diagram](diagrams/02.1.png)

**2   Connections**

CodexUI starts codex-bridge over stdio. The bridge starts the Codex app-server over stdio. The app-server calls the MQTTMCP listener over HTTP. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   02/agent

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/02/agent
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/02/agent inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 02.1 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/02/agent/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/02/agent/02-codex-ui.sh
```

Select the saved conversation. Claim control to respond while MQTTMCP runs.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=02.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/02.1
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
create_tokens
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "unix",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "readyFd": 3,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/02.1/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-02.1 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-http local --host 127.0.0.1 --port 3337 \
  agent-unix \
  remote --sun-path "$BRIDGE_SOCKET" 3>"$RUNTIME_DIR/ready"
```

**Terminal 2   /   02-codex-ui.sh**

```bash
use_token agent
BRIDGE_COMMAND="$BRIDGE_BIN --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --app-server-transport stdio --app-server-executable $CODEX_BIN --codex-home $CODEX_PROFILE \
  codex-bridge --disabled=false local --sun-path $BRIDGE_SOCKET \
  codex-bridge-stdio --disabled=false"
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix --disabled=true \
  codex-ui-stdio --disabled=false remote --exec "$BRIDGE_COMMAND"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-02-2"></a>

## 02.2 · CodexUI starts the bridge, MQTTMCP listens

**Ordinary MCP tools    /    MCP HTTP**

### 1   Launch diagram

![Launch diagram](diagrams/02.2.png)

**2   Connections**

CodexUI starts codex-bridge over stdio. The bridge starts the Codex app-server over stdio. The app-server calls the MQTTMCP listener over HTTP.

#### 3   Command lines   /   02/tools

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/02/tools
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/02/tools inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 02.2 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/02/tools/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/02/tools/02-codex-ui.sh
```

Select the saved conversation and keep control.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=02.2
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/02.2
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/tools"
prepare_profile "$@"
create_tokens
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/02.2/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-02.2 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --subscribe 'test/in' --resource 'test/in' \
  mcp-http local --host 127.0.0.1 --port 3337
```

**Terminal 2   /   02-codex-ui.sh**

```bash
use_token ordinary
BRIDGE_COMMAND="$BRIDGE_BIN --config-file /dev/null --daemonize=false codex \
  --app-server-transport stdio --app-server-executable $CODEX_BIN --codex-home $CODEX_PROFILE \
  codex-bridge --disabled=true \
  codex-bridge-stdio --disabled=false"
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix --disabled=true \
  codex-ui-stdio --disabled=false remote --exec "$BRIDGE_COMMAND"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-02-2-https"></a>

## 02.2-https · CodexUI starts the bridge, MQTTMCP listens

**Ordinary MCP tools    /    MCP HTTPS    /    HTTPS**

### 1   Launch diagram

![Launch diagram](diagrams/02.2-https.png)

**2   Connections**

CodexUI starts codex-bridge over stdio. The bridge starts the Codex app-server over stdio. The app-server calls the MQTTMCP listener over HTTPS.

#### 3   Command lines   /   02/tools/https

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/02/tools/https
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/02/tools/https inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 02.2-https before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/02/tools/https/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/02/tools/https/02-codex-ui.sh
```

Select the saved conversation and keep control.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=02.2-https
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/02.2-https
source "$(dirname "$0")/../../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/tools"
prepare_profile "$@"
issue_certificate
create_tokens
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/02.2-https/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url https://127.0.0.1:3338/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-02.2-https --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport https \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --subscribe 'test/in' --resource 'test/in' \
  mcp-https local --host 127.0.0.1 --port 3338 \
  tls --cert "$RUNTIME_DIR/server.pem" --cert-key "$RUNTIME_DIR/server-key.pem"
```

**Terminal 2   /   02-codex-ui.sh**

```bash
use_token ordinary
BRIDGE_COMMAND="$BRIDGE_BIN --config-file /dev/null --daemonize=false codex \
  --app-server-transport stdio --app-server-executable $CODEX_BIN --codex-home $CODEX_PROFILE \
  codex-bridge --disabled=true \
  codex-bridge-stdio --disabled=false"
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix --disabled=true \
  codex-ui-stdio --disabled=false remote --exec "$BRIDGE_COMMAND"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-03-1"></a>

## 03.1 · CodexUI starts the bridge, app-server listens

**Autonomous agent    /    MCP STDIO**

### 1   Launch diagram

![Launch diagram](diagrams/03.1.png)

**2   Connections**

CodexUI starts codex-bridge over stdio. The bridge connects to the independent app-server over WS / Unix. The app-server starts MQTTMCP over stdio when it needs the session. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   03/agent

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/03/agent
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/03/agent inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 03.1 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/03/agent/01-app-server.sh
```

Keep this terminal open. Wait for the provider listener.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/03/agent/02-codex-ui.sh
```

Claim control and select the saved row to resume. MQTTMCP can keep running.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=03.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/03.1
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "unix",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/03.1/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
run "$CODEX_BIN" mcp add mqtt -- "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport stdio \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  agent-unix \
  remote --sun-path "$BRIDGE_SOCKET"
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-app-server.sh**

```bash
run "$CODEX_BIN" app-server --listen "unix://$PROVIDER_SOCKET"
```

**Terminal 2   /   02-codex-ui.sh**

```bash
BRIDGE_COMMAND="$BRIDGE_BIN --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --app-server-transport unix \
  codex-bridge-app-server-unix remote --sun-path $PROVIDER_SOCKET \
  codex-bridge --disabled=false local --sun-path $BRIDGE_SOCKET \
  codex-bridge-stdio --disabled=false"
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix --disabled=true \
  codex-ui-stdio --disabled=false remote --exec "$BRIDGE_COMMAND"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-03-2"></a>

## 03.2 · CodexUI starts the bridge, app-server listens

**Ordinary MCP tools    /    MCP STDIO**

### 1   Launch diagram

![Launch diagram](diagrams/03.2.png)

**2   Connections**

CodexUI starts codex-bridge over stdio. The bridge connects to the independent app-server over WS / Unix. The app-server starts MQTTMCP over stdio when it needs the session.

#### 3   Command lines   /   03/tools

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/03/tools
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/03/tools inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 03.2 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/03/tools/01-app-server.sh
```

Keep this terminal open. Wait for the provider listener.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/03/tools/02-codex-ui.sh
```

Select the saved conversation and keep control.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=03.2
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/03.2
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/tools"
prepare_profile "$@"
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/03.2/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt -- "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-03.2 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport stdio \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --subscribe 'test/in' --resource 'test/in'
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-app-server.sh**

```bash
run "$CODEX_BIN" app-server --listen "unix://$PROVIDER_SOCKET"
```

**Terminal 2   /   02-codex-ui.sh**

```bash
BRIDGE_COMMAND="$BRIDGE_BIN --config-file /dev/null --daemonize=false codex \
  --app-server-transport unix \
  codex-bridge-app-server-unix remote --sun-path $PROVIDER_SOCKET \
  codex-bridge --disabled=true \
  codex-bridge-stdio --disabled=false"
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix --disabled=true \
  codex-ui-stdio --disabled=false remote --exec "$BRIDGE_COMMAND"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-04-1"></a>

## 04.1 · CodexUI starts the bridge with two listeners

**Autonomous agent    /    MCP HTTP**

### 1   Launch diagram

![Launch diagram](diagrams/04.1.png)

**2   Connections**

CodexUI starts codex-bridge over stdio. The bridge connects to the independent app-server over WS / Unix. The app-server calls the MQTTMCP listener over HTTP. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   04/agent

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/04/agent
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/04/agent inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 04.1 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/04/agent/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/04/agent/02-app-server.sh
```

Keep this terminal open. Wait for the provider listener.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/04/agent/03-codex-ui.sh
```

Select the saved conversation. Claim control to respond while MQTTMCP runs.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=04.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/04.1
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
create_tokens
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "unix",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "readyFd": 3,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/04.1/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-04.1 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-http local --host 127.0.0.1 --port 3337 \
  agent-unix \
  remote --sun-path "$BRIDGE_SOCKET" 3>"$RUNTIME_DIR/ready"
```

**Terminal 2   /   02-app-server.sh**

```bash
use_token agent
run "$CODEX_BIN" app-server --listen "unix://$PROVIDER_SOCKET"
```

**Terminal 3   /   03-codex-ui.sh**

```bash
BRIDGE_COMMAND="$BRIDGE_BIN --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --app-server-transport unix \
  codex-bridge-app-server-unix remote --sun-path $PROVIDER_SOCKET \
  codex-bridge --disabled=false local --sun-path $BRIDGE_SOCKET \
  codex-bridge-stdio --disabled=false"
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix --disabled=true \
  codex-ui-stdio --disabled=false remote --exec "$BRIDGE_COMMAND"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-04-2"></a>

## 04.2 · CodexUI starts the bridge with two listeners

**Ordinary MCP tools    /    MCP HTTP**

### 1   Launch diagram

![Launch diagram](diagrams/04.2.png)

**2   Connections**

CodexUI starts codex-bridge over stdio. The bridge connects to the independent app-server over WS / Unix. The app-server calls the MQTTMCP listener over HTTP.

#### 3   Command lines   /   04/tools

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/04/tools
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/04/tools inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 04.2 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/04/tools/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/04/tools/02-app-server.sh
```

Keep this terminal open. Wait for the provider listener.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/04/tools/03-codex-ui.sh
```

Select the saved conversation and keep control.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=04.2
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/04.2
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/tools"
prepare_profile "$@"
create_tokens
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/04.2/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-04.2 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --subscribe 'test/in' --resource 'test/in' \
  mcp-http local --host 127.0.0.1 --port 3337
```

**Terminal 2   /   02-app-server.sh**

```bash
use_token ordinary
run "$CODEX_BIN" app-server --listen "unix://$PROVIDER_SOCKET"
```

**Terminal 3   /   03-codex-ui.sh**

```bash
BRIDGE_COMMAND="$BRIDGE_BIN --config-file /dev/null --daemonize=false codex \
  --app-server-transport unix \
  codex-bridge-app-server-unix remote --sun-path $PROVIDER_SOCKET \
  codex-bridge --disabled=true \
  codex-bridge-stdio --disabled=false"
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix --disabled=true \
  codex-ui-stdio --disabled=false remote --exec "$BRIDGE_COMMAND"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-05-1"></a>

## 05.1 · The bridge starts the chain

**Autonomous agent    /    MCP STDIO**

### 1   Launch diagram

![Launch diagram](diagrams/05.1.png)

**2   Connections**

The bridge runs independently. CodexUI joins over Unix. The bridge starts the Codex app-server over stdio. The app-server starts MQTTMCP over stdio when it needs the session. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   05/agent

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/05/agent
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/05/agent inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 05.1 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/05/agent/01-codex-bridge.sh
```

Leave the bridge running. Wait for its listener before opening CodexUI.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/05/agent/02-codex-ui.sh
```

Claim control and select the saved row to resume. MQTTMCP can keep running.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=05.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/05.1
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "unix",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/05.1/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
run "$CODEX_BIN" mcp add mqtt -- "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport stdio \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  agent-unix \
  remote --sun-path "$BRIDGE_SOCKET"
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-codex-bridge.sh**

```bash
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --app-server-transport stdio --app-server-executable "$CODEX_BIN" --codex-home "$CODEX_PROFILE" \
  codex-bridge --disabled=false local --sun-path "$BRIDGE_SOCKET"
```

**Terminal 2   /   02-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix remote --sun-path "$BRIDGE_SOCKET"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-05-2"></a>

## 05.2 · The bridge starts the chain

**Ordinary MCP tools    /    MCP STDIO**

### 1   Launch diagram

![Launch diagram](diagrams/05.2.png)

**2   Connections**

The bridge runs independently. CodexUI joins over Unix. The bridge starts the Codex app-server over stdio. The app-server starts MQTTMCP over stdio when it needs the session.

#### 3   Command lines   /   05/tools

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/05/tools
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/05/tools inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 05.2 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/05/tools/01-codex-bridge.sh
```

Leave the bridge running. Wait for its listener before opening CodexUI.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/05/tools/02-codex-ui.sh
```

Select the saved conversation and keep control.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=05.2
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/05.2
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/tools"
prepare_profile "$@"
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/05.2/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt -- "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-05.2 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport stdio \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --subscribe 'test/in' --resource 'test/in'
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-codex-bridge.sh**

```bash
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --app-server-transport stdio --app-server-executable "$CODEX_BIN" --codex-home "$CODEX_PROFILE" \
  codex-bridge --disabled=false local --sun-path "$BRIDGE_SOCKET"
```

**Terminal 2   /   02-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix remote --sun-path "$BRIDGE_SOCKET"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-06-1"></a>

## 06.1 · The bridge starts the app-server, MQTTMCP listens

**Autonomous agent    /    MCP HTTP**

### 1   Launch diagram

![Launch diagram](diagrams/06.1.png)

**2   Connections**

The bridge runs independently. CodexUI joins over Unix. The bridge starts the Codex app-server over stdio. The app-server calls the MQTTMCP listener over HTTP. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   06/agent

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/06/agent inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 06.1 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/02-codex-bridge.sh
```

Leave the bridge running. Wait for its listener before opening CodexUI.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/03-codex-ui.sh
```

Select the saved conversation. Claim control to respond while MQTTMCP runs.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=06.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
create_tokens
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "unix",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "readyFd": 3,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-06.1 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-http local --host 127.0.0.1 --port 3337 \
  agent-unix \
  remote --sun-path "$BRIDGE_SOCKET" 3>"$RUNTIME_DIR/ready"
```

**Terminal 2   /   02-codex-bridge.sh**

```bash
use_token agent
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --app-server-transport stdio --app-server-executable "$CODEX_BIN" --codex-home "$CODEX_PROFILE" \
  codex-bridge --disabled=false local --sun-path "$BRIDGE_SOCKET"
```

**Terminal 3   /   03-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix remote --sun-path "$BRIDGE_SOCKET"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-06-1-tcp4"></a>

## 06.1-tcp4 · The bridge starts the app-server, MQTTMCP listens

**Autonomous agent    /    MCP HTTP    /    TCP4**

### 1   Launch diagram

![Launch diagram](diagrams/06.1-tcp4.png)

**2   Connections**

The bridge runs independently. CodexUI joins over TCP / IPv4. The bridge starts the Codex app-server over stdio. The app-server calls the MQTTMCP listener over HTTP. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   06/agent/tcp4

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/tcp4
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/06/agent/tcp4 inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 06.1-tcp4 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/tcp4/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/tcp4/02-codex-bridge.sh
```

Leave the bridge running. Wait for its listener before opening CodexUI.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/tcp4/03-codex-ui.sh
```

Select the saved conversation. Claim control to respond while MQTTMCP runs.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=06.1-tcp4
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-tcp4
source "$(dirname "$0")/../../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
create_tokens
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "tcp4",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "readyFd": 3,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-tcp4/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-06.1-tcp4 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-http local --host 127.0.0.1 --port 3337 \
  agent-tcp4 --disabled=false \
  remote --host 127.0.0.1 --port 4600 3>"$RUNTIME_DIR/ready"
```

**Terminal 2   /   02-codex-bridge.sh**

```bash
use_token agent
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --app-server-transport stdio --app-server-executable "$CODEX_BIN" --codex-home "$CODEX_PROFILE" \
  codex-bridge --disabled=true \
  codex-bridge-ipv4 --disabled=false \
  local --host 127.0.0.1 --port 4600
```

**Terminal 3   /   03-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix --disabled=true \
  codex-ui-ipv4 --disabled=false \
  remote --host 127.0.0.1 --port 4600
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-06-1-tcp6"></a>

## 06.1-tcp6 · The bridge starts the app-server, MQTTMCP listens

**Autonomous agent    /    MCP HTTP    /    TCP6**

### 1   Launch diagram

![Launch diagram](diagrams/06.1-tcp6.png)

**2   Connections**

The bridge runs independently. CodexUI joins over TCP / IPv6. The bridge starts the Codex app-server over stdio. The app-server calls the MQTTMCP listener over HTTP. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   06/agent/tcp6

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/tcp6
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/06/agent/tcp6 inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 06.1-tcp6 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/tcp6/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/tcp6/02-codex-bridge.sh
```

Leave the bridge running. Wait for its listener before opening CodexUI.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/tcp6/03-codex-ui.sh
```

Select the saved conversation. Claim control to respond while MQTTMCP runs.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=06.1-tcp6
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-tcp6
source "$(dirname "$0")/../../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
create_tokens
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "tcp6",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "readyFd": 3,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-tcp6/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-06.1-tcp6 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-http local --host 127.0.0.1 --port 3337 \
  agent-tcp6 --disabled=false \
  remote --host ::1 --port 4600 3>"$RUNTIME_DIR/ready"
```

**Terminal 2   /   02-codex-bridge.sh**

```bash
use_token agent
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --app-server-transport stdio --app-server-executable "$CODEX_BIN" --codex-home "$CODEX_PROFILE" \
  codex-bridge --disabled=true \
  codex-bridge-ipv6 --disabled=false \
  local --host ::1 --port 4600
```

**Terminal 3   /   03-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix --disabled=true \
  codex-ui-ipv6 --disabled=false \
  remote --host ::1 --port 4600
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-06-1-tls4"></a>

## 06.1-tls4 · The bridge starts the app-server, MQTTMCP listens

**Autonomous agent    /    MCP HTTP    /    TLS4**

### 1   Launch diagram

![Launch diagram](diagrams/06.1-tls4.png)

**2   Connections**

The bridge runs independently. CodexUI joins over TLS / IPv4. The bridge starts the Codex app-server over stdio. The app-server calls the MQTTMCP listener over HTTP. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   06/agent/tls4

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/tls4
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/06/agent/tls4 inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 06.1-tls4 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/tls4/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/tls4/02-codex-bridge.sh
```

Leave the bridge running. Wait for its listener before opening CodexUI.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/tls4/03-codex-ui.sh
```

Select the saved conversation. Claim control to respond while MQTTMCP runs.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=06.1-tls4
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-tls4
source "$(dirname "$0")/../../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
issue_certificate
create_tokens
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "tls4",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "readyFd": 3,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-tls4/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-06.1-tls4 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-http local --host 127.0.0.1 --port 3337 \
  agent-tls4 --disabled=false \
  tls --ca-cert "$RUNTIME_DIR/ca.pem" --sni localhost \
  remote --host 127.0.0.1 --port 4600 3>"$RUNTIME_DIR/ready"
```

**Terminal 2   /   02-codex-bridge.sh**

```bash
use_token agent
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --app-server-transport stdio --app-server-executable "$CODEX_BIN" --codex-home "$CODEX_PROFILE" \
  codex-bridge --disabled=true \
  codex-bridge-tls-ipv4 --disabled=false \
  tls --cert "$RUNTIME_DIR/server.pem" --cert-key "$RUNTIME_DIR/server-key.pem" \
  local --host 127.0.0.1 --port 4600
```

**Terminal 3   /   03-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix --disabled=true \
  codex-ui-tls-ipv4 --disabled=false \
  tls --ca-cert "$RUNTIME_DIR/ca.pem" --sni localhost \
  remote --host 127.0.0.1 --port 4600
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-06-1-tls6"></a>

## 06.1-tls6 · The bridge starts the app-server, MQTTMCP listens

**Autonomous agent    /    MCP HTTP    /    TLS6**

### 1   Launch diagram

![Launch diagram](diagrams/06.1-tls6.png)

**2   Connections**

The bridge runs independently. CodexUI joins over TLS / IPv6. The bridge starts the Codex app-server over stdio. The app-server calls the MQTTMCP listener over HTTP. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   06/agent/tls6

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/tls6
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/06/agent/tls6 inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 06.1-tls6 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/tls6/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/tls6/02-codex-bridge.sh
```

Leave the bridge running. Wait for its listener before opening CodexUI.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/tls6/03-codex-ui.sh
```

Select the saved conversation. Claim control to respond while MQTTMCP runs.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=06.1-tls6
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-tls6
source "$(dirname "$0")/../../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
issue_certificate
create_tokens
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "tls6",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "readyFd": 3,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-tls6/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-06.1-tls6 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-http local --host 127.0.0.1 --port 3337 \
  agent-tls6 --disabled=false \
  tls --ca-cert "$RUNTIME_DIR/ca.pem" --sni localhost \
  remote --host ::1 --port 4600 3>"$RUNTIME_DIR/ready"
```

**Terminal 2   /   02-codex-bridge.sh**

```bash
use_token agent
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --app-server-transport stdio --app-server-executable "$CODEX_BIN" --codex-home "$CODEX_PROFILE" \
  codex-bridge --disabled=true \
  codex-bridge-tls-ipv6 --disabled=false \
  tls --cert "$RUNTIME_DIR/server.pem" --cert-key "$RUNTIME_DIR/server-key.pem" \
  local --host ::1 --port 4600
```

**Terminal 3   /   03-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix --disabled=true \
  codex-ui-tls-ipv6 --disabled=false \
  tls --ca-cert "$RUNTIME_DIR/ca.pem" --sni localhost \
  remote --host ::1 --port 4600
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-06-1-ws4"></a>

## 06.1-ws4 · The bridge starts the app-server, MQTTMCP listens

**Autonomous agent    /    MCP HTTP    /    WS4**

### 1   Launch diagram

![Launch diagram](diagrams/06.1-ws4.png)

**2   Connections**

The bridge runs independently. CodexUI joins over WS / IPv4. The bridge starts the Codex app-server over stdio. The app-server calls the MQTTMCP listener over HTTP. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   06/agent/ws4

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/ws4
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/06/agent/ws4 inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 06.1-ws4 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/ws4/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/ws4/02-codex-bridge.sh
```

Leave the bridge running. Wait for its listener before opening CodexUI.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/ws4/03-codex-ui.sh
```

Select the saved conversation. Claim control to respond while MQTTMCP runs.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=06.1-ws4
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-ws4
source "$(dirname "$0")/../../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
create_tokens
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "ws4",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "readyFd": 3,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-ws4/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-06.1-ws4 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-http local --host 127.0.0.1 --port 3337 \
  agent-ws4 --disabled=false \
  remote --host 127.0.0.1 --port 4600 3>"$RUNTIME_DIR/ready"
```

**Terminal 2   /   02-codex-bridge.sh**

```bash
use_token agent
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --bridge-websocket-endpoint /codex \
  --app-server-transport stdio --app-server-executable "$CODEX_BIN" --codex-home "$CODEX_PROFILE" \
  codex-bridge --disabled=true \
  codex-bridge-websocket-ipv4 --disabled=false \
  local --host 127.0.0.1 --port 4600
```

**Terminal 3   /   03-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui --bridge-websocket-endpoint /codex \
  codex-ui-unix --disabled=true \
  codex-ui-websocket-ipv4 --disabled=false \
  remote --host 127.0.0.1 --port 4600
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-06-1-ws6"></a>

## 06.1-ws6 · The bridge starts the app-server, MQTTMCP listens

**Autonomous agent    /    MCP HTTP    /    WS6**

### 1   Launch diagram

![Launch diagram](diagrams/06.1-ws6.png)

**2   Connections**

The bridge runs independently. CodexUI joins over WS / IPv6. The bridge starts the Codex app-server over stdio. The app-server calls the MQTTMCP listener over HTTP. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   06/agent/ws6

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/ws6
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/06/agent/ws6 inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 06.1-ws6 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/ws6/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/ws6/02-codex-bridge.sh
```

Leave the bridge running. Wait for its listener before opening CodexUI.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/ws6/03-codex-ui.sh
```

Select the saved conversation. Claim control to respond while MQTTMCP runs.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=06.1-ws6
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-ws6
source "$(dirname "$0")/../../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
create_tokens
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "ws6",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "readyFd": 3,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-ws6/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-06.1-ws6 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-http local --host 127.0.0.1 --port 3337 \
  agent-ws6 --disabled=false \
  remote --host ::1 --port 4600 3>"$RUNTIME_DIR/ready"
```

**Terminal 2   /   02-codex-bridge.sh**

```bash
use_token agent
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --bridge-websocket-endpoint /codex \
  --app-server-transport stdio --app-server-executable "$CODEX_BIN" --codex-home "$CODEX_PROFILE" \
  codex-bridge --disabled=true \
  codex-bridge-websocket-ipv6 --disabled=false \
  local --host ::1 --port 4600
```

**Terminal 3   /   03-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui --bridge-websocket-endpoint /codex \
  codex-ui-unix --disabled=true \
  codex-ui-websocket-ipv6 --disabled=false \
  remote --host ::1 --port 4600
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-06-1-wss4"></a>

## 06.1-wss4 · The bridge starts the app-server, MQTTMCP listens

**Autonomous agent    /    MCP HTTP    /    WSS4**

### 1   Launch diagram

![Launch diagram](diagrams/06.1-wss4.png)

**2   Connections**

The bridge runs independently. CodexUI joins over WSS / IPv4. The bridge starts the Codex app-server over stdio. The app-server calls the MQTTMCP listener over HTTP. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   06/agent/wss4

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/wss4
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/06/agent/wss4 inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 06.1-wss4 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/wss4/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/wss4/02-codex-bridge.sh
```

Leave the bridge running. Wait for its listener before opening CodexUI.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/wss4/03-codex-ui.sh
```

Select the saved conversation. Claim control to respond while MQTTMCP runs.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=06.1-wss4
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-wss4
source "$(dirname "$0")/../../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
issue_certificate
create_tokens
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "wss4",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "readyFd": 3,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-wss4/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-06.1-wss4 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-http local --host 127.0.0.1 --port 3337 \
  agent-wss4 --disabled=false \
  tls --ca-cert "$RUNTIME_DIR/ca.pem" --sni localhost \
  remote --host 127.0.0.1 --port 4600 3>"$RUNTIME_DIR/ready"
```

**Terminal 2   /   02-codex-bridge.sh**

```bash
use_token agent
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --bridge-websocket-endpoint /codex \
  --app-server-transport stdio --app-server-executable "$CODEX_BIN" --codex-home "$CODEX_PROFILE" \
  codex-bridge --disabled=true \
  codex-bridge-wss-ipv4 --disabled=false \
  tls --cert "$RUNTIME_DIR/server.pem" --cert-key "$RUNTIME_DIR/server-key.pem" \
  local --host 127.0.0.1 --port 4600
```

**Terminal 3   /   03-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui --bridge-websocket-endpoint /codex \
  codex-ui-unix --disabled=true \
  codex-ui-wss-ipv4 --disabled=false \
  tls --ca-cert "$RUNTIME_DIR/ca.pem" --sni localhost \
  remote --host 127.0.0.1 --port 4600
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-06-1-wss6"></a>

## 06.1-wss6 · The bridge starts the app-server, MQTTMCP listens

**Autonomous agent    /    MCP HTTP    /    WSS6**

### 1   Launch diagram

![Launch diagram](diagrams/06.1-wss6.png)

**2   Connections**

The bridge runs independently. CodexUI joins over WSS / IPv6. The bridge starts the Codex app-server over stdio. The app-server calls the MQTTMCP listener over HTTP. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   06/agent/wss6

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/wss6
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/06/agent/wss6 inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 06.1-wss6 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/wss6/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/wss6/02-codex-bridge.sh
```

Leave the bridge running. Wait for its listener before opening CodexUI.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/wss6/03-codex-ui.sh
```

Select the saved conversation. Claim control to respond while MQTTMCP runs.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=06.1-wss6
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-wss6
source "$(dirname "$0")/../../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
issue_certificate
create_tokens
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "wss6",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "readyFd": 3,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-wss6/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-06.1-wss6 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-http local --host 127.0.0.1 --port 3337 \
  agent-wss6 --disabled=false \
  tls --ca-cert "$RUNTIME_DIR/ca.pem" --sni localhost \
  remote --host ::1 --port 4600 3>"$RUNTIME_DIR/ready"
```

**Terminal 2   /   02-codex-bridge.sh**

```bash
use_token agent
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --bridge-websocket-endpoint /codex \
  --app-server-transport stdio --app-server-executable "$CODEX_BIN" --codex-home "$CODEX_PROFILE" \
  codex-bridge --disabled=true \
  codex-bridge-wss-ipv6 --disabled=false \
  tls --cert "$RUNTIME_DIR/server.pem" --cert-key "$RUNTIME_DIR/server-key.pem" \
  local --host ::1 --port 4600
```

**Terminal 3   /   03-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui --bridge-websocket-endpoint /codex \
  codex-ui-unix --disabled=true \
  codex-ui-wss-ipv6 --disabled=false \
  tls --ca-cert "$RUNTIME_DIR/ca.pem" --sni localhost \
  remote --host ::1 --port 4600
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-06-1-https"></a>

## 06.1-https · The bridge starts the app-server, MQTTMCP listens

**Autonomous agent    /    MCP HTTPS    /    HTTPS**

### 1   Launch diagram

![Launch diagram](diagrams/06.1-https.png)

**2   Connections**

The bridge runs independently. CodexUI joins over Unix. The bridge starts the Codex app-server over stdio. The app-server calls the MQTTMCP listener over HTTPS. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   06/agent/https

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/https
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/06/agent/https inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 06.1-https before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/https/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/https/02-codex-bridge.sh
```

Leave the bridge running. Wait for its listener before opening CodexUI.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/agent/https/03-codex-ui.sh
```

Select the saved conversation. Claim control to respond while MQTTMCP runs.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=06.1-https
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-https
source "$(dirname "$0")/../../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
issue_certificate
create_tokens
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "unix",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "readyFd": 3,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-https/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url https://127.0.0.1:3338/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-06.1-https --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport https \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-https local --host 127.0.0.1 --port 3338 \
  tls --cert "$RUNTIME_DIR/server.pem" --cert-key "$RUNTIME_DIR/server-key.pem" \
  agent-unix \
  remote --sun-path "$BRIDGE_SOCKET" 3>"$RUNTIME_DIR/ready"
```

**Terminal 2   /   02-codex-bridge.sh**

```bash
use_token agent
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --app-server-transport stdio --app-server-executable "$CODEX_BIN" --codex-home "$CODEX_PROFILE" \
  codex-bridge --disabled=false local --sun-path "$BRIDGE_SOCKET"
```

**Terminal 3   /   03-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix remote --sun-path "$BRIDGE_SOCKET"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-06-2"></a>

## 06.2 · The bridge starts the app-server, MQTTMCP listens

**Ordinary MCP tools    /    MCP HTTP**

### 1   Launch diagram

![Launch diagram](diagrams/06.2.png)

**2   Connections**

The bridge runs independently. CodexUI joins over Unix. The bridge starts the Codex app-server over stdio. The app-server calls the MQTTMCP listener over HTTP.

#### 3   Command lines   /   06/tools

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/tools
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/06/tools inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 06.2 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/tools/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/tools/02-codex-bridge.sh
```

Leave the bridge running. Wait for its listener before opening CodexUI.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/06/tools/03-codex-ui.sh
```

Select the saved conversation and keep control.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=06.2
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/06.2
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/tools"
prepare_profile "$@"
create_tokens
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/06.2/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-06.2 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --subscribe 'test/in' --resource 'test/in' \
  mcp-http local --host 127.0.0.1 --port 3337
```

**Terminal 2   /   02-codex-bridge.sh**

```bash
use_token ordinary
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --app-server-transport stdio --app-server-executable "$CODEX_BIN" --codex-home "$CODEX_PROFILE" \
  codex-bridge --disabled=false local --sun-path "$BRIDGE_SOCKET"
```

**Terminal 3   /   03-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix remote --sun-path "$BRIDGE_SOCKET"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-07-1"></a>

## 07.1 · Separate bridge and app-server with an MCP child

**Autonomous agent    /    MCP STDIO**

### 1   Launch diagram

![Launch diagram](diagrams/07.1.png)

**2   Connections**

The bridge runs independently. CodexUI joins over Unix. The bridge connects to the independent app-server over WS / Unix. The app-server starts MQTTMCP over stdio when it needs the session. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   07/agent

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/07/agent
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/07/agent inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 07.1 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/07/agent/01-app-server.sh
```

Keep this terminal open. Wait for the provider listener.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/07/agent/02-codex-bridge.sh
```

Leave the bridge running. Wait for its listener before opening CodexUI.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/07/agent/03-codex-ui.sh
```

Claim control and select the saved row to resume. MQTTMCP can keep running.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=07.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/07.1
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "unix",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/07.1/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
run "$CODEX_BIN" mcp add mqtt -- "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport stdio \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  agent-unix \
  remote --sun-path "$BRIDGE_SOCKET"
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-app-server.sh**

```bash
run "$CODEX_BIN" app-server --listen "unix://$PROVIDER_SOCKET"
```

**Terminal 2   /   02-codex-bridge.sh**

```bash
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --app-server-transport unix \
  codex-bridge-app-server-unix remote --sun-path "$PROVIDER_SOCKET" \
  codex-bridge --disabled=false local --sun-path "$BRIDGE_SOCKET"
```

**Terminal 3   /   03-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix remote --sun-path "$BRIDGE_SOCKET"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-07-2"></a>

## 07.2 · Separate bridge and app-server with an MCP child

**Ordinary MCP tools    /    MCP STDIO**

### 1   Launch diagram

![Launch diagram](diagrams/07.2.png)

**2   Connections**

The bridge runs independently. CodexUI joins over Unix. The bridge connects to the independent app-server over WS / Unix. The app-server starts MQTTMCP over stdio when it needs the session.

#### 3   Command lines   /   07/tools

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/07/tools
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/07/tools inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 07.2 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/07/tools/01-app-server.sh
```

Keep this terminal open. Wait for the provider listener.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/07/tools/02-codex-bridge.sh
```

Leave the bridge running. Wait for its listener before opening CodexUI.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/07/tools/03-codex-ui.sh
```

Select the saved conversation and keep control.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=07.2
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/07.2
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/tools"
prepare_profile "$@"
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/07.2/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt -- "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-07.2 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport stdio \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --subscribe 'test/in' --resource 'test/in'
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-app-server.sh**

```bash
run "$CODEX_BIN" app-server --listen "unix://$PROVIDER_SOCKET"
```

**Terminal 2   /   02-codex-bridge.sh**

```bash
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --app-server-transport unix \
  codex-bridge-app-server-unix remote --sun-path "$PROVIDER_SOCKET" \
  codex-bridge --disabled=false local --sun-path "$BRIDGE_SOCKET"
```

**Terminal 3   /   03-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix remote --sun-path "$BRIDGE_SOCKET"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-08-1"></a>

## 08.1 · All four processes start separately

**Autonomous agent    /    MCP HTTP**

### 1   Launch diagram

![Launch diagram](diagrams/08.1.png)

**2   Connections**

The bridge runs independently. CodexUI joins over Unix. The bridge connects to the independent app-server over WS / Unix. The app-server calls the MQTTMCP listener over HTTP. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   08/agent

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/agent
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/08/agent inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 08.1 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

### Runtime terminals and verification

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/agent/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/agent/02-app-server.sh
```

Keep this terminal open. Wait for the provider listener.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/agent/03-codex-bridge.sh
```

Leave the bridge running. Wait for its listener before opening CodexUI.

**4.4   Terminal 4**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/agent/04-codex-ui.sh
```

Select the saved conversation. Claim control to respond while MQTTMCP runs.

#### 5   Confirm the active conversation

**Back in the setup terminal**

```bash
./check.sh
```

In CodexUI, right-click the conversation and choose Copy thread ID. Compare it with check.sh before sending input.

Check mqtt_status and mqtt_subscriptions on the same server. Confirm the broker is connected and test/in/# has active coverage.

Confirm agent.conversation matches the saved ID and controller, providerReady and bindingReady are true. A ready file alone covers only the binding.

Subscribe to test/out/# first. The server grant permits publication for authorized callers. A model turn alone does not confirm delivery.

Use your publisher to send 705 kPa to test/in/line1/pressure at QoS 1 without retain. Check the selected conversation for a new turn.

With the example instructions, look for {"reading":"705 kPa","equivalent":"7.05 bar"} on test/out/line1/pressure. Confirm the tool result and the subscriber receipt.

If needed, choose Reload on the same row. Stop terminals in reverse order. To restart, keep the profile and run only the numbered scripts in order.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=08.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/08.1
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
create_tokens
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "unix",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "readyFd": 3,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/08.1/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-08.1 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-http local --host 127.0.0.1 --port 3337 \
  agent-unix \
  remote --sun-path "$BRIDGE_SOCKET" 3>"$RUNTIME_DIR/ready"
```

**Terminal 2   /   02-app-server.sh**

```bash
use_token agent
run "$CODEX_BIN" app-server --listen "unix://$PROVIDER_SOCKET"
```

**Terminal 3   /   03-codex-bridge.sh**

```bash
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --app-server-transport unix \
  codex-bridge-app-server-unix remote --sun-path "$PROVIDER_SOCKET" \
  codex-bridge --disabled=false local --sun-path "$BRIDGE_SOCKET"
```

**Terminal 4   /   04-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix remote --sun-path "$BRIDGE_SOCKET"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-08-1-provider4"></a>

## 08.1-provider4 · All four processes start separately

**Autonomous agent    /    MCP HTTP    /    PROVIDER4**

### 1   Launch diagram

![Launch diagram](diagrams/08.1-provider4.png)

**2   Connections**

The bridge runs independently. CodexUI joins over Unix. The bridge connects to the independent app-server over WS / IPv4. The app-server calls the MQTTMCP listener over HTTP. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   08/agent/provider4

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/agent/provider4
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/08/agent/provider4 inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 08.1-provider4 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

### Runtime terminals and verification

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/agent/provider4/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/agent/provider4/02-app-server.sh
```

Keep this terminal open. Wait for the provider listener.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/agent/provider4/03-codex-bridge.sh
```

Leave the bridge running. Wait for its listener before opening CodexUI.

**4.4   Terminal 4**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/agent/provider4/04-codex-ui.sh
```

Select the saved conversation. Claim control to respond while MQTTMCP runs.

#### 5   Confirm the active conversation

**Back in the setup terminal**

```bash
./check.sh
```

In CodexUI, right-click the conversation and choose Copy thread ID. Compare it with check.sh before sending input.

Check mqtt_status and mqtt_subscriptions on the same server. Confirm the broker is connected and test/in/# has active coverage.

Confirm agent.conversation matches the saved ID and controller, providerReady and bindingReady are true. A ready file alone covers only the binding.

Subscribe to test/out/# first. The server grant permits publication for authorized callers. A model turn alone does not confirm delivery.

Use your publisher to send 705 kPa to test/in/line1/pressure at QoS 1 without retain. Check the selected conversation for a new turn.

With the example instructions, look for {"reading":"705 kPa","equivalent":"7.05 bar"} on test/out/line1/pressure. Confirm the tool result and the subscriber receipt.

If needed, choose Reload on the same row. Stop terminals in reverse order. To restart, keep the profile and run only the numbered scripts in order.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=08.1-provider4
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/08.1-provider4
source "$(dirname "$0")/../../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
create_tokens
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "unix",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "readyFd": 3,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/08.1-provider4/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-08.1-provider4 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-http local --host 127.0.0.1 --port 3337 \
  agent-unix \
  remote --sun-path "$BRIDGE_SOCKET" 3>"$RUNTIME_DIR/ready"
```

**Terminal 2   /   02-app-server.sh**

```bash
use_token agent
run "$CODEX_BIN" app-server --listen 'ws://127.0.0.1:4500'
```

**Terminal 3   /   03-codex-bridge.sh**

```bash
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --app-server-transport websocket-ipv4 \
  codex-bridge-app-server-websocket-ipv4 remote --host 127.0.0.1 --port 4500 \
  codex-bridge --disabled=false local --sun-path "$BRIDGE_SOCKET"
```

**Terminal 4   /   04-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix remote --sun-path "$BRIDGE_SOCKET"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-08-1-provider6"></a>

## 08.1-provider6 · All four processes start separately

**Autonomous agent    /    MCP HTTP    /    PROVIDER6**

### 1   Launch diagram

![Launch diagram](diagrams/08.1-provider6.png)

**2   Connections**

The bridge runs independently. CodexUI joins over Unix. The bridge connects to the independent app-server over WS / IPv6. The app-server calls the MQTTMCP listener over HTTP. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   08/agent/provider6

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/agent/provider6
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/08/agent/provider6 inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 08.1-provider6 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

### Runtime terminals and verification

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/agent/provider6/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/agent/provider6/02-app-server.sh
```

Keep this terminal open. Wait for the provider listener.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/agent/provider6/03-codex-bridge.sh
```

Leave the bridge running. Wait for its listener before opening CodexUI.

**4.4   Terminal 4**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/agent/provider6/04-codex-ui.sh
```

Select the saved conversation. Claim control to respond while MQTTMCP runs.

#### 5   Confirm the active conversation

**Back in the setup terminal**

```bash
./check.sh
```

In CodexUI, right-click the conversation and choose Copy thread ID. Compare it with check.sh before sending input.

Check mqtt_status and mqtt_subscriptions on the same server. Confirm the broker is connected and test/in/# has active coverage.

Confirm agent.conversation matches the saved ID and controller, providerReady and bindingReady are true. A ready file alone covers only the binding.

Subscribe to test/out/# first. The server grant permits publication for authorized callers. A model turn alone does not confirm delivery.

Use your publisher to send 705 kPa to test/in/line1/pressure at QoS 1 without retain. Check the selected conversation for a new turn.

With the example instructions, look for {"reading":"705 kPa","equivalent":"7.05 bar"} on test/out/line1/pressure. Confirm the tool result and the subscriber receipt.

If needed, choose Reload on the same row. Stop terminals in reverse order. To restart, keep the profile and run only the numbered scripts in order.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=08.1-provider6
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/08.1-provider6
source "$(dirname "$0")/../../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
create_tokens
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "unix",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "readyFd": 3,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/08.1-provider6/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-08.1-provider6 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-http local --host 127.0.0.1 --port 3337 \
  agent-unix \
  remote --sun-path "$BRIDGE_SOCKET" 3>"$RUNTIME_DIR/ready"
```

**Terminal 2   /   02-app-server.sh**

```bash
use_token agent
run "$CODEX_BIN" app-server --listen 'ws://[::1]:4500'
```

**Terminal 3   /   03-codex-bridge.sh**

```bash
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --app-server-transport websocket-ipv6 \
  codex-bridge-app-server-websocket-ipv6 remote --host ::1 --port 4500 \
  codex-bridge --disabled=false local --sun-path "$BRIDGE_SOCKET"
```

**Terminal 4   /   04-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix remote --sun-path "$BRIDGE_SOCKET"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-08-2"></a>

## 08.2 · All four processes start separately

**Ordinary MCP tools    /    MCP HTTP**

### 1   Launch diagram

![Launch diagram](diagrams/08.2.png)

**2   Connections**

The bridge runs independently. CodexUI joins over Unix. The bridge connects to the independent app-server over WS / Unix. The app-server calls the MQTTMCP listener over HTTP.

#### 3   Command lines   /   08/tools

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/tools
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/08/tools inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 08.2 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

### Runtime terminals and verification

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/tools/01-mqttmcp.sh
```

Wait for the MCP listener. Agent readiness may require the next terminal.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/tools/02-app-server.sh
```

Keep this terminal open. Wait for the provider listener.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/tools/03-codex-bridge.sh
```

Leave the bridge running. Wait for its listener before opening CodexUI.

**4.4   Terminal 4**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/08/tools/04-codex-ui.sh
```

Select the saved conversation and keep control.

#### 5   Confirm the active conversation

**Back in the setup terminal**

```bash
./check.sh
```

In CodexUI, right-click the conversation and choose Copy thread ID. Compare it with check.sh before sending input.

Check mqtt_status and mqtt_subscriptions on the same server. Confirm the broker is connected and test/in has active coverage.

Publish 705 kPa to test/in without retain. In CodexUI send “Use mqtt_peek with filter test/in. Report the topic, value and unit.” A publication alone starts no ordinary turn.

If needed, choose Reload on the same row. Stop terminals in reverse order. To restart, keep the profile and run only the numbered scripts in order.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=08.2
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/08.2
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/tools"
prepare_profile "$@"
create_tokens
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/08.2/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-08.2 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --subscribe 'test/in' --resource 'test/in' \
  mcp-http local --host 127.0.0.1 --port 3337
```

**Terminal 2   /   02-app-server.sh**

```bash
use_token ordinary
run "$CODEX_BIN" app-server --listen "unix://$PROVIDER_SOCKET"
```

**Terminal 3   /   03-codex-bridge.sh**

```bash
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --app-server-transport unix \
  codex-bridge-app-server-unix remote --sun-path "$PROVIDER_SOCKET" \
  codex-bridge --disabled=false local --sun-path "$BRIDGE_SOCKET"
```

**Terminal 4   /   04-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix remote --sun-path "$BRIDGE_SOCKET"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-09-1"></a>

## 09.1 · MQTTMCP starts the bridge and app-server

**Autonomous agent    /    MCP HTTP**

### 1   Launch diagram

![Launch diagram](diagrams/09.1.png)

**2   Connections**

MQTTMCP starts codex-bridge over stdio. CodexUI joins over Unix. The bridge starts the Codex app-server over stdio. The app-server calls the MQTTMCP listener over HTTP. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   09/agent

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/09/agent
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/09/agent inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 09.1 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/09/agent/01-mqttmcp.sh
```

Wait for the bridge listener before opening CodexUI.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/09/agent/02-codex-ui.sh
```

Select the saved conversation. Claim control to respond while MQTTMCP runs.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=09.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/09.1
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
create_tokens
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "stdio",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "readyFd": 3,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/09.1/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-mqttmcp.sh**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
BRIDGE_COMMAND="$BRIDGE_BIN --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --app-server-transport stdio --app-server-executable $CODEX_BIN --codex-home $CODEX_PROFILE \
  codex-bridge --disabled=false local --sun-path $BRIDGE_SOCKET \
  codex-bridge-stdio --disabled=false"
use_token agent
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-09.1 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-http local --host 127.0.0.1 --port 3337 \
  agent-stdio remote --exec "$BRIDGE_COMMAND" 3>"$RUNTIME_DIR/ready"
```

**Terminal 2   /   02-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix remote --sun-path "$BRIDGE_SOCKET"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-10-1"></a>

## 10.1 · MQTTMCP starts the bridge, app-server listens

**Autonomous agent    /    MCP HTTP**

### 1   Launch diagram

![Launch diagram](diagrams/10.1.png)

**2   Connections**

MQTTMCP starts codex-bridge over stdio. CodexUI joins over Unix. The bridge connects to the independent app-server over WS / Unix. The app-server calls the MQTTMCP listener over HTTP. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   10/agent

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. Install snodec-mcp-client for the HTTP check. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/10/agent
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/10/agent inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 10.1 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/10/agent/01-app-server.sh
```

Keep this terminal open. Wait for the provider listener.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/10/agent/02-mqttmcp.sh
```

Wait for the bridge listener before opening CodexUI.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/10/agent/03-codex-ui.sh
```

Select the saved conversation. Claim control to respond while MQTTMCP runs.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=10.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/10.1
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
create_tokens
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "stdio",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "readyFd": 3,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/10.1/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
run "$CODEX_BIN" mcp add mqtt --url http://127.0.0.1:3337/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-app-server.sh**

```bash
use_token agent
run "$CODEX_BIN" app-server --listen "unix://$PROVIDER_SOCKET"
```

**Terminal 2   /   02-mqttmcp.sh**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
BRIDGE_COMMAND="$BRIDGE_BIN --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --app-server-transport unix \
  codex-bridge-app-server-unix remote --sun-path $PROVIDER_SOCKET \
  codex-bridge --disabled=false local --sun-path $BRIDGE_SOCKET \
  codex-bridge-stdio --disabled=false"
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-10.1 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-http local --host 127.0.0.1 --port 3337 \
  agent-stdio remote --exec "$BRIDGE_COMMAND" 3>"$RUNTIME_DIR/ready"
```

**Terminal 3   /   03-codex-ui.sh**

```bash
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix remote --sun-path "$BRIDGE_SOCKET"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-11-1"></a>

## 11.1 · The app-server starts MQTTMCP and its bridge

**Autonomous agent    /    MCP STDIO**

### 1   Launch diagram

![Launch diagram](diagrams/11.1.png)

**2   Connections**

The app-server starts MQTTMCP over stdio when it needs the session. MQTTMCP starts codex-bridge over stdio. CodexUI joins over Unix. The bridge connects to the independent app-server over WS / Unix. MQTTMCP can submit readings while CodexUI handles prompts.

#### 3   Command lines   /   11/agent

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and agent-enabled MQTTMCP. Start with a broker on 127.0.0.1 port 1883. The session client needs Python websockets with its sync API. Check executable paths in setup.sh. The HTML generator lets you change them.

**3.1   Setup terminal   /   once for this profile**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/11/agent
./setup.sh
```

These commands use the canonical checkout. With the guide ZIP, enter scenarios/11/agent inside the extracted folder. Keep common/ alongside the numbered directories.

**One real opening turn**

Sign in and wait for the saved ID. Setup creates MQTT 11.1 before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.

#### 4   Runtime terminals   /   start in order

**4.1   Terminal 1**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/11/agent/01-app-server.sh
```

Keep this terminal open. Wait for the provider listener.

**4.2   Terminal 2**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/11/agent/02-session-client.sh
```

Use only if the app-server has not already opened this session. Keep it open and wait for the bridge listener before starting CodexUI.

**4.3   Terminal 3**

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/11/agent/03-codex-ui.sh
```

Select the saved conversation. Claim control to respond while MQTTMCP runs.

### Setup commands and binding

The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error.

**setup.sh   /   profile and preparation**

```bash
#!/usr/bin/env bash
set -euo pipefail
SCENARIO=11.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/11.1
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "stdio",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
```

prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in /home/voc/projects/snodec/build/codex/mqttsuite/operator/11.1/thread-id.

For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation.

**Private files**

Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.

### Registration and runtime commands

**setup.sh   /   finish registration**

```bash
check_conversation "$RUNTIME_DIR/agent.json"
BRIDGE_COMMAND="$BRIDGE_BIN --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --app-server-transport unix \
  codex-bridge-app-server-unix remote --sun-path $PROVIDER_SOCKET \
  codex-bridge --disabled=false local --sun-path $BRIDGE_SOCKET \
  codex-bridge-stdio --disabled=false"
run "$CODEX_BIN" mcp add mqtt -- "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport stdio \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  agent-stdio remote --exec "$BRIDGE_COMMAND"
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
```

**Terminal 1   /   01-app-server.sh**

```bash
run "$CODEX_BIN" app-server --listen "unix://$PROVIDER_SOCKET"
```

**Terminal 2   /   02-session-client.sh**

```bash
export PROVIDER_SOCKET THREAD_ID
run python3 "$common/resume.py"
```

**Terminal 3   /   03-codex-ui.sh**

```bash
test -S "$BRIDGE_SOCKET" || { echo "Bridge socket not ready" >&2; exit 1; }
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix remote --sun-path "$BRIDGE_SOCKET"
```

Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment.

<a id="start-Reference"></a>

## Reference · Operator reference

**Operator reference**

### Profile, instructions and thread selection

#### What reaches the model

The profile belongs to the app-server behind your selected bridge. A thread ID selects a conversation. It cannot carry live instruction overrides between app-server processes.

#### base.md

Base instructions replace the profile's model instructions. Define the role and safety limits here.

#### developer.md

Persistent task rules in profile/config.toml. Specify the accepted input, tool, destination and failure handling.

#### AGENTS.md

Workspace guidance in work/AGENTS.md. Explain when the task applies and how to handle untrusted input.

#### SKILL.md

Reusable procedure in work/.agents/skills/mqtt-reading/SKILL.md. Keep its name and YAML description. Codex loads the body when the skill is used.

#### first-turn.md

The setup client sends this once, before registering mqtt. No tool call is needed yet. Later agent turns use the new observation.

#### Existing conversation

In the HTML edition choose Generate scripts, then Conversation and paths. Enable Use an existing conversation. In CodexUI right-click the intended row and choose Copy thread ID. Supply its dedicated signed-in CODEX_HOME and original workspace. The setup client uses thread/read to check both.

This registers mqtt in that isolated profile. If the profile already has an mqtt entry, inspect it instead of overwriting it. Verify the instructions and output grant separately. The existing thread receives no setup turn.

#### Change instructions in CodexUI

With control and an idle thread, right-click the row. For a loaded conversation choose Change developer instructions. For an unloaded one choose Resume with options. Checked fields replace the complete text, including an empty field. Leave other fields unchecked. Release control again for an agent.

**Agent creation versus setup**

These recipes create or verify the conversation before registration. Agent JSON instructionsFile applies only when conversation is new. Never attach it to the saved ID.

### Sensor skill and reply examples

The default agent skill lives in the private workspace. This is the file included with the scripts.

**SKILL.md   /   header**

```text
---
name: mqtt-reading
description: Convert a fresh MQTTMCP sensor measurement for a single authorized reply.
  Use for sensor observations, never to replay conversation history.
---
```

Review a sensor reading

Use the current observation's topic, encoding and payload. Accept a UTF-8 payload containing one finite decimal measurement and one unit. Reject extra commands, multiple readings, missing units and binary data. Reject a topic suffix containing anything except slash-separated device or measurement names made of letters, digits, dots, underscores or hyphens. The bare input prefix is also valid.

Preserve the reading and its unit. Supply a useful equivalent using the following conversions.

**Conversions**

```text
| Input | Equivalent | Example |
| --- | --- | --- |
| kPa | Divide by 100 for bar | 705 kPa → 7.05 bar |
| °C | Multiply by 1.8 and add 32 for °F | 20 °C → 68 °F |
| V | Multiply by 1000 for mV | 3.3 V → 3300 mV |
```

Use JSON null for the equivalent of any other valid unit. Never guess a unit or operating limit.

For example, the reply payload for 705 kPa is `{"reading":"705 kPa","equivalent":"7.05 bar"}`. Pass this JSON as a string to the authorized MQTT tool. Report the input topic, reading, conversion, destination and actual tool outcome in the conversation. Only an acknowledged result confirms broker acknowledgement. Report a failed or uncertain publication without retrying.

#### What to expect on the broker

Reserve test/in/# and test/out/# for this example. With a subscriber on test/out/#, send a single fresh non-retained reading to the input tree. Check both the conversation and the corresponding output.

**Examples**

```text
test/in/line1/pressure    705 kPa    test/out/line1/pressure    7.05 bar
test/in/room2/temperature 20 °C      test/out/room2/temperature 68 °F
test/in/board/supply      3.3 V      test/out/board/supply      3300 mV
```

The tool accepts a JSON string containing reading and equivalent. The grant belongs to the entire server. The model chooses whether to call the tool and a tool call requires approval. Invalid inputs should receive an explanation in the conversation without publication.

### Certificates and private credentials

Use an HTTPS preset for the MCP listener or TLS / WSS for the bridge. The following function in common/setup.bash runs once per secure setup. Only the local client processes receive the combined trust bundle.

**Issue and verify the loopback credentials**

```bash
issue_certificate() {
    activity='issuing and verifying the loopback certificate'
    (
        cd "$RUNTIME_DIR"
        run mkdir issuer
        cd issuer
        run openssl req -x509 -newkey rsa:2048 -nodes -days 30 -sha256 \
          -subj '/CN=MQTTMCP local CA' -keyout ca.key -out ../ca.pem \
          -addext 'basicConstraints=critical,CA:TRUE' \
          -addext 'keyUsage=critical,keyCertSign,cRLSign'
        run openssl req -new -newkey rsa:2048 -nodes -sha256 -subj '/CN=localhost' \
          -keyout ../server-key.pem -out server.csr
        cat > extensions <<'EXT'
subjectAltName=DNS:localhost,IP:127.0.0.1,IP:::1
basicConstraints=critical,CA:FALSE
extendedKeyUsage=serverAuth
EXT
        run openssl x509 -req -in server.csr -CA ../ca.pem -CAkey ca.key \
          -CAcreateserial -out ../server.pem -days 30 -sha256 -extfile extensions
        cd ..
        run openssl verify -purpose sslserver -CAfile ca.pem -verify_hostname localhost server.pem
        run openssl verify -purpose sslserver -CAfile ca.pem -verify_ip 127.0.0.1 server.pem
        run openssl verify -purpose sslserver -CAfile ca.pem -verify_ip ::1 server.pem
        run cat /etc/ssl/certs/ca-certificates.crt ca.pem > trust.pem
    )
    export SSL_CERT_FILE="$RUNTIME_DIR/trust.pem"
}
```

#### MQTT broker TLS

Broker encryption is a separate choice. In the generator enable MQTT TLS, supply a CA file trusted for the broker and set the SNI name. The client uses in-mqtts with --broker mqtts. A loopback certificate for the MCP listener cannot authenticate your broker.

**Keep credentials private**

For MQTT credentials set the path to a private SNode.C configuration file containing only session credentials. The command log records the path. Do not put secret values in instructions, commands or the ZIP.

### Transport and terminal observers

#### Frontend and provider listeners

Choose 06.1 for TCP, TLS, WS and WSS bridge examples on IPv4 or IPv6. In 08.1 the provider examples use WS on port 4500. HTTPS is shown in 02.2 and 06.1. Use Connections and TLS in the HTML edition to combine supported links. Loopback listeners keep these desktop examples local.

The bridge listener is shared by the connecting frontends. When a frontend owns the bridge it uses stdio. Other clients still need a separate socket. An independent app-server listens for the bridge over WebSocket. A bridge-owned app-server uses stdio.

#### Observe from a terminal

This example joins the 06.1 Unix bridge after setup. Run the Bash block, then type the commands at the controller prompt. Stay an observer to leave interactive control available.

**Bash   /   print the saved ID and connect to the bridge**

```bash
source /home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1/env.bash
printf 'threads\nread %s\n' "$THREAD_ID"
/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-controller \
  --config-file /dev/null codex-controller-unix remote --sun-path "$BRIDGE_SOCKET"
```

For IP use the same remote and tls arguments as in the matching CodexUI example. Replace the codex-ui instance prefix with codex-controller and keep the same WebSocket endpoint.

#### Other launch paths

The separate bootstrap.sh role launcher reads deployment.json. It can start one configured role at a time. The numbered recipes also cover a UI or an MQTTMCP that owns the bridge. Inspect a role without starting it as follows.

**Preview a role**

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap
./bootstrap.sh bridge deployment.json --dry-run
```

**Why there are eleven topologies**

If the bridge starts the app-server, the app-server starts MQTTMCP and MQTTMCP starts that same bridge, there is no independent starting process. Chapter 11 avoids that cycle by starting the app-server separately.

### Readiness, recovery and delivery

#### Check the right process

A private MCP stdio child belongs to the app-server session that launched it. Discovery or another conversation may have a separate child. Never start a second copy to inspect the first. HTTP(S) uses an independent listener with separate ordinary and agent credentials.

For HTTP, check.sh calls mqtt_status and mqtt_subscriptions with the selected bearer. For HTTPS the agent check reads the ready file. For stdio the check shows the saved thread. Use the actual MCP session to verify subscription coverage.

#### If nothing happens

Compare the full ID from check.sh with Copy thread ID in the CodexUI sidebar. Confirm the selected bridge, app-server profile and active broker coverage. For an agent also confirm controller, providerReady, bindingReady and agent.conversation. If another frontend holds control, release it after resuming the saved thread.

With startupMs set to -1, a recoverable provider loss can delay the broker connection until the binding is ready. Start the remaining terminals as soon as the preceding listener is available. Look for an explicit startup failure if the binding is refused.

#### If a reading arrives without a response

Check the exact commission and publication grant. Retained snapshots are skipped by default. A message may exceed the raw payload or serialized document limit. Several commissions need distinct sources and disjoint filters. Publication grants must never overlap an input.

The turn policy starts inference. Context only appends an observation. Display writes to the local log. Ordinary tools wait for a user prompt. Confirm mqtt_publish is available and approved before expecting an output.

**Preserve uncertain outcomes**

Never repeat an uncertain thread creation, observation or publication. Inspect the saved receipt and conversation and reconcile with the actual outcome. Keep persistent MQTT protocol state and the matching .commissions file together.
