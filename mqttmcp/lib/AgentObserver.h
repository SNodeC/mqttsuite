/* SPDX-License-Identifier: GPL-3.0-or-later */
#pragma once

#include <ai/agent/Observation.h>
#include <core/timer/Timer.h>
#include <cstdint>
#include <functional>
#include <nlohmann/json_fwd.hpp>
#include <string>
#include <string_view>
#include <vector>

namespace ai::openai::codex::frontend {
    class AutonomousController;
}

namespace mqtt::mqttmcp::lib {
    class MqttMcp;
    class ConfigMcp;
    class ConfigSession;
    struct Commission;
    struct Publication;

    class AgentObserver {
    public:
        AgentObserver(ai::openai::codex::frontend::AutonomousController& controller, MqttMcp& server);
        ~AgentObserver();

        void configure(const ConfigMcp& config, const ConfigSession& session);
        void start(std::function<void()> connect);
        std::string change(const std::string& filter, bool desired, std::uint8_t qos);
        void rejected(const std::string& filter);
        void offer(const Publication& publication);
        nlohmann::json status() const;

        std::string transport;
        std::string endpoint;
        int maxBackoff = 60;
        static bool intersects(std::string_view left, std::string_view right);

    private:
        void commission(const std::string& filter, Commission value);
        void save();
        void connect();

        ai::openai::codex::frontend::AutonomousController& controller;
        MqttMcp& server;
        std::vector<std::string> outputs;
        ai::agent::ObservationBinding binding;
        std::uint64_t nextSource = 1;
        char* store = nullptr;
        std::uint64_t matched = 0, ineligible = 0, retainedSkipped = 0, tooLarge = 0, encodingFailed = 0, rejectedCommissions = 0;

        int startupMs = 30000;
        core::timer::Timer deadline;
        std::function<void()> connectBroker;
    };
} // namespace mqtt::mqttmcp::lib
