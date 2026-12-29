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

#include <iot/mqtt/Topic.h>
#include <iot/mqtt/packets/Connack.h>
#include <iot/mqtt/packets/Publish.h>
#include <iot/mqtt/packets/Suback.h>

#ifndef DOXYGEN_SHOULD_SKIP_THIS

#include "lib/Log.h"

#include <cstring>
#include <stdexcept>
#include <utility>
#include <utils/system/signal.h>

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
        mqttsuite::log::storeLog().debug() << "MQTTStore client id: " << clientId;
        mqttsuite::log::storeLog().debug() << "  Keep Alive: " << keepAlive;
        mqttsuite::log::storeLog().debug() << "  Clean Session: " << cleanSession;
        mqttsuite::log::storeLog().debug() << "  Will Topic: " << willTopic;
        mqttsuite::log::storeLog().debug() << "  Will QoS: " << static_cast<std::uint16_t>(willQoS);
        mqttsuite::log::storeLog().debug() << "  Will Retain: " << willRetain;
        mqttsuite::log::storeLog().debug() << "  Username configured: " << (!username.empty());
    }

    void Mqtt::onConnected() {
        mqttsuite::log::storeLog().debug() << "MQTTStore: initiating MQTT session";
        sendConnect(cleanSession, willTopic, willMessage, willQoS, willRetain, username, password);
    }

    bool Mqtt::onSignal(int signum) {
        mqttsuite::log::storeLog().debug() << "MQTTStore: exit due to '" << strsignal(signum) << "' (SIG"
                                           << utils::system::sigabbrev_np(signum) << " = " << signum << ")";
        sendDisconnect();

        return Super::onSignal(signum);
    }

    void Mqtt::onConnack(const iot::mqtt::packets::Connack&) {
        try {
            std::list<iot::mqtt::Topic> topics;
            for (const auto& value : subTopics) {
                const auto& topic = topics.emplace_back(mqtt::lib::splitTopic(value, qoSDefault));
                mqttsuite::log::storeLog().info()
                    << "MQTTStore subscribe: QoS " << static_cast<int>(topic.getQoS()) << " | " << topic.getName();
            }

            if (sendSubscribe(topics).status != Submission::Status::Pending) {
                throw std::invalid_argument("SUBSCRIBE rejected locally, check the filters and session");
            }
        } catch (const std::invalid_argument& error) {
            mqttsuite::log::storeLog().info() << connectionName << " MQTTStore subscription failed: " << error.what();
            sendDisconnect();
        }
    }

    void Mqtt::onPublish(const iot::mqtt::packets::Publish& publish) {
        mqttsuite::log::storeLog().debug() << connectionName << " MQTTStore received publish: topic='" << publish.getTopic()
                                           << "' qos=" << static_cast<std::uint16_t>(publish.getQoS())
                                           << " retain=" << (publish.getRetain() != 0) << " dup=" << (publish.getDup() != 0);

        storage.store({.connectionName = connectionName,
                       .topic = publish.getTopic(),
                       .payload = publish.getMessage(),
                       .qoS = publish.getQoS(),
                       .retain = publish.getRetain() != 0,
                       .dup = publish.getDup() != 0,
                       .packetIdentifier = publish.getPacketIdentifier()});
    }

    void Mqtt::onSuback(const iot::mqtt::packets::Suback& suback) {
        mqttsuite::log::storeLog().debug() << "MQTTStore Suback";

        for (auto returnCode : suback.getReturnCodes()) {
            mqttsuite::log::storeLog().info() << "  r: " << static_cast<int>(returnCode);
        }
    }

} // namespace mqtt::mqttstore::lib
