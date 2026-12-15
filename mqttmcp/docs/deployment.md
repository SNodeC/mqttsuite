# Who starts the Codex bridge?

The `bridge.transport` field in the [deployment description](../bootstrap/deployment.schema.json) determines how a frontend reaches the bridge and who owns the process. The transport between the bridge and the app-server is a separate choice.

| Deployment | Bridge lifetime | Observation handling |
|---|---|---|
| [Listening bridge](../bootstrap/deployment.json) | Its launcher or service manager starts and stops it. CodexUI can connect and disconnect. | A separate `codex-bridge-client` can acquire control and run the configured observation policy. |
| [Private stdio bridge](../bootstrap/deployment.codexui.json) | CodexUI starts the bridge and owns the pipes and child process. | There is no listener for a separate controller. Use this profile for interactive work. |

The private stdio profile describes the agreed ownership model. The bootstrap script recognizes it. The qualified CodexUI and bridge binaries still require a listener. The command-line proposal below is for their subsequent implementation.

## Select a role

Run `./bootstrap.sh ROLE [deployment.json] [options]` from `mqttmcp/bootstrap/`. Use the same role names as in the deployment description. The five choices are `mqttbroker`, `mqttmcp`, `app-server`, `bridge` and `controller`. Omit the filename to use the script's adjacent `deployment.json`.

The default deployment has three independently started roles. Preview their commands with the same broker port override on the listener and its client.

```bash
./bootstrap.sh mqttbroker --mqttbroker-port 18883 --dry-run
./bootstrap.sh bridge --mqttbroker-port 18883 --dry-run
./bootstrap.sh controller --dry-run
```

In this deployment the bridge starts the app-server, which starts MQTTMCP. Start either child separately only when its configured transport provides a listener. Use `./bootstrap.sh --help` for the endpoint options.

## Endpoint defaults

You can omit `transport`, `family` and `security` in the [default deployment](../bootstrap/deployment.json). The launcher applies command-line overrides first and fills in missing values from the schema. Each client uses the settings of the listener it contacts.

| Endpoint | Default | Other choices |
|---|---|---|
| MQTTBroker | TCP with TLS on `127.0.0.1:8883` | `legacy` selects plain MQTT on port 1883. |
| MQTTMCP | stdio | `http` selects HTTPS on port 3338. Adding `"security": "legacy"` selects HTTP on port 3337. |
| Codex app-server | stdio | Unix socket or `ws` on port 4500. The app-server has no WSS listener, so WS requires explicit `"security": "legacy"`. |
| Codex bridge | TCP with TLS on `127.0.0.1:4600` | WebSocket, Unix socket, Bluetooth RFCOMM or the planned private stdio connection. TCP, WebSocket and RFCOMM default to TLS. |

IP endpoints default to `ipv4`. The bridge and app-server also support `ipv6`, with `::1` as the default host. Both IP connections of this MQTTMCP build use IPv4. An explicit host or port takes precedence over a derived default. Omit IP and security fields on stdio and Unix sockets.

Use the same overrides on both sides of a connection. For example, these commands preview a bridge and controller using WSS over IPv6.

```bash
./bootstrap.sh bridge --bridge-transport ws --bridge-family ipv6 --dry-run
./bootstrap.sh controller --bridge-transport ws --bridge-family ipv6 --dry-run
```

## Local test certificates

For a loopback test, choose a new directory outside the checkout. Its parent must already exist. The first command below creates a separate seven-day self-signed certificate and private key for each TLS listener using [OpenSSL req](https://docs.openssl.org/3.6/man1/openssl-req/). The remaining commands preview how the default deployment uses them.

```bash
tls_dir="${XDG_RUNTIME_DIR:?}/mqttmcp-test-tls"
./bootstrap.sh certificates --tls-dir "$tls_dir"
./bootstrap.sh mqttbroker --tls-dir "$tls_dir" --dry-run
./bootstrap.sh bridge --tls-dir "$tls_dir" --dry-run
./bootstrap.sh controller --tls-dir "$tls_dir" --dry-run
```

Use the same deployment file and overrides for certificate creation and startup. The launcher refuses to overwrite an existing directory. It restricts the directory and keys to the current user. Only the server command receives the path to its private key. Ordinary startup never generates keys or installs certificates. The controller still needs its own observation configuration.

For remote endpoints, configure certificates and trust in the applications' native configuration files and omit `--tls-dir`. When MQTTMCP serves HTTPS, configure the Codex client's trust separately, even for a loopback test. The app-server also needs `MCP_BEARER_TOKEN` to match the MQTTMCP token configuration.

## Private graphical session

Codex Manager retains the profile and passes the launch instructions to CodexUI. It starts neither a second bridge nor a separate readiness client on the private pipes. CodexUI establishes readiness over its own connection and shuts down its child when the session ends.

In the graphical example, three independent stdio relationships happen to form a single process tree.

```text
CodexUI
└── codex-bridge
    └── codex app-server
        └── mqttmcp
```

The broker runs separately. If the app-server uses WebSocket instead, the bridge connects to the existing app-server. Closing CodexUI then stops its bridge and leaves that independent app-server running. The same ownership rule applies to MQTTMCP over HTTP or HTTPS.

Omit `controller` and all listener settings from a private bridge deployment. The following check runs from `mqttmcp/bootstrap/` and starts no processes from the deployment.

```bash
./bootstrap.sh bridge deployment.codexui.json --dry-run
```

The script reports CodexUI ownership. An independent bridge start, a controller start or a bridge host or port override is rejected. For unattended reception or explicit controller handover, select a listening bridge instead. Process ownership alone grants no observation authority.

## Proposed CodexUI command line

Codex Manager translates the selected bridge endpoint into a named SNode.C client instance. CodexUI already requires exactly one enabled outgoing instance. Its default is `codex-ui-unix`. The examples use `--config-file /dev/null` to isolate the command from saved settings.

### Connect to a listening bridge

The existing instances use the `remote` section for the address and the `tls` section for trust settings. The WebSocket path belongs to the `codex-ui` application subcommand. Closing the frontend leaves the listening bridge running.

```bash
codex-ui --config-file /dev/null \
  codex-ui-unix remote --sun-path /run/user/1000/codex-bridge.sock

codex-ui --config-file /dev/null \
  codex-ui-unix --disabled=true \
  codex-ui-tls-ipv4 --disabled=false \
    tls --ca-cert "$tls_dir/bridge.crt" --sni localhost \
    remote --host 127.0.0.1 --port 4600

codex-ui --config-file /dev/null \
  codex-ui --bridge-websocket-endpoint /codex \
  codex-ui-unix --disabled=true \
  codex-ui-wss-ipv6 --disabled=false \
    tls --ca-cert-dir-use-default=true --sni bridge.example.org \
    remote --host bridge.example.org --port 4600
```

For plain TCP use `codex-ui-ipv4` or `codex-ui-ipv6`. Plain WebSocket uses `codex-ui-websocket-ipv4` or `codex-ui-websocket-ipv6`. Bluetooth builds provide `codex-ui-rfcomm` and `codex-ui-rfcomm-tls` with `remote --host ADDRESS --channel NUMBER`. Select only transports available in the build.

### Launch a private bridge over stdio

The proposed `codex-ui-stdio` client and `codex-bridge-stdio` server use the existing SNode.C stdio transports. Both new instances should be disabled by default. The following command illustrates the proposed integration and requires updated binaries.

```bash
codex-ui --config-file /dev/null \
  codex-ui-unix --disabled=true \
  codex-ui-stdio --disabled=false \
    remote --exec 'codex-bridge --config-file /dev/null --daemonize=false codex-bridge --disabled=true codex-bridge-stdio --disabled=false'
```

The inner `codex-bridge --disabled=true` disables the bridge's default Unix listener. The bridge's connection to its app-server remains independently configurable through `codex --app-server-transport`. A managed deployment can supply a native bridge configuration file in the child command.

Manager passes the complete child command as one `--exec` value using SNode.C's CLI11 quoting rules. The stdio client executes the program directly and owns its lifetime. Reserve the child's stdin and stdout for the frontend protocol and send diagnostics to stderr. Report an invalid selection, missing program or launch failure without falling back to another transport. Configuration inspection must never start a child.
