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

#include "ConfigSections.h"
#include "Mqtt.h"
#include "lib/Log.h"

#include <iot/mqtt/Topic.h>
#include <mcp/server/Reply.h>
#include <mcp/server/Results.h>
#include <utils/base64.h>

#ifndef DOXYGEN_SHOULD_SKIP_THIS

#include <algorithm>
#include <optional>
#include <stdexcept>
#include <utility>

#endif

namespace mqtt::mqttmcp::lib {

    using mcp::server::Json;
    using mcp::server::ToolCall;
    using mcp::server::ToolResult;

    static Json objectSchema(const Json& properties, const Json& required = Json::array()) {
        return {{"type", "object"}, {"properties", properties}, {"required", required}, {"additionalProperties", false}};
    }

    static std::string encode(const std::string& bytes) {
        return base64::base64_encode(reinterpret_cast<const unsigned char*>(bytes.data()), bytes.size());
    }

    MqttMcp::MqttMcp(const ConfigMcp& config)
        : config(config) {
    }

    void MqttMcp::registerTools(mcp::server::Server& server, std::uint8_t defaultQoS) {
        const auto publishFilters = config.getAllowPublish();
        for (const auto& filter : config.getAllowSubscribe()) {
            subscriptions.try_emplace(filter);
        }
        for (const auto& filter : config.getSubscribe()) {
            subscriptions[filter].desired = true;
        }
        const auto valid = [](const std::string& filter) {
            return filter.size() <= 256 && iot::mqtt::isValidTopicFilter(filter);
        };
        if (subscriptions.size() > 64 || publishFilters.size() > 64 || !std::ranges::all_of(publishFilters, valid)) {
            throw std::invalid_argument("Use at most 64 valid MQTT filters per direction, each up to 256 bytes");
        }
        for (auto& [filter, subscription] : subscriptions) {
            if (!valid(filter)) {
                throw std::invalid_argument("Invalid or oversized subscription filter");
            }
            subscription.qoS = defaultQoS;
            if (subscription.desired) {
                subscription.state = "unavailable";
            }
        }

        const Json empty = objectSchema(Json::object());
        const Json boolean = {{"type", "boolean"}};
        const Json integer = {{"type", "integer"}};
        const Json string = {{"type", "string"}};
        const Json filterSchema = {{"type", "string"}, {"minLength", 1}, {"maxLength", 256}};
        const Json qos = {{"type", "integer"}, {"minimum", 0}, {"maximum", 2}};
        const Json encoding = {{"type", "string"}, {"enum", {"utf8", "base64"}}};
        const Json readOnly = {{"readOnlyHint", true}, {"openWorldHint", false}};
        const auto outcome = std::make_optional(objectSchema({{"status", string}, {"packetId", integer}, {"grantedQos", qos}}, {"status"}));
        server.tool({.name = "mqtt_status",
                     .description = "Check broker availability, pending acknowledgements and the last connection rejection.",
                     .inputSchema = empty,
                     .outputSchema = std::make_optional(objectSchema({{"connected", boolean}, {"rejection", integer}, {"pending", integer}},
                                                                     {"connected", "rejection", "pending"})),
                     .annotations = readOnly},
                    [this](const ToolCall&, const Reply& reply) {
                        reply->result(
                            ToolResult::json({{"connected", mqtt != nullptr}, {"rejection", rejection}, {"pending", pending.size()}}));
                    });
        server.tool(
            {.name = "mqtt_publish",
             .description = "Publish UTF-8 text or canonical Base64 bytes to a permitted topic. QoS 0 reports local submission. QoS 1 and "
                            "2 wait for broker acknowledgement only. Do not retry unknown outcomes automatically.",
             .inputSchema =
                 objectSchema({{"topic", filterSchema}, {"payload", string}, {"encoding", encoding}, {"qos", qos}, {"retain", boolean}},
                              {"topic", "payload"}),
             .outputSchema = outcome,
             .annotations = {{"readOnlyHint", false}, {"destructiveHint", true}, {"idempotentHint", false}, {"openWorldHint", true}}},
            [this, publishFilters](const ToolCall& call, const Reply& reply) {
                const auto& args = call.arguments;
                const auto topic = args.at("topic").get<std::string>();
                const bool retain = args.value("retain", false);
                const auto payload = args.at("payload").get<std::string>();
                const bool binary = args.value("encoding", "utf8") == "base64";
                const bool ascii = std::ranges::all_of(payload, [](unsigned char c) {
                    return c < 128;
                });
                const auto bytes = binary && ascii ? base64::base64_decode(payload) : payload;
                if ((retain && !config.getAllowRetain()) || !std::ranges::any_of(publishFilters, [&topic](const auto& filter) {
                        return iot::mqtt::matchTopic(topic, filter);
                    })) {
                    reply->result(ToolResult::toolError("Invalid or unauthorized publication"));
                } else if (binary && (!ascii || encode(bytes) != payload)) {
                    reply->result(ToolResult::toolError("Expected canonical Base64"));
                } else if (bytes.size() > 65536 || pending.size() >= 128) {
                    reply->result(ToolResult::toolError("Publication exceeds byte or pending operation limit"));
                } else if (mqtt == nullptr) {
                    reply->result(ToolResult::toolError("NotReady"));
                } else {
                    submitted(mqtt->sendPublish(topic, bytes, args.value("qos", std::uint8_t{0}), retain), nullptr, reply, &call.context);
                }
            });
        server.tool({.name = "mqtt_subscriptions",
                     .description = "List authorized filters, desired interest, requested QoS and broker-confirmed state. Only active "
                                    "entries have grantedQos.",
                     .inputSchema = empty,
                     .outputSchema = std::make_optional(objectSchema(
                         {{"subscriptions",
                           {{"type", "array"},
                            {"items",
                             objectSchema({{"filter", string}, {"desired", boolean}, {"qos", qos}, {"state", string}, {"grantedQos", qos}},
                                          {"filter", "desired", "qos", "state"})}}}},
                         {"subscriptions"})),
                     .annotations = readOnly},
                    [this](const ToolCall&, const Reply& reply) {
                        Json entries = Json::array();
                        for (const auto& [filter, subscription] : subscriptions) {
                            Json entry = {{"filter", filter},
                                          {"desired", subscription.desired},
                                          {"qos", subscription.qoS},
                                          {"state", subscription.state}};
                            if (subscription.state == "active") {
                                entry["grantedQos"] = subscription.granted;
                            }
                            entries.push_back(std::move(entry));
                        }
                        reply->result(ToolResult::json({{"subscriptions", std::move(entries)}}));
                    });
        for (const bool desired : {true, false}) {
            Json properties = {{"filter", filterSchema}};
            if (desired) {
                properties["qos"] = qos;
            }
            server.tool(
                {.name = desired ? "mqtt_subscribe" : "mqtt_unsubscribe",
                 .description = desired
                                    ? "Request one exact authorized filter and wait for SUBACK. Unsubscribe before changing active QoS."
                                    : "Remove interest in one authorized filter and wait for UNSUBACK. Buffered messages remain available.",
                 .inputSchema = objectSchema(properties, {"filter"}),
                 .outputSchema = outcome,
                 .annotations = {{"readOnlyHint", false}, {"destructiveHint", !desired}, {"openWorldHint", true}}},
                [this, desired, defaultQoS](const ToolCall& call, const Reply& reply) {
                    const auto filter = call.arguments.at("filter").get<std::string>();
                    auto it = subscriptions.find(filter);
                    if (it == subscriptions.end()) {
                        reply->result(ToolResult::toolError("Unauthorized subscription filter"));
                    } else if (it->second.state == "pending") {
                        reply->result(ToolResult::toolError("A change to this filter is pending"));
                    } else if (mqtt == nullptr) {
                        reply->result(ToolResult::toolError("NotReady"));
                    } else if (desired && it->second.state == "active") {
                        reply->result(ToolResult::toolError("Already active. Unsubscribe before changing QoS"));
                    } else {
                        subscribe(filter, it->second, desired, call.arguments.value("qos", defaultQoS), reply, &call.context);
                    }
                });
        }
    }

    void MqttMcp::subscribe(const std::string& filter,
                            Subscription& subscription,
                            bool desired,
                            std::uint8_t qoS,
                            const Reply& reply,
                            const mcp::server::RequestContext* context) {
        const auto submission = desired ? mqtt->sendSubscribe({{filter, qoS}}) : mqtt->sendUnsubscribe({filter});
        if (submission.status == Submission::Status::Pending) {
            subscription.desired = desired;
            subscription.qoS = qoS;
            subscription.state = "pending";
        }
        submitted(submission, &subscription, reply, context);
    }

    void
    MqttMcp::submitted(Submission submission, Subscription* subscription, const Reply& reply, const mcp::server::RequestContext* context) {
        using Status = Submission::Status;
        if (submission.status == Status::Pending) {
            const auto id = submission.packetIdentifier;
            auto& operation = pending[id];
            operation.subscription = subscription;
            if (reply) {
                operation.reply = reply;
                operation.timeout = core::timer::Timer::singleshotTimer(
                    [this, id] {
                        auto& current = pending.at(id);
                        if (auto waiting = std::move(current.reply)) {
                            waiting->result(ToolResult::json({{"status", "timeout_unknown"}, {"packetId", id}}));
                        }
                    },
                    config.getAckTimeout() / 1000.0);
                context->onCancel([this, id](auto) {
                    if (auto it = pending.find(id); it != pending.end()) {
                        it->second.timeout.cancel();
                        it->second.reply.reset();
                    }
                });
            }
        } else if (submission.status == Status::Submitted) {
            reply->result(ToolResult::json({{"status", "submitted"}}));
        } else {
            const std::string reason = submission.status == Status::NotReady    ? "NotReady"
                                       : submission.status == Status::Invalid   ? "Invalid"
                                       : submission.status == Status::Exhausted ? "Exhausted"
                                                                                : "Rejected";
            if (reply) {
                reply->result(ToolResult::toolError(reason));
            } else {
                mqttsuite::log::mcpLog().warn() << "Subscription recovery failed: " << reason;
            }
        }
    }

    void MqttMcp::acknowledged(std::uint16_t packetIdentifier, std::uint8_t code) {
        if (auto node = pending.extract(packetIdentifier)) {
            auto& operation = node.mapped();
            operation.timeout.cancel();
            Json result = {{"status", "acknowledged"}, {"packetId", packetIdentifier}};
            if (auto* subscription = operation.subscription) {
                subscription->state = subscription->desired ? (code == 0x80 ? "rejected" : "active") : "inactive";
                if (subscription->state == "active") {
                    subscription->granted = code;
                    result["grantedQos"] = code;
                }
            }
            if (operation.reply) {
                operation.reply->result(code == 0x80 ? ToolResult::toolError("Broker rejected subscription")
                                                     : ToolResult::json(std::move(result)));
            }
        }
    }

    void MqttMcp::connected(Mqtt& client) {
        mqtt = &client;
        rejection = 0;
        for (auto& [filter, subscription] : subscriptions) {
            if (subscription.desired || subscription.state == "unavailable") {
                subscribe(filter, subscription, subscription.desired, subscription.qoS);
            }
        }
    }

    void MqttMcp::rejected(std::uint8_t code) {
        rejection = code;
    }

    void MqttMcp::disconnected(const Mqtt& client) {
        if (mqtt == &client) {
            mqtt = nullptr;
            for (auto& [filter, subscription] : subscriptions) {
                if (subscription.desired || subscription.state == "pending") {
                    subscription.state = "unavailable";
                }
            }
            for (auto& [id, operation] : pending) {
                operation.timeout.cancel();
                if (auto reply = std::move(operation.reply)) {
                    reply->result(ToolResult::json({{"status", "disconnected_unknown"}, {"packetId", id}}));
                }
            }
            pending.clear();
        }
    }

} // namespace mqtt::mqttmcp::lib
