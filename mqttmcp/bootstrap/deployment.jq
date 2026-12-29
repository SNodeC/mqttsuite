# Resolve overrides before defaults so the server and its client share one endpoint.
def required_string($field):
    if type == "string" and length > 0 and (test("[[:cntrl:]]") | not) then .
    else error("Invalid \($field)") end;

def local_path:
    if startswith("/") then . else $directory + "/" + . end;

def ip_endpoint($role; $port):
    if .family == "ipv4" then {host: "127.0.0.1"} + .
    elif .family == "ipv6" and ($role == "bridge" or $role == "app-server") then {host: "::1"} + .
    else error("Invalid address family for \($role)") end
    | .host |= required_string("\($role) host")
    | if (.host | test("[[:space:]/?#@\\[\\]]") or startswith("-")) or
         (.family == "ipv4" and (.host | contains(":"))) then error("Invalid \($role) host") else . end
    | {port: $port} + .
    | if .port | type == "number" and floor == . and . >= 1 and . <= 65535 then .
      else error("Invalid \($role) port (expected 1–65535)") end;

def connection($role; $definitions):
    if (.transport != "unix" and has("path")) or (.transport != "rfcomm" and has("channel")) then
        error("Unexpected path or channel for \($role)")
    elif .transport == "stdio" or .transport == "unix" then
        if has("security") or has("host") or has("port") or has("family") or has("channel") then
            error("\($role) uses \(.transport) and has no network settings")
        elif .transport == "unix" then
            .path |= (required_string("Unix socket path") | local_path
                | if utf8bytelength > 107 then
                    error("\($role) Unix socket path is \(utf8bytelength) bytes (maximum 107). Use a shorter private extraction directory or socket name.")
                  else . end)
        else . end
    else
        {security: $definitions.security.default} + .
        | if (.security != "tls" and .security != "legacy") then error("Expected legacy or tls for \($role)")
          elif $role == "app-server" and .security != "legacy" then
              error("Codex app-server has no WSS listener. Select legacy explicitly for plain WS.")
          elif .transport == "rfcomm" then
              if has("family") or has("port") then error("RFCOMM has no IP endpoint") else . end
              | .host |= required_string("Bluetooth address")
              | if .channel | type == "number" and floor == . and . >= 1 and . <= 30 then .
                else error("Expected an RFCOMM channel between 1 and 30") end
          else
              {family: $definitions.ipEndpoint.properties.family.default} + .
              | if $role == "mqttbroker" then ip_endpoint($role; if .security == "tls" then 8883 else 1883 end)
                elif $role == "mqttmcp" then ip_endpoint($role; if .security == "tls" then 3338 else 3337 end)
                elif $role == "app-server" then ip_endpoint($role; 4500)
                else ip_endpoint($role; 4600) end
          end
    end;

# A stdio registration may supply its native config as the first argument pair.
def stdio_args:
    if .transport != "stdio" or (.args | type != "array" or any(.[]; type != "string" or test("\u0000"))) then
        error("mqttmcp.args requires an array of strings and stdio")
    elif .args[0] == "--config-file" then
        if has("config") then error("Specify mqttmcp.config only once")
        else .config = .args[1] | .args = .args[2:] end
    else . end;

def service($role; $definitions):
    $definitions[if $role == "app-server" then "appServer" elif $role == "codex-ui" then "codexUI" else $role end].properties as $properties
    | if type != "object" then error("Missing or invalid \($role) role") else . end
    | {command: $properties.command.default} + .
    | .command |= (required_string("\($role) command") | if contains("/") then local_path else . end)
    | if $role == "controller" or $role == "codex-ui" then .
      else
          {transport: $properties.transport.default} + .
          | .transport as $transport
          | if ($transport | type) != "string" or
               (($properties.transport.enum // [$properties.transport.const]) | index($transport) == null) then
                error("Unsupported transport for \($role)")
            else connection($role; $definitions) end
      end
    | if $role == "mqttmcp" and has("args") then stdio_args else . end
    | if has("config") then .config |= (required_string("\($role) config") | local_path) else . end;

if length != 1 or (.[0] | type) != "object" then error("Expected one deployment object") else .[0] end

| $ARGS.positional as $options
| reduce range(0; $options | length; 3) as $index (.;
    $options[$index + 1] as $property
    | .[$options[$index]][$property] = ($options[$index + 2] | if $property == "port" then tonumber else . end)
  )

| $schema[0]["$defs"] as $definitions
| reduce ["mqttbroker", "mqttmcp", "app-server", "bridge"][] as $role (.;
    .[$role] |= service($role; $definitions)
  )
| if has("controller") then .controller |= service("controller"; $definitions)
  elif .bridge.transport != "stdio" and (has("codex-ui") | not) then error("Missing controller or codex-ui") else . end
| if has("codex-ui") or .bridge.transport == "stdio" and (has("controller") | not) then
      .["codex-ui"] = ((.["codex-ui"] // {}) | service("codex-ui"; $definitions)) else . end
| if .bridge.transport == "stdio" and (.bridge | has("owner") | not) then
      .bridge.owner = (if has("controller") then "controller" else "codex-ui" end) else . end
| if .mqttmcp.agent then .mqttmcp.agent |= (required_string("agent file") | local_path) else . end
| if .bridge.owner == "mqttmcp" then
      if .mqttmcp.agent == null or (.mqttmcp.transport == "stdio" and .["app-server"].transport == "stdio")
      then error("MQTTMCP ownership needs an agent and an independent gateway or app-server") else . end
  elif .bridge.owner and ((.bridge.owner != "controller" and .bridge.owner != "codex-ui") or (has(.bridge.owner) | not))
      then error("Missing bridge owner")
  elif .mqttmcp.agent and (.bridge.transport == "stdio" or .bridge.transport == "rfcomm")
      then error("The agent needs a Unix or IP bridge listener") else . end
| if (.mqttbroker | has("ca") != has("sni")) or (.mqttbroker.ca and .mqttbroker.security != "tls")
  then error("Use ca and sni together with MQTT over TLS") else . end
| if .mqttbroker.ca then .mqttbroker.ca |= (required_string("CA") | local_path) else . end
| reduce ["session","mcp"][] as $section (.;
    ($definitions.mqttmcp.properties[$section].properties | keys) as $allowed
    | if ((.mqttmcp[$section] // {} | keys) - $allowed | length) != 0 then
        error("Unknown native option in " + $section) else . end)
| if has("setup") then
      if .mqttmcp.args or .mqttmcp.mcp."token-file" or .mqttmcp.mcp."agent-token-file" then
          error("Setup manages registration and token files") else . end
      | .setup.directory |= (required_string("private directory") | local_path)
      | .setup.instructions |= (required_string("instruction directory") | local_path)
      | .setup.name |= required_string("scenario name")
      | if .setup | has("thread") then
            .setup.workspace |= (required_string("workspace") | local_path)
            | .["app-server"]["codex-home"] |= required_string("existing profile")
            | $definitions.setup.properties.thread as $id
            | if .setup.thread | required_string("thread") | . != $id.not.const and test($id.pattern)
              then . else error("Expected an existing thread ID") end
        elif .setup.workspace then error("A supplied workspace requires an existing thread")
        else .["app-server"]["codex-home"] = (.setup.directory + "/profile") end
  else . end

| if .["app-server"] | has("codex-home") then
      .["app-server"]["codex-home"] |= (required_string("codex-home") | local_path)
  else . end
| if .bridge | has("endpoint") then
      if .bridge.transport == "ws" and (.bridge.endpoint | required_string("WebSocket endpoint") | startswith("/")) then .
      else error("Expected a WebSocket path starting with /") end
  else . end
