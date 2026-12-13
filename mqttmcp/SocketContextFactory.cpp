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

#include "SocketContextFactory.h"

#include "lib/Mqtt.h"

#include <core/socket/stream/SocketConnection.h>
#include <iot/mqtt/SocketContext.h>

namespace mqtt::mqttmcp {

    SocketContextFactory::SocketContextFactory(lib::MqttMcp& mqttMcp, const lib::ConfigSession& configSession)
        : mqttMcp(mqttMcp)
        , configSession(configSession) {
    }

    core::socket::stream::SocketContext* SocketContextFactory::create(core::socket::stream::SocketConnection* socketConnection) {
        return new iot::mqtt::SocketContext(socketConnection, new lib::Mqtt(socketConnection->getConnectionName(), mqttMcp, configSession));
    }

} // namespace mqtt::mqttmcp
