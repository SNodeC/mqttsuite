<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../docs/media/nav/banner-mqttmcp-compact.svg"><img src="../../docs/media/nav/banner-mqttmcp.svg" alt="MQTTSuite — MQTTMCP" width="100%"></picture></p>
<p><a href="README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/up-guides-dark.svg"><img src="../../docs/media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-dark.svg"><img align="right" src="../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-dark.svg"><img align="right" src="../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-dark.svg"><img align="right" src="../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTMCP Operator’s Guide figures

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Follow the [Operator’s Guide](operator-guide.md) from the first connection through recovery. The checks below use the same figure numbers as the PDF.

## Preparation

### 01 · The operational ecosystem

![The MQTTMCP agent connects to the bridge. Codex app-server calls MQTTMCP tools independently. CodexUI and the interactive terminal are also bridge clients. Claude Code uses ordinary MCP and can receive channel events.](figures/mqttmcp-peers.svg)

Identify the process that owns the MQTT client ID before opening a second connection.

### 02 · Choosing an operational arrangement

![Choose a broker and an owner for MQTTMCP first. Continue with the Codex or Claude Code procedures. For Codex, distribution, independent operation and a graphical frontend can be combined where supported.](figures/deployment-selection.svg)

Combine the applicable procedures. Use the numbered Bootstrap scenarios for the complete launch order.

### 03 · Process ownership and listeners

![Over stdio the parent launches a private child. For a Unix socket or an HTTPS listener a client connects to a service with its own lifetime. The Unix socket is local. The network example separates two hosts. Solid arrows show who starts each process. Dashed arrows lead to listeners.](figures/process-ownership.svg)

Check who will stop each child and which services should survive.

### 04 · Where an application keeps its files

![A Linux account can keep the Codex home, project workspace and deployment directory separate. The private runtime directory holds temporary files and sockets. Service keys stay with the services that need them.](figures/operational-directories.svg)

Keep the workspace separate from private configuration and credentials.

### 05 · Inside one MQTTMCP process

![MQTTMCP shares one MQTT connection between ordinary tools and commissioned sources. The agent opens its own frontend connection to the bridge. SNode.C dispatches events for all these connections.](figures/mqttmcp-runtime.svg)

Check ordinary counters and agent counters on the same gateway.

### 06 · Resolving a private headless deployment

![The private controller profile uses TLS with a default broker port of 8883. Passing --mqttbroker-port 9883 to both launches makes the broker and the controller’s MQTTMCP descendant use 127.0.0.1:9883.](figures/bootstrap-resolution.svg)

Preview the broker and the parent that launches its client.

### 07 · Trust and authorization boundaries

![Instructions guide the model. Codex checks permissions. Unattended requests for approval are refused. With shared control the interactive owner can receive prompts. MQTTMCP enforces the publication grants for both roles. The broker checks its own policy.](figures/application-trust.svg)

Use the credential for the intended role. Keep each private key on its own server.

## Deployments

### 08 · What stays in the inbox?

![A peek leaves all three entries available. Three successful mqtt_wait calls consume the entries in arrival order. The latest value stays at 26 °C.](figures/ordinary-inbox.svg)

In A1 compare the ID from the peek with the ID from the first consuming wait.

### 09 · A reading displayed at the gateway

![The display callback sends the reading to the gateway logger at INFO level. The displayed counter records a successful callback even if the logger suppresses the message. The reading never crosses the bridge.](figures/local-display.svg)

In A2 verify the display callback and the independent ordinary inbox entry.

### 10 · Reusing an existing broker

![Both applications own a private stdio MQTTMCP client. It connects over MQTT with TLS to an independently operated broker, either on the same host or at the illustrative remote host meter.example.org.](figures/existing-broker.svg)

Leave an existing broker under its owner during the test.

### 11 · Private and independently run MQTTMCP

![An MCP client can own an MQTTMCP child through stdio or connect to a separately running Streamable HTTP service. Both MQTTMCP processes establish their own broker connection.](figures/mqttmcp-service.svg)

Give the app-server one registration for the selected process or URL.

### 12 · Two clients sharing the same inbox

![Client A peeks at 21 degrees. Client B consumes that message. Client A then receives 24 degrees. The latest-value resource continues to report 26 degrees. Subscriptions, waits and inbox contents are shared by both clients of the same process.](figures/shared-inbox.svg)

Use a peek when inspection must leave the oldest entry available.

### 13 · Separating the broker, gateway and AI host

![Host A runs the broker. Host B runs MQTTMCP and makes the MQTT connection. On host C the controller connects to the local bridge, which starts Codex app-server over stdio. The app-server connects to the gateway and the external provider.](figures/distributed-mqttmcp.svg)

In D1 verify the gateway’s MQTT and HTTPS connections separately.

### 14 · Three ways to reach Codex app-server

![The bridge starts a private app-server over stdio or connects over WebSocket using a local Unix socket or an unencrypted IP connection. Codex home, workspace and MCP registration stay with the app-server.](figures/app-server-ownership.svg)

For an independent provider, put the profile and MCP registration on the app-server host.

### 15 · The analyst connects to a distributed application

![CodexUI observes the selected thread over WSS. The gateway sends meter readings through its own WSS connection to the bridge. Codex calls the gateway’s MCP tools over HTTPS. The gateway subscribes to the broker over TLS.](figures/meter-gateway.svg)

In D3 verify both directions between the AI host and the gateway.

### 16 · Starting a distributed application

![The broker, gateway and bridge can start independently. On the AI host, open a thread with the ordinary server registered. Check the subscription and inspect the inbox on that server.](figures/distributed-startup.svg)

Check the actual server attached to the selected conversation.

### 17 · Independent applications on one broker

![Each MQTTMCP process has its own client ID, agent policy and output grants. The three agents use separate bridges and conversations. One inserts context while the other two request turns.](figures/independent-agents.svg)

Verify that one test publication advances the expected agent’s counters.

### 18 · Two arrangements of the same system

![In these local examples each frontend connects to a listening bridge. The operator starts the headless roles. Codex Manager manages the graphical profile. The bridge owns its stdio app-server, which starts MQTTMCP. Both arrangements use an independent MQTT broker. Solid arrows show who starts each process. Dashed arrows lead to listeners.](figures/headless-and-managed.svg)

Check the profile before launching another listener.

### 19 · Private, managed and external bridges

![CodexUI owns a private stdio bridge. Codex Manager can start a listening bridge alongside CodexUI. With an external profile CodexUI connects to a service that is already running. A separate controller can join only a listening bridge.](figures/bridge-ownership.svg)

For observation, join the bridge the agent already uses.

### 20 · Operating MQTTMCP with Claude Code

![For ordinary tools Claude Code can launch a private stdio server or contact an HTTP or HTTPS service. A channel uses a dedicated stdio server and delivers selected events to an enabled session. Each MQTTMCP process connects to its configured broker.](figures/claude-deployments.svg)

Check tool access and channel eligibility independently.

## Operation

### 21 · The installation inputs and output grants

![Ordinary readers follow sensor reports. A commission selects the combined measurement for the agent. The broker grants the subscription. Each output must match an independent publication grant.](figures/topic-grants.svg)

Test intended inputs and keep replies outside the commissioned filters.

### 22 · Establishing an observation binding

![A commission delivers a labelled reading to the agent inside MQTTMCP. It needs controller authority, a ready provider and a selected conversation. Display logs locally, context inserts a reading and turn requests inference.](figures/observation-binding.svg)

Compare the selected policy with the observed result.

### 23 · An observation arrives during a turn

![With room for a waiting reading the agent can defer work until the thread is idle. If the reading reaches its age limit first, it expires without starting a turn.](figures/queued-reading.svg)

Compare the oldest pending reading with the allowed age.

### 24 · Who has control of the bridge?

![In exclusive mode the gateway agent leaves the independently operated bridge. CodexUI takes control for an interactive turn and releases it. The restarted agent selects the saved thread and checks the binding again.](figures/agent-handover.svg)

Save the thread ID before transferring control.

### 25 · Supervision and process lifetime

![A service manager can supervise a monitor, a listening bridge and an HTTP gateway. The bridge owns its stdio app-server. In another arrangement MQTTMCP can own its bridge.](figures/process-supervision.svg)

Leave private children to their parent.

### 26 · Controlled shutdown

![Pause inputs and save the thread ID. Check the queue, active turn, tool results and subscriber. Preserve uncertain outcomes, stop only owned processes and verify the surviving listeners.](figures/controlled-shutdown.svg)

Keep the monitor running until the final result is known or recorded as uncertain.

## Diagnosis and recovery

### 27 · Evidence along the message path

![Follow the measurement from the broker through the commission, bridge authority and binding to the selected turn. Check the publication result and the subscriber independently.](figures/operational-evidence.svg)

Record counters before and after the test in the same process lifetime.

### 28 · MQTT-triggered inference and response publication

![A commissioned reading starts a turn through the bridge. Codex calls mqtt_publish on MQTTMCP separately for the assessment and each channel target. The diagram shows one of the three exchanges. A subscriber sees the three outputs independently.](figures/measurement-turn.svg)

Check each publication separately even when one turn requested all three.

### 29 · What survives a restart?

![The effect of a restart depends on which process ended. A transient broker disconnect can leave older readings in MQTTMCP. Restarting MQTTMCP clears its in-memory data. Recheck saved conversations after app-server loss, restore control and observation grants, and account for owned children.](figures/restart-recovery.svg)

Restore the original identities and verify fresh coverage.

### 30 · When the reply to a turn request is lost

![A request can fail to arrive or a turn can begin before its reply is lost. The agent counts the outcome as uncertain and never resubmits that reading. After recoverable loss it verifies the same thread before accepting new work.](figures/revoked-observation.svg)

Inspect the thread and the subscriber before considering another action.

### 31 · Which copy will a restart use?

![Setup reads the input folder once to prepare the case. The launcher continues to read the deployment and native settings on later launches. The gateway uses the prepared binding, while the app-server uses the profile and workspace.](figures/prepared-case.svg)
