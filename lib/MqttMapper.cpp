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

#include "MqttMapper.h"

#include "MqttMapperPlugin.h"

#include <core/DynamicLoader.h>
#include <iot/mqtt/Topic.h>

#ifndef DOXYGEN_SHOULD_SKIP_THIS

#include <exception>
#include <nlohmann/json-schema.hpp>

#ifdef __GNUC__
#pragma GCC diagnostic push
#ifdef __has_warning
#if __has_warning("-Wcovered-switch-default")
#pragma GCC diagnostic ignored "-Wcovered-switch-default"
#endif
#if __has_warning("-Wnrvo")
#pragma GCC diagnostic ignored "-Wnrvo"
#endif
#if __has_warning("-Wsuggest-override")
#pragma GCC diagnostic ignored "-Wsuggest-override"
#endif
#if __has_warning("-Wmissing-noreturn")
#pragma GCC diagnostic ignored "-Wmissing-noreturn"
#endif
#if __has_warning("-Wdeprecated-copy-with-user-provided-dtor")
#pragma GCC diagnostic ignored "-Wdeprecated-copy-with-user-provided-dtor"
#endif
#endif
#endif
#include "inja.hpp"
#ifdef __GNUC_
#pragma GCC diagnostic pop
#endif

#include "lib/Log.h"

#include <algorithm>
#include <ios>
#include <nlohmann/json.hpp>
#include <stdexcept>
#include <utility>
#include <vector>

#endif

namespace mqtt::lib {

#include "mapping-schema.json.h" // definition of 'static const std::string mappingJsonSchemaString;'

    const nlohmann::json_schema::json_validator
        MqttMapper::validator(nlohmann::json::parse(mappingJsonSchemaString), nullptr, nlohmann::json_schema::default_string_format_check);

    MqttMapper::MqttMapper()
        : injaEnvironment(new inja::Environment) {
        load({});
    }

    MqttMapper::~MqttMapper() {
        delete injaEnvironment;

        for (void* pluginHandle : pluginHandles) {
            core::DynamicLoader::dlClose(pluginHandle);
        }
    }

    const std::string& MqttMapper::getSchema() {
        return mappingJsonSchemaString;
    }

    bool MqttMapper::setMapping(nlohmann::json mappingJson, const std::function<void()>& beforeActivate) {
        MqttMapper candidate;
        candidate.load(mappingJson);
        const bool mustReconnect = this->mappingJson.at("connection") != candidate.mappingJson.at("connection");

        if (beforeActivate) {
            beforeActivate();
        }

        this->mappingJson.swap(candidate.mappingJson);
        mappingJsonUnpatched.swap(candidate.mappingJsonUnpatched);
        pluginHandles.swap(candidate.pluginHandles);
        std::swap(injaEnvironment, candidate.injaEnvironment);

        return mustReconnect;
    }

    void MqttMapper::load(const nlohmann::json& mappingJson) {
        try {
            this->mappingJson = mappingJson.patch(validator.validate(mappingJson));
            mappingJsonUnpatched = mappingJson.empty() ? this->mappingJson : mappingJson;
        } catch (const std::exception&) {
            throw std::invalid_argument("Check the mapping against the schema");
        }

        if (this->mappingJson.at("mapping").contains("plugins")) {
            for (const nlohmann::json& pluginJson : this->mappingJson["mapping"]["plugins"]) {
                const std::string plugin = pluginJson;

                void* handle = core::DynamicLoader::dlOpen(plugin);

                if (handle != nullptr) {
                    pluginHandles.push_back(handle);

                    const std::vector<mqtt::lib::Function>* loadedFunctions =
                        static_cast<std::vector<mqtt::lib::Function>*>(core::DynamicLoader::dlSym(handle, "functions"));
                    if (loadedFunctions != nullptr) {
                        for (const mqtt::lib::Function& function : *loadedFunctions) {
                            if (function.numArgs >= 0) {
                                injaEnvironment->add_callback(function.name, function.numArgs, function.function);
                            } else {
                                injaEnvironment->add_callback(function.name, function.function);
                            }
                        }
                    }

                    const std::vector<mqtt::lib::VoidFunction>* loadedVoidFunctions =
                        static_cast<std::vector<mqtt::lib::VoidFunction>*>(core::DynamicLoader::dlSym(handle, "voidFunctions"));
                    if (loadedVoidFunctions != nullptr) {
                        for (const mqtt::lib::VoidFunction& voidFunction : *loadedVoidFunctions) {
                            if (voidFunction.numArgs >= 0) {
                                injaEnvironment->add_void_callback(voidFunction.name, voidFunction.numArgs, voidFunction.function);
                            } else {
                                injaEnvironment->add_void_callback(voidFunction.name, voidFunction.function);
                            }
                        }
                    }

                    if (loadedFunctions == nullptr && loadedVoidFunctions == nullptr) {
                        throw std::runtime_error("Mapping plugin has no callback table");
                    }
                } else {
                    throw std::runtime_error("Cannot load mapping plugin");
                }
            }
        }
    }

    const nlohmann::json& MqttMapper::getMapping() const {
        return mappingJsonUnpatched;
    }

    std::string MqttMapper::getClientId() const {
        return mappingJson["connection"]["client_id"];
    }

    uint16_t MqttMapper::getKeepAlive() const {
        return mappingJson["connection"]["keep_alive"];
    }

    uint64_t MqttMapper::getRevision() const {
        return mappingJson["meta"]["revision"];
    }

    MqttMapper::ConnectParameter MqttMapper::getConnectPayload() const {
        const nlohmann::json& connectionJson = mappingJson["connection"];

        return std::make_tuple(connectionJson["clean_session"],
                               connectionJson["will_topic"],
                               connectionJson["will_message"],
                               connectionJson["will_qos"],
                               connectionJson["will_retain"],
                               connectionJson["username"],
                               connectionJson["password"]);
    }

    std::list<iot::mqtt::Topic> MqttMapper::extractSubscriptions() const {
        std::list<iot::mqtt::Topic> topicList;

        extractSubscriptions(mappingJson["mapping"], "", topicList);

        return topicList;
    }

    MqttMapper::MappedPublishes MqttMapper::getMappings(const iot::mqtt::packets::Publish& publish) {
        MappedPublishes mappedPublishes;
        if (mappingJson.contains("mapping") && !mappingJson["mapping"].empty()) {
            nlohmann::json matchingTopicLevel = findMatchingTopicLevel(mappingJson["mapping"]["topic_level"], publish.getTopic());

            if (!matchingTopicLevel.empty()) {
                const nlohmann::json& subscription = matchingTopicLevel["subscription"];

                if (subscription.contains("static")) {
                    getStaticMappings(subscription["static"], publish, mappedPublishes);
                }

                if (subscription.contains("value")) {
                    nlohmann::json json;
                    json["message"] = publish.getMessage();

                    getTemplateMappings(subscription["value"], json, publish, mappedPublishes);
                }

                if (subscription.contains("json")) {
                    try {
                        nlohmann::json json;
                        json["message"] = nlohmann::json::parse(publish.getMessage());

                        getTemplateMappings(subscription["json"], json, publish, mappedPublishes);
                    } catch (const nlohmann::json::parse_error& e) {
                        mqttsuite::log::mappingLog().debug()
                            << "Invalid JSON input at byte " << e.byte << "  Topic: " << nlohmann::json(publish.getTopic());
                    }
                }
            }
        }

        return mappedPublishes;
    }

    const nlohmann::json MqttMapper::validate(const nlohmann::json& json) {
        return validator.validate(json);
    }

    const nlohmann::json MqttMapper::validate(const nlohmann::json& json, nlohmann::json_schema::basic_error_handler& err) {
        return validator.validate(json, err);
    }

    void MqttMapper::extractSubscription(const nlohmann::json& topicLevelJson,
                                         const std::string& topic,
                                         std::list<iot::mqtt::Topic>& topicList) {
        const std::string name = topicLevelJson["name"];

        if (topicLevelJson.contains("subscription")) {
            const uint8_t qoS = topicLevelJson["subscription"]["qos"];

            topicList.emplace_back(topic + ((topic.empty() || topic == "/") && !name.empty() ? "" : "/") + name, qoS);
        }

        if (topicLevelJson.contains("topic_level")) {
            extractSubscriptions(topicLevelJson, topic + ((topic.empty() || topic == "/") && !name.empty() ? "" : "/") + name, topicList);
        }
    }

    void
    MqttMapper::extractSubscriptions(const nlohmann::json& mappingJson, const std::string& topic, std::list<iot::mqtt::Topic>& topicList) {
        if (mappingJson.contains("topic_level")) {
            const nlohmann::json& topicLevels = mappingJson["topic_level"];

            if (topicLevels.is_object()) {
                extractSubscription(topicLevels, topic, topicList);
            } else {
                for (const nlohmann::json& topicLevel : topicLevels) {
                    extractSubscription(topicLevel, topic, topicList);
                }
            }
        }
    }

    nlohmann::json MqttMapper::findMatchingTopicLevel(const nlohmann::json& topicLevel, const std::string& topic) const {
        nlohmann::json foundTopicLevel;

        if (topicLevel.is_object()) {
            const std::string::size_type slashPosition = topic.find('/');
            const std::string topicLevelName = topic.substr(0, slashPosition);

            if (topicLevel["name"] == "#") {
                foundTopicLevel = topicLevel;
            } else if (topicLevel["name"] == topicLevelName || topicLevel["name"] == "+") {
                if (slashPosition == std::string::npos) {
                    foundTopicLevel = topicLevel;

                    if (!topicLevel.contains("subscription") && topicLevel.contains("topic_level")) {
                        const nlohmann::json& childTopicLevel = topicLevel["topic_level"];

                        if (childTopicLevel.is_object()) {
                            if (childTopicLevel["name"] == "#") {
                                foundTopicLevel = childTopicLevel;
                            }
                        } else if (childTopicLevel.is_array()) {
                            for (auto childTopicLevelEntry = childTopicLevel.cbegin();
                                 childTopicLevelEntry != childTopicLevel.cend() && foundTopicLevel == topicLevel;
                                 ++childTopicLevelEntry) {
                                if ((*childTopicLevelEntry)["name"] == "#") {
                                    foundTopicLevel = *childTopicLevelEntry;
                                }
                            }
                        }
                    }
                } else if (topicLevel.contains("topic_level")) {
                    foundTopicLevel = findMatchingTopicLevel(topicLevel["topic_level"], topic.substr(slashPosition + 1));
                }
            }
        } else if (topicLevel.is_array()) {
            for (auto topicLevelEntry = topicLevel.cbegin(); topicLevelEntry != topicLevel.cend() && foundTopicLevel.empty();
                 ++topicLevelEntry) {
                foundTopicLevel = findMatchingTopicLevel(*topicLevelEntry, topic);
            }
        }

        return foundTopicLevel;
    }

    void
    MqttMapper::getMappedTemplate(const nlohmann::json& templateMapping, nlohmann::json& json, MappedPublishes& mappedPublishes) const {
        const std::string& mappingTemplate = templateMapping["mapping_template"];
        const std::string& mappedTopic = templateMapping["mapped_topic"];

        try {
            // Render topic
            const std::string renderedTopic = injaEnvironment->render(mappedTopic, json);
            json["mapped_topic"] = renderedTopic;

            try {
                // Render message
                const std::string renderedMessage = injaEnvironment->render(mappingTemplate, json);

                const nlohmann::json& suppressions = templateMapping["suppressions"];
                const bool retain = templateMapping["retain"];

                if (suppressions.empty() || std::find(suppressions.begin(), suppressions.end(), renderedMessage) == suppressions.end() ||
                    (retain && renderedMessage.empty())) {
                    const uint8_t qoS = templateMapping["qos"];
                    const double delay = templateMapping["delay"];

                    getMappedMessage(renderedTopic, renderedMessage, qoS, retain, delay, mappedPublishes);
                } else {
                    mqttsuite::log::mappingLog().debug()
                        << "Mapping suppressed  Input: " << json["topic"] << "  Output: " << nlohmann::json(renderedTopic);
                }
            } catch (const inja::InjaError& e) {
                mqttsuite::log::mappingLog().warn() << "Cannot render payload  Input: " << json["topic"]
                                                    << "  Template position: " << e.location.line << ":" << e.location.column;
            }
        } catch (const inja::InjaError& e) {
            mqttsuite::log::mappingLog().warn() << "Cannot render topic  Input: " << json["topic"]
                                                << "  Template position: " << e.location.line << ":" << e.location.column;
        }
    }

    void MqttMapper::getTemplateMappings(const nlohmann::json& templateMapping,
                                         nlohmann::json& json,
                                         const iot::mqtt::packets::Publish& publish,
                                         MappedPublishes& mappedPublishes) const {
        json["topic"] = publish.getTopic();
        json["qos"] = publish.getQoS();
        json["retain"] = publish.getRetain();
        json["package_identifier"] = publish.getPacketIdentifier();

        try {
            if (templateMapping.is_object()) {
                getMappedTemplate(templateMapping, json, mappedPublishes);
            } else {
                for (const nlohmann::json& concreteTemplateMapping : templateMapping) {
                    getMappedTemplate(concreteTemplateMapping, json, mappedPublishes);
                }
            }
        } catch (const nlohmann::json::exception&) {
            mqttsuite::log::mappingLog().warn() << "Invalid template data  Topic: " << nlohmann::json(publish.getTopic());
        }
    }

    void MqttMapper::getStaticMappings(const nlohmann::json& staticMapping,
                                       const iot::mqtt::packets::Publish& publish,
                                       MappedPublishes& mappedPublishes) {
        if (staticMapping.is_object()) {
            getMappedMessage(staticMapping, publish, mappedPublishes);
        } else if (staticMapping.is_array()) {
            for (const nlohmann::json& concreteStaticMapping : staticMapping) {
                getMappedMessage(concreteStaticMapping, publish, mappedPublishes);
            }
        }
    }

    void MqttMapper::getMappedMessage(
        const std::string& topic, const std::string& message, uint8_t qoS, bool retain, double delay, MappedPublishes& mappedPublishes) {
        const auto log = mqttsuite::log::mappingLog();
        if (log.enabled(snode::log::Level::Debug)) {
            auto record = log.debug();
            record << "Mapping prepared  Topic: " << nlohmann::json(topic) << "  QoS: " << static_cast<unsigned>(qoS)
                   << "  Retain: " << std::boolalpha << retain;
            if (delay >= 0.0) {
                record << "  Delay: " << delay << " s";
            }
        }

        if (delay < 0.0) {
            std::get<0>(mappedPublishes).emplace_back(0, topic, message, qoS, false, retain);
        } else {
            std::get<1>(mappedPublishes).push_back({delay, iot::mqtt::packets::Publish(0, topic, message, qoS, false, retain)});
        }
    }

    void MqttMapper::getMappedMessage(const nlohmann::json& staticMapping,
                                      const iot::mqtt::packets::Publish& publish,
                                      MappedPublishes& mappedPublishes) {
        const nlohmann::json& messageMapping = staticMapping["message_mapping"];

        if (messageMapping.is_object()) {
            if (messageMapping["message"] == publish.getMessage()) {
                getMappedMessage(staticMapping["mapped_topic"],
                                 messageMapping["mapped_message"],
                                 staticMapping["qos"],
                                 staticMapping["retain"],
                                 staticMapping["delay"],
                                 mappedPublishes);
            } else {
                mqttsuite::log::mappingLog().trace() << "No matching value  Topic: " << nlohmann::json(publish.getTopic());
            }
        } else {
            const nlohmann::json::const_iterator matchedMessageMappingIterator =
                std::find_if(messageMapping.begin(), messageMapping.end(), [&publish](const nlohmann::json& messageMappingCandidat) {
                    return messageMappingCandidat["message"] == publish.getMessage();
                });

            if (matchedMessageMappingIterator != messageMapping.end()) {
                getMappedMessage(staticMapping["mapped_topic"],
                                 (*matchedMessageMappingIterator)["mapped_message"],
                                 staticMapping["qos"],
                                 staticMapping["retain"],
                                 staticMapping["delay"],
                                 mappedPublishes);
            } else {
                mqttsuite::log::mappingLog().trace() << "No matching value  Topic: " << nlohmann::json(publish.getTopic());
            }
        }
    }

} // namespace mqtt::lib
