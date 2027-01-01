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

#include "lib/MariaDbStorage.h"
#include "lib/MqttMessage.h" // IWYU pragma: keep
#include "lib/StoragePlan.h"
#include "lib/Topic.h"

#include <core/socket/stream/SocketConnection.h>
#include <iot/mqtt/MqttContext.h>
#include <iot/mqtt/Topic.h>
#include <iot/mqtt/packets/Publish.h>
#include <iot/mqtt/packets/Suback.h>

#ifndef DOXYGEN_SHOULD_SKIP_THIS

#include "lib/Log.h"

#include <stdexcept>
#include <utility>

#endif

namespace mqtt::mqttstore::lib {

    Mqtt::Mqtt(const std::string& connectionName,
               const std::string& clientId,
               std::uint8_t qoSDefault,
               std::uint16_t keepAlive,
               bool cleanSession,
               const std::string& willTopic,
               const std::string& willMessage,
               std::uint8_t willQoS,
               bool willRetain,
               const std::string& username,
               const std::string& password,
               const std::list<std::string>& subTopics,
               MariaDbStorage::ConnectionConfig connectionConfig,
               const std::string& rawTable,
               bool autoCreateRawTable,
               StoragePlan storagePlan,
               const std::string& sessionStoreFileName)
        : iot::mqtt::client::Mqtt(connectionName, clientId, keepAlive, sessionStoreFileName)
        , storage(connectionName, connectionConfig, rawTable, autoCreateRawTable, std::move(storagePlan))
        , qoSDefault(qoSDefault)
        , cleanSession(cleanSession)
        , willTopic(willTopic)
        , willMessage(willMessage)
        , willQoS(willQoS)
        , willRetain(willRetain)
        , username(username)
        , password(password)
        , subTopics(subTopics) {
    }

    void Mqtt::onConnected() {
        sendConnect(cleanSession, willTopic, willMessage, willQoS, willRetain, username, password);
    }

    bool Mqtt::onSignal(int signum) {
        sendDisconnect();

        return Super::onSignal(signum);
    }

    void Mqtt::onConnack(const iot::mqtt::packets::Connack&) {
        try {
            std::list<iot::mqtt::Topic> topics;
            for (const auto& value : subTopics) {
                topics.emplace_back(mqtt::lib::splitTopic(value, qoSDefault));
            }

            if (sendSubscribe(topics).status != Submission::Status::Pending) {
                throw std::invalid_argument("SUBSCRIBE rejected locally, check the filters and session");
            }
        } catch (const std::invalid_argument& error) {
            snode::log::forConnection(*mqttContext->getSocketConnection(), mqttsuite::log::store).error()
                << "SUBSCRIBE failed: " << error.what();
            sendDisconnect();
        }
    }

    void Mqtt::onPublish(const iot::mqtt::packets::Publish& publish) {
        storage.store({.connectionName = connectionName,
                       .topic = publish.getTopic(),
                       .payload = publish.getMessage(),
                       .qoS = publish.getQoS(),
                       .retain = publish.getRetain() != 0,
                       .dup = publish.getDup() != 0,
                       .packetIdentifier = publish.getPacketIdentifier()});
    }

    void Mqtt::onSuback(const iot::mqtt::packets::Suback& suback) {
        mqttsuite::log::reportSuback(
            snode::log::forConnection(*mqttContext->getSocketConnection(), mqttsuite::log::store), suback, subTopics);
    }

} // namespace mqtt::mqttstore::lib
