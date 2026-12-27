<a id="banner"></a>

<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../media/nav/banner-guides-compact.svg"><img src="../media/nav/banner-guides.svg" alt="MQTTSuite — Guides" width="100%"></picture></p>
<p><a href="README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../media/nav/up-guides-dark.svg"><img src="../media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/account-dark.svg"><img align="right" src="../media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/organization-dark.svg"><img align="right" src="../media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/repository-dark.svg"><img align="right" src="../media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# Configure and deploy MQTTSuite

The example clients connect through loopback, with disposable IDs and small topic filters. Broker listeners retain their defaults unless explicitly bound or disabled; a loopback client address does not make every listener private. A deployment also needs explicit network access, credentials, state ownership and recovery policy.

## Configuration

Each application exposes SNode.C’s configuration system. Application-wide sections, connection instances and protocol sections have different scopes:

```text
mqttbroker broker --help
mqttbridge bridge --help
mqttcli in-mqtt --help=expanded
snodec-control --target "$(command -v mqttbroker)" --ui
```

The terminal UI requires Curses support. Append `-w` to a working command to save persistent settings to the default configuration file and exit. Run the application without arguments as the same user to load those settings. `--write-config file.conf` saves to a chosen file; `--config-file file.conf` loads that file. These files use INI-style dotted option names:

```ini
in-mqtt.disabled=false
in-mqtt.remote.host="127.0.0.1"
in-mqtt.remote.port=18883
```

These keys describe a client connection. Use the application's `-w` output when preparing a persistent configuration. Do not mistake saving for starting a service. Store credentials in permission-restricted files rather than command-line arguments; configuration dumps can reveal those credentials too.

## Broker and management listeners

MQTTBroker enables its compiled listeners by default. Bind the listeners you use deliberately and disable the others. The [first publish/subscribe example](../../README.md#publish-your-first-message) shows a first-run command; other compiled listeners remain enabled with their defaults.

To inspect the Web UI locally, start without a saved configuration and with ports **18883** and **18080** free:

```text
mqttbroker \
    in-mqtt \
        local --port 18883 \
    in-http \
        local --port 18080
```

Open `http://127.0.0.1:18080/`. The packaged/installed web assets must be available at the application’s HTML root. Keep administrative surfaces private or place them behind deliberately configured access controls; do not assume the demonstration setup provides an authenticated public management service.

MQTTBroker's `in-http` and `in-https` instances serve both MQTT-over-WebSocket and the client-inspection UI. Exposing one also exposes the other unless you add explicit access policy in front of it.

The dashboard reads server-sent events from `/api/mqtt/events` (also available at `/sse`). Both the initial snapshot and live `retained-message-set` events include the original payload length in bytes as `size`. The broker sends valid UTF-8 in full in `message`, even beyond 65,535 bytes, with embedded zero bytes escaped in JSON. An empty retained publication produces `retained-message-deleted`. Non-retained publications do not update this display.

For invalid UTF-8 the event contains `"message": "[binary payload]"` and `"messageBinary": true`. The inspector uses this flag to show `BINARY` and the original byte count. It hides the placeholder and omits the copy action. A literal UTF-8 message containing `[binary payload]` remains visible and copyable as `TEXT`, even at the same byte count. Subscribe to the MQTT topic to read the original bytes.

Client events use the same rule for `willMessage` and `willMessageBinary`. The `password` field contains `********` when `passwordFlag` is set and an empty string otherwise. These display values also apply to event logs. Subscribers and the session store receive the original message bytes.

MQTTIntegrator starts its own mapping-admin API on `in-http` (default port 8085) and `in-https` (8086). Its current built-in Basic-auth credentials are **`admin` / `admin`**; the application passes those defaults directly to its router, without a dedicated CLI credential option. The API can deploy mappings and write the active mapping file. Disable both instances when not needed, as in the [integrator example](mapping.md#use-a-separate-integrator). If you enable the API, bind it to loopback and place any remote access behind separately enforced authentication and TLS; do not expose the default credentials to an untrusted network.

MQTTBridge starts `admin-legacy` on **8081** and `admin-tls` on **8082** by default. Its router serves `/config` and allows bridge-definition changes, without built-in authentication middleware. With a valid `bridge.json`, disable both with `mqttbridge bridge --definition bridge.json admin-legacy --disabled admin-tls --disabled` when unused. To use management deliberately, configure their `local --host` and ports, keep them private, and put remote access behind an external authenticated TLS boundary. TLS on `admin-tls` encrypts the connection; it does not add a user login.

[MQTTMCP](../../mqttmcp/docs/reference/tools.md#https-and-remote-deployment) shares one ordinary inbox across sessions in a process. Use a separate process for each independent consumer. Keep stdio private to its launching host. Protect remote access with HTTPS and a dedicated token file, and grant only the needed filters.

MQTTBroker records CONNECT username/password fields but does not validate them or enforce topic ACLs. Restrict broker access through network controls or an authenticated gateway.

For MQTT over WebSockets, use a client advertising the **`mqtt`** subprotocol. TLS/WSS requires certificates, private keys and peer-trust settings. Do not ship the repository’s demo certificates as production identity material.

## Management APIs: inspect, stage, deploy

These interfaces change live configuration. Restrict access as described above and keep a backup of the active mapping or topology before editing.

### MQTTIntegrator mapping API

Routes are rooted at the selected `in-http`/`in-https` listener, not at `/api`. Every route uses the application's built-in Basic-auth middleware (`admin` / `admin`); there is no dedicated CLI credential replacement. JSON writes require `Content-Type: application/json`. Its browser UI is `/ui`.

| Method and path | Effect |
| --- | --- |
| `GET /schema`, `GET /config` | Fetch mapping schema or the active in-memory mapping |
| `POST /config/validate` | Validate a supplied complete JSON document; invalid schema yields 422 |
| `POST /config` | Replace the on-disk draft with a complete JSON object, without deployment |
| `PATCH /config` | Apply a JSON Patch to the **active** mapping and save it as a draft; successive PATCH calls do not compose over a previous draft |
| `GET /config/validateDraft` | Validate the saved draft; absent draft yields 404 |
| `POST /config/deploy` | Promote the draft, load/persist it and update/reconnect subscriptions as needed |
| `GET /config/history` | List recorded versions (`id`, `comment`, `date`) |
| `POST /config/rollback` | Supply `{"version_id":"ID_FROM_HISTORY"}` to restore/load/persist that version and update subscriptions |

For a loopback listener, read the active mapping with `curl --user admin http://127.0.0.1:8085/config` (curl prompts for the password). Adjust the port if needed. Validate a candidate, stage it with POST, validate the saved draft, then deploy it. Check the HTTP status and returned `deploy-ack`/reload information, inspect `GET /config`, and publish a representative message to verify the mapping. After a failed deployment or rollback, inspect the active mapping and saved file before retrying.

Draft and active revision checks reject stale client edits.

### MQTTBridge topology API

The administration listener serves `/config` as the browser editor. `GET /api/bridge/config` reads the topology; `PATCH /api/bridge/config` applies a JSON Patch, persists the definition and may reconnect bridges. `/api/bridge/sse` streams updates. This is a different API from the integrator's draft/deploy workflow; it has no built-in authentication and no corresponding draft/history/rollback routes. Back up the definition before editing, handle 409 while restarting, and verify connections/topic paths after the change. Disabling `admin-legacy` and `admin-tls` does not prevent encrypted broker connections.

## Configure TLS

Use an installed TLS-enabled component and a PEM certificate chain/private key appropriate to the listener's identity. The native SNode.C `tls` section accepts `--cert`, `--cert-key`, `--ca-cert` and `--ca-cert-dir`; inspect the selected instance before configuring it:

```text
mqttbroker in-mqtts --help=expanded
mqttcli in-mqtts tls --help
```

For example, after replacing the certificate paths with your own files:

```text
mqttbroker in-mqtts local --host 127.0.0.1 --port 18884 \
  tls --cert /path/to/server-chain.pem --cert-key /path/to/server-key.pem
mqttcli in-mqtts --disabled=false remote --host 127.0.0.1 --port 18884 \
  tls --ca-cert /path/to/trusted-ca.pem \
  sub --topic 'demo/#'
```

These commands configure the chosen endpoints, not all other broker listeners. Disable unused compiled instances and inspect the effective configuration before deployment. Restrict key-file permissions, configure peer verification/trust as required by your application, and test the actual DNS/IP identity and rejected-peer cases. Do not enable `--ca-cert-accept-unknown` as a production workaround, and never use the repository's demonstration certificates as identity material. TLS trust is separate from MQTT user authorization.

## Persistent data

- **MQTT sessions.** Configure session persistence where needed; clean-session behavior is a separate choice.
- **Broker session store.** Set `broker --mqtt-session-store <file>` and give the service account write access. Session state is saved on clean shutdown, not continuously. The store is removed after it is successfully opened at startup; back it up before starting the broker if you need to retain a recovery copy.
- **Mapping definitions and administration data.** Give each process its own mapping file and administration storage. Administration data is stored in `$TMPDIR/mqttsuite/admin/<application>`; use separate `TMPDIR` directories for separate instances. JSON files are overwritten directly, so keep backups for recovery after interrupted writes.
- **Bridge topology.** Use unique client IDs, narrow subscriptions, explicit prefixes and loop prevention.
- **MariaDB.** Provision users/schema, migrations, capacity, retention and backups separately.
- **MQTTStore writes.** See [storage behavior](storage.md#storage-behavior) for raw-message and projection persistence.

## Service supervision

Under systemd or a container supervisor, run the process in the foreground with an explicit configuration path and a dedicated account. Do not combine daemon mode with a supervisor expecting a foreground process. DEB/RPM packages currently do not ship systemd units; create a unit for the application and configuration you intend to run. OpenWrt packages include procd scripts for MQTTBroker, MQTTBridge and MQTTIntegrator.

On OpenWrt, after configuring `/etc/snode.c/mqttbroker.conf`, the packaged init script can be used:

```text
/etc/init.d/mqttbroker enable
/etc/init.d/mqttbroker start
```

Confirm the intended listeners and logs before opening firewall access. See [Packages](https://github.com/SNodeC/Packages#banner) for platform-specific setup and updates.

## Before an upgrade

- Keep framework libraries, application libraries, executables and WebSocket plugins ABI-compatible.
- Back up configurations, mapping/bridge definitions, session data and databases.
- Verify reconnect behavior with the actual brokers and network conditions.
- Set appropriate connection/write-queue limits and logging levels. Trace-level payload logging is for diagnosis, not a mandatory operating mode.
- Re-run a representative publish → map/bridge/store path after upgrading. MQTT QoS does not replace application-level verification of the final effect.

## Troubleshoot the first connection

- **Port in use:** check the broker's listener log and effective `--show-config`; select an unused port and update every client/topology reference together. Do not stop an unrelated service to make a demo work.
- **No received message:** confirm the selected transport is enabled, wait for subscriber/bridge/integrator connection before publishing, and compare the topic filter with the output topic. The README gives exact expected topics for each walkthrough.
- **Unexpected mapped output:** do not run the same mapping in broker and integrator unless duplication is intended; verify input/output namespaces cannot feed back into a rule.
- **Cannot load a shared library or plugin:** use binaries, libraries and WebSocket modules from a compatible installation; check custom-prefix runtime lookup and build components.
- **Database/projection failure:** distinguish MQTT delivery, raw persistence and typed insert failures. Follow [the storage walkthrough](storage.md#banner) and [MQTTStore troubleshooting](../mqttstore-user-guide.md#7-troubleshooting) for schema, permissions and socket settings.
