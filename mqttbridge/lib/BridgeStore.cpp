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

#include "BridgeStore.h"

#include "config.h"
#include "lib/JsonFile.h"
#include "lib/Log.h"
#include "lib/SSEDistributor.h"

#ifndef DOXYGEN_SHOULD_SKIP_THIS

#include <exception>
#include <filesystem>
#include <fstream>
#include <list>
#include <map>
#include <nlohmann/json-schema.hpp>
#include <stdexcept>
#include <utility>

#endif // DOXYGEN_SHOULD_SKIP_THIS

namespace mqtt::bridge::lib {

#include "bridge-schema.json.h"

    BridgeStore& BridgeStore::instance() {
        static BridgeStore bridgeConfigLoader;

        return bridgeConfigLoader;
    }

    static bool supported(const nlohmann::json& network) {
        const bool tls = network.at("encryption") == "tls";
        const bool websocket = network.at("transport") == "websocket";
        const auto& protocol = network.at("protocol");

        bool enabled = false;
        if (protocol == "in") {
            enabled = tls ? CONFIG_MQTTSUITE_BRIDGE_TLS_IPV4 : CONFIG_MQTTSUITE_BRIDGE_TCP_IPV4;
        } else if (protocol == "in6") {
            enabled = tls ? CONFIG_MQTTSUITE_BRIDGE_TLS_IPV6 : CONFIG_MQTTSUITE_BRIDGE_TCP_IPV6;
        } else if (protocol == "un") {
            enabled = tls ? CONFIG_MQTTSUITE_BRIDGE_UNIX_TLS : CONFIG_MQTTSUITE_BRIDGE_UNIX;
        }

        return enabled && (!websocket || (tls ? CONFIG_MQTTSUITE_BRIDGE_WSS : CONFIG_MQTTSUITE_BRIDGE_WS));
    }

    void BridgeStore::stage(const nlohmann::json& candidate) {
        nlohmann::json validated;
        try {
            validated = candidate.patch(validator.validate(candidate));
        } catch (const std::exception&) {
            throw std::invalid_argument("Check the definition against the bridge schema");
        }

        std::map<std::string, std::string> identities;
        const auto registerName = [&identities](const std::string& name, const std::string& path) {
            const auto [first, unique] = identities.emplace(name, path);
            if (!unique) {
                throw std::invalid_argument("Conflicting names at " + first->second + " and " + path);
            }
        };

        for (const auto& [index, group] : validated.at("bridges").items()) {
            const std::string name = group.at("name");
            const std::string root = "/bridges/" + index;
            registerName(name, root + "/name");

            for (const auto& [member, broker] : group.at("brokers").items()) {
                const std::string path = root + "/brokers/" + member;
                const auto& network = broker.at("network");
                registerName(name + "+" + network.at("instance_name").get<std::string>(), path + "/network/instance_name");

                if (!supported(network)) {
                    throw std::invalid_argument("Client not enabled in this build at " + path + "/network");
                }

                for (const auto& topic : broker.at("topics")) {
                    if (!iot::mqtt::isValidTopicFilter(topic.at("topic").get_ref<const std::string&>())) {
                        throw std::invalid_argument("Invalid MQTT filter at " + path + "/topics");
                    }
                }
            }
        }

        bridgesConfigJsonStaged.swap(validated);
    }

    bool BridgeStore::loadAndValidate(const std::string& fileName) {
        bool success = false;

        try {
            std::ifstream input(fileName);
            if (!input) {
                throw std::invalid_argument("Cannot open the bridge definition");
            }

            validator.set_root_schema(nlohmann::json::parse(bridgeJsonSchemaString));
            stage(nlohmann::json::parse(input));

            this->fileName = fileName;
            activateStaged();
            success = true;
        } catch (const std::invalid_argument& error) {
            mqttsuite::log::bridgeLog().error() << "Bridge startup failed: " << error.what();
        } catch (const std::exception&) {
            mqttsuite::log::bridgeLog().error() << "Cannot read the bridge definition as JSON";
        }

        return success;
    }

    void BridgeStore::patch(const nlohmann::json& jsonPatch) {
        stage(bridgesConfigJsonActive.patch(jsonPatch));
        mqtt::lib::replaceJsonFile(fileName, bridgesConfigJsonStaged);
    }

    void BridgeStore::activateStaged() {
        for (auto& [fullInstanceName, bridge] : bridgeMap) {
            bridge.clear();
        }

        bridgeMap.clear();

        bridgesConfigJsonActive.swap(bridgesConfigJsonStaged);

        for (const nlohmann::json& bridgeConfigJson : bridgesConfigJsonActive["bridges"]) {
            const std::string name = bridgeConfigJson.at("name");
            Bridge& bridge = bridgeMap.emplace(name, Bridge{name, bridgeConfigJson["prefix"], bridgeConfigJson["disabled"]}).first->second;

            for (const nlohmann::json& brokerConfigJson : bridgeConfigJson["brokers"]) {
                std::list<iot::mqtt::Topic> topics;
                for (const nlohmann::json& topicJson : brokerConfigJson["topics"]) {
                    topics.emplace_back(topicJson["topic"], topicJson["qos"]);
                }

                const nlohmann::json& mqtt = brokerConfigJson["mqtt"];
                const nlohmann::json& network = brokerConfigJson["network"];

                const std::string fullInstanceName = name + "+" + network["instance_name"].get<std::string>();

                bridge.addBroker(fullInstanceName,
                                 Broker(bridge,
                                        brokerConfigJson["session_store"],
                                        fullInstanceName,
                                        network["protocol"],
                                        network["encryption"],
                                        network["transport"],
                                        network[network["protocol"]],
                                        mqtt["client_id"],
                                        mqtt["keep_alive"],
                                        mqtt["clean_session"],
                                        mqtt["will_topic"],
                                        mqtt["will_message"],
                                        mqtt["will_qos"],
                                        mqtt["will_retain"],
                                        mqtt["username"],
                                        mqtt["password"],
                                        mqtt["loop_prevention"],
                                        brokerConfigJson["prefix"],
                                        brokerConfigJson["disabled"],
                                        topics));
            }
        }
    }

    const std::map<const std::string, Bridge>& BridgeStore::getBridgeMap() {
        return bridgeMap;
    }

    const nlohmann::json& BridgeStore::getBridgesConfigJson() {
        return bridgesConfigJsonActive;
    }

    void BridgeStore::mqttConnected(Broker& broker, Mqtt* mqtt) const {
        broker.getBridge().addMqtt(mqtt);

        bool allConnected = true;

        for (const auto& [bridgeName, bridge] : bridgeMap) {
            allConnected &= bridge.getAllConnected1();
        }

        if (allConnected) {
            mqtt::bridge::lib::SSEDistributor::instance().bridgesStarted();
        }
    }

    void BridgeStore::mqttDisconnected(Broker& broker, Mqtt* mqtt) const {
        broker.getBridge().removeMqtt(mqtt);
    }

    Broker* BridgeStore::getBroker(const std::string& fullInstanceName) {
        const auto group = bridgeMap.find(fullInstanceName.substr(0, fullInstanceName.find('+')));

        return group == bridgeMap.end() ? nullptr : group->second.getBroker(fullInstanceName);
    }

} // namespace mqtt::bridge::lib
