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

#ifndef MQTTMCP_LIB_MQTTMCP_H
#define MQTTMCP_LIB_MQTTMCP_H

#include <core/timer/Timer.h> // IWYU pragma: keep  // Timer members require a complete type.
#include <iot/mqtt/Mqtt.h>
#include <mcp/Types.h>
#include <mcp/server/Reply.h>
#include <mcp/server/Server.h>

#ifndef DOXYGEN_SHOULD_SKIP_THIS

#include <chrono>
#include <cstddef>
#include <cstdint>
#include <list>
#include <map>
#include <memory>
#include <nlohmann/json.hpp>
#include <string>
#include <vector>

#endif

namespace mcp::server {
    class RequestContext;
    struct ToolCall;
} // namespace mcp::server

namespace iot::mqtt::packets {
    class Publish;
}

namespace mqtt::mqttmcp::lib {
    class Mqtt;
    class ConfigMcp;

    class MqttMcp {
    public:
        MqttMcp(const ConfigMcp& config, mcp::server::Server& server);

        void fail();
        [[nodiscard]] bool failed() const;
        void configure(std::uint8_t defaultQoS);
        void connected(Mqtt& client, bool sessionPresent);
        void rejected(std::uint8_t code);
        void disconnected(const Mqtt& client);
        void published(const iot::mqtt::packets::Publish& publish);
        void acknowledged(std::uint16_t packetIdentifier, std::uint8_t code = 0);

    private:
        using Reply = std::shared_ptr<mcp::server::ToolReply>;
        using Submission = iot::mqtt::Mqtt::Submission;

        struct Subscription {
            bool desired = false;
            std::uint8_t qoS = 0;
            std::string state = "unavailable";
            std::uint8_t granted = 0;
        };

        struct Pending {
            Subscription* subscription = nullptr;
            Reply reply;
            core::timer::Timer timeout;
        };

        struct Publication {
            mcp::Json value;
            std::size_t size;
        };

        struct Wait {
            std::string filter;
            Reply reply;
            std::chrono::steady_clock::time_point deadline;
            core::timer::Timer timeout;
        };

        void registerTools(std::uint8_t defaultQoS, const std::vector<std::string>& publishFilters);
        void registerObservations();
        void offerClaude(const std::string& content);
        void enqueue(const std::string& topic, Publication publication);
        void receive(const mcp::server::ToolCall& call, const Reply& reply, bool peek, unsigned timeout);
        bool deliver(const Reply& reply, const mcp::Json& publication) const;
        void endWait(const mcp::server::ToolReply* request, bool expired);
        void submitted(Submission submission, Subscription* subscription, const Reply& reply, const mcp::server::RequestContext* context);
        void subscribe(const std::string& filter,
                       Subscription& subscription,
                       bool desired,
                       std::uint8_t qoS,
                       const Reply& reply = {},
                       const mcp::server::RequestContext* context = nullptr);

        std::list<Publication> inbox;
        std::list<Wait> waits;
        std::uint64_t received = 0;
        std::uint64_t dropped = 0;
        std::size_t bufferedBytes = 0;

        const ConfigMcp& config;
        mcp::server::Server& server;
        std::map<std::string, mcp::Json> resources;
        mcp::server::Server::NotificationSender claude;
        std::chrono::steady_clock::time_point nextClaudeOffer{};
        std::uint64_t claudeRejected = 0;
        bool failure = false;
        Mqtt* mqtt = nullptr;
        std::uint8_t rejection = 0;
        std::map<std::string, Subscription> subscriptions;
        std::map<std::uint16_t, Pending> pending;
    };

} // namespace mqtt::mqttmcp::lib

#endif // MQTTMCP_LIB_MQTTMCP_H
