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

#include "SocketContextFactory.h"
#include "config.h"
#include "lib/ConfigApplication.h"
#include "lib/Mqtt.h"
#include "lib/MqttModel.h"

#include <core/SNodeC.h>
#include <utils/Config.h>
//
#include <express/middleware/JsonMiddleware.h>
#include <express/middleware/StaticMiddleware.h>
#include <iot/mqtt/MqttContext.h>
#include <iot/mqtt/Topic.h>
#include <iot/mqtt/server/broker/Broker.h>
#include <net/config/ConfigInstance.h>
#include <net/config/ConfigTls.h> // IWYU pragma: keep  // getSubCommand needs ConfigTls even without TLS listeners.

#ifdef CONFIG_MQTTSUITE_BROKER_TCP_IPV4
#include <express/legacy/in/Server.h>
#ifdef CONFIG_MQTTSUITE_BROKER_TLS_IPV4
#include <express/tls/in/Server.h>
#endif
#endif

#ifdef CONFIG_MQTTSUITE_BROKER_TCP_IPV6
#include <express/legacy/in6/Server.h>
#ifdef CONFIG_MQTTSUITE_BROKER_TLS_IPV6
#include <express/tls/in6/Server.h>
#endif
#endif

#ifdef CONFIG_MQTTSUITE_BROKER_UNIX
#include <express/legacy/un/Server.h>
#ifdef CONFIG_MQTTSUITE_BROKER_UNIX_TLS
#include <express/tls/un/Server.h>
#endif
#endif

//
#ifdef CONFIG_MQTTSUITE_BROKER_TCP_IPV4
#include <net/in/stream/legacy/SocketServer.h>
#ifdef CONFIG_MQTTSUITE_BROKER_TLS_IPV4
#include <net/in/stream/tls/SocketServer.h>
#endif
#endif

#ifdef CONFIG_MQTTSUITE_BROKER_TCP_IPV6
#include <net/in6/stream/legacy/SocketServer.h>
#ifdef CONFIG_MQTTSUITE_BROKER_TLS_IPV6
#include <net/in6/stream/tls/SocketServer.h>
#endif
#endif

#ifdef CONFIG_MQTTSUITE_BROKER_UNIX
#include <net/un/stream/legacy/SocketServer.h>
#ifdef CONFIG_MQTTSUITE_BROKER_UNIX_TLS
#include <net/un/stream/tls/SocketServer.h>
#endif
#endif

#ifndef DOXYGEN_SHOULD_SKIP_THIS

#include "lib/Log.h"

#include <compare>
#include <nlohmann/json.hpp>

#endif

static void upgrade APPLICATION(req, res) {
    const auto* connection = res->getSocketContext()->getSocketConnection();
    const bool tls = connection->getConfigInstance()->getSubCommand<net::config::ConfigTls>() != nullptr;
    const bool enabled = tls ? CONFIG_MQTTSUITE_BROKER_WSS : CONFIG_MQTTSUITE_BROKER_WS;
    if (enabled && req->get("sec-websocket-protocol").find("mqtt") != std::string::npos) {
        res->upgrade(req, [connectionName = connection->getConnectionName()](const std::string& name) {
            mqttsuite::log::brokerLog().debug() << connectionName << ": WebSocket upgrade " << (name.empty() ? "failed" : "accepted");
        });
    } else {
        res->sendStatus(404);
    }
}

static express::Router getRouter(std::shared_ptr<iot::mqtt::server::broker::Broker> broker, const std::string& webRoot) {
    const express::Router router;

    // Browser isolation complements the operator's network and access controls.
    const auto browserBoundary = [] MIDDLEWARE(req, res, next) {
        const auto& site = req->get("Sec-Fetch-Site");
        const auto& origin = req->get("Origin");
        const auto& host = req->get("Host");
        if ((!site.empty() && site != "same-origin" && site != "none") ||
            (!origin.empty() && origin != "http://" + host && origin != "https://" + host)) {
            res->sendStatus(403);
        } else {
            next();
        }
    };
    router.use("/api/mqtt", browserBoundary);
    router.use("/sse", browserBoundary);
    router.use(express::middleware::JsonMiddleware());
    for (const std::string action : {"disconnect", "unsubscribe", "release", "subscribe"}) {
        router.post("/api/mqtt/" + action, [broker, action] APPLICATION(req, res) {
            req->getAttribute<nlohmann::json>(
                [&res, &action, &broker](const nlohmann::json& json) {
                    const auto client = json.find("clientId");
                    const auto topic = json.find("topic");
                    const auto qos = json.find("qos");
                    const bool hasClient = client != json.end() && client->is_string();
                    const bool hasTopic = topic != json.end() && topic->is_string();
                    const bool validQoS = qos != json.end() && qos->is_number_unsigned() && *qos <= 2;

                    if (action == "release") {
                        if (hasTopic && iot::mqtt::isValidTopicName(topic->get_ref<const std::string&>())) {
                            broker->publish("", *topic, "", 0, true);
                            mqtt::mqttbroker::lib::MqttModel::instance().publishMessage(*topic, "", 0, true);
                            res->send(R"({"success": true, "message": "Retained message released successfully"})"_json.dump());
                        } else {
                            res->sendStatus(400);
                        }
                    } else if (!hasClient ||
                               (action != "disconnect" &&
                                (!hasTopic || !iot::mqtt::isValidTopicFilter(topic->get_ref<const std::string&>()))) ||
                               (action == "subscribe" && !validQoS)) {
                        res->sendStatus(400);
                    } else if (auto* mqtt = mqtt::mqttbroker::lib::MqttModel::instance().getMqtt(*client)) {
                        if (action == "disconnect") {
                            mqtt->getMqttContext()->getSocketConnection()->close();
                            res->send(R"({"success": true, "message": "Client disconnected successfully"})"_json.dump());
                        } else if (action == "subscribe") {
                            mqtt->subscribe(*topic, *qos);
                            res->send(R"({"success": true, "message": "Client subscribed successfully"})"_json.dump());
                        } else {
                            mqtt->unsubscribe(*topic);
                            res->send(R"({"success": true, "message": "Client unsubscribed successfully"})"_json.dump());
                        }
                    } else {
                        res->status(404).send(R"({"success": false, "error": "Client not found"})"_json.dump());
                    }
                },
                [&res](const std::string&) {
                    res->sendStatus(400);
                });
        });
    }

    const auto stream = [broker] APPLICATION(req, res) {
        if (web::http::ciContains(req->get("Accept"), "text/event-stream")) {
            res->set({{"Content-Type", "text/event-stream"}, {"Cache-Control", "no-cache"}, {"Connection", "keep-alive"}});
            res->sendHeader();
            mqtt::mqttbroker::lib::MqttModel::instance().addEventReceiver(res, req->get("Last-Event-ID"), broker);
        } else {
            res->redirect("/clients");
        }
    };
    router.get("/api/mqtt/events", stream);
    router.get("/sse", stream);

    for (const std::string path : {"/ws", "/mqtt", "/"}) {
        router.get(path, [] APPLICATION(req, res) {
            if (req->headers.contains("upgrade")) {
                upgrade(req, res);
            } else {
                res->redirect("/clients");
            }
        });
    }

    router.get("/clients", [] APPLICATION(req, res) {
        res->redirect("/clients/index.html");
    });

    router.use("/clients", express::middleware::StaticMiddleware(webRoot));

    router.get("*", [] APPLICATION(req, res) {
        res->redirect("/clients/index.html");
    });

    return router;
}

static void
reportState(const std::string& instanceName, const core::socket::SocketAddress& socketAddress, const core::socket::State& state) {
    switch (state) {
        case core::socket::State::OK:
            mqttsuite::log::brokerLog().debug() << instanceName << ": listening on '" << socketAddress.toString() << "'";
            break;
        case core::socket::State::DISABLED:
            mqttsuite::log::brokerLog().debug() << instanceName << ": disabled";
            break;
        case core::socket::State::ERROR:
            mqttsuite::log::brokerLog().debug() << instanceName << ": " << socketAddress.toString() << ": " << state.what();
            break;
        case core::socket::State::FATAL:
            mqttsuite::log::brokerLog().debug() << instanceName << ": " << socketAddress.toString() << ": " << state.what();
            break;
    }
}

int main(int argc, char* argv[]) {
    utils::Config::configRoot.newSubCommand<mqtt::lib::ConfigMqttBroker>()->setHtmlRoot(MQTTSUITE_HTML_DIR);

    core::SNodeC::init(argc, argv);

    std::shared_ptr<iot::mqtt::server::broker::Broker> broker = iot::mqtt::server::broker::Broker::instance(
        SUBSCRIPTION_MAX_QOS, utils::Config::configRoot.getSubCommand<mqtt::lib::ConfigMqttBroker>()->getSessionStore());

#ifdef CONFIG_MQTTSUITE_BROKER_TCP_IPV4
    net::in::stream::legacy::Server<mqtt::mqttbroker::SocketContextFactory>( //
        "in-mqtt",
        [](net::in::stream::legacy::config::ConfigSocketServer* config) {
            config->setPort(1883);
            config->setRetry();
            config->setDisableNagleAlgorithm();
        },
        broker)
        .listen([](const auto& socketAddress, core::socket::State state) {
            reportState("in-mqtt", socketAddress, state);
        });

#ifdef CONFIG_MQTTSUITE_BROKER_TLS_IPV4
    net::in::stream::tls::Server<mqtt::mqttbroker::SocketContextFactory>( //
        "in-mqtts",
        [](net::in::stream::tls::config::ConfigSocketServer* config) {
            config->setPort(8883);
            config->setRetry();
            config->setDisableNagleAlgorithm();
        },
        broker)
        .listen([](const auto& socketAddress, core::socket::State state) {
            reportState("in-mqtts", socketAddress, state);
        });
#endif
#endif

#ifdef CONFIG_MQTTSUITE_BROKER_TCP_IPV6
    net::in6::stream::legacy::Server<mqtt::mqttbroker::SocketContextFactory>( //
        "in6-mqtt",
        [](net::in6::stream::legacy::config::ConfigSocketServer* config) {
            config->setPort(1883);
            config->setRetry();
            config->setDisableNagleAlgorithm();

            config->setIPv6Only();
        },
        broker)
        .listen([](const auto& socketAddress, core::socket::State state) {
            reportState("in6-mqtt", socketAddress, state);
        });

#ifdef CONFIG_MQTTSUITE_BROKER_TLS_IPV6
    net::in6::stream::tls::Server<mqtt::mqttbroker::SocketContextFactory>( //
        "in6-mqtts",
        [](net::in6::stream::tls::config::ConfigSocketServer* config) {
            config->setPort(8883);
            config->setRetry();
            config->setDisableNagleAlgorithm();

            config->setIPv6Only();
        },
        broker)
        .listen([](const auto& socketAddress, core::socket::State state) {
            reportState("in6-mqtts", socketAddress, state);
        });
#endif
#endif

#ifdef CONFIG_MQTTSUITE_BROKER_UNIX
    net::un::stream::legacy::Server<mqtt::mqttbroker::SocketContextFactory>( //
        "un-mqtt",
        [](net::un::stream::legacy::config::ConfigSocketServer* config) {
            config->setSunPath("/tmp/" + utils::Config::getApplicationName() + "-" + config->getInstanceName());
            config->setRetry();
        },
        broker)
        .listen([](const auto& socketAddress, core::socket::State state) {
            reportState("un-mqtt", socketAddress, state);
        });

#ifdef CONFIG_MQTTSUITE_BROKER_UNIX_TLS
    net::un::stream::tls::Server<mqtt::mqttbroker::SocketContextFactory>( //
        "un-mqtts",
        [](net::un::stream::tls::config::ConfigSocketServer* config) {
            config->setSunPath("/tmp/" + utils::Config::getApplicationName() + "-" + config->getInstanceName());
            config->setRetry();
        },
        broker)
        .listen([](const auto& socketAddress, core::socket::State state) {
            reportState("un-mqtts", socketAddress, state);
        });
#endif
#endif
    express::Router router = getRouter(broker, utils::Config::configRoot.getSubCommand<mqtt::lib::ConfigMqttBroker>()->getHtmlRoot());

#ifdef CONFIG_MQTTSUITE_BROKER_TCP_IPV4
    express::legacy::in::Server( //
        "in-http",
        router,
        reportState,
        [](net::in::stream::legacy::config::ConfigSocketServer* config) {
            config->Local::setHost("127.0.0.1")->setPort(8080);
            config->setRetry();
            config->setDisableNagleAlgorithm();
        });

#ifdef CONFIG_MQTTSUITE_BROKER_TLS_IPV4
    express::tls::in::Server( //
        "in-https",
        router,
        reportState,
        [](net::in::stream::tls::config::ConfigSocketServer* config) {
            config->Local::setHost("127.0.0.1")->setPort(8088);
            config->setRetry();
            config->setDisableNagleAlgorithm();
        });
#endif
#endif

#ifdef CONFIG_MQTTSUITE_BROKER_TCP_IPV6
    express::legacy::in6::Server( //
        "in6-http",
        router,
        reportState,
        [](net::in6::stream::legacy::config::ConfigSocketServer* config) {
            config->Local::setHost("::1")->setPort(8080);
            config->setRetry();
            config->setDisableNagleAlgorithm();

            config->setIPv6Only();
        });

#ifdef CONFIG_MQTTSUITE_BROKER_TLS_IPV6
    express::tls::in6::Server( //
        "in6-https",
        router,
        reportState,
        [](net::in6::stream::tls::config::ConfigSocketServer* config) {
            config->Local::setHost("::1")->setPort(8088);
            config->setRetry();
            config->setDisableNagleAlgorithm();

            config->setIPv6Only();
        });
#endif
#endif

#ifdef CONFIG_MQTTSUITE_BROKER_UNIX
    express::legacy::un::Server( //
        "un-http",
        router,
        reportState,
        [](net::un::stream::legacy::config::ConfigSocketServer* config) {
            config->setSunPath("/tmp/" + utils::Config::getApplicationName() + "-" + config->getInstanceName());
        });

#ifdef CONFIG_MQTTSUITE_BROKER_UNIX_TLS
    express::tls::un::Server( //
        "un-https",
        router,
        reportState,
        [](net::un::stream::tls::config::ConfigSocketServer* config) {
            config->setSunPath("/tmp/" + utils::Config::getApplicationName() + "-" + config->getInstanceName());
        });
#endif
#endif

    return core::SNodeC::start();
}
