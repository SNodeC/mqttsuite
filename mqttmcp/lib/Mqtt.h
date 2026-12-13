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

#ifndef MQTTMCP_LIB_MQTT_H
#define MQTTMCP_LIB_MQTT_H

#include <iot/mqtt/client/Mqtt.h>

#ifndef DOXYGEN_SHOULD_SKIP_THIS

#include <string>

#endif

namespace mqtt::mqttmcp::lib {
    class MqttMcp;
    class ConfigSession;

    class Mqtt : public iot::mqtt::client::Mqtt {
        using Super = iot::mqtt::client::Mqtt;

    public:
        Mqtt(const std::string& connectionName, MqttMcp& mqttMcp, const ConfigSession& configSession);

    private:
        void onConnected() final;
        void onDisconnected() final;
        bool onSignal(int signum) final;
        void onConnack(const iot::mqtt::packets::Connack& connack) final;
        void onConnackRejected(const iot::mqtt::packets::Connack& connack) final;

        void onPublish(const iot::mqtt::packets::Publish& publish) final;
        void onPuback(const iot::mqtt::packets::Puback& packet) final;
        void onPubcomp(const iot::mqtt::packets::Pubcomp& packet) final;
        void onSuback(const iot::mqtt::packets::Suback& packet) final;
        void onUnsuback(const iot::mqtt::packets::Unsuback& packet) final;

        MqttMcp& mqttMcp;
        const ConfigSession& configSession;
    };

} // namespace mqtt::mqttmcp::lib

#endif // MQTTMCP_LIB_MQTT_H
