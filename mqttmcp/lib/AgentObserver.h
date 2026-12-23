/* SPDX-License-Identifier: GPL-3.0-or-later */
#pragma once

#include "SubscriptionRegistry.h"

#include <ai/agent/Observation.h>
#include <core/timer/Timer.h>
#include <functional>
#include <vector>

namespace ai::openai::codex::frontend {
    class AutonomousController;
}

namespace mqtt::mqttmcp::lib {
    class MqttMcp;
    class ConfigMcp;
    class ConfigSession;
    class AgentObserver {
    public:
        AgentObserver(ai::openai::codex::frontend::AutonomousController& controller, MqttMcp& server);
        ~AgentObserver();

        void configure(const ConfigMcp& config, const ConfigSession& session, std::string socket);
        void start(std::function<void()> connect);
        std::string change(const std::string& filter, bool desired, std::uint8_t qos);
        std::string rejected(const std::string& filter);
        void offer(const Publication& publication);
        nlohmann::json status() const;

    private:
        static bool intersects(std::string_view left, std::string_view right);

        void commission(const std::string& filter, Commission value, bool persist = false);
        void restore();
        void save(const std::string& changed = {}, const Commission* replacement = nullptr) const;
        void connect();
        bool checkWorkspace(const std::string& path);

        ai::openai::codex::frontend::AutonomousController& controller;
        MqttMcp& server;
        std::vector<std::string> outputs;
        ai::agent::ObservationBinding binding;
        std::uint64_t nextSource = 1;
        std::string store;
        std::vector<std::string> privateFiles;
        std::uint64_t matched = 0, ineligible = 0, retainedSkipped = 0, tooLarge = 0, encodingFailed = 0, rejectedCommissions = 0;

        int waitForInferenceMs = 0;
        core::timer::Timer deadline;
        std::function<void()> connectBroker;
    };
} // namespace mqtt::mqttmcp::lib
