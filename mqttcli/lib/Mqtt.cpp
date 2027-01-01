/*
 * MQTTSuite - A lightweight MQTT Integration System
 * Copyright (C) Volker Christian <me@vchrist.at>
 *               2022, 2023, 2024, 2025, 2026
 *
 * This program is free software: you can redistribute it and/or modify it
 * under the terms of the GNU General Public License as published by the Free
 * Software Foundation, either version 3 of the License, or (at your option)
 * any later version.
 *
 * This program is distributed in the hope that it will be useful, but WITHOUT
 * ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or
 * FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for
 * more details.
 *
 * You should have received a copy of the GNU General Public License along
 * with this program. If not, see <https://www.gnu.org/licenses/>.
 */

/*
 * MIT License
 *
 * Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal
 * in the Software without restriction, including without limitation the rights
 * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the Software, and to permit persons to whom the Software is
 * furnished to do so, subject to the following conditions:
 *
 * The above copyright notice and this permission notice shall be included in
 * all copies or substantial portions of the Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 * OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
 * THE SOFTWARE.
 */

#include "Mqtt.h"

#include "lib/Topic.h"

#include <core/socket/stream/SocketConnection.h>
#include <iot/mqtt/MqttContext.h>
#include <iot/mqtt/SemanticLog.h>
#include <iot/mqtt/Topic.h>
#include <iot/mqtt/packets/Connack.h>
#include <iot/mqtt/packets/Puback.h>
#include <iot/mqtt/packets/Pubcomp.h>
#include <iot/mqtt/packets/Publish.h>
#include <iot/mqtt/packets/Suback.h>
#include <iot/mqtt/types/String.h>

#ifndef DOXYGEN_SHOULD_SKIP_THIS

#include "lib/Log.h"

#include <iomanip>
#include <list>
#include <nlohmann/json.hpp>
#include <sstream>
#include <stdexcept>
#include <string>

#endif

namespace mqtt::mqttcli::lib {

    Mqtt::Mqtt(const std::string& connectionName,
               const std::string& clientId,
               uint8_t qoSDefault,
               uint16_t keepAlive,
               bool cleanSession,
               const std::string& willTopic,
               const std::string& willMessage,
               uint8_t willQoS,
               bool willRetain,
               const std::string& username,
               const std::string& password,
               const std::list<std::string>& subTopics,
               const std::string& pubTopic,
               const std::string& pubMessage,
               bool pubRetain,
               const std::string& sessionStoreFileName)
        : iot::mqtt::client::Mqtt(connectionName, clientId, keepAlive, sessionStoreFileName)
        , qoSDefault(qoSDefault)
        , cleanSession(cleanSession)
        , willTopic(willTopic)
        , willMessage(willMessage)
        , willQoS(willQoS)
        , willRetain(willRetain)
        , username(username)
        , password(password)
        , subTopics(subTopics)
        , pubTopic(pubTopic)
        , pubMessage(pubMessage)
        , pubRetain(pubRetain) {
    }

    std::set<std::string> Mqtt::unfinished;

    void Mqtt::onConnected() {
        unfinished.insert(mqttContext->getSocketConnection()->getInstanceName());
        sendConnect(cleanSession, willTopic, willMessage, willQoS, willRetain, username, password);
    }

    bool Mqtt::onSignal(int signum) {
        sendDisconnect();

        return Super::onSignal(signum);
    }

    void Mqtt::onConnackRejected(const iot::mqtt::packets::Connack& connack) {
        snode::log::forConnection(*mqttContext->getSocketConnection(), mqttsuite::log::cli).error()
            << "CONNECT refused, code " << static_cast<int>(connack.getReturnCode());
        mqttContext->close();
    }

    void Mqtt::onConnack(const iot::mqtt::packets::Connack&) {
        const auto log = snode::log::forConnection(*mqttContext->getSocketConnection(), mqttsuite::log::cli);
        try {
            const auto destination = mqtt::lib::splitTopic(pubTopic, qoSDefault);
            if (!pubTopic.empty() && !iot::mqtt::isValidTopicName(destination.getName())) {
                throw std::invalid_argument("Invalid publication topic");
            }

            if (!subTopics.empty()) {
                std::list<iot::mqtt::Topic> filters;
                for (const auto& value : subTopics) {
                    filters.emplace_back(mqtt::lib::splitTopic(value, qoSDefault));
                }

                if (sendSubscribe(filters).status != Submission::Status::Pending) {
                    throw std::invalid_argument("SUBSCRIBE rejected locally, check the filters");
                }
            }

            if (!pubTopic.empty()) {
                const auto result = sendPublish(destination.getName(), pubMessage, destination.getQoS(), pubRetain);
                if (result.status != Submission::Status::Pending && result.status != Submission::Status::Submitted) {
                    throw std::invalid_argument("PUBLISH rejected locally");
                }

                if (log.enabled(snode::log::Level::Info)) {
                    auto record = log.info();
                    record << "PUBLISH submitted";
                    iot::mqtt::semantic::publishFields(
                        record, clientId, destination.getName(), destination.getQoS(), pubRetain, false, result.packetIdentifier);
                    record << "\n    Bytes: " << pubMessage.size();
                }
            }
        } catch (const std::invalid_argument& error) {
            refused = true;
            log.error() << error.what();
        }

        finishIfReady();
    }

    void Mqtt::onSuback(const iot::mqtt::packets::Suback& suback) {
        mqttsuite::log::reportSuback(
            snode::log::forConnection(*mqttContext->getSocketConnection(), mqttsuite::log::cli), suback, subTopics);
        for (const auto code : suback.getReturnCodes()) {
            listening |= code <= 2;
            refused |= code == 128;
        }

        finishIfReady();
    }

    void Mqtt::finishIfReady() {
        if (pendingTransactions() == 0) {
            if (!refused) {
                unfinished.erase(mqttContext->getSocketConnection()->getInstanceName());
            }

            if (!listening) {
                sendDisconnect();
            }
        }
    }

    void Mqtt::onPublish(const iot::mqtt::packets::Publish& publish) {
        const auto log = snode::log::forConnection(*mqttContext->getSocketConnection(), mqttsuite::log::cli);
        if (log.enabled(snode::log::Level::Info)) {
            std::ostringstream record;
            record << "PUBLISH received";
            iot::mqtt::semantic::publishFields(record,
                                               clientId,
                                               publish.getTopic(),
                                               publish.getQoS(),
                                               publish.getRetain(),
                                               publish.getDup(),
                                               publish.getPacketIdentifier());

            const auto message = publish.getMessage();
            if (message.empty()) {
                log.info() << record.view() << "\n  Payload: empty (0 bytes)";
            } else if (!iot::mqtt::types::String::isValidUtf8(message) || message.find('\0') != std::string::npos) {
                record << "\n  Payload: binary";
                log.hexDump(snode::log::Level::Info, record.view(), message);
            } else {
                const auto json = nlohmann::json::parse(message, nullptr, false);
                const bool structured = json.is_object() || json.is_array();
                record << "\n  Payload: " << (structured ? "JSON" : "text") << " (" << message.size() << " bytes)\n"
                       << (structured ? json.dump(2) : nlohmann::json(message).dump());
                log.info() << record.view();
            }
        }
    }

    void Mqtt::onPuback(const iot::mqtt::packets::Puback& packet) {
        snode::log::forConnection(*mqttContext->getSocketConnection(), mqttsuite::log::cli).info()
            << "PUBACK received  Packet ID: 0x" << std::hex << std::setfill('0') << std::setw(4) << packet.getPacketIdentifier();
        finishIfReady();
    }

    void Mqtt::onPubcomp(const iot::mqtt::packets::Pubcomp& packet) {
        snode::log::forConnection(*mqttContext->getSocketConnection(), mqttsuite::log::cli).info()
            << "PUBCOMP received  Packet ID: 0x" << std::hex << std::setfill('0') << std::setw(4) << packet.getPacketIdentifier();
        finishIfReady();
    }

} // namespace mqtt::mqttcli::lib
