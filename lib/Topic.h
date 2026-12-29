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

#ifndef MQTTSUITE_LIB_TOPIC_H
#define MQTTSUITE_LIB_TOPIC_H

#include <cstdint>
#include <iot/mqtt/Topic.h>
#include <stdexcept>
#include <string>

namespace mqtt::lib {

    [[nodiscard]] inline iot::mqtt::Topic splitTopic(const std::string& value, std::uint8_t qos) {
        const auto suffix = value.rfind("##");
        if (suffix != std::string::npos) {
            if (value.size() - suffix != 3 || value.back() < '0' || value.back() > '2') {
                throw std::invalid_argument("Expected a complete QoS suffix (##0, ##1 or ##2)");
            }
            qos = static_cast<std::uint8_t>(value.back() - '0');
        }

        return iot::mqtt::Topic(value.substr(0, suffix), qos);
    }

} // namespace mqtt::lib

#endif // MQTTSUITE_LIB_TOPIC_H
