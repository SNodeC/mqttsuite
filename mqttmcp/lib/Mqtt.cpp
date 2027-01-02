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

#include "Mqtt.h"

#include "ConfigSections.h"
#include "MqttMcp.h"
#include "lib/Log.h"

#include <core/socket/stream/SocketConnection.h>
#include <functional>
#include <ios>
#include <iot/mqtt/MqttContext.h>
#include <iot/mqtt/packets/Connack.h>
#include <iot/mqtt/packets/Puback.h>
#include <iot/mqtt/packets/Pubcomp.h>
#include <iot/mqtt/packets/Suback.h>
#include <iot/mqtt/packets/Unsuback.h>

#ifndef DOXYGEN_SHOULD_SKIP_THIS

#include <list>

#endif

namespace mqtt::mqttmcp::lib {

    Mqtt::Mqtt(const std::string& connectionName, MqttMcp& mqttMcp, const ConfigSession& configSession)
        : iot::mqtt::client::Mqtt(connectionName,
                                  configSession.getClientId(),
                                  configSession.getKeepAlive(),
                                  configSession.getRetainSession() ? configSession.getSessionStore() : "",
                                  [&mqttMcp] {
                                      mqttMcp.fail();
                                  })
        , mqttMcp(mqttMcp)
        , configSession(configSession) {
    }

    void Mqtt::onConnected() {
        sendConnect(!configSession.getRetainSession(), {}, {}, 0, false, configSession.getUsername(), configSession.getPassword());
    }

    void Mqtt::onConnack(const iot::mqtt::packets::Connack& connack) {
        snode::log::forConnection(*mqttContext->getSocketConnection(), mqttsuite::log::mcp).info()
            << "MQTT session accepted  Session present: " << std::boolalpha << connack.getSessionPresent();
        mqttMcp.connected(*this, connack.getSessionPresent());
    }

    void Mqtt::onConnackRejected(const iot::mqtt::packets::Connack& connack) {
        snode::log::forConnection(*mqttContext->getSocketConnection(), mqttsuite::log::mcp).error()
            << "MQTT session rejected  Code: " << static_cast<int>(connack.getReturnCode());
        mqttMcp.rejected(connack.getReturnCode());
        mqttContext->close();
    }

    void Mqtt::onDisconnected() {
        mqttMcp.disconnected(*this);
    }

    void Mqtt::onPublish(const iot::mqtt::packets::Publish& publish) {
        mqttMcp.published(publish);
    }

    void Mqtt::onPuback(const iot::mqtt::packets::Puback& packet) {
        mqttMcp.acknowledged(*this, packet.getPacketIdentifier());
    }

    void Mqtt::onPubcomp(const iot::mqtt::packets::Pubcomp& packet) {
        mqttMcp.acknowledged(*this, packet.getPacketIdentifier());
    }

    void Mqtt::onSuback(const iot::mqtt::packets::Suback& packet) {
        mqttMcp.acknowledged(*this, packet.getPacketIdentifier(), packet.getReturnCodes().front());
    }

    void Mqtt::onUnsuback(const iot::mqtt::packets::Unsuback& packet) {
        mqttMcp.acknowledged(*this, packet.getPacketIdentifier());
    }

    bool Mqtt::onSignal(int signum) {
        sendDisconnect();
        return Super::onSignal(signum);
    }

} // namespace mqtt::mqttmcp::lib
