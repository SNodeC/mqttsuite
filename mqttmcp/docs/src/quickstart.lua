local page = {
  ["greenhouse-monitoring-and-shade-control"] = true,
  ["the-reference-deployment"] = true,
  ["prerequisites-and-preparation"] = true,
  ["reading-deployment.json"] = true,
  ["prepare-the-local-deployment"] = true,
  ["give-the-greenhouse-its-instructions"] = true,
  ["starting-the-environment"] = true,
  ["terminal-2-start-the-observation-controller"] = true,
  ["receiving-mqtt-measurements-through-mcp"] = true,
  ["terminal-4-publish-the-first-reading"] = true,
  ["interpreting-a-reading-with-ai"] = true,
  ["check-two-probes-with-one-subscription"] = true,
  ["updating-the-conversation-without-inference"] = true,
  ["mqtt-triggered-inference-and-shade-commands"] = true,
  ["verify-all-three-mqtt-outputs"] = true,
  ["open-both-shades-under-cloud"] = true,
  ["how-the-publication-starts-a-turn"] = true,
  ["follow-the-result-back-to-the-greenhouse"] = true,
  ["verify-shutdown-and-prepare-for-another-run"] = true,
}

function Header(el)
  local result = el
  if FORMAT == "latex" and page[el.identifier] then
    result = {pandoc.RawBlock('latex', '\\clearpage'), el}
  end

  return result
end

widths = {
  ["figures/mqttmcp-overview.svg"] = 86,
  ["figures/greenhouse-monitoring.svg"] = 76,
  ["figures/local-deployment.svg"] = 73,
  ["figures/configuration.svg"] = 69,
  ["figures/terminals.svg"] = 89,
  ["figures/startup.svg"] = 68,
  ["figures/greenhouse-topics.svg"] = 76,
  ["figures/observation.svg"] = 72,
  ["figures/inference-context.svg"] = 73,
  ["figures/observation-policies.svg"] = 87,
  ["figures/greenhouse-shade-targets.svg"] = 100,
  ["figures/mqtt-triggered-inference.svg"] = 83,
  ["figures/event-driven-inference.svg"] = 74,
}
