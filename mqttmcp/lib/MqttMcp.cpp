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

#include "MqttMcp.h"

#include <mcp/server/Reply.h>
#include <mcp/server/Results.h>

namespace mqtt::mqttmcp::lib {

    using mcp::server::Json;
    using mcp::server::ToolResult;

    void MqttMcp::registerTools(mcp::server::Server& server) {
        server.tool({.name = "mqtt_status",
                     .description = "Check broker availability and the last connection rejection before submitting work.",
                     .inputSchema = {{"type", "object"}, {"additionalProperties", false}},
                     .outputSchema = std::make_optional(
                         Json{{"type", "object"},
                              {"properties", {{"connected", {{"type", "boolean"}}}, {"rejection", {{"type", "integer"}}}}},
                              {"required", {"connected", "rejection"}}}),
                     .annotations = {{"readOnlyHint", true}}},
                    [this](const auto&, const auto& reply) {
                        reply->result(ToolResult::json({{"connected", mqtt != nullptr}, {"rejection", rejection}}));
                    });
    }

    void MqttMcp::connected(Mqtt& client) {
        mqtt = &client;
        rejection = 0;
    }

    void MqttMcp::rejected(std::uint8_t code) {
        rejection = code;
    }

    void MqttMcp::disconnected(const Mqtt& client) {
        if (mqtt == &client) {
            mqtt = nullptr;
        }
    }

} // namespace mqtt::mqttmcp::lib
