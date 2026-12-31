<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../media/nav/banner-guides-compact.svg"><img src="../media/nav/banner-guides.svg" alt="MQTTSuite — Guides" width="100%"></picture></p>
<p><a href="README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../media/nav/up-guides-dark.svg"><img src="../media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/account-dark.svg"><img align="right" src="../media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/organization-dark.svg"><img align="right" src="../media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/repository-dark.svg"><img align="right" src="../media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# Configure and deploy MQTTSuite

The example clients connect through loopback, with disposable IDs and small topic filters. Broker listeners retain their defaults unless explicitly bound or disabled; a loopback client address does not make every listener private. A deployment also needs explicit network access, credentials, state ownership and recovery policy.

## Where did the message stop?

Use evidence from the last attempt. Do not send an uncertain command again to diagnose the connection.

| Last event you saw | Check next |
| --- | --- |
| No connection or no subscription grant | [Check the listener and logs](#troubleshoot-the-first-connection), then the client ID, exact filter and access rights. A refusal is different from silence. |
| Publisher received PUBACK | Look for the same topic and payload in an independent reader that already had a grant. Acknowledgement alone says nothing about another client. |
| Raw input reached the site, mapped output is missing | Compare the input topic and JSON types with the [translation test](../../mqttintegrator/docs/quickstart.md#3-exercise-both-sides). |
| Site reader received a message, office reader did not | Check both bridge grants and the [destination prefix](../../mqttbridge/docs/quickstart.md#2-export-a-measurement) on the office broker. |
| Reader received data, database query is empty | Check the Store grant, [raw archive and projection](../../mqttstore/docs/quickstart.md) in order. With a raw row, inspect conversion and insert errors. |
| Agent turn ended, command is missing | Check the [tool result](../../mqttmcp/docs/reference/tools.md#publication-status), topic permissions and receiver log. Preserve packet IDs for uncertain outcomes. |

## Configuration

Run the exercises from the top of the MQTTSuite checkout. Keep private files in a directory called `mqtt-work` beside it. Use `umask 077` before creating the directory. If you already have one, check that only your account can access it. Each exercise uses its own subdirectory. A client with `--config-file ""` starts without reading saved options. The quotes pass an empty filename to the program.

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

## Inspect a command before running it

Start with the command below, inserting `--command-line=standard` immediately after `mqttcli`. Place inspection at application scope. A request inside `pub` can leave out the adjacent remote endpoint. A pipe to `cat` gives uncolored stdout. Keep stderr separate. The framework prints a legend followed by the command. Here the nonpersistent `--config-file ""` has been restored to prevent loading a saved user configuration.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        socket \
            --reconnect=false \
        session \
            --qos 0 \
        pub \
            --topic demo/hello \
            --message 'Hello from MQTTSuite!'
```

| Mode | Question to ask |
| --- | --- |
| `--command-line=standard` | Which configured and required values and instance selections should I run? |
| `--command-line=active` | Which defaults also apply on active instances? |
| `--command-line=complete` | What other sections and disabled instances exist in this build? |
| `--command-line=required` | Which values and instance selections do I have to supply? |

Compare `mqttbridge --config-file "" --command-line=required` before and after adding `bridge --definition mqttbridge/docs/examples/bridge.json` from the repository root. The first attempt exits with status 1 and reports an unresolved definition. The configured inspection exits with status 2. Only the second describes a configured topology. Never paste the legend, unresolved `<REQUIRED>` or automatic `<OMIT>` markers into a shell. Inspection can return 2 for both success and errors. Check diagnostics, preserve quoting and continuations, restore one-shot options and repeat inspection on the reconstructed arguments. Then verify delivery. A valid command cannot prove the peer is listening.

Try `mqttcli --config-file "" --command-line=active in-mqtt --disabled=false remote --host 127.0.0.1`. Look for the default port 1883 and compare it with `mqttcli --config-file "" --command-line=complete`. The latter also shows inactive connections. Use `--show-config` to inspect native settings and `--help=expanded` for allowed values. Treat these outputs like the original credentials.

Use the same publication for all four inspections. In a private Bash terminal, keep the full command above and change just the mode, even when the printed command looks shorter. With the reference build inspect these landmarks.

| Mode | What to find in this example |
| --- | --- |
| Standard | `in-mqtt`, the configured port 18883, the quoted message and the explicit QoS 0 |
| Active | In addition, defaults including `--log-level 4` and `--log-format text` |
| Complete | Also `in-mqtts` with `--disabled=true` and optional fields such as `--client-id <OMIT>` |
| Required | Only the changed instance selection and the remote host. This view alone loses the port and payload |

The required view, after the explanatory lines, reads as follows when invoked by name.

```text
mqttcli \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1
```

Keep the original publication command. Copy the standard output below the legend to a private file, restore `--config-file ""` directly beneath the program name with the same continuation style and check it with `bash -n`. Insert `--command-line=standard` again to check that the argument list reproduces the same command. Remove inspection only when the independent reader is waiting.

For multiple publication grants, repeat `--allow-publish` once per filter as in the [manual greenhouse launch](../../mqttmcp/docs/user-guide.md). The native inspection can list several values after one option. Pasting that list as a single occurrence produces unexpected arguments. Check that the reloaded settings contain all five topics. Leave inspection output containing private paths, identity or tokens out of reports.

## Save and reload a reader

A service should start with the same broker, client ID and filter after a reboot. From the repository root, create a private file and inspect it before running anything. This exercise uses the [first exchange](../../README.md#first-success) broker. Stop its reader first. Use an ordinary interactive Bash shell so the configuration writer’s inspection status does not end the shell.

```bash
umask 077
mkdir -p ../mqtt-work
profile_dir=$(mktemp -d "$PWD/../mqtt-work/reader.XXXXXXXX")
mqttcli \
    --config-file "" \
    --write-config "$profile_dir/reader.conf" \
    --log-level 4 \
    --log-format json \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        session \
            --client-id site-reader \
            --qos 1 \
        sub \
            --topic 'demo/#'
```

The writer can exit with status 2. Require an actual file and check diagnostics. The next steps are read-only inspections. Running them in the same shell preserves `profile_dir`.

```bash
test -s "$profile_dir/reader.conf"
grep -vE '^(#|$)' "$profile_dir/reader.conf"
mqttcli --config-file "$profile_dir/reader.conf" --command-line=standard
mqttcli --config-file "$profile_dir/reader.conf" --command-line=active
```

Compare the saved active lines with the following.

```ini
log-format="json"
in-mqtt.disabled=false
in-mqtt.remote.host="127.0.0.1"
in-mqtt.remote.port=18883
in-mqtt.session.client-id="site-reader"
in-mqtt.session.qos=1
in-mqtt.sub.topic="demo/#"
```

The file captures the changed settings. Level 4 is the default, so the saved profile can leave it implicit. Active inspection shows the effective value. Neither the command that wrote the file nor the choice of input file becomes a startup setting. Keep the explicit path in the service command. Run the following reader and repeat the first publication in a different terminal.

```bash
mqttcli --config-file "$profile_dir/reader.conf"
```

Expect a broker connection, a subscription and a delivery on `demo/hello`. Stop with Ctrl+C. A saved transport setting can point to the wrong host even if parsing succeeds. Compare the effective address with the actual listener before changing anything else.

## Read the logs

Text output suits an interactive terminal. JSON output lets a supervisor separate the source, connection and event. A framework connection can succeed while the application still waits for a protocol acknowledgement. In the example above, identify the `in-mqtt` instance and follow its connection through MQTT startup. Look for an application entry from `mqttsuite.cli` with the subscription result. If no entry appears, check the selected log destination and minimum level before assuming the client is idle.

| Setting | Use |
| --- | --- |
| `--log-format text` or `json` | Human-readable terminal output or structured events |
| `--log-console stderr` | Keep stdout available for protocol traffic, particularly MCP stdio |
| `--log-level` | 0 off, 1 critical, 2 error, 3 warning, 4 information, 5 debug, 6 trace |
| `--log-instance-level=in-mqtt=5` | Increase detail for one instance during a short diagnostic run |
| `--log-component-level=mqttsuite.cli=5` | Select a named component visible in the structured log |
| `--log-file` | Choose a writable filename for file logging. Check the process mode and `--enforce-log-file` when the file is absent |

MQTTBroker can log message bytes at the default information level. SNode.C records them when matching subscriptions and again when delivering to a session. Add `--log-component-level=iot.mqtt.broker=3,iot.mqtt.session=3` at application scope to limit both components to warnings and more serious events. Test with a synthetic reading and an independent subscriber. Check that the reading arrives and inspect the broker log for fragments of its payload. Byte dumps split long messages across lines.

Use synthetic traffic for debug and trace. At debug level the MQTT WebSocket adapter can dump incoming frames, including a client's CONNECT credentials at the broker and message bytes at a subscriber. Add `--log-component-level=iot.mqtt.websocket=3` on each receiving process to limit that component as well. Trace can expose raw protocol bytes even with all three limits in place. Limit diagnostic capture to the affected component and time window. Treat payloads, broker addresses and paths as sensitive. Rotate files under the service account and verify that new events continue to reach the intended destination.

## Transport and access boundaries

The compiled instance list is authoritative. `in-` and `in6-` identify IPv4 and IPv6, `un-` a local Unix socket. A client selects `remote` and may specify a local bind. A listener selects `local`. Use a protected parent directory for a Unix socket and verify both account permissions and path length. When moving a service from loopback to a LAN, inventory every enabled family. Binding an IPv4 client to loopback says nothing about an IPv6 listener.

Native MQTT uses a byte stream. TLS adds a protected connection. WebSocket requires an HTTP upgrade with subprotocol `mqtt` and compatible plugins on both ends. WSS adds TLS to that handshake. Independent MQTT, HTTP and MCP endpoints have their own security settings. A supplied username, a certificate and a topic permission solve different problems. Verify peer identity, authenticate the caller and limit the operations it may perform.

The IP dashboard and administration listeners default to loopback. Before changing the address for a WebSocket device, remember that the same broker listener serves the dashboard. Its event stream is available at `/api/mqtt/events` and `/sse`. POST operations can subscribe or unsubscribe a client, disconnect it or release a retained value. Restrict both the read and write paths. See the [broker routes](../../mqttbroker/docs/reference/README.md).

| Boundary | Before opening it |
| --- | --- |
| [Broker](../../mqttbroker/README.md#security) | CONNECT fields do not enforce authentication or per-topic access. Keep the combined dashboard and WebSocket listener private |
| [Mapping editor](../../mqttintegrator/docs/reference/README.md#management-api) | Built-in Basic authentication uses fixed defaults. Disable unused listeners and independently protect writes |
| [Bridge editor](../../mqttbridge/docs/reference/README.md#management-api) | Mutable topology has no built-in authentication. Isolate both administration ports |
| [MCP](../../mqttmcp/docs/reference/tools.md#https-and-remote-deployment) | Protect tokens and separate independent inbox consumers |
| [Database](../../mqttstore/README.md#security) | Restrict grants, transport access and recovery copies |

## Configure TLS

Mara wants to protect the connection to her greenhouse broker. She also wants to check who issued its certificate and which names it covers. In this exercise you create a private certificate authority (CA), sign a certificate for `localhost` and exchange a message over TLS on `127.0.0.1:18884`. Start with a certificate on the broker. Then [require client certificates with mutual TLS](#check-mutual-tls-with-two-certificate-authorities). MQTT topic permissions are a separate decision.

Use Bash, OpenSSL 3, MQTTBroker and MQTTCLI with TLS support. Use three terminals on the same machine. Check that loopback port 18884 is free and start in the MQTTSuite repository root. Stop if a preparation command fails.

### Create a private test CA

In **terminal 1**, make a fresh directory outside the checkout. Save the printed path for the other terminals. The [private broker profile](../../mqttbroker/docs/examples/private.conf) disables the other listeners. Keep a copy to configure below.

```bash
umask 077
mkdir -p ../mqtt-work
tls_dir=$(mktemp -d "$PWD/../mqtt-work/tls.XXXXXXXX") &&
    cp mqttbroker/docs/examples/private.conf "$tls_dir/private.conf" &&
    cd "$tls_dir" &&
    pwd
```

Generate a signing key and a self-signed CA certificate valid for 30 days. The [certificate extensions](https://docs.openssl.org/3.5/man5/x509v3_config/) allow this CA to sign server certificates directly. A path length of zero excludes intermediate CAs.

```bash
openssl req -x509 -newkey rsa:3072 -noenc -sha256 -days 30 \
    -subj '/CN=MQTTSuite local test CA' \
    -addext 'basicConstraints=critical,CA:TRUE,pathlen:0' \
    -addext 'keyUsage=critical,keyCertSign,cRLSign' \
    -keyout ca.key -out ca.pem
```

The client trusts `ca.pem` for this exercise. Keep `ca.key` private. Anyone holding it can sign another certificate the client will trust. The keys in this lab are unencrypted so the commands run unattended. The private directory and `umask 077` restrict access to your account. Never install this CA in the system trust store.

### Issue the broker certificate

Still in **terminal 1**, generate the broker’s own key and certificate signing request. Put both the DNS name and the IPv4 address in the subject alternative names (SANs) of the signed certificate. A client checking a literal address needs an IP entry. For a network deployment supply the actual names and addresses clients use to reach the broker.

```bash
openssl req -new -newkey rsa:3072 -noenc -sha256 \
    -subj '/CN=localhost' -keyout server.key -out server.csr

cat > server.ext <<'EOF'
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=DNS:localhost,IP:127.0.0.1
EOF

openssl x509 -req -in server.csr -CA ca.pem -CAkey ca.key \
    -CAcreateserial -days 7 -sha256 -extfile server.ext -out server.pem

openssl x509 -in server.pem -noout -issuer -dates -ext subjectAltName
openssl verify -CAfile ca.pem -purpose sslserver \
    -verify_hostname localhost server.pem
openssl verify -CAfile ca.pem -purpose sslserver \
    -verify_ip 127.0.0.1 server.pem
```

Look for `DNS:localhost` and `IP Address:127.0.0.1`. Both checks must print `server.pem: OK`. If either fails, check the clock, the issuing CA and the SANs in the signed certificate. Changing `server.ext` takes effect when you sign a new certificate.

| Where | Files needed |
| --- | --- |
| Signing authority | Protect `ca.key` and retain the serial file `ca.srl` for further issuance. Keep signing material off deployed brokers and clients. |
| Broker | `server.pem` and its matching `server.key`. Limit private key access to the service account. |
| Client | Obtain `ca.pem` through a trusted channel. No private key is needed for this server-only exercise. |

For a managed service, use your deployment’s CA. If it issues through intermediates, supply the broker certificate first followed by the intermediate certificates in the broker’s PEM chain file. Configure the client with the trusted root.

### Start the TLS listener

In **terminal 1**, replace the profile’s TLS disable setting and explicitly disable the clear listener. Preserve all remaining entries. The file paths below are relative to the broker’s working directory. Use absolute paths under a service supervisor.

```bash
sed '/^in-mqtts\.disabled=/d' private.conf > secure.conf
cat >> secure.conf <<'EOF'
in-mqtt.disabled=true
in-mqtts.disabled=false
in-mqtts.local.host="127.0.0.1"
in-mqtts.local.port=18884
in-mqtts.tls.cert="server.pem"
in-mqtts.tls.cert-key="server.key"
EOF
mqttbroker --config-file secure.conf
```

Wait for `listener started` on `in-mqtts`. If you see `Address already in use` after a restart, check for another listener or sockets in `TIME_WAIT` with `ss -tan 'sport = :18884'`. Let the port become available before testing. For certificate errors, check the working directory, key permissions and certificate/key pairing. Inspect `mqttbroker in-mqtts tls --help` and `mqttcli in-mqtts tls --help` for the TLS settings on each side.

### Check the live server and failure cases

In **terminal 2**, change to the directory printed by terminal 1. Check the certificate the running broker actually presents. The [OpenSSL client](https://docs.openssl.org/3.5/man1/openssl-s_client/) sends `localhost` as Server Name Indication (SNI) and independently verifies that name against the certificate. The verification error flag makes a failed check terminate the handshake.

```bash
openssl s_client -connect 127.0.0.1:18884 -servername localhost \
    -verify_hostname localhost -verify_return_error -CAfile ca.pem < <(:)
```

Require a successful command exit and look for `Verification: OK` or `Verify return code: 0 (ok)`. A TLS alert can abort a handshake even when the output includes `Verification: OK`. The probe closes without sending an MQTT CONNECT. A broker log reporting that disconnect is expected.

Run the next two probes separately. **Both must fail.** First omit the test CA and disable default trust sources for this one command. Expect an issuer verification error.

```bash
openssl s_client -connect 127.0.0.1:18884 -servername localhost \
    -verify_hostname localhost -verify_return_error \
    -no-CAfile -no-CApath -no-CAstore < <(:)
```

Restore trust and change only the expected name. Expect a hostname mismatch. A connection refusal would mean the probe never reached certificate verification.

```bash
openssl s_client -connect 127.0.0.1:18884 -servername localhost \
    -verify_hostname wrong.invalid -verify_return_error -CAfile ca.pem < <(:)
```

### Choose the server name independently

A single address can serve several virtual hosts. For example, Mara can connect to the loopback address and request a virtual host called `greenhouse.example` without creating a DNS record for it. Three choices determine what happens during the handshake.

| Choice | MQTTCLI | OpenSSL client |
| --- | --- | --- |
| Where to connect | `remote --host 127.0.0.1 --port 18884` | `-connect 127.0.0.1:18884` |
| Which name to send to the broker | `tls --sni greenhouse.example` | `-servername greenhouse.example` |
| Which issuer to trust | `tls --ca-cert ca.pem` | `-CAfile ca.pem` |

You can choose the SNI name independently of the connection address and the certificate names. The broker uses SNI to select a certificate. In this example it serves its default certificate for an unrecognised name. A broker configured with `--force-sni=true` rejects an unrecognised name sent by the client.

In **terminal 2**, change the requested virtual host while keeping the expected certificate name `localhost`.

```bash
openssl s_client -connect 127.0.0.1:18884 -servername greenhouse.example \
    -verify_hostname localhost -verify_return_error -CAfile ca.pem < <(:)
```

Expect a warning about the unknown SNI name in terminal 1 and successful verification in terminal 2. OpenSSL checks the default certificate against `localhost`. To establish the identity of `greenhouse.example` itself, the certificate would need to cover that name and the client would need to verify it.

MQTTCLI validates the chain with `--ca-cert`. Its `--sni` option sends the chosen name without checking it against the certificate. An OpenSSL probe checks only its own connection. If your deployment requires hostname verification, use a client or trusted TLS endpoint that enforces the expected identity on each connection. Keep unknown issuers disabled.

### Exchange a message

In **terminal 2**, start the subscriber.

```bash
mqttcli \
    --config-file "" \
    in-mqtts \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18884 \
        tls \
            --ca-cert ca.pem \
            --sni localhost \
        sub \
            --topic 'demo/#'
```

Wait for `r: 0` after the subscription to `demo/#`. This grants QoS 0. In **terminal 3**, change to the same directory and publish a marker.

```bash
mqttcli \
    --config-file "" \
    in-mqtts \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18884 \
        socket \
            --reconnect=false \
        tls \
            --ca-cert ca.pem \
            --sni localhost \
        pub \
            --topic demo/tls \
            --message 'Hello over TLS'
```

Expect `Hello over TLS` on `demo/tls` in terminal 2. If the handshake succeeds but the message is missing, check the subscription grant, port and topic before replacing certificates. Verify topic authorization separately at the [access boundary](#transport-and-access-boundaries). Stop the subscriber and broker with Ctrl+C. Keep the private directory for the mTLS exercise below. If you stop here, discard the directory and its keys.

### Check mutual TLS with two certificate authorities

Mara wants only clients with greenhouse credentials to reach her MQTT listener. With mutual TLS (mTLS), the broker also requests a certificate from each client. Each peer proves possession of its own private key and checks the other peer’s certificate chain. SNode.C supplies both sides of this exchange.

Continue in the private directory from [the TLS exercise](#configure-tls). Stop the subscriber and broker, keep the files and check that loopback port 18885 is free. The negative tests use GNU `timeout` from coreutils. Start with `secure.conf`, `server.pem`, `server.key`, `ca.pem`, `ca.key` and `ca.srl`. You will use the existing CA for the broker and a second CA for clients. Separate issuers let you test each direction independently.

| Peer | Presents | Checks the other peer against |
| --- | --- | --- |
| MQTTBroker | `server.pem` with `server.key` | `client-ca.pem` |
| MQTTCLI observer | `observer.pem` with `observer.key` | `ca.pem` |
| MQTTCLI sensor | `sensor.pem` with `sensor.key` | `ca.pem` |

The `ca-cert` setting always names the authority trusted to issue the **peer’s** certificate. Keep both CA private keys with the issuer. Each deployed client needs only its own certificate and private key plus the public broker CA certificate. Keep each private key readable only by its owner.

#### Issue separate client credentials

In **terminal 1**, generate the second CA. Use the same private directory for this local exercise so the signing commands can find both authorities.

```bash
umask 077
openssl req -x509 -newkey rsa:3072 -noenc -sha256 -days 30 \
    -subj '/CN=Greenhouse client CA' \
    -addext 'basicConstraints=critical,CA:TRUE,pathlen:0' \
    -addext 'keyUsage=critical,keyCertSign,cRLSign' \
    -keyout client-ca.key -out client-ca.pem
```

Issue a certificate for each role. The [extended key usage](https://docs.openssl.org/3.5/man5/x509v3_config/#extended-key-usage) is `clientAuth`. The two clients have separate keys so one credential can be replaced without copying the other client’s key.

```bash
cat > client.ext <<'EOF'
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
extendedKeyUsage=clientAuth
EOF

for client in observer sensor; do
    openssl req -new -newkey rsa:3072 -noenc -sha256 \
        -subj "/CN=greenhouse-$client" \
        -keyout "$client.key" -out "$client.csr" &&
    openssl x509 -req -in "$client.csr" -CA client-ca.pem -CAkey client-ca.key \
        -CAcreateserial -days 7 -sha256 -extfile client.ext \
        -out "$client.pem" &&
    openssl verify -CAfile client-ca.pem -purpose sslclient "$client.pem"
done
```

Require both `observer.pem: OK` and `sensor.pem: OK`. These checks establish that the certificates are suitable for TLS client authentication under the client CA.

Prepare one deliberate mismatch before starting the broker. Sign the **same sensor request** with the broker CA. This keeps the subject, public key and client purpose constant. The issuer changes. This test certificate is for the private exercise only.

```bash
openssl x509 -req -in sensor.csr -CA ca.pem -CAkey ca.key \
    -CAserial ca.srl -days 7 -sha256 -extfile client.ext \
    -out other-issuer.pem
openssl verify -CAfile ca.pem -purpose sslclient other-issuer.pem
```

Expect `other-issuer.pem: OK` under `ca.pem`. Cross-check the trust decisions offline with the following commands. Run each separately and expect an issuer error in all three cases.

```bash
openssl verify -CAfile client-ca.pem -purpose sslserver server.pem
openssl verify -CAfile ca.pem -purpose sslclient sensor.pem
openssl verify -CAfile client-ca.pem -purpose sslclient other-issuer.pem
```

If one succeeds, check the CA files and the issuer of the leaf with `openssl x509 -in sensor.pem -noout -subject -issuer`, substituting the certificate under test. Resolve unexpected trust before starting the listener.

#### Require a client certificate on the broker

In **terminal 1**, make a separate configuration on port 18885. The broker keeps its server certificate. Setting `in-mqtts.tls.ca-cert` to the client CA makes SNode.C require and verify the peer certificate on this listener. Leave `ca-cert-accept-unknown` disabled.

```bash
sed 's/^in-mqtts\.local\.port=18884$/in-mqtts.local.port=18885/' \
    secure.conf > mutual.conf
printf '%s\n' 'in-mqtts.tls.ca-cert="client-ca.pem"' >> mutual.conf
mqttbroker --config-file mutual.conf
```

Wait for `listener started` on `in-mqtts`. A connection to port 18884 would test the server-only profile. Use 18885 for every check below.

#### Test both directions of trust

In **terminal 2**, use the sensor credentials and the trusted broker CA together.

```bash
openssl s_client -brief -connect 127.0.0.1:18885 -servername localhost \
    -verify_hostname localhost -verify_return_error -CAfile ca.pem \
    -cert sensor.pem -key sensor.key < <(:)
```

Expect a successful exit, `Verification: OK` and a verified peer name of `localhost`. This is a TLS probe. The MQTT exchange below confirms that the broker also admitted the client.

Run these three negative checks separately. Keep the listener and SNI name unchanged. Watch terminal 1 as well as terminal 2. With TLS 1.3 the client can report successful verification of the **server** before the server’s rejection of the **client** arrives. [OpenSSL’s `-ign_eof`](https://docs.openssl.org/3.5/man1/openssl-s_client/#note-on-non-interactive-use) keeps the probe reading for that alert. A timeout (exit 124) or connection refusal is inconclusive.

**1. Omit the client certificate.** The client still trusts the broker. The broker must reject the connection because the peer supplied no certificate.

```bash
timeout 5s openssl s_client -brief -ign_eof \
    -connect 127.0.0.1:18885 -servername localhost \
    -verify_hostname localhost -verify_return_error -CAfile ca.pem < <(:)
```

Look for `certificate required` on the client or `peer did not return a certificate` on the broker.

**2. Present a client certificate from the wrong CA.** Use the alternate certificate with the same sensor key. Continue to verify the broker against `ca.pem`.

```bash
timeout 5s openssl s_client -brief -ign_eof \
    -connect 127.0.0.1:18885 -servername localhost \
    -verify_hostname localhost -verify_return_error -CAfile ca.pem \
    -cert other-issuer.pem -key sensor.key < <(:)
```

Expect an `unknown ca` alert at the client and a certificate verification failure at the broker. The sensor’s certificate passes verification under its issuer, but that issuer is outside the broker’s client trust configuration.

**3. Give the client the wrong broker CA.** Restore the correct sensor certificate. Change only the client’s trust file relative to the successful probe.

```bash
openssl s_client -brief -connect 127.0.0.1:18885 -servername localhost \
    -verify_hostname localhost -verify_return_error -CAfile client-ca.pem \
    -cert sensor.pem -key sensor.key < <(:)
```

Expect `unable to get local issuer certificate` on the client. This time the client rejects the broker. An `unknown ca` alert in the broker log comes from its peer. The side reporting the local verification failure tells you which trust file to inspect.

#### Confirm MQTT delivery with both certificates

In **terminal 2**, start the observer. Disabling retry and reconnect keeps a failed check to one attempt. The MQTT client ID labels the session independently of the certificate subject.

```bash
mqttcli \
    --config-file "" \
    in-mqtts \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18885 \
        socket \
            --retry=false \
            --reconnect=false \
        tls \
            --cert observer.pem \
            --cert-key observer.key \
            --ca-cert ca.pem \
            --sni localhost \
        session \
            --client-id greenhouse-observer \
        sub \
            --topic demo/mtls
```

Wait for the subscription grant `r: 0`. In **terminal 3**, use the sensor’s credentials to send a marker.

```bash
mqttcli \
    --config-file "" \
    in-mqtts \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18885 \
        socket \
            --retry=false \
            --reconnect=false \
        tls \
            --cert sensor.pem \
            --cert-key sensor.key \
            --ca-cert ca.pem \
            --sni localhost \
        session \
            --client-id greenhouse-sensor \
        pub \
            --topic demo/mtls \
            --message 'Greenhouse sensor online'
```

Look for `Greenhouse sensor online` on `demo/mtls` in terminal 2 and both client IDs in the broker log. Check delivery even when the publisher exits successfully. With retries off, expect a failed handshake to end the pending publish with a nonzero status. Check the subscriber separately.

To repeat the issuer checks with MQTTCLI, run the publisher with `--cert other-issuer.pem` and its matching `--cert-key sensor.key`. Then restore `--cert sensor.pem` and change only `--ca-cert` to `client-ca.pem`. Neither attempt should deliver another marker. Compare the direction of each alert with the OpenSSL checks.

The broker verifies client certificates at connection time. It does not bind the certificate subject to an MQTT client ID or grant topic permissions. Review [broker access controls](../../mqttbroker/README.md#security) separately. Stop the observer and broker with Ctrl+C and discard the private test directory, including both CA keys.

## Persistent data

- **MQTT sessions.** Configure session persistence where needed; clean-session behavior is a separate choice.
- **Broker session store.** Set `broker --mqtt-session-store <file>` and give the service account write access. Session state is saved on clean shutdown, not continuously. The store is removed after it is successfully opened at startup; back it up before starting the broker if you need to retain a recovery copy.
- **Mapping definitions and administration data.** Give each process its own mapping file and administration storage. Administration data is stored in `$TMPDIR/mqttsuite/admin/<application>`; use separate `TMPDIR` directories for separate instances. Active file-backed mappings and bridge definitions use checked replacement. The parent directory must permit a temporary file and rename. Preserve an independent backup and test a cold restart. A saved editor draft and a live broker subscription are separate outcomes.
- **Bridge topology.** Use unique client IDs, narrow subscriptions, explicit prefixes and loop prevention.
- **MariaDB.** Provision users/schema, migrations, capacity, retention and backups separately.
- **MQTTStore writes.** See [storage behavior](../../mqttstore/docs/reference/temperature.md#storage-behavior) for raw-message and projection persistence.

## Service supervision

Under systemd or a container supervisor, run the process in the foreground with an explicit configuration path and a dedicated account. Do not combine daemon mode with a supervisor expecting a foreground process. For a native service, supply a systemd unit for the application and configuration you intend to run. OpenWrt packages include procd scripts for MQTTBroker, MQTTBridge and MQTTIntegrator.

On OpenWrt, open the system configuration directory (`etc`), configure `snode.c/mqttbroker.conf` and run the packaged init script from that directory.

```text
./init.d/mqttbroker enable
./init.d/mqttbroker start
```

Confirm the intended listeners and logs before opening firewall access. See [Packages](packages.md#banner) for platform-specific setup and updates.

### A supervised broker

Install the [loopback configuration](../../mqttbroker/docs/examples/private.conf) as `mqttsuite/broker.conf` under the system configuration directory with read access for a dedicated `mqttlab` account. Check that `mqttbroker` is installed in systemd’s executable search path. The unit uses systemd’s `%S`, `%t` and `%E` for the state, runtime and configuration directories. In a systemd unit named `mqttlab.service` use the following service and install sections.

```ini
[Service]
User=mqttlab
StateDirectory=mqttlab
RuntimeDirectory=mqttlab
WorkingDirectory=%S/mqttlab
Environment=TMPDIR=%t/mqttlab
ExecStart=mqttbroker --config-file %E/mqttsuite/broker.conf \
    --log-component-level=iot.mqtt.broker=3,iot.mqtt.session=3 \
    --log-component-level=iot.mqtt.websocket=3
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

After installing the unit use `systemctl daemon-reload`, `systemctl start mqttlab` and `journalctl -u mqttlab -b` with appropriate privileges. Expect the IPv4 listener on 18883. Check with `ss -ltn` and a test publication before enabling at boot. The [component limits](#read-the-logs) suppress broker and session payload dumps and cover the WebSocket adapter if you enable it. Keep them in place when briefly increasing `--log-level` from 4 (info) to 5 (debug) to locate a failing instance. Keep MCP stdout free of logs.

Keep sockets and temporary admin data in the runtime directory. Keep durable files in the state directory. To recover, stop producers, drain consumers, stop the broker gracefully and save the closed session file before any restart. Copy definitions, private profiles and secrets with permissions intact. Back up the database separately. Restore to a private host first, check ownership and certificates, start the broker before consumers and replay one synthetic reading. Compare every destination before reconnecting live producers. Never reissue a possibly executed actuator request as a recovery probe.

## Before an upgrade

- Keep framework libraries, application libraries, executables and WebSocket plugins ABI-compatible.
- Back up configurations, mapping/bridge definitions, session data and databases.
- Verify reconnect behavior with the actual brokers and network conditions.
- Set appropriate connection/write-queue limits and logging levels. Trace-level payload logging is for diagnosis, not a mandatory operating mode.
- Re-run a representative publish → map/bridge/store path after upgrading. MQTT QoS does not replace application-level verification of the final effect.

## Troubleshoot the first connection

- **Port in use:** check the broker's listener log and effective `--show-config`; select an unused port and update every client/topology reference together. Do not stop an unrelated service to make a demo work.
- **No received message:** confirm the selected transport is enabled, wait for subscriber/bridge/integrator connection before publishing, and compare the topic filter with the output topic. Check the expected output topic in the application Quickstart.
- **Unexpected mapped output:** do not run the same mapping in broker and integrator unless duplication is intended; verify input/output namespaces cannot feed back into a rule.
- **Cannot load a shared library or plugin:** use binaries, libraries and WebSocket modules from a compatible installation; check custom-prefix runtime lookup and build components.
- **Database/projection failure:** distinguish MQTT delivery, raw persistence and typed insert failures. Follow [the storage walkthrough](../../mqttstore/docs/quickstart.md) and [MQTTStore troubleshooting](../../mqttstore/README.md#troubleshooting) for schema, permissions and socket settings.

## Read a topic tree

![Home topic levels from rooms to appliance readings](../media/mqtt-topics.png)

A device publishes to a complete name such as `Home/Kitchen/Fridge/Temperature`. A dashboard can select both fridge readings with `Home/Kitchen/Fridge/+` or the whole kitchen with `Home/Kitchen/#`. Slashes delimit levels. Topic names are case-sensitive. Check one exact topic before broadening a subscription. See [MQTTCLI filters](../../mqttcli/docs/user-guide.md) for a live example.
