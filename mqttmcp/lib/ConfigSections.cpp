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

namespace mqtt::mqttmcp::lib {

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
        , agentConfigOpt(setConfigurable(
              addOption("--agent-config", "Enable the agent with this commissioning JSON", "file", CLI::ExistingFile), true))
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
    std::string ConfigMcp::getAgentConfig() const {
        return agentConfigOpt->as<std::string>();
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
