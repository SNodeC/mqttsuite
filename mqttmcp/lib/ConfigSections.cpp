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

#include "ConfigSections.h"

#include <utils/CLI11.hpp>

namespace mqtt::mqttmcp::lib {

    ConfigSession::ConfigSession(utils::SubCommand* parent)
        : utils::SubCommand(parent, this, "MQTT session")
        , clientIdOpt(setConfigurable(
              addOption(
                  "--client-id", "MQTT client identity (required for persistent sessions)", "string", CLI::TypeValidator<std::string>()),
              true))
        , keepAliveOpt(setConfigurable(
              addOption("--keep-alive", "MQTT keep alive in seconds", "seconds", "60", CLI::TypeValidator<std::uint16_t>()), true))
        , retainSessionOpt(setConfigurable(addFlag("--retain-session{true}",
                                                   "Resume MQTT protocol state using --client-id and --session-store",
                                                   "bool",
                                                   "false",
                                                   CLI::IsMember({"true", "false"})),
                                           true))
        , sessionStoreOpt(setConfigurable(
              addOption("--session-store", "Private session file for this persistent MQTT client", "filename", !CLI::ExistingDirectory),
              true))
        , usernameOpt(setConfigurable(addOption("--username", "MQTT username", "string", CLI::TypeValidator<std::string>()), true))
        , passwordOpt(setConfigurable(addOption("--password", "MQTT password", "string", CLI::TypeValidator<std::string>()), true)) {
    }

    ConfigSession::~ConfigSession() = default;

    std::string ConfigSession::getClientId() const {
        return clientIdOpt->as<std::string>();
    }

    std::uint16_t ConfigSession::getKeepAlive() const {
        return keepAliveOpt->as<std::uint16_t>();
    }

    bool ConfigSession::getRetainSession() const {
        return retainSessionOpt->as<bool>();
    }

    std::string ConfigSession::getSessionStore() const {
        return sessionStoreOpt->as<std::string>();
    }

    std::string ConfigSession::getUsername() const {
        return usernameOpt->as<std::string>();
    }

    std::string ConfigSession::getPassword() const {
        return passwordOpt->as<std::string>();
    }

    ConfigMcp::ConfigMcp(utils::SubCommand* parent)
        : mcp::server::Config(parent)
        , transportOpt(setConfigurable(addOption("--transport",
                                                 "Select mcp-stdio, mcp-http or mcp-https",
                                                 "stdio|http|https",
                                                 "stdio",
                                                 CLI::IsMember({"stdio", "http", "https"})),
                                       true))
        , brokerOpt(setConfigurable(
              addOption("--broker", "Select in-mqtt or in-mqtts", "mqtt|mqtts", "mqtt", CLI::IsMember({"mqtt", "mqtts"})), true))
        , tokenFileOpt(setConfigurable(addOption("--token-file",
                                                 "File containing the single consumer bearer token (required for HTTP and HTTPS)",
                                                 "filename",
                                                 CLI::ExistingFile),
                                       true)) {
    }

    ConfigMcp::~ConfigMcp() = default;

    std::string ConfigMcp::getTransport() const {
        return transportOpt->as<std::string>();
    }

    std::string ConfigMcp::getBroker() const {
        return brokerOpt->as<std::string>();
    }

    std::string ConfigMcp::getTokenFile() const {
        return tokenFileOpt->as<std::string>();
    }

} // namespace mqtt::mqttmcp::lib
