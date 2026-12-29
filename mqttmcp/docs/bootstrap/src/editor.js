const byId = id => document.getElementById(id);
const container = byId("fields");
let recipe;
let c;
const drafts = new Map();
let tab = "order";
let preview = "deployment.json";
let variant = "";

function el(parent, tag, text = "", className = "") {
    const node = document.createElement(tag);
    node.textContent = text;
    node.className = className;
    parent.append(node);
    return node;
}

function button(parent, title, action) {
    const control = el(parent, "button", title);
    control.type = "button";
    control.onclick = action;
    return control;
}

function selectOptions(select, pairs, selected) {
    select.replaceChildren();
    for (const [value, name] of pairs) {
        select.add(new Option(name, value, false, value === selected));
    }
}

function section(title, open) {
    const details = el(container, "details");
    details.open = open;
    el(details, "summary", title);
    return el(details, "div", "", "fields");
}

function field(parent, key, label, hint, options = null, obj = c) {
    const type = typeof obj[key];
    const box = el(parent, "label", "", type === "string" || type === "boolean" ? "wide" : "");
    const title = el(box, "span", label);
    const input = el(box, options && type === "string" ? "select" : "input");
    input.name = key;
    input.setAttribute("aria-label", label);
    if (type === "boolean") {
        input.type = "checkbox";
        input.checked = obj[key];
        title.prepend(input);
    } else if (type === "number") {
        input.type = "number";
        input.required = true;
        [input.min, input.max] = options;
        input.value = obj[key];
    } else if (options) {
        selectOptions(input, options, obj[key]);
    } else {
        input.value = obj[key];
        input.spellcheck = false;
    }
    if (hint) {
        el(box, "small", hint);
    }
    input.oninput = () => {
        obj[key] = type === "boolean" ? input.checked : type === "number" ? input.valueAsNumber : input.value;
        if (key === "https" && [3337, 3338].includes(c.httpPort)) {
            c.httpPort = c.https ? 3338 : 3337;
        }
        if (key === "mqtts" && [1883, 8883].includes(c.port)) {
            c.port = c.mqtts ? 8883 : 1883;
        }
        if (["existing", "frontend", "https", "provider", "mqtts", "publish", "persistent"].includes(key)) {
            fields();
            container.querySelector('[name="' + key + '"]').focus({
                preventScroll: true
            });
        }
        refresh();
    };
}

function fields() {
    const open = Array.from(container.children, node => node.open);
    container.replaceChildren();
    const profile = section("Conversation and paths", open[0] ?? true);
    field(profile, "root", "Private directory", "Setup creates this directory beside deployment.json. Keep the full socket name within 107 bytes, including the location of mqtt-work. It contains run/, ui/ and, for new threads, profile/ and work/. Choose a fresh path for a different configuration.");
    field(profile, "existing", "Use an existing conversation", "Leave off to sign in to a new isolated profile. Setup sends one real model turn, then saves its ID.");
    if (c.existing) {
        field(profile, "thread", "Saved thread ID", "Right-click the row in CodexUI and choose Copy thread ID.");
        field(profile, "profile", "Dedicated CODEX_HOME", "Use an isolated, signed-in profile with no mqtt entry. Setup adds that registration. Never use your personal .codex directory.");
        field(profile, "work", "Existing workspace", "Must match the selected thread. Setup checks thread/read and sends no opening prompt.");
    }
    for (const [key, label] of [
            ["broker", "MQTTBroker"],
            ["mqttmcp", "MQTTMCP"],
            ["bridge", "Codex bridge"],
            ["ui", "CodexUI"],
            ["codex", "Codex CLI"]
        ]) {
        field(profile, key, label + " executable");
    }
    const transports = section("Connections and TLS", open[1]);
    if (c.agent || c.owner !== "ui") {
        field(transports, "frontend", "Bridge listener", "The UI and agent use this listener wherever they connect independently. Child links stay on stdio.", frontends.map(value => [value, links({
            ...c,
            frontend: value
        }).frontLabel]));
        if (c.frontend !== "unix") {
            field(transports, "frontPort", "Bridge port", "Loopback only.", [1, 65535]);
        }
        if (c.frontend.startsWith("ws")) {
            field(transports, "endpoint", "WebSocket endpoint", "Used by both ends of the bridge connection.");
        }
    }
    if (c.external && c.number !== "11") {
        field(transports, "provider", "App-server listener", "The bridge connects by WebSocket.", [
            ["unix", "Unix socket"],
            ["provider4", "IPv4 loopback"],
            ["provider6", "IPv6 loopback"]
        ]);
        if (c.provider !== "unix") {
            field(transports, "providerPort", "App-server port", "Keep the unauthenticated listener private.", [1, 65535]);
        }
    } else if (c.external) {
        el(transports, "p", "The session client resumes the saved thread on the app-server’s Unix socket.", "hint");
    }
    if (c.http) {
        field(transports, "https", "MCP over HTTPS", "Setup generates distinct ordinary and agent bearer tokens locally.");
        field(transports, "httpPort", "MCP listener port", "Binds to 127.0.0.1.", [1, 65535]);
    } else {
        el(transports, "p", "The app-server manages the MCP stdio child. There is no separate MQTTMCP terminal.", "hint");
    }
    if (links(c).secure) {
        el(transports, "p", "Setup creates and verifies a 30-day loopback certificate and private CA with OpenSSL. The ZIP contains no keys.", "hint");
    }
    const mqtt = section("MQTT broker and session", open[2]);
    if (c.greenhouse) {
        el(mqtt, "p", "Start a dedicated broker on 127.0.0.1. Use a free port, never a broker connected to equipment.", "hint");
    } else {
        field(mqtt, "host", "Broker host", "An existing MQTT broker, reachable by IPv4.");
    }
    field(mqtt, "port", "Broker port", "", [1, 65535]);
    field(mqtt, "mqtts", "Use TLS for MQTT", "Independent of HTTPS and bridge encryption.");
    if (c.mqtts) {
        if (c.greenhouse) {
            field(mqtt, "brokerConfig", "Private broker TLS configuration", "Choose a file beside deployment.json. Set in-mqtts.tls.cert and in-mqtts.tls.cert-key for your test identity.");
        }
        field(mqtt, "brokerCA", "Trusted broker CA file", "Put this file beside deployment.json. Run the MQTTCLI checks from mqtt-work.");
        field(mqtt, "sni", "Broker TLS server name");
    }
    field(mqtt, "credentials", "Private MQTTMCP config file (optional)", "Path only. Use a protected SNode.C file with session username and password. Keep credentials out of the generator.");
    field(mqtt, "client", "Client ID", "Keep unique per concurrent client. Leave empty for automatic selection.");
    field(mqtt, "keepAlive", "Keepalive (s)", "", [0, 65535]);
    field(mqtt, "qos", "Session QoS", "Default subscription QoS.", [0, 2]);
    field(mqtt, "persistent", "Retain the MQTT session", "Choose a stable client ID. New profiles store protocol beside work/. For an existing conversation with a relative setup directory, look for protocol- followed by the scenario key in its private workspace. Back up the file with its .commissions companion.");
    const topics = section(c.agent ? "Inputs and publication rights" : "Ordinary tools", open[3]);
    if (c.agent && !c.greenhouse) {
        for (const [index, source] of c.commissions.entries()) {
            const row = el(topics, "div", "", "row");
            el(row, "h3", "Commission " + (index + 1), "space");
            if (c.commissions.length > 1) {
                button(row, "Remove", () => {
                    c.commissions.splice(index, 1);
                    fields();
                    refresh();
                });
            }
            field(topics, "filter", "Input filter", "Also grants this exact subscription filter.", null, source);
            field(topics, "source", "Source ID", "", [0, Number.MAX_SAFE_INTEGER], source);
            field(topics, "qos", "Subscription QoS", "", [0, 2], source);
            field(topics, "namespace", "Namespace", "", null, source);
            field(topics, "name", "Source name", "", null, source);
            field(topics, "retained", "Accept retained snapshots", "May process stored readings on subscription.", null, source);
            field(topics, "rawBytes", "Raw bytes", "Maximum payload.", [0, 65536], source);
            field(topics, "documentBytes", "Document bytes", "Includes metadata.", [1, 65536], source);
        }
        button(topics, "+ Add commission", () => {
            c.commissions.push({
                ...defaultSource,
                source: Math.max(...c.commissions.map(s => s.source)) + 1,
                filter: ""
            });
            fields();
            refresh();
        }).disabled = c.commissions.length >= 64;
        field(topics, "publish", "Allow MQTT publication", "The grant applies to authorized callers of this server. Publication still needs a tool call.");
        if (c.publish) {
            field(topics, "output", "Publication grant", "Use paired prefix/# filters for automatic suffix mapping. With several inputs or wildcard mappings, specify destinations in the developer instructions.");
            field(topics, "approve", "Preapprove mqtt_publish", "Writes an approval entry for this tool only in the selected profile.");
            field(topics, "retain", "Permit retained publication", "The default prompt still requests non-retained reports.");
        }
    } else if (c.greenhouse) {
        el(topics, "p", "Fresh readings on " + c.commissions[0].filter + " · QoS " + c.commissions[0].qos, "hint");
        el(topics, "pre", c.output.join("\n"), "wide");
        field(topics, "approve", "Preapprove mqtt_publish", "Only the five simulation topics are granted.");
    } else {
        field(topics, "topic", "Subscribed resource topic", "An exact topic for --subscribe and --resource. Use mqtt_peek on request.");
    }
    const limits = section("Policies and limits", open[4]);
    if (c.agent) {
        if (!c.greenhouse) {
            field(limits, "policy", "Observation policy", "Turn starts inference. Context inserts observations into history. Display writes to the local log.", [
                ["turn", "Start a turn"],
                ["context", "Add context"],
                ["display", "Display only"]
            ]);
        }
        field(limits, "startupMs", "Startup (ms)", "−1 waits for binding readiness. 0 connects to MQTT immediately. Positive values bound the wait.", [-1, 3600000]);
        field(limits, "capacity", "Capacity", "Pending observations.", [0, 1024]);
        field(limits, "intervalMs", "Minimum interval (ms)", "", [100, 3600000]);
        field(limits, "maxAgeMs", "Maximum age (ms)", "", [1000, 86400000]);
        field(limits, "maxBytes", "Agent bytes", "Maximum observation size.", [256, 65536]);
        if (c.owner === "mqtt") {
            field(limits, "maxBackoffSeconds", "Backoff limit (s)", "Private bridge respawn.", [1, 3600]);
        }
    }
    field(limits, "ackTimeout", "Ack timeout (ms)", "", [1, 300000]);
    field(limits, "maxMessages", "Inbox messages", "", [1, 4096]);
    field(limits, "inboxBytes", "Inbox bytes", "", [1, 67108864]);
    field(limits, "incoming", "Incoming bytes", "Per payload.", [0, 16777216]);
    field(limits, "outgoing", "Outgoing bytes", "Per publication.", [0, 16777216]);
    const texts = section("Instructions and first turn", open[5]);
    if (c.existing) {
        el(texts, "p", "The existing thread keeps its own instructions. Verify that they match any grants before starting.", "hint");
    } else {
        el(texts, "p", "Edit the files before setup. Review all five files against the selected grants. Instructions are saved as data. Never include secrets.", "hint");
        const edits = c.agent && !c.publish ? c.notes : c.edits;
        for (const [name, text] of Object.entries(instructions(c))) {
            const label = el(texts, "label", "", "wide");
            el(label, "span", name);
            el(label, "small", setupTexts[name]);
            const area = el(label, "textarea");
            area.setAttribute("aria-label", name);
            area.value = text;
            area.rows = Math.min(16, Math.max(4, Math.ceil(text.length / 58)));
            area.name = name;
            area.oninput = () => {
                edits[name] = area.value;
                refresh();
            };
            button(texts, "Restore " + name, () => {
                delete edits[name];
                fields();
                refresh();
            });
        }
    }
}
// Store UTF-8 files with Unix modes. Local headers and the directory share the CRC and size.
function archive(files) {
    const encoder = new TextEncoder();
    const records = [],
        directory = [];
    let offset = 0,
        size = 0;
    const word = n => [n & 255, n >>> 8 & 255];
    const dword = n => [...word(n), ...word(n >>> 16)];
    for (const [path, content] of Object.entries(files)) {
        const name = encoder.encode(path);
        const data = encoder.encode(content);
        let crc = -1;
        for (const byte of data) {
            crc ^= byte;
            for (let bit = 0; bit < 8; bit++) {
                crc = crc >>> 1 ^ (crc & 1 ? 0xedb88320 : 0);
            }
        }
        const common = [...word(20), ...word(2048), ...word(0), ...word(0), ...word(33), ...dword(~crc), ...dword(data.length), ...dword(data.length), ...word(name.length), ...word(0)];
        const local = new Uint8Array([80, 75, 3, 4, ...common, ...name]);
        records.push(local, data);
        const mode = path.endsWith(".sh") ? 0o100755 : 0o100644;
        const entry = new Uint8Array([80, 75, 1, 2, 20, 3, ...common, 0, 0, 0, 0, 0, 0, ...dword(mode << 16), ...dword(offset), ...name]);
        directory.push(entry);
        offset += local.length + data.length;
        size += entry.length;
    }
    const count = word(directory.length);
    const end = new Uint8Array([80, 75, 5, 6, 0, 0, 0, 0, ...count, ...count, ...dword(size), ...dword(offset), 0, 0]);
    return new Blob([...records, ...directory, end], {
        type: "application/zip"
    });
}
async function copy(control, text) {
    let ok = false;
    try {
        await navigator.clipboard.writeText(text);
        ok = true;
    } catch {
        const area = el(document.body, "textarea");
        area.value = text;
        area.select();
        ok = document.execCommand("copy");
        area.remove();
    }
    const title = control.textContent;
    control.textContent = ok ? "Copied" : "Select manually";
    setTimeout(() => {
        control.textContent = title;
    }, 1500);
}

function showOutput() {
    const target = byId("output");
    target.replaceChildren();
    for (const id of ["order", "files", "checks"]) {
        byId(id).setAttribute("aria-pressed", String(tab === id));
    }
    if (recipe && tab === "order") {
        el(target, "p", "Choose Download scenario ZIP. Extract the archive into a fresh private mqtt-work directory. Open START.txt beside bootstrap.sh. Start each Bash terminal in that folder. The scripts for this selection are under scenarios/" + c.number + "/. Run setup only when preparing the profile.", "hint");
        el(target, "p", setupNotice(c), "hint warn");
        const action = (name, file, help) => {
            const item = el(target, "div", "", "action");
            const heading = el(item, "header");
            el(heading, "h3", name);
            const text = "bash scenarios/" + c.directory + "/" + file;
            button(heading, "Copy", event => copy(event.currentTarget, text));
            el(item, "pre", text);
            el(item, "p", help, "small");
        };
        action("Setup terminal", "setup.sh", c.existing ? "Verify the existing ID and register mqtt in the chosen profile." : "Sign in to the private profile. Setup sends one request to the model. Wait until it saves the conversation ID.");
        for (const step of recipe.order) {
            action(step.terminal ? "Terminal " + step.terminal : "Back in setup", step.file, step.action + " " + step.wait);
        }
    } else if (recipe && tab === "files") {
        const allFiles = {...recipe.files, ...launcher};
        const paths = Object.keys(allFiles).sort();
        const select = el(target, "select");
        select.id = "file";
        select.setAttribute("aria-label", "Preview file");
        const current = c.directory + "/" + preview;
        selectOptions(select, paths.map(name => [name, name]), paths.includes(current) ? current : paths.includes(preview) ? preview : c.directory + "/deployment.json");
        const code = el(target, "pre", allFiles[select.value]);
        code.id = "preview";
        select.onchange = () => {
            preview = select.value.startsWith(c.directory + "/") ? select.value.slice(c.directory.length + 1) : select.value;
            code.textContent = allFiles[select.value];
            code.scrollTop = 0;
        };
        button(target, "Copy file", event => copy(event.currentTarget, code.textContent));
        button(target, "Save this file", () => download(select.value.split("/").pop(), new Blob([code.textContent], {type: "text/plain"})));
        el(target, "p", "Use the scenario ZIP to preserve folders and executable permissions. A single saved file contains only the text above.");
    } else if (recipe) {
        el(target, "p", "The settings are consistent. Once the programs are running, follow these steps to check that a reading reaches the right conversation.", "hint");
        showChecks(target);
    }
}

function showChecks(target) {
    const list = el(target, "ol");
    for (const row of checkGuide(c)) {
        if (row.includes("\n")) {
            el(list.lastElementChild, "pre", row);
        } else {
            el(list, "li", row.replace(/^(\d+)   /, "Reading $1 · "));
        }
    }
}

function prerequisites() {
    const requirements = ["Use a private Linux desktop with Bash, jq, OpenSSL, Python 3.11 or later, Codex, CodexUI, codex-bridge and MQTTMCP. Use MQTTCLI to send and observe test readings."];

    if (c.number === "11") {
        requirements.push("The session client needs the Python websockets package with its sync API. It resumes the saved thread without a new prompt.");
    }
    if (c.http && !c.https) {
        requirements.push("Install snodec-mcp-client for the HTTP status check.");
    }
    if (c.agent) {
        requirements.push("Use an agent-enabled MQTTMCP. Check that mqttmcp mcp --help lists --agent-config.");
    }
    requirements.push("If you choose a WebSocket connection, check that the programs at both ends support it.");

    return requirements;
}

function showGuide() {
    const target = byId("guide");
    target.replaceChildren();
    el(target, "div", "Bootstrap guide", "kicker");
    el(target, "h2", "Before you start");
    el(target, "p", "You can explore this page offline. Choose Generate scripts and open Conversation and paths. Check the program locations and choose a private directory. Return to Guide when you are ready.");
    el(target, "p", c.greenhouse ? "For the greenhouse, terminal 1 starts a private broker. Keep it separate from real equipment." : "Have a test broker running at the address under Generate scripts before starting the programs.");
    el(target, "p", "Under Generate scripts, choose Files. Open " + c.directory + "/deployment.json in the file selector. Read the bridge entry to find who starts it. Look under setup for the private directory that will hold the conversation ID.");
    if (c.agent) {
        el(target, "p", "Open " + c.directory + "/agent.json next. Compare the incoming filters with the publication grants in the deployment. After setup, open run/agent.json in the private directory to check the conversation ID against thread-id.");
    }
    for (const requirement of prerequisites()) {
        el(target, "p", requirement);
    }
    el(target, "h3", "1 · Prepare the conversation");
    el(target, "p", setupNotice(c), "hint warn");
    el(target, "p", "Choose Download scenario ZIP under Startup scripts, extract it and open START.txt. Use the directory containing that file for each terminal.");
    el(target, "h3", "2 · Start the terminals");
    el(target, "p", "Open Startup order under Startup scripts. For each numbered step, open another terminal in the extracted folder. Leave it running while you start the next program. Add --dry-run for a preview or --verbose to see the launch details. " + recipe.selection);
    el(target, "h3", "3 · Verify and use the thread");
    showChecks(target);
    for (const [file, text] of Object.entries(recipe.texts)) {
        const details = el(target, "details");
        el(details, "summary", file);
        const box = el(details, "div");
        el(box, "p", setupTexts[file]);
        el(box, "pre", text);
    }
}

function refresh() {
    recipe = makeRecipe(c);
    byId("figure").innerHTML = figure(recipe);
    byId("kicker").textContent = c.id.replace(/^0/, "") + "   /   " + byId("mode").selectedOptions[0].textContent + "   /   MCP " + recipe.link.mcp.toUpperCase();
    byId("title").textContent = c.title + " · " + byId("application").selectedOptions[0].textContent;
    byId("terminals").textContent = recipe.steps.length + (recipe.steps.length === 1 ? " runtime terminal" : " runtime terminals");
    byId("description").textContent = describe(recipe);
    byId("modeNote").textContent = c.owner === "mqtt" ? "In this arrangement MQTTMCP starts the bridge. Leave MQTTMCP running when you close CodexUI." : c.agent ? "MQTTMCP can send readings to the conversation. To answer a prompt, choose Claim control in CodexUI." : "Open the conversation in CodexUI and ask Codex to read a message with the MQTT tools.";
    const errors = problems(c);
    byId("preset").options[0].textContent = variant ? "Default · local" : (c.frontend !== "unix" || c.provider !== "unix" || c.https || c.mqtts ? "Custom links" : "Default · local");
    for (const field of container.querySelectorAll("input:invalid")) {
        errors.push(field.getAttribute("aria-label") + " must be an integer from " + field.min + " to " + field.max + ".");
    }
    for (const [file, text] of Object.entries(recipe.texts)) {
        if (!(file in (c.agent && !c.publish ? c.notes : c.edits))) {
            container.elements.namedItem(file).value = text;
        }
    }
    const alerts = byId("errors");
    alerts.replaceChildren();
    alerts.hidden = !errors.length;
    byId("download").disabled = !!errors.length;
    if (errors.length) {
        for (const message of errors) {
            el(alerts, "p", message);
        }
        recipe = null;
        byId("guide").replaceChildren();
        el(byId("guide"), "p", "Open Generate scripts to correct the settings shown alongside.");
    } else {
        showGuide();
    }
    showOutput();
}

function view(edit) {
    byId("layout").classList.toggle("editing", edit);
    byId("settings").hidden = !edit;
    byId("guide").hidden = edit;
    byId("configure").hidden = edit;
    byId("read").setAttribute("aria-pressed", String(!edit));
    byId("edit").setAttribute("aria-pressed", String(edit));
}

function choose(id, preset = "", application = "") {
    variant = preset;
    const settings = defaults(id, preset, application);
    c = drafts.get(settings.key) || settings;
    drafts.set(c.key, c);
    byId("topology").value = c.number;
    const examples = [["", c.agent ? "Unit converter" : "Read a measurement"]];
    if (id === "09.1") {
        examples.push(["greenhouse", "Tomato greenhouse"]);
    }
    selectOptions(byId("application"), examples, application);
    byId("application").disabled = examples.length === 1;
    const modes = [
        [c.number + ".1", "Autonomous agent"]
    ];
    if (c.owner !== "mqtt") {
        modes.push([c.number + ".2", "Ordinary MCP tools"]);
    }
    selectOptions(byId("mode"), modes, c.id);
    byId("mode").disabled = modes.length === 1;
    const options = [
        ["", "Default · local"]
    ];
    for (const v of presets[id] || []) {
        const link = links(defaults(id, v));
        options.push([v, v === "https" ? "MCP · HTTPS" : v.startsWith("provider") ? "Provider · " + link.providerLabel : "Bridge · " + link.frontLabel]);
    }
    selectOptions(byId("preset"), options, variant);
    byId("preset").disabled = options.length === 1;
    preview = "deployment.json";
    tab = "order";
    fields();
    refresh();
    history.replaceState(null, "", "#" + c.key);
}
function download(name, blob) {
    const url = URL.createObjectURL(blob);
    const link = el(document.body, "a");
    link.href = url;
    link.download = name;
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
}

byId("download").onclick = () => {
    if (recipe) {
        const start = [
            "MQTTMCP " + c.key.replace(/^0/, ""),
            describe(recipe),
            "",
            ...prerequisites(),
            c.greenhouse ? "Terminal 1 starts MQTTBroker. Disconnect all equipment." : "Prepare your own test broker on " + c.host + " port " + c.port + " first.",
            "Extract into a private mqtt-work directory. Run from there in separate Bash terminals.",
            setupNotice(c),
            "",
            "bash scenarios/" + c.directory + "/setup.sh"
        ];
        for (const step of recipe.order) {
            start.push(step.action, "bash scenarios/" + c.directory + "/" + step.file, step.wait);
        }
        start.push("", ...checkGuide(c));
        download("mqttmcp-" + c.key + ".zip", archive({
            ...launcher,
            ...Object.fromEntries(Object.entries(recipe.files).map(([name, text]) => ["scenarios/" + name, text])),
            "START.txt": start.join("\n") + "\n"
        }));
    }
};
byId("read").onclick = () => view(false);
byId("edit").onclick = () => view(true);
byId("configure").onclick = () => {
    view(true);
    byId("settings").scrollIntoView();
};
for (const id of ["order", "files", "checks"]) {
    byId(id).onclick = () => {
        tab = id;
        showOutput();
    };
}
container.onsubmit = event => event.preventDefault();
selectOptions(byId("topology"), topologies.map(t => [t.number, Number(t.number) + " · " + t.title]), "01");
byId("topology").onchange = () => {
    const number = byId("topology").value;
    choose(number + (c.agent || Number(number) > 8 ? ".1" : ".2"));
};
byId("mode").onchange = () => choose(byId("mode").value);
byId("application").onchange = () => choose(c.id, variant, byId("application").value);
byId("preset").onchange = () => choose(c.id, byId("preset").value, byId("application").value);
byId("reset").onclick = () => {
    drafts.delete(c.key);
    choose(c.id, variant, byId("application").value);
};
const [initial, transport] = location.hash.slice(1).split("-");
view(false);
choose(/^(0[1-8]\.[12]|(09|10|11)\.1)$/.test(initial) ? initial : "01.1", presets[initial]?.includes(transport) ? transport : "", initial === "09.1" && transport === "greenhouse" ? transport : "");