# MQTTMCP Operator’s Guide figures

These figures accompany the previous-edition chapters of the [Operator’s Guide](operator-guide.md). See the [System Guide figures](system-guide-figures.md) for AISuite 4.

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

## Preparing the operational environment

### 01 · The operational ecosystem

![Devices and MQTTCLI connect to MQTTBroker. MQTTMCP links the broker to the MCP client in either Codex app-server or Claude Code. The Codex bridge connects the controller and graphical frontend. Codex Manager manages selected processes.](figures/operational-ecosystem.svg)

Read the arrows from each connecting client to its service. The two AI integrations are alternatives. Each can use a separate MQTTMCP process.

### 02 · Choosing an operational arrangement

![Choose a broker and an owner for MQTTMCP first. Continue with the Codex or Claude Code procedures. For Codex, distribution, independent operation and a graphical frontend can be combined where supported.](figures/deployment-selection.svg)

The letters refer to procedures. Combine the applicable decisions, then check the transport and ownership table for the selected roles.

### 03 · Process ownership and listeners

![Over stdio the parent launches a private child. For a Unix socket or an HTTPS listener a client connects to a service with its own lifetime. The Unix socket is local. The network example separates two hosts.](figures/process-ownership.svg)

Check who starts each endpoint before issuing a bootstrap command. A client connection by itself grants no authority to stop the service.

### 04 · Where an application keeps its files

![A Linux account can keep the Codex home, project workspace and deployment directory separate. The private runtime directory holds temporary files and sockets. Service keys stay with the services that need them.](figures/operational-directories.svg)

Example layout on one host. Use paths on the host that opens each file. For a new observation thread the client also checks the workspace path locally.

### 05 · Where application settings belong

![The deployment file defines endpoints and process relationships. TLS settings establish trust. MQTTMCP enforces topic permissions. The controller selects the observation policy and conversation. Workspace instructions guide the model. The Codex profile selects the provider and account.](figures/configuration.svg)

Check which component reads each setting. The controller can supply a procedure when it creates a thread. Workspace instructions apply separately. MQTTMCP checks each topic against its grants.

### 06 · How a broker endpoint reaches both processes

![An explicit port of 9883 overrides port 8884 in the deployment and the default TLS port of 8883. Apply the same override to the broker and to the controller launching the stdio chain. The broker listens where MQTTMCP connects.](figures/bootstrap-endpoints.svg)

In the private headless arrangement the controller invocation supplies the broker address to its descendants. Use the role previews to check both ends before startup.

### 07 · Trust and authorization boundaries

![Separate checks govern the provider account, bridge controller, host tools, MCP listener, MQTTMCP topic grants and broker policy. Secure each network link. Workspace instructions and message content cannot establish authority.](figures/trust-boundaries.svg)

The rows identify different decision makers. For private MCP over stdio the process owner controls access to the pipes. The HTTPS listener row applies to a network service.

## Deploying the infrastructure

### 08 · Local reference deployment

![The controller starts a private bridge, the bridge starts Codex app-server and Codex starts MQTTMCP. All three child connections use stdio. MQTTMCP and independent MQTT clients connect to the local broker over TLS. Codex contacts an external model provider.](figures/local-deployment.svg)

In A1 start the broker and controller separately with `deployment.controller.json`. The private bridge has no listener. The provider connection leaves the local host.

### 09 · Local startup and readiness

![Start the broker and then the controller. The controller starts a private bridge, which starts Codex app-server. Codex starts MQTTMCP. Verify the provider, MCP tools, controller authority and active reception before publishing. The checks can complete at different times.](figures/startup.svg)

Check provider readiness, control and the exact subscription before sending a non-retained test measurement. A running process alone cannot confirm reception.

### 10 · Reusing an existing broker

![Both applications own a private stdio MQTTMCP client. It connects over MQTT with TLS to an independently operated broker, either on the same host or at the illustrative remote host meter.example.org.](figures/existing-broker.svg)

The host name changes between these examples. The operator responsible for the broker retains control of it in both cases.

### 11 · Private and independently run MQTTMCP

![An MCP client can own an MQTTMCP child through stdio or connect to a separately running Streamable HTTP service. Both MQTTMCP processes establish their own broker connection.](figures/mqttmcp-service.svg)

Use a private child for a dedicated client. For a service, check the endpoint and access credentials before relying on its inbox.

### 12 · Two clients sharing the same inbox

![Client A peeks at 21 degrees. Client B consumes that message. Client A then receives 24 degrees. The latest-value resource continues to report 26 degrees. Subscriptions, waits and inbox contents are shared by both clients of the same process.](figures/shared-inbox.svg)

The two clients use the same filter. Separate HTTP sessions do not give each client a copy of every publication.

### 13 · Separating the broker, gateway and AI host

![Host A runs the broker. Host B runs MQTTMCP and makes the MQTT connection. On host C the controller connects to the local bridge, which starts Codex app-server over stdio. The app-server connects to the gateway and the external provider.](figures/distributed-mqttmcp.svg)

D1 uses three hosts. The operator starts four roles across them. The bridge starts its own app-server. The ports shown are the bootstrap defaults for TLS.

### 14 · Three ways to reach Codex app-server

![The bridge starts a private app-server over stdio or connects over WebSocket using a local Unix socket or an unencrypted IP connection. Codex home, workspace and MCP registration stay with the app-server.](figures/app-server-ownership.svg)

D2 changes the app-server owner. The supported app-server network listener uses plain WS. WSS on a bridge frontend is a separate choice.

### 15 · Four hosts and one conversation

![From the workstation the observation controller connects to the AI host via WSS. The bridge owns a stdio app-server, which uses HTTPS to reach MQTTMCP on a gateway. Its MQTT client subscribes at the building broker over TLS. Blue arrows trace the observed reading in the reverse direction.](figures/remote-energy-desk.svg)

Follow the connection requests from the workstation to the building broker. A reading travels back through the same services to reach the selected conversation.

### 16 · Starting a distributed application

![Configuration and trust must be available on the hosts. Broker, gateway and bridge can start independently. The gateway establishes its broker session. The controller needs bridge control, provider readiness and the selected thread before checking MQTT status and requesting a wait through Codex.](figures/distributed-startup.svg)

Read down the three host lanes. The gateway may already have the required subscription. Verify an active filter in either case. The first reading tests the complete path.

### 17 · Independent applications sharing a broker

![Each column is a separate deployment with its own client identity, grants, workspace and conversation. Each bridge permits one active controller with one authorized source and destination. Distinct CODEX_HOME directories can isolate profiles and session storage.](figures/independent-ai-applications.svg)

Use separate bridges for simultaneous, independently controlled applications. Check client identities and topic grants at the shared broker.

### 18 · Headless and managed graphical operation

![In these local examples each frontend connects to a listening bridge. The operator starts the headless roles. Codex Manager manages the graphical profile. The bridge owns its stdio app-server, which starts MQTTMCP. Both arrangements use an independent MQTT broker.](figures/headless-and-managed.svg)

Both examples use a listening bridge for handover. Manager runs `codex-controller` with `--json --events=false` to check readiness. The probe does not run the observation policy.

### 19 · Private, managed and external bridges

![CodexUI owns a private stdio bridge. Codex Manager can start a listening bridge alongside CodexUI. With an external profile CodexUI connects to a service that is already running. A separate controller can join only a listening bridge.](figures/bridge-ownership.svg)

F1 shows the graphical owner. In A1, `codex-controller` owns its own private bridge. CodexUI reports private readiness directly. An independently operated app-server stays under its own owner even when a private bridge exits.

### 20 · Operating MQTTMCP with Claude Code

![For ordinary tools Claude Code can launch a private stdio server or contact an HTTP or HTTPS service. A channel uses a dedicated stdio server and delivers selected events to an enabled session. Each MQTTMCP process connects to its configured broker.](figures/claude-deployments.svg)

The top two arrangements support requests from the AI client. Only the bottom one also shows an unsolicited channel notification. Delivery and a completed model response are separate observations.

## Operating AI applications

### 21 · Verifying MQTT topic permissions

![Start with the sensor filter active and the measurement subscription still inactive. Once the broker grants the request, the controller can receive measurements. The two publication grants apply independently.](figures/greenhouse-access.svg)

Compare the permitted filters with the active subscriptions. Permission to subscribe still requires a subscription request and a grant from the broker.

### 22 · Establishing an observation binding

![One active controller on a bridge binds one exact MQTT topic to one selected conversation. Display ends locally. Context inserts external output. Turn requests inference in the selected conversation when eligible. A new conversation needs a workspace.](figures/observation-binding.svg)

Check the selected thread ID. A new conversation can receive instructions at creation. Native skill selection applies to an explicit turn. Read the policy branches as alternatives. An MQTT publication cannot choose a thread, assign a controller or grant permission to publish a reply.

### 23 · Handing over control

![Codex Manager opens CodexUI against the existing listening bridge. The client disables observations and releases control. After the interactive session, restart the observation client with the saved thread ID and check its new grant and receiving state.](figures/controller-handover.svg)

Keep the listening bridge running. Record the thread ID before releasing control so that the returning controller can resume the same conversation.

### 24 · Supervision and process lifetime

![A bootstrap invocation executes a role in the foreground. In the illustrated URL mode codex-mqtt-run starts the observation client, an owned bridge and a standalone MQTTMCP. The bridge owns a stdio app-server. The broker runs separately.](figures/process-supervision.svg)

Dashed arrows show ownership. Losing an owned bridge or MQTTMCP ends this supervised group. A controller exit can leave services available for handover. An external supervisor sets its own restart policy.

### 25 · Controlled shutdown

![Pause input, disable observations and allow the last wait to finish. Check active work and any publications. Release control and quit the client. Stop only owned processes and confirm the expected services are still available.](figures/controlled-shutdown.svg)

In A1 the controller stops its private bridge. For a separate listener, respect its owner. For a managed or supervised group use its owner’s stop procedure after accounting for outstanding work.

### 26 · Evidence along the message path

![Follow the input through broker logs, MQTTMCP status, MCP tool results, bridge control, controller counters and Codex turn results. Verify the outgoing publication at an independent subscriber. A dashboard and database writer may subscribe at the broker.](figures/operational-evidence.svg)

Use a distinct sample on a known topic. For display or context, stop at the corresponding controller outcome. An assessment on MQTT also requires a publication request.

## Diagnostics and recovery

### 27 · Where is the missing message?

![Trace one publication using independent evidence at each boundary. An intentional stop, a refusal, an uncertain outcome and a missing delivery require different responses. Check existing evidence before repeating anything that could start a turn.](figures/missing-message.svg)

Find the last confirmed step in the exchange. If a turn or publication may already have completed, check its outcome before sending the measurement again.

### 28 · What survives a restart?

![The effect of a restart depends on which process ended. A transient broker disconnect can leave older readings in MQTTMCP. Restarting MQTTMCP clears its in-memory data. Recheck saved conversations after app-server loss, restore control and observation grants, and account for owned children.](figures/restart-recovery.svg)

Read the row for each stopped process, including any children that exited with it. An external service may still be running. An empty thread can lack saved history after a restart. Reconcile uncertain outcomes before repeating an action.
