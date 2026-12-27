local same = {
  ["using-mqttmcp-with-aisuite-4"] = true,
  ["inspect-a-message-on-request"] = true,
  ["let-a-reading-start-a-turn"] = true,
  ["making-information-accessible"] = true,
  ["change-applications"] = true,
  ["compare-generation-and-demand"] = true,
  ["the-last-person-at-the-door"] = true,
  ["a-low-flow-alarm"] = true,
  ["two-shades-on-one-roof"] = true,

  ["what-has-already-been-provided"] = true,
  ["stop-the-test-environment"] = true,
  ["keep-a-measurement-history"] = true,
  ["know-whether-a-shade-moved"] = true,
  ["reference-material"] = true,
}

function Header(el)
  local result = el
  if FORMAT == "latex" and el.level > 1 and not same[el.identifier] then
    result = {pandoc.RawBlock('latex', '\\clearpage'), el}
  end

  return result
end

widths = {
  ["figures/greenhouse-monitoring.svg"] = 73,
  ["figures/mqttmcp-overview.svg"] = 78,
  ["figures/greenhouse-access.svg"] = 76,
  ["figures/network-status.svg"] = 61,
  ["figures/inbox-and-latest-value.svg"] = 68,
  ["figures/waiting-for-a-message.svg"] = 72,
  ["figures/observation-policies.svg"] = 81,
  ["figures/energy-observations.svg"] = 56,
  ["figures/conversation-identity.svg"] = 64,
  ["figures/connected-home.svg"] = 78,
  ["figures/home-mqtt-integration.svg"] = 65,
  ["figures/home-departure-context.svg"] = 64,
  ["figures/home-departure-event.svg"] = 63,
  ["figures/pump-alarm-sequence.svg"] = 61,
  ["figures/deferred-observation.svg"] = 72,
  ["figures/inference-context.svg"] = 69,
  ["figures/claude-pump-alarm.svg"] = 81,
  ["figures/greenhouse-shade-targets.svg"] = 96,
  ["figures/three-publications.svg"] = 68,
  ["figures/shade-maintenance.svg"] = 78,
  ["figures/application-responsibilities.svg"] = 76,
  ["figures/greenhouse-specialists.svg"] = 71,
  ["figures/probe-review.svg"] = 78,
  ["figures/application-comparison.svg"] = 79,
  ["figures/site-access.svg"] = 72,
  ["figures/remote-energy-desk.svg"] = 79,
  ["figures/headless-and-managed.svg"] = 72,
  ["figures/controller-handover.svg"] = 73,
  ["figures/desk-review.svg"] = 75,
  ["figures/independent-ai-applications.svg"] = 71,
  ["figures/missing-message.svg"] = 66,
  ["figures/information-lifetime.svg"] = 61,
  ["figures/command-and-feedback.svg"] = 57,
  ["figures/mqtt-application-ecosystem.svg"] = 58,
}
