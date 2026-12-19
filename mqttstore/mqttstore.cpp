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

#include "SocketContextFactory.h" // IWYU pragma: keep  // SocketClient checks the factory base class.
#include "config.h"
#include "lib/ConfigSections.h"

#ifdef LINK_SUBPROTOCOL_STATIC

#include "websocket/SubProtocolFactory.h"

#include <web/websocket/client/SubProtocolFactorySelector.h>

#endif

#if defined(LINK_WEBSOCKET_STATIC) || defined(LINK_SUBPROTOCOL_STATIC)

#include <web/websocket/client/SocketContextUpgradeFactory.h>

#endif

#include <core/SNodeC.h>
#include <net/config/ConfigInstance.h>
//
#include <net/in/stream/legacy/SocketClient.h>
#include <net/in/stream/tls/SocketClient.h>
#include <net/in6/stream/legacy/SocketClient.h>
#include <net/in6/stream/tls/SocketClient.h>
#include <net/un/stream/legacy/SocketClient.h>
#include <net/un/stream/tls/SocketClient.h>
#include <web/http/client/ConfigHTTP.h>
#include <web/http/http_utils.h>
#include <web/http/legacy/in/Client.h>
#include <web/http/legacy/in6/Client.h>
#include <web/http/legacy/un/Client.h>
#include <web/http/tls/in/Client.h>
#include <web/http/tls/in6/Client.h>
#include <web/http/tls/un/Client.h>

#ifndef DOXYGEN_SHOULD_SKIP_THIS

#include "lib/Log.h"

#include <cstdlib>
#include <exception>
#include <iostream>

#endif

static void
reportState(const std::string& instanceName, const core::socket::SocketAddress& socketAddress, const core::socket::State& state) {
    switch (state) {
        case core::socket::State::OK:
            mqttsuite::log::storeLog().debug() << instanceName << ": connected to '" << socketAddress.toString() << "'";
            break;
        case core::socket::State::DISABLED:
            mqttsuite::log::storeLog().debug() << instanceName << ": disabled";
            break;
        case core::socket::State::ERROR:
            mqttsuite::log::storeLog().debug() << instanceName << ": " << socketAddress.toString() << ": " << state.what();
            break;
        case core::socket::State::FATAL:
            mqttsuite::log::storeLog().debug() << instanceName << ": " << socketAddress.toString() << ": " << state.what();
            break;
    }
}

static void logResponse(const std::shared_ptr<web::http::client::Request>& req, const std::shared_ptr<web::http::client::Response>& res) {
    mqttsuite::log::storeLog().debug()
        << req->getConnectionName() << " HTTP response for: " << req->method << " " << req->url << " HTTP/" << req->httpMajor << "."
        << req->httpMinor << "\n"
        << httputils::toString(req->method,
                               req->url,
                               "HTTP/" + std::to_string(req->httpMajor) + "." + std::to_string(req->httpMinor),
                               req->getQueries(),
                               req->getHeaders(),
                               req->getTrailer(),
                               req->getCookies(),
                               {})
        << "\n"
        << httputils::toString(res->httpVersion, res->statusCode, res->reason, res->headers, res->cookies, res->body);
}

template <template <typename SocketContextFactoryT, typename... ArgsT> typename SocketClient>
static SocketClient<mqtt::mqttstore::SocketContextFactory>
startClient(const std::string& instanceName,
            const std::function<void(typename SocketClient<mqtt::mqttstore::SocketContextFactory>::Config*)>& configurator) {
    using Client = SocketClient<mqtt::mqttstore::SocketContextFactory>;
    using SocketAddress = typename Client::SocketAddress;

    Client socketClient = core::socket::stream::Client<Client>(instanceName, configurator);

    socketClient.getConfig()->setRetry();
    socketClient.getConfig()->setRetryBase(1);
    socketClient.getConfig()->setReconnect();
    socketClient.getConfig()->setDisabled();

    socketClient.connect([instanceName](const SocketAddress& socketAddress, const core::socket::State& state) {
        reportState(instanceName, socketAddress, state);
    });

    return socketClient;
}

template <typename HttpClient>
static HttpClient startClient(const std::string& name, const std::function<void(typename HttpClient::Config*)>& configurator) {
    using SocketAddress = typename HttpClient::SocketAddress;

    const HttpClient httpClient(
        name,
        [](const std::shared_ptr<web::http::client::MasterRequest>& req) {
            const std::string connectionName = req->getSocketContext()->getSocketConnection()->getConnectionName();
            const std::string target = req->getSocketContext()
                                           ->getSocketConnection()
                                           ->getConfigInstance()
                                           ->getSubCommand<web::http::client::ConfigHTTP>()
                                           ->getOption("--target")
                                           ->as<std::string>();

            req->set("Sec-WebSocket-Protocol", "mqtt");

            req->upgrade(
                target,
                "websocket",
                [connectionName](bool success) {
                    mqttsuite::log::storeLog().debug()
                        << connectionName << ": HTTP Upgrade (http -> websocket||mqtt) start " << (success ? "success" : "failed");
                },
                [connectionName](const std::shared_ptr<web::http::client::Request>& req,
                                 const std::shared_ptr<web::http::client::Response>& res,
                                 bool success) {
                    logResponse(req, res);
                    mqttsuite::log::storeLog().debug() << connectionName << ": HTTP Upgrade " << (success ? "success" : "failed");
                },
                [connectionName](const std::shared_ptr<web::http::client::Request>& req, const std::string& message) {
                    mqttsuite::log::storeLog().debug() << connectionName << ": Response parse error: " << message;
                    mqttsuite::log::storeLog().debug()
                        << "  Request was: " << req->method << " " << req->url << " HTTP/" << req->httpMajor << "." << req->httpMinor;
                });
        },
        []([[maybe_unused]] const std::shared_ptr<web::http::client::Request>& req) {
            mqttsuite::log::storeLog().debug() << "Session ended";
        });

    configurator(httpClient.getConfig());

    httpClient.getConfig()->setRetry();
    httpClient.getConfig()->setRetryBase(1);
    httpClient.getConfig()->setReconnect();
    httpClient.getConfig()->setDisabled();

    httpClient.connect([name](const SocketAddress& socketAddress, const core::socket::State& state) {
        reportState(name, socketAddress, state);
    });

    return httpClient;
}

static void createConfig(net::config::ConfigInstance* config) {
    config //
        ->newSubCommand<mqtt::mqttstore::lib::ConfigSession>();

    config //
        ->newSubCommand<mqtt::mqttstore::lib::ConfigSubscribe>();

    config //
        ->newSubCommand<mqtt::mqttstore::lib::ConfigDatabase>()
        ->newSubCommand<mqtt::mqttstore::lib::ConfigStorage>();
}

static void createWSConfig(net::config::ConfigInstance* config) {
    createConfig(config);

    config->getSubCommand<web::http::client::ConfigHTTP>()
        ->addOption("--target", "Websocket endpoint", "string", "/ws", CLI::TypeValidator<std::string>())
        ->configurable();
}

static int run(int argc, char* argv[]) {
    core::SNodeC::init(argc, argv);

#ifdef CONFIG_MQTTSUITE_STORE_TCP_IPV4
    startClient<net::in::stream::legacy::SocketClient>("in-mqtt", [](net::in::stream::legacy::config::ConfigSocketClient* config) {
        config->Remote::setPort(1883);
        config->setDisableNagleAlgorithm();
        createConfig(config);
    });
#endif

#ifdef CONFIG_MQTTSUITE_STORE_TLS_IPV4
    startClient<net::in::stream::tls::SocketClient>("in-mqtts", [](net::in::stream::tls::config::ConfigSocketClient* config) {
        config->Remote::setPort(1883);
        config->setDisableNagleAlgorithm();
        createConfig(config);
    });
#endif

#ifdef CONFIG_MQTTSUITE_STORE_TCP_IPV6
    startClient<net::in6::stream::legacy::SocketClient>("in6-mqtt", [](net::in6::stream::legacy::config::ConfigSocketClient* config) {
        config->Remote::setPort(1883);
        config->setDisableNagleAlgorithm();
        createConfig(config);
    });
#endif

#ifdef CONFIG_MQTTSUITE_STORE_TLS_IPV6
    startClient<net::in6::stream::tls::SocketClient>("in6-mqtts", [](net::in6::stream::tls::config::ConfigSocketClient* config) {
        config->Remote::setPort(1883);
        config->setDisableNagleAlgorithm();
        createConfig(config);
    });
#endif

#ifdef CONFIG_MQTTSUITE_STORE_UNIX
    startClient<net::un::stream::legacy::SocketClient>("un-mqtt", [](net::un::stream::legacy::config::ConfigSocketClient* config) {
        createConfig(config);
    });
#endif

#ifdef CONFIG_MQTTSUITE_STORE_UNIX_TLS
    startClient<net::un::stream::tls::SocketClient>("un-mqtts", [](net::un::stream::tls::config::ConfigSocketClient* config) {
        createConfig(config);
    });
#endif

#if defined(CONFIG_MQTTSUITE_STORE_TCP_IPV4) && defined(CONFIG_MQTTSUITE_STORE_WS)
    startClient<web::http::legacy::in::Client>("in-wsmqtt", [](net::in::stream::legacy::config::ConfigSocketClient* config) {
        config->Remote::setPort(8080);
        config->setDisableNagleAlgorithm();
        createWSConfig(config);
    });
#endif

#if defined(CONFIG_MQTTSUITE_STORE_TLS_IPV4) && defined(CONFIG_MQTTSUITE_STORE_WSS)
    startClient<web::http::tls::in::Client>("in-wsmqtts", [](net::in::stream::tls::config::ConfigSocketClient* config) {
        config->Remote::setPort(8088);
        config->setDisableNagleAlgorithm();
        createWSConfig(config);
    });
#endif

#if defined(CONFIG_MQTTSUITE_STORE_TCP_IPV6) && defined(CONFIG_MQTTSUITE_STORE_WS)
    startClient<web::http::legacy::in6::Client>("in6-wsmqtt", [](net::in6::stream::legacy::config::ConfigSocketClient* config) {
        config->Remote::setPort(8080);
        config->setDisableNagleAlgorithm();
        createWSConfig(config);
    });
#endif

#if defined(CONFIG_MQTTSUITE_STORE_TLS_IPV6) && defined(CONFIG_MQTTSUITE_STORE_WSS)
    startClient<web::http::tls::in6::Client>("in6-wsmqtts", [](net::in6::stream::tls::config::ConfigSocketClient* config) {
        config->Remote::setPort(8088);
        config->setDisableNagleAlgorithm();
        createWSConfig(config);
    });
#endif

#if defined(CONFIG_MQTTSUITE_STORE_UNIX) && defined(CONFIG_MQTTSUITE_STORE_WS)
    startClient<web::http::legacy::un::Client>("un-wsmqtt", [](net::un::stream::legacy::config::ConfigSocketClient* config) {
        createWSConfig(config);
    });
#endif

#if defined(CONFIG_MQTTSUITE_STORE_UNIX_TLS) && defined(CONFIG_MQTTSUITE_STORE_WSS)
    startClient<web::http::tls::un::Client>("un-wsmqtts", [](net::un::stream::tls::config::ConfigSocketClient* config) {
        createWSConfig(config);
    });
#endif

    return core::SNodeC::start();
}

int main(int argc, char* argv[]) {
    try {
        return run(argc, argv);
    } catch (const std::exception& exception) {
        std::cerr << "mqttstore: fatal startup error: " << exception.what() << std::endl;
        return EXIT_FAILURE;
    } catch (...) {
        std::cerr << "mqttstore: fatal startup error: unknown exception" << std::endl;
        return EXIT_FAILURE;
    }
}
