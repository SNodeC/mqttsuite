/*
 * MQTTSuite - A lightweight MQTT Integration System
 * Copyright (C) Volker Christian <me@vchrist.at>
 *               2022, 2023, 2024, 2025, 2026
 *               Tobias Pfeil
 *               2025, 2026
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

#include "SocketContextFactory.h" // IWYU pragma: keep  // SocketClient checks the factory base class.
#include "config.h"
#include "lib/ConfigApplication.h"

#ifdef LINK_SUBPROTOCOL_STATIC

#include "websocket/SubProtocolFactory.h"

#include <web/websocket/client/SubProtocolFactorySelector.h>

#endif

#if defined(LINK_WEBSOCKET_STATIC) || defined(LINK_SUBPROTOCOL_STATIC)

#include <web/websocket/client/SocketContextUpgradeFactory.h>

#endif

#include <core/SNodeC.h>
#include <utils/Config.h>
//
#include <net/in/stream/legacy/SocketClient.h>
#include <net/in/stream/tls/SocketClient.h>
#include <net/in6/stream/legacy/SocketClient.h>
#include <net/in6/stream/tls/SocketClient.h>
#include <net/un/stream/legacy/SocketClient.h>
#include <net/un/stream/tls/SocketClient.h>
#include <web/http/client/Response.h>
#include <web/http/legacy/in/Client.h>
#include <web/http/legacy/in6/Client.h>
#include <web/http/legacy/un/Client.h>
#include <web/http/tls/in/Client.h>
#include <web/http/tls/in6/Client.h>
#include <web/http/tls/un/Client.h>
//
#include <express/legacy/in/Server.h>
#include <express/tls/in/Server.h>
//

#ifndef DOXYGEN_SHOULD_SKIP_THIS

#include "lib/Log.h"
//
#include <utility>

#endif

// admin API
#include "lib/MappingAdminRouter.h"
#include "lib/Mqtt.h"

static void
reportState(const std::string& instanceName, const core::socket::SocketAddress& socketAddress, const core::socket::State& state) {
    mqttsuite::log::reportState(mqttsuite::log::integrator, instanceName, socketAddress, state);
}

template <template <typename SocketContextFactoryT, typename... ArgsT> typename SocketClientT, typename... Args>
static SocketClientT<mqtt::mqttintegrator::SocketContextFactory, Args...>
startClient(const std::string& instanceName,
            const std::function<void(typename SocketClientT<mqtt::mqttintegrator::SocketContextFactory>::Config*)>& configurator,
            Args&&... args) {
    using Client = SocketClientT<mqtt::mqttintegrator::SocketContextFactory, Args...>;
    using SocketAddress = typename Client::SocketAddress;

    Client socketClient = core::socket::stream::Client<Client>(instanceName, configurator, std::forward<Args>(args)...);

    socketClient.getConfig()->setDisabled();
    socketClient.getConfig()->setRetry();
    socketClient.getConfig()->setRetryBase(1);
    socketClient.getConfig()->setReconnect();

    socketClient.connect([instanceName](const SocketAddress& socketAddress, const core::socket::State& state) {
        reportState(instanceName, socketAddress, state);
    });

    return socketClient;
}

template <typename HttpClient>
HttpClient startClient(const std::string& name, const std::function<void(typename HttpClient::Config*)>& configurator = nullptr) {
    using SocketAddress = typename HttpClient::SocketAddress;

    const HttpClient httpClient(
        name,
        [](const std::shared_ptr<web::http::client::MasterRequest>& req) {
            const auto log = snode::log::forConnection(*req->getSocketContext()->getSocketConnection(), mqttsuite::log::integrator);

            req->set("Sec-WebSocket-Protocol", "mqtt");

            req->upgrade(
                "/ws",
                "websocket",
                [log](bool success) {
                    if (!success) {
                        log.error() << "WebSocket upgrade request failed";
                    }
                },
                [log](const std::shared_ptr<web::http::client::Request>&,
                      const std::shared_ptr<web::http::client::Response>& response,
                      bool success) {
                    (success ? log.debug() : log.error())
                        << "WebSocket upgrade " << (success ? "accepted" : "refused") << "  HTTP status: " << response->statusCode;
                },
                [log](const std::shared_ptr<web::http::client::Request>&, const std::string&) {
                    log.error() << "WebSocket upgrade failed: invalid HTTP response";
                });
        },
        [](const std::shared_ptr<web::http::client::Request>&) {
        });

    if (configurator != nullptr) {
        configurator(httpClient.getConfig());
    }

    httpClient.getConfig()->setDisabled();
    httpClient.getConfig()->setRetry();
    httpClient.getConfig()->setRetryBase(1);
    httpClient.getConfig()->setReconnect();

    httpClient.connect([name](const SocketAddress& socketAddress, const core::socket::State& state) {
        reportState(name, socketAddress, state);
    });

    return httpClient;
}

int main(int argc, char* argv[]) {
    mqtt::lib::ConfigMqttIntegrator* configMqttIntegrator = utils::Config::configRoot.newSubCommand<mqtt::lib::ConfigMqttIntegrator>();
    configMqttIntegrator->setHtmlDir(MQTTSUITE_HTML_DIR);

    configMqttIntegrator->setMapping(
        R"(
              {
                "discover_prefix": "",
                "connection": {
                  "keep_alive": 60,
                  "client_id": "",
                  "clean_session": true,
                  "will_topic": "",
                  "will_message": "",
                  "will_qos": 0,
                  "will_retain": false
                },
                "mapping": {
                  "plugins": [],
                  "topic_level": [{
                    "name": "value",
                    "subscription": {
                      "value": {
                        "mapped_topic": "mapping/json",
                        "mapping_template": "{\"state\":\"{{message}}\"}"
                      }
                    }
                  }]
                }
              }
            )");
    core::SNodeC::init(argc, argv);

    // Instanciate Admin Router for Mapping Management
    express::Router router = mqtt::lib::admin::makeMappingAdminRouter(
        configMqttIntegrator, configMqttIntegrator->getHtmlDir(), mqtt::lib::admin::AdminOptions{}, [](bool mustReconnect) {
            return mqtt::mqttintegrator::lib::Mqtt::updateSubscriptions(mustReconnect);
        });

    express::legacy::in::Server("in-http", router, reportState, [](net::in::stream::legacy::config::ConfigSocketServer* config) {
        config->Local::setHost("127.0.0.1")->setPort(8085);
        config->setRetry();
    });

    express::tls::in::Server("in-https", router, reportState, [](net::in::stream::tls::config::ConfigSocketServer* config) {
        config->Local::setHost("127.0.0.1")->setPort(8086);
        config->setRetry();
    });

#if defined(CONFIG_MQTTSUITE_INTEGRATOR_TCP_IPV4)
    startClient<net::in::stream::legacy::SocketClient>( //
        "in-mqtt",
        [](net::in::stream::legacy::config::ConfigSocketClient* config) {
            config->Remote::setPort(1883);

            config->setDisableNagleAlgorithm();
        });
#endif // CONFIG_MQTTSUITE_INTEGRATOR_TCP_IPV4

#if defined(CONFIG_MQTTSUITE_INTEGRATOR_TLS_IPV4)
    startClient<net::in::stream::tls::SocketClient>( //
        "in-mqtts",
        [](net::in::stream::tls::config::ConfigSocketClient* config) {
            config->Remote::setPort(1883);
            config->setDisableNagleAlgorithm();
        });
#endif

#if defined(CONFIG_MQTTSUITE_INTEGRATOR_TCP_IPV6)
    startClient<net::in6::stream::legacy::SocketClient>( //
        "in6-mqtt",
        [](net::in6::stream::legacy::config::ConfigSocketClient* config) {
            config->Remote::setPort(1883);
            config->setDisableNagleAlgorithm();
        });
#endif

#if defined(CONFIG_MQTTSUITE_INTEGRATOR_TLS_IPV6)
    startClient<net::in6::stream::tls::SocketClient>( //
        "in6-mqtts",
        [](net::in6::stream::tls::config::ConfigSocketClient* config) {
            config->Remote::setPort(1883);
            config->setDisableNagleAlgorithm();
        });
#endif

#if defined(CONFIG_MQTTSUITE_INTEGRATOR_UNIX)
    startClient<net::un::stream::legacy::SocketClient>( //
        "un-mqtt",
        []([[maybe_unused]] const net::un::stream::legacy::config::ConfigSocketClient* config) {
        });
#endif

#if defined(CONFIG_MQTTSUITE_INTEGRATOR_UNIX_TLS)
    startClient<net::un::stream::tls::SocketClient>( //
        "un-mqtts",
        []([[maybe_unused]] const net::un::stream::tls::config::ConfigSocketClient* config) {
        });
#endif

#if defined(CONFIG_MQTTSUITE_INTEGRATOR_TCP_IPV4) && defined(CONFIG_MQTTSUITE_INTEGRATOR_WS)
    startClient<web::http::legacy::in::Client>( //
        "in-wsmqtt",
        [](net::in::stream::legacy::config::ConfigSocketClient* config) {
            config->Remote::setPort(8080);
            config->setDisableNagleAlgorithm();
        });
#endif

#if defined(CONFIG_MQTTSUITE_INTEGRATOR_TLS_IPV4) && defined(CONFIG_MQTTSUITE_INTEGRATOR_WSS)
    startClient<web::http::tls::in::Client>( //
        "in-wsmqtts",
        [](net::in::stream::tls::config::ConfigSocketClient* config) {
            config->Remote::setPort(8088);
            config->setDisableNagleAlgorithm();
        });
#endif

#if defined(CONFIG_MQTTSUITE_INTEGRATOR_TCP_IPV6) && defined(CONFIG_MQTTSUITE_INTEGRATOR_WS)
    startClient<web::http::legacy::in6::Client>( //
        "in6-wsmqtt",
        [](net::in6::stream::legacy::config::ConfigSocketClient* config) {
            config->Remote::setPort(8080);
            config->setDisableNagleAlgorithm();
        });
#endif

#if defined(CONFIG_MQTTSUITE_INTEGRATOR_TLS_IPV6) && defined(CONFIG_MQTTSUITE_INTEGRATOR_WSS)
    startClient<web::http::tls::in6::Client>( //
        "in6-wsmqtts",
        [](net::in6::stream::tls::config::ConfigSocketClient* config) {
            config->Remote::setPort(8088);
            config->setDisableNagleAlgorithm();
        });
#endif

#if defined(CONFIG_MQTTSUITE_INTEGRATOR_UNIX) && defined(CONFIG_MQTTSUITE_INTEGRATOR_WS)
    startClient<web::http::legacy::un::Client>( //
        "un-wsmqtt",
        []([[maybe_unused]] const net::un::stream::legacy::config::ConfigSocketClient* config) {
        });
#endif

#if defined(CONFIG_MQTTSUITE_INTEGRATOR_UNIX_TLS) && defined(CONFIG_MQTTSUITE_INTEGRATOR_WSS)
    startClient<web::http::tls::un::Client>( //
        "un-wsmqtts",
        []([[maybe_unused]] const net::un::stream::tls::config::ConfigSocketClient* config) {
        });
#endif

    return core::SNodeC::start();
}
