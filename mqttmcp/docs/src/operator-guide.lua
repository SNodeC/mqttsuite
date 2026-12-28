labels = {
  [1] = "Preparation",
  [5] = "Deployments",
  [10] = "Operation",
  [13] = "Diagnosis and recovery",
  [15] = "Reference",
}

columnWidth = 0.34
optionWidth = 0.4

widths = {
  ["figures/prepared-case.svg"] = 71,
  ["figures/mqttmcp-peers.svg"] = 61.5,
  ["figures/deployment-selection.svg"] = 65.8,
  ["figures/process-ownership.svg"] = 61.2,
  ["figures/operational-directories.svg"] = 75.3,
  ["figures/mqttmcp-runtime.svg"] = 66,
  ["figures/bootstrap-resolution.svg"] = 67.2,
  ["figures/application-trust.svg"] = 58.8,
  ["figures/ordinary-inbox.svg"] = 77,
  ["figures/local-display.svg"] = 74,
  ["figures/existing-broker.svg"] = 69.1,
  ["figures/mqttmcp-service.svg"] = 73.0,
  ["figures/shared-inbox.svg"] = 67.6,
  ["figures/distributed-mqttmcp.svg"] = 65.3,
  ["figures/app-server-ownership.svg"] = 65.4,
  ["figures/meter-gateway.svg"] = 63,
  ["figures/distributed-startup.svg"] = 66.6,
  ["figures/independent-agents.svg"] = 67,
  ["figures/headless-and-managed.svg"] = 79.7,
  ["figures/bridge-ownership.svg"] = 63.9,
  ["figures/claude-deployments.svg"] = 63.8,
  ["figures/greenhouse-grants.svg"] = 72,
  ["figures/observation-binding.svg"] = 66.8,
  ["figures/queued-reading.svg"] = 77,
  ["figures/agent-handover.svg"] = 66,
  ["figures/process-supervision.svg"] = 66.6,
  ["figures/controlled-shutdown.svg"] = 65.2,
  ["figures/operational-evidence.svg"] = 64.4,
  ["figures/measurement-turn.svg"] = 62,
  ["figures/restart-recovery.svg"] = 64.6,
  ["figures/revoked-observation.svg"] = 69,
}

-- Keep one copyable JSON document in Markdown and HTML. In print each code
-- panel has a fixed height, so paginate this listing at source line boundaries.
function Blocks(blocks)
  local result = pandoc.List()
  for _, block in ipairs(blocks) do
    if FORMAT == "latex" and block.t == "CodeBlock" and block.classes:includes("json") and block.text:find('"$defs"', 1, true) then
      local lines = pandoc.List()
      for line in (block.text .. "\n"):gmatch("(.-)\n") do
        lines:insert(line)
      end

      for start = 1, #lines, 38 do
        local last = math.min(start + 37, #lines)
        local title = start == 1 and "" or [[\clearpage]]
        result:insert(pandoc.RawBlock("latex", title .. string.format(
          [[\noindent\textbf{deployment.schema.json \enspace · \enspace lines %d–%d}\par\fvset{breaklines=true,breakanywhere=true}]], start, last)))
        result:insert(pandoc.CodeBlock(table.concat(lines, "\n", start, last)))
      end
    else
      result:insert(block)
    end
  end

  return result
end
