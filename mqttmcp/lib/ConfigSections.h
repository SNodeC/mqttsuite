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

#ifndef MQTTMCP_LIB_CONFIGSECTIONS_H
#define MQTTMCP_LIB_CONFIGSECTIONS_H

#ifdef MQTTMCP_AGENT
#include "SubscriptionRegistry.h"

#include <ai/agent/Observation.h>
#include <utility>
#endif

#include <mcp/server/Config.h>
#include <utils/SubCommand.h>

#ifndef DOXYGEN_SHOULD_SKIP_THIS

#include <cstddef>
#include <cstdint>
#include <string>
#include <string_view>
#include <vector>

#endif

namespace mqtt::mqttmcp::lib {

    class ConfigSession : public utils::SubCommand {
    public:
        constexpr static std::string_view NAME{"session"};
        constexpr static std::string_view DESCRIPTION{"MQTT session behavior"};

        explicit ConfigSession(utils::SubCommand* parent);
        ~ConfigSession() override;

        [[nodiscard]] std::string getClientId() const;
        [[nodiscard]] std::uint16_t getKeepAlive() const;
        [[nodiscard]] bool getRetainSession() const;
        [[nodiscard]] std::string getSessionStore() const;
        [[nodiscard]] std::string getUsername() const;
        [[nodiscard]] std::string getPassword() const;
        [[nodiscard]] std::uint8_t getQoS() const;

    private:
        CLI::Option* clientIdOpt;
        CLI::Option* keepAliveOpt;
        CLI::Option* retainSessionOpt;
        CLI::Option* sessionStoreOpt;
        CLI::Option* usernameOpt;
        CLI::Option* passwordOpt;
        CLI::Option* qoSOpt;
    };

    class ConfigMcp : public mcp::server::Config {
    public:
        explicit ConfigMcp(utils::SubCommand* parent);
        ~ConfigMcp() override;

        [[nodiscard]] std::string getTransport() const;
        [[nodiscard]] std::string getBroker() const;
        [[nodiscard]] std::string getTokenFile() const;
#ifdef MQTTMCP_AGENT
        [[nodiscard]] bool hasAgentOptions() const;
        [[nodiscard]] ai::agent::ObservationBinding getAgentBinding() const;
        [[nodiscard]] std::string getAgentInstructionsFile() const;
        [[nodiscard]] int getAgentReadyFd() const;
        [[nodiscard]] int getMqttWaitForInferenceMs() const;
        [[nodiscard]] int getAgentRespawnLimit() const;
        [[nodiscard]] const std::vector<std::string>& getAgentAllowSubscribe() const;
        [[nodiscard]] std::size_t getAgentCommissionCount() const;
        [[nodiscard]] std::pair<std::string, Commission> getAgentCommission(std::size_t index) const;
        [[nodiscard]] std::string getAgentTokenFile() const;
#endif
        [[nodiscard]] std::vector<std::string> getAllowPublish() const;
        [[nodiscard]] std::vector<std::string> getAllowSubscribe() const;
        [[nodiscard]] std::vector<std::string> getSubscribe() const;
        [[nodiscard]] bool getAllowRetain() const;
        [[nodiscard]] unsigned getAckTimeout() const;
        [[nodiscard]] std::size_t getMaxMessages() const;
        [[nodiscard]] std::size_t getMaxBytes() const;
        [[nodiscard]] std::size_t getMaxIncomingPayloadBytes() const;
        [[nodiscard]] std::size_t getMaxOutgoingPayloadBytes() const;
        [[nodiscard]] unsigned getMaxWait() const;
        [[nodiscard]] std::vector<std::string> getResource() const;
        [[nodiscard]] const std::vector<std::string>& getClaudeChannel() const;
        [[nodiscard]] unsigned getClaudeMinInterval() const;

    private:
        CLI::Option* transportOpt;
        CLI::Option* brokerOpt;
        CLI::Option* tokenFileOpt;
#ifdef MQTTMCP_AGENT
        CLI::Option* agentConversationOpt;
        CLI::Option* agentWorkspaceOpt;
        CLI::Option* agentInstructionsOpt;
        CLI::Option* agentPolicyOpt;
        CLI::Option* agentCapacityOpt;
        CLI::Option* agentIntervalOpt;
        CLI::Option* agentAgeOpt;
        CLI::Option* agentBytesOpt;
        CLI::Option* agentReadyFdOpt;
        CLI::Option* waitForInferenceOpt;
        CLI::Option* agentRespawnLimitOpt;
        CLI::Option* agentAllowSubscribeOpt;
        std::vector<std::string> commandCommissions;
        CLI::Option* agentCommissionOpt;
        CLI::Option* agentTokenOpt;
#endif
        CLI::Option* allowPublishOpt;
        CLI::Option* allowSubscribeOpt;
        CLI::Option* subscribeOpt;
        CLI::Option* allowRetainOpt;
        CLI::Option* ackTimeoutOpt;
        CLI::Option* maxMessagesOpt;
        CLI::Option* maxBytesOpt;
        CLI::Option* maxIncomingPayloadBytesOpt;
        CLI::Option* maxOutgoingPayloadBytesOpt;
        CLI::Option* maxWaitOpt;
        CLI::Option* resourceOpt;
        CLI::Option* claudeChannelOpt;
        CLI::Option* claudeMinIntervalOpt;
    };

} // namespace mqtt::mqttmcp::lib

#endif // MQTTMCP_LIB_CONFIGSECTIONS_H
