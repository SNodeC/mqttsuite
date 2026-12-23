/* SPDX-License-Identifier: GPL-3.0-or-later */
#pragma once

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <map>
#include <nlohmann/json.hpp>
#include <optional>
#include <string>

namespace mqtt::mqttmcp::lib {
    struct Publication {
        std::string topic;
        std::string payload;
        std::uint8_t qos;
        bool retained;
        bool dup;
        std::uint64_t sequence;
        std::int64_t receivedMs;
        std::chrono::steady_clock::time_point received;

        nlohmann::json document(std::uint64_t id) const;
    };

    struct Commission {
        std::uint64_t source;
        std::string nameSpace;
        std::string name;
        std::uint8_t qos;
        bool retained;
        std::size_t rawBytes;
        std::size_t documentBytes;
        bool configured;
    };

    struct Subscription {
        bool ordinary = false;
        bool agent = false;
        bool desired = false;
        std::uint8_t qoS = 0;
        std::optional<Commission> commission;
        bool withdrawing = false;
        std::uint64_t revision = 0;

        std::string state = "unknown";
        std::optional<std::uint8_t> confirmed;
        std::uint8_t granted = 0;

        std::optional<std::uint8_t> target() const {
            std::optional<std::uint8_t> request;
            if (desired) {
                request = qoS;
            }
            if (commission) {
                request = std::max(request.value_or(0), commission->qos);
            }

            return request;
        }

        bool pending() const {
            return state == "pending" || state == "pending-timeout";
        }

        nlohmann::json view(bool forAgent, bool connected) const {
            const bool wanted = forAgent ? commission.has_value() : desired;
            const auto requested = target();
            const auto roleState = !wanted && requested ? "inactive" : state == "unknown" || (wanted && !connected) ? "unavailable" : state;
            nlohmann::json result{{"desired", wanted},
                                  {"qos", forAgent ? (commission ? commission->qos : 0) : qoS},
                                  {"revision", revision},
                                  {"pending", pending()},
                                  {"state", roleState},
                                  {"reconciliationOutstanding", state == "unavailable" || state == "unknown"}};
            if (forAgent && commission) {
                result["source"] = commission->source;
                result["owner"] = commission->configured ? "configuration" : "agent";
            }
            if (requested) {
                result["effectiveQos"] = *requested;
            }
            if (confirmed) {
                result["appliedQos"] = *confirmed;
                result["grantedQos"] = granted;
            }

            return result;
        }
    };

    using SubscriptionRegistry = std::map<std::string, Subscription>;
} // namespace mqtt::mqttmcp::lib
