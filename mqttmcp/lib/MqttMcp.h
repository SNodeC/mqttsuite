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

#include <mcp/server/Server.h>

#ifndef DOXYGEN_SHOULD_SKIP_THIS

#include <cstdint>

#endif

namespace mqtt::mqttmcp::lib {
    class Mqtt;

    class MqttMcp {
    public:
        void registerTools(mcp::server::Server& server);
        void connected(Mqtt& client);
        void rejected(std::uint8_t code);
        void disconnected(const Mqtt& client);

    private:
        Mqtt* mqtt = nullptr;
        std::uint8_t rejection = 0;
    };

} // namespace mqtt::mqttmcp::lib

#endif // MQTTMCP_LIB_MQTTMCP_H
