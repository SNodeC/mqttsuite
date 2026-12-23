/*
 * MQTTSuite - A lightweight MQTT Integration System
 * Copyright (C) Volker Christian <me@vchrist.at>
 *               2022, 2023, 2024, 2025, 2026
 *
 * This program is free software: you can redistribute it and/or modify it
 * under the terms of the GNU General Public License as published by the Free
 * Software Foundation, either version 3 of the License, or (at your option)
 * any later version.
 */

#include "ConfigSections.h"

#ifdef MQTTMCP_AGENT
#include <algorithm>
#include <charconv>
#include <climits>
#include <iot/mqtt/Topic.h>
#endif

namespace mqtt::mqttmcp::lib {
#ifdef MQTTMCP_AGENT
    using ai::agent::ObservationBinding;
    static constexpr int commissionFields = 8;
#endif

    ConfigSession::ConfigSession(utils::SubCommand* parent)
        : utils::SubCommand(parent, this, "MQTT session")
        , clientIdOpt(setConfigurable(
              addOption(
                  "--client-id", "MQTT client identity (required for persistent sessions)", "string", CLI::TypeValidator<std::string>()),
              true))
        , keepAliveOpt(setConfigurable(
              addOption("--keep-alive", "MQTT keep alive in seconds", "seconds", "60", CLI::TypeValidator<std::uint16_t>()), true))
        , retainSessionOpt(setConfigurable(addFlag("--retain-session{true}",
                                                   "Resume MQTT protocol state using --client-id and --session-store",
                                                   "bool",
                                                   "false",
                                                   CLI::IsMember({"true", "false"})),
                                           true))
        , sessionStoreOpt(setConfigurable(
              addOption("--session-store", "Private session file for this persistent MQTT client", "filename", !CLI::ExistingDirectory),
              true))
        , usernameOpt(setConfigurable(addOption("--username", "MQTT username", "string", CLI::TypeValidator<std::string>()), true))
        , passwordOpt(setConfigurable(addOption("--password", "MQTT password", "string", CLI::TypeValidator<std::string>()), true))
        , qoSOpt(setConfigurable(addOption("--qos", "Default subscription QoS", "uint8_t", "0", CLI::Range(0, 2)), true)) {
    }

    ConfigSession::~ConfigSession() = default;

    std::string ConfigSession::getClientId() const {
        return clientIdOpt->as<std::string>();
    }

    std::uint16_t ConfigSession::getKeepAlive() const {
        return keepAliveOpt->as<std::uint16_t>();
    }

    bool ConfigSession::getRetainSession() const {
        return retainSessionOpt->as<bool>();
    }

    std::string ConfigSession::getSessionStore() const {
        return sessionStoreOpt->as<std::string>();
    }

    std::string ConfigSession::getUsername() const {
        return usernameOpt->as<std::string>();
    }

    std::string ConfigSession::getPassword() const {
        return passwordOpt->as<std::string>();
    }

    std::uint8_t ConfigSession::getQoS() const {
        return qoSOpt->as<std::uint8_t>();
    }

    ConfigMcp::ConfigMcp(utils::SubCommand* parent)
        : mcp::server::Config(parent)
        , transportOpt(setConfigurable(addOption("--transport",
                                                 "Select stdio, http or https (instances mcp-stdio, mcp-http or mcp-https)",
                                                 "stdio|http|https",
                                                 "stdio",
                                                 CLI::IsMember({"stdio", "http", "https"})),
                                       true))
        , brokerOpt(setConfigurable(addOption("--broker",
                                              "Select mqtt or mqtts (instances in-mqtt or in-mqtts)",
                                              "mqtt|mqtts",
                                              "mqtt",
                                              CLI::IsMember({"mqtt", "mqtts"})),
                                    true))
        , tokenFileOpt(setConfigurable(addOption("--token-file",
                                                 "File containing the ordinary consumer bearer token (required for HTTP and HTTPS)",
                                                 "filename",
                                                 CLI::ExistingFile),
                                       true))
#ifdef MQTTMCP_AGENT
        , agentConversationOpt(setConfigurable(
              addOption("--agent-conversation", "Existing thread ID or new", "thread", CLI::TypeValidator<std::string>()), true))
        , agentWorkspaceOpt(setConfigurable(
              addOption("--agent-workspace", "Absolute workspace for a new conversation", "directory", CLI::ExistingDirectory), true))
        , agentInstructionsOpt(setConfigurable(
              addOption("--agent-instructions-file", "Developer instructions for a new conversation", "file", CLI::ExistingFile), true))
        , agentPolicyOpt(setConfigurable(addOption("--agent-policy",
                                                   "Observation delivery policy",
                                                   "display|context|turn",
                                                   ObservationBinding{}.policy,
                                                   CLI::IsMember({"display", "context", "turn"})),
                                         true))
        , agentCapacityOpt(setConfigurable(addOption("--agent-capacity",
                                                     "Pending observations per binding",
                                                     "count",
                                                     ObservationBinding{}.capacity,
                                                     CLI::Range(0, ObservationBinding::maxCapacity)),
                                           true))
        , agentIntervalOpt(setConfigurable(addOption("--agent-interval-ms",
                                                     "Minimum spacing between submissions",
                                                     "milliseconds",
                                                     ObservationBinding{}.intervalMs,
                                                     CLI::Range(ObservationBinding::minInterval, ObservationBinding::maxInterval)),
                                           true))
        , agentAgeOpt(setConfigurable(addOption("--agent-max-age-ms",
                                                "Maximum age at dispatch",
                                                "milliseconds",
                                                ObservationBinding{}.maxAgeMs,
                                                CLI::Range(ObservationBinding::minAge, ObservationBinding::maxAge)),
                                      true))
        , agentBytesOpt(setConfigurable(addOption("--agent-max-bytes",
                                                  "Maximum observation document size",
                                                  "bytes",
                                                  ObservationBinding{}.maxBytes,
                                                  CLI::Range(ObservationBinding::minSize, ObservationBinding::maxSize)),
                                        true))
        , agentReadyFdOpt(setConfigurable(
              addOption("--agent-ready-fd", "Notify this inherited pipe or socket once", "fd", 0, CLI::Range(0, INT_MAX)), true))
        , waitForInferenceOpt(setConfigurable(addOption("--mqtt-wait-for-inference-ms",
                                                        "Initial MQTT wait for inference (0 immediate, -1 indefinite)",
                                                        "milliseconds",
                                                        30000,
                                                        CLI::Range(-1, 3600000)),
                                              true))
        , agentRespawnLimitOpt(setConfigurable(
              addOption("--agent-respawn-limit", "Maximum delay before restarting the private bridge", "seconds", 60, CLI::Range(1, 3600)),
              true))
        , agentAllowSubscribeOpt(setConfigurable(addOption("--agent-allow-subscribe",
                                                           "Permit commissioning this exact MQTT filter (repeatable)",
                                                           "filter",
                                                           CLI::TypeValidator<std::string>()),
                                                 true)
                                     ->take_all())
        , agentCommissionOpt(
              setConfigurable(
                  getAppWithPtr()->add_option(
                      "--agent-commission",
                      [this](const CLI::results_t& fields) {
                          // CLI11 records one entry per argument even for bracketed values. File arrays have none.
                          const auto arguments = std::ranges::count(getAppWithPtr()->parse_order(), agentCommissionOpt);
                          const bool complete = arguments ? fields.size() == commissionFields &&
                                                                std::cmp_equal(arguments, commandCommissions.size() + commissionFields)
                                                          : fields.size() % commissionFields == 0;
                          if (!complete) {
                              const auto index = (arguments ? commandCommissions.size() : fields.size()) / commissionFields;
                              throw CLI::ValidationError("--agent-commission #" + std::to_string(index + 1) + " requires eight fields");
                          }

                          if (arguments) {
                              commandCommissions.insert(commandCommissions.end(), fields.begin(), fields.end());
                          }

                          return true;
                      },
                      "Commission an input (repeatable)"),
                  true)
                  ->type_name("FILTER ID NAMESPACE NAME QOS RETAINED RAW_BYTES DOCUMENT_BYTES")
                  ->expected(0, -1)
                  ->allow_extra_args()
                  ->take_all()
                  ->trigger_on_parse())
        , agentTokenOpt(setConfigurable(
              addOption("--agent-token-file", "Distinct HTTP bearer credential for the agent", "file", CLI::ExistingFile), true))
#endif
        , allowPublishOpt(setConfigurable(addOption("--allow-publish",
                                                    "Permit publishing concrete topics matching this MQTT filter (repeatable)",
                                                    "filter",
                                                    CLI::TypeValidator<std::string>()),
                                          true)
                              ->take_all())
        , allowSubscribeOpt(setConfigurable(addOption("--allow-subscribe",
                                                      "Permit exactly this subscription filter, including its wildcards (repeatable)",
                                                      "filter",
                                                      CLI::TypeValidator<std::string>()),
                                            true)
                                ->take_all())
        , subscribeOpt(setConfigurable(addOption("--subscribe",
                                                 "Permit and subscribe to this filter on startup (repeatable)",
                                                 "filter",
                                                 CLI::TypeValidator<std::string>()),
                                       true)
                           ->take_all())
        , allowRetainOpt(setConfigurable(addFlag("--allow-retain{true}",
                                                 "Allow retained publication on permitted topics",
                                                 "bool",
                                                 "false",
                                                 CLI::IsMember({"true", "false"})),
                                         true))
        , ackTimeoutOpt(setConfigurable(
              addOption("--ack-timeout-ms", "Maximum wait for a broker acknowledgement", "milliseconds", 10000, CLI::Range(1, 300000)),
              true))
        , maxMessagesOpt(setConfigurable(
              addOption("--max-messages", "Inbox publication count limit (oldest dropped first)", "count", 256, CLI::Range(1, 4096)), true))
        , maxBytesOpt(setConfigurable(
              addOption("--max-bytes", "Inbox limit in serialized publication bytes", "bytes", 1048576, CLI::Range(1, 67108864)), true))
        , maxIncomingPayloadBytesOpt(setConfigurable(
              addOption("--max-incoming-payload-bytes", "Decoded payload limit per observation", "bytes", 65536, CLI::Range(0, 16777216)),
              true))
        , maxOutgoingPayloadBytesOpt(setConfigurable(
              addOption("--max-outgoing-payload-bytes", "Decoded payload limit per publish", "bytes", 65536, CLI::Range(0, 16777216)),
              true))
        , maxWaitOpt(setConfigurable(
              addOption("--max-wait-ms", "Maximum and default wait for a publication", "milliseconds", 10000, CLI::Range(1, 300000)), true))
        , resourceOpt(setConfigurable(addOption("--resource",
                                                "Expose the latest observation of an authorized concrete MQTT topic (repeatable)",
                                                "topic",
                                                CLI::TypeValidator<std::string>()),
                                      true)
                          ->take_all())
        , claudeChannelOpt(
              setConfigurable(addOption("--claude-channel",
                                        "Offer live observations of this authorized concrete topic to Claude over stdio (repeatable)",
                                        "topic",
                                        CLI::TypeValidator<std::string>()),
                              true)
                  ->take_all())
        , claudeMinIntervalOpt(setConfigurable(addOption("--claude-min-interval-ms",
                                                         "Minimum time between Claude channel offers across all topics",
                                                         "milliseconds",
                                                         1000,
                                                         CLI::Range(100, 3600000)),
                                               true)) {
        description("MQTT and MCP endpoints, consumer permissions, resources, limits and Origin policy");
#ifdef MQTTMCP_AGENT
        // CLI11 clears the option between occurrences. Publish the validated groups as one array for reads and --write-config.
        finalCallback([this] {
            if (!commandCommissions.empty()) {
                agentCommissionOpt->clear();
                agentCommissionOpt->add_result(std::exchange(commandCommissions, {}));
            }
        });
#endif
    }

    ConfigMcp::~ConfigMcp() = default;

    std::string ConfigMcp::getTransport() const {
        return transportOpt->as<std::string>();
    }

    std::string ConfigMcp::getBroker() const {
        return brokerOpt->as<std::string>();
    }

    std::string ConfigMcp::getTokenFile() const {
        return tokenFileOpt->as<std::string>();
    }

#ifdef MQTTMCP_AGENT
    bool ConfigMcp::hasAgentOptions() const {
        return std::ranges::any_of(getAppWithPtr()->get_options(), [this](const auto* option) {
            return option->count() && (option == waitForInferenceOpt || option->get_name().starts_with("--agent-"));
        });
    }

    ObservationBinding ConfigMcp::getAgentBinding() const {
        return {.conversation = agentConversationOpt->as<std::string>(),
                .policy = agentPolicyOpt->as<std::string>(),
                .maxBytes = agentBytesOpt->as<int>(),
                .maxAgeMs = agentAgeOpt->as<int>(),
                .intervalMs = agentIntervalOpt->as<int>(),
                .workspace = agentWorkspaceOpt->as<std::string>(),
                .capacity = agentCapacityOpt->as<int>()};
    }

    std::string ConfigMcp::getAgentInstructionsFile() const {
        return agentInstructionsOpt->as<std::string>();
    }

    int ConfigMcp::getAgentReadyFd() const {
        const int fd = agentReadyFdOpt->as<int>();

        if (agentReadyFdOpt->count() && fd < 3) {
            throw std::invalid_argument("invalid ready descriptor, expected inherited writer");
        }

        return fd;
    }

    int ConfigMcp::getMqttWaitForInferenceMs() const {
        return waitForInferenceOpt->as<int>();
    }

    int ConfigMcp::getAgentRespawnLimit() const {
        return agentRespawnLimitOpt->as<int>();
    }

    const std::vector<std::string>& ConfigMcp::getAgentAllowSubscribe() const {
        return agentAllowSubscribeOpt->results();
    }

    std::size_t ConfigMcp::getAgentCommissionCount() const {
        return agentCommissionOpt->count() / commissionFields;
    }

    std::pair<std::string, Commission> ConfigMcp::getAgentCommission(std::size_t index) const {
        const auto fields = agentCommissionOpt->results().begin() + index * commissionFields;
        const auto number = [](const std::string& field, const char* name, std::uint64_t minimum, std::uint64_t maximum) {
            std::uint64_t value = 0;
            const auto end = field.data() + field.size();
            const auto parsed = std::from_chars(field.data(), end, value);
            if (parsed.ec != std::errc{} || parsed.ptr != end || value < minimum || value > maximum) {
                throw std::invalid_argument(std::string("Invalid ") + name + " " + field);
            }

            return value;
        };

        if (fields[0].size() > 256 || !iot::mqtt::isValidTopicFilter(fields[0])) {
            throw std::invalid_argument("Invalid filter " + fields[0]);
        }
        if (fields[5] != "true" && fields[5] != "false") {
            throw std::invalid_argument("Expected true or false for retained");
        }

        return {fields[0],
                {number(fields[1], "source ID", 0, UINT64_MAX - 1),
                 fields[2],
                 fields[3],
                 static_cast<std::uint8_t>(number(fields[4], "QoS", 0, 2)),
                 fields[5] == "true",
                 static_cast<std::size_t>(number(fields[6], "raw bytes", 0, ObservationBinding::maxSize)),
                 static_cast<std::size_t>(number(fields[7], "document bytes", 1, agentBytesOpt->as<int>())),
                 true}};
    }

    std::string ConfigMcp::getAgentTokenFile() const {
        return agentTokenOpt->as<std::string>();
    }
#endif

    std::vector<std::string> ConfigMcp::getAllowPublish() const {
        return allowPublishOpt->results();
    }

    std::vector<std::string> ConfigMcp::getAllowSubscribe() const {
        return allowSubscribeOpt->results();
    }

    std::vector<std::string> ConfigMcp::getSubscribe() const {
        return subscribeOpt->results();
    }

    bool ConfigMcp::getAllowRetain() const {
        return allowRetainOpt->as<bool>();
    }

    unsigned ConfigMcp::getAckTimeout() const {
        return ackTimeoutOpt->as<unsigned>();
    }

    std::size_t ConfigMcp::getMaxMessages() const {
        return maxMessagesOpt->as<std::size_t>();
    }

    std::size_t ConfigMcp::getMaxBytes() const {
        return maxBytesOpt->as<std::size_t>();
    }

    std::size_t ConfigMcp::getMaxIncomingPayloadBytes() const {
        return maxIncomingPayloadBytesOpt->as<std::size_t>();
    }

    std::size_t ConfigMcp::getMaxOutgoingPayloadBytes() const {
        return maxOutgoingPayloadBytesOpt->as<std::size_t>();
    }

    unsigned ConfigMcp::getMaxWait() const {
        return maxWaitOpt->as<unsigned>();
    }

    std::vector<std::string> ConfigMcp::getResource() const {
        return resourceOpt->results();
    }

    const std::vector<std::string>& ConfigMcp::getClaudeChannel() const {
        return claudeChannelOpt->results();
    }

    unsigned ConfigMcp::getClaudeMinInterval() const {
        return claudeMinIntervalOpt->as<unsigned>();
    }

} // namespace mqtt::mqttmcp::lib
