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

#include "ConfigBridge.h"
#include "SocketContextFactory.h" // IWYU pragma: keep  // SocketClient checks the factory base class.
#include "config.h"
#include "lib/BridgeStore.h"
#include "lib/Mqtt.h"
#include "lib/SSEDistributor.h"

#include <core/SNodeC.h>
#include <express/legacy/in/Server.h>
#include <express/middleware/JsonMiddleware.h>
#include <express/middleware/StaticMiddleware.h>
#include <express/tls/in/Server.h>
#include <iot/mqtt/MqttContext.h>
#include <utils/Config.h>
//

#ifndef DOXYGEN_SHOULD_SKIP_THIS

//
#include "lib/Log.h"

#include <utility>
//
//

// Select necessary include files
// ==============================
#if CONFIG_MQTTSUITE_BRIDGE_TCP_IPV4
#include <net/in/stream/legacy/SocketClient.h>
#if CONFIG_MQTTSUITE_BRIDGE_TLS_IPV4
#include <net/in/stream/tls/SocketClient.h>
#endif
#endif

#if CONFIG_MQTTSUITE_BRIDGE_TCP_IPV6
#include <net/in6/stream/legacy/SocketClient.h>
#if CONFIG_MQTTSUITE_BRIDGE_TLS_IPV6
#include <net/in6/stream/tls/SocketClient.h>
#endif
#endif

#if CONFIG_MQTTSUITE_BRIDGE_UNIX
#include <net/un/stream/legacy/SocketClient.h>
#if CONFIG_MQTTSUITE_BRIDGE_UNIX_TLS
#include <net/un/stream/tls/SocketClient.h>
#endif
#endif

#if CONFIG_MQTTSUITE_BRIDGE_TCP_IPV4 && CONFIG_MQTTSUITE_BRIDGE_WS
#include <web/http/legacy/in/Client.h>
#if CONFIG_MQTTSUITE_BRIDGE_TLS_IPV4 && CONFIG_MQTTSUITE_BRIDGE_WSS
#include <web/http/tls/in/Client.h>
#endif
#endif

#if CONFIG_MQTTSUITE_BRIDGE_TCP_IPV6 && CONFIG_MQTTSUITE_BRIDGE_WS
#include <web/http/legacy/in6/Client.h>
#if CONFIG_MQTTSUITE_BRIDGE_TLS_IPV6 && CONFIG_MQTTSUITE_BRIDGE_WSS
#include <web/http/tls/in6/Client.h>
#endif
#endif

#if CONFIG_MQTTSUITE_BRIDGE_UNIX && CONFIG_MQTTSUITE_BRIDGE_WS
#include <web/http/legacy/un/Client.h>
#if CONFIG_MQTTSUITE_BRIDGE_UNIX_TLS && CONFIG_MQTTSUITE_BRIDGE_WSS
#include <web/http/tls/un/Client.h>
#endif
#endif

#include <cstdlib>
#include <list>
#include <nlohmann/json.hpp>
#include <stdexcept>

#endif

static std::map<uint64_t, std::weak_ptr<core::socket::stream::ClientFlowController>> flowControllers;

static bool restart = false;

static void startBridges();

static void restartBridges() {
    if (restart) {
        mqttsuite::log::bridgeLog().trace() << "Restarting bridges...";

        mqtt::bridge::lib::BridgeStore::instance().activateStaged();

        startBridges();

        restart = false;
        if (!core::SNodeC::reconfigure()) {
            core::SNodeC::stop();
        }
    }
}

template <typename Client>
static void handleFlowControllers(const Client& client,
                                  const std::shared_ptr<core::socket::stream::ClientFlowController>& clientFlowController) {
    flowControllers.emplace(clientFlowController->getId(), clientFlowController);
    mqttsuite::log::bridgeLog().trace() << "Added FlowController for: [" << clientFlowController->getId() << "] "
                                        << clientFlowController->getInstanceName();

    // Restart only after the shared instance releases its registered name.
    client.setOnDestroy([id = clientFlowController->getId(), instanceName = clientFlowController->getInstanceName()] {
        flowControllers.erase(id);
        mqttsuite::log::bridgeLog().trace() << "Erased FlowController of: [" << id << "] " << instanceName;

        if (flowControllers.empty() && restart) {
            restartBridges();
        }
    });
}

static bool closeBridges() {
    restart = true;

    if (!flowControllers.empty()) {
        mqtt::bridge::lib::SSEDistributor::instance().bridgesStopping();

        for (const auto& [bridgeName, bridge] : mqtt::bridge::lib::BridgeStore::instance().getBridgeMap()) {
            mqtt::bridge::lib::SSEDistributor::instance().bridgeStopping(bridgeName);

            for (const auto& mqtt : bridge.getMqttList()) {
                mqtt::bridge::lib::SSEDistributor::instance().brokerDisconnecting(
                    bridgeName, mqtt->getMqttContext()->getSocketConnection()->getInstanceName());

                mqtt->sendDisconnect();
            }
        }

        for (auto& [id, flowController] : flowControllers) {
            if (const auto flow = flowController.lock()) {
                mqttsuite::log::bridgeLog().debug() << "Terminating Flow of: [" << flow->getId() << "] " << flow->getInstanceName();

                flow->terminateFlow();
            }
        }
    }

    return flowControllers.empty();
}

static void
reportState(const std::string& instanceName, const core::socket::SocketAddress& socketAddress, const core::socket::State& state) {
    switch (state) {
        case core::socket::State::OK:
            mqttsuite::log::bridgeLog().debug() << instanceName << ": connected to '" << socketAddress.toString() << "'";
            break;
        case core::socket::State::DISABLED:
            mqttsuite::log::bridgeLog().debug() << instanceName << ": disabled";
            break;
        case core::socket::State::ERROR:
            mqttsuite::log::bridgeLog().debug() << instanceName << ": " << socketAddress.toString() << ": " << state.what();
            break;
        case core::socket::State::FATAL:
            mqttsuite::log::bridgeLog().debug() << instanceName << ": " << socketAddress.toString() << ": " << state.what();
            break;
    }
}

template <template <typename SocketContextFactoryT, typename... ArgsT> typename SocketClient>
static SocketClient<mqtt::bridge::SocketContextFactory> startClient( //
    const std::string& instanceName,
    const std::function<void(typename SocketClient<mqtt::bridge::SocketContextFactory>::Config*)>& configurator) {
    using Client = SocketClient<mqtt::bridge::SocketContextFactory>;
    using SocketAddress = typename Client::SocketAddress;

    Client socketClient = core::socket::stream::Client<Client>(instanceName, configurator);

    socketClient.getConfig()->Instance::configurable(false);
    socketClient.getConfig()->Remote::configurable(false);
    socketClient.getConfig()->setRetry()->setRetryBase(1);
    socketClient.getConfig()->setReconnect();

    const auto flow = socketClient.connect([instanceName](const SocketAddress& socketAddress, const core::socket::State& state) {
        reportState(instanceName, socketAddress, state);
    });
    handleFlowControllers(socketClient, flow);

    return socketClient;
}

template <typename HttpClient>
static HttpClient startClient( //
    const std::string& instanceName,
    const std::function<void(typename HttpClient::Config*)>& configurator) {
    using SocketAddress = typename HttpClient::SocketAddress;

    HttpClient httpClient(
        instanceName,
        [](const std::shared_ptr<web::http::client::MasterRequest>& req) {
            const std::string connectionName = req->getSocketContext()->getSocketConnection()->getConnectionName();

            req->set("Sec-WebSocket-Protocol", "mqtt");

            req->upgrade(
                "/ws",
                "websocket",
                [connectionName](bool success) {
                    mqttsuite::log::bridgeLog().debug() << connectionName << ": HTTP Upgrade (http -> websocket||"
                                                        << "mqtt" << ") start " << (success ? "success" : "failed");
                },
                []([[maybe_unused]] const std::shared_ptr<web::http::client::Request>& req,
                   [[maybe_unused]] const std::shared_ptr<web::http::client::Response>& res,
                   [[maybe_unused]] bool success) {
                },
                [connectionName]([[maybe_unused]] const std::shared_ptr<web::http::client::Request>& req, const std::string& message) {
                    mqttsuite::log::bridgeLog().debug() << connectionName << ": Request parse error: " << message;
                });
        },
        []([[maybe_unused]] const std::shared_ptr<web::http::client::Request>& req) {
            mqttsuite::log::bridgeLog().debug() << "Session ended";
        });

    configurator(httpClient.getConfig());

    httpClient.getConfig()->Instance::configurable(false);
    httpClient.getConfig()->Remote::configurable(false);
    httpClient.getConfig()->setRetry()->setRetryBase(1);
    httpClient.getConfig()->setReconnect();

    const auto flow = httpClient.connect([instanceName](const SocketAddress& socketAddress, const core::socket::State& state) {
        reportState(instanceName, socketAddress, state);
    });
    handleFlowControllers(httpClient, flow);

    return httpClient;
}

static void startBridges() {
    mqtt::bridge::lib::SSEDistributor::instance().bridgesStarting();

    for (const auto& [bridgeName, bridge] : mqtt::bridge::lib::BridgeStore::instance().getBridgeMap()) {
        mqttsuite::log::bridgeLog().info() << "Starting bridge: " << bridgeName;

        if (!bridge.getDisabled()) {
            mqtt::bridge::lib::SSEDistributor::instance().bridgeStarting(bridgeName);

            for (const auto& [fullInstanceName, broker] : bridge.getBrokerMap()) {
                if (!broker.getDisabled()) {
                    mqtt::bridge::lib::SSEDistributor::instance().brokerConnecting(bridgeName, fullInstanceName);

                    mqttsuite::log::bridgeLog().debug() << "  Creating broker instance: " << fullInstanceName;
                    const std::string& transport = broker.getTransport();
                    const std::string& protocol = broker.getProtocol();
                    const std::string& encryption = broker.getEncryption();

                    if (transport == "stream") {
                        if (protocol == "in") {
                            if (encryption == "legacy") {
#if CONFIG_MQTTSUITE_BRIDGE_TCP_IPV4
                                startClient<net::in::stream::legacy::SocketClient>( //
                                    fullInstanceName,
                                    [&broker](net::in::stream::legacy::config::ConfigSocketClient* config) {
                                        config->setDisableNagleAlgorithm();

                                        config->Remote::setHost(broker.getAddress()["host"]);
                                        config->Remote::setPort(broker.getAddress()["port"]);

                                        config->setDisabled(broker.getDisabled() || broker.getBridge().getDisabled());
                                    });
#endif // CONFIG_MQTTSUITE_BRIDGE_TCP_IPV4
                            } else if (encryption == "tls") {
#if CONFIG_MQTTSUITE_BRIDGE_TLS_IPV4
                                startClient<net::in::stream::tls::SocketClient>( //
                                    fullInstanceName,
                                    [&broker](net::in::stream::tls::config::ConfigSocketClient* config) {
                                        config->setDisableNagleAlgorithm();

                                        config->Remote::setHost(broker.getAddress()["host"]);
                                        config->Remote::setPort(broker.getAddress()["port"]);

                                        config->setDisabled(broker.getDisabled() || broker.getBridge().getDisabled());
                                    });
#endif // CONFIG_MQTTSUITE_BRIDGE_TLS_IPV4
                            }
                        } else if (protocol == "in6") {
                            if (encryption == "legacy") {
#if CONFIG_MQTTSUITE_BRIDGE_TCP_IPV6
                                startClient<net::in6::stream::legacy::SocketClient>( //
                                    fullInstanceName,
                                    [&broker](net::in6::stream::legacy::config::ConfigSocketClient* config) {
                                        config->setDisableNagleAlgorithm();

                                        config->Remote::setHost(broker.getAddress()["host"]);
                                        config->Remote::setPort(broker.getAddress()["port"]);

                                        config->setDisabled(broker.getDisabled() || broker.getBridge().getDisabled());
                                    });
#endif // CONFIG_MQTTSUITE_BRIDGE_TCP_IPV6
                            } else if (encryption == "tls") {
#if CONFIG_MQTTSUITE_BRIDGE_TLS_IPV6
                                startClient<net::in6::stream::tls::SocketClient>( //
                                    fullInstanceName,
                                    [&broker](net::in6::stream::tls::config::ConfigSocketClient* config) {
                                        config->setDisableNagleAlgorithm();

                                        config->Remote::setHost(broker.getAddress()["host"]);
                                        config->Remote::setPort(broker.getAddress()["port"]);

                                        config->setDisabled(broker.getDisabled() || broker.getBridge().getDisabled());
                                    });
#endif // CONFIG_MQTTSUITE_BRIDGE_TLS_IPV6
                            }
                        } else if (protocol == "un") {
                            if (encryption == "legacy") {
#if CONFIG_MQTTSUITE_BRIDGE_UNIX
                                startClient<net::un::stream::legacy::SocketClient>( //
                                    fullInstanceName,
                                    [&broker](net::un::stream::legacy::config::ConfigSocketClient* config) {
                                        config->Remote::setSunPath(broker.getAddress()["path"]);

                                        config->setDisabled(broker.getDisabled() || broker.getBridge().getDisabled());
                                    });
#endif // CONFIG_MQTTSUITE_BRIDGE_UNIX
                            } else if (encryption == "tls") {
#if CONFIG_MQTTSUITE_BRIDGE_UNIX_TLS
                                startClient<net::un::stream::tls::SocketClient>( //
                                    fullInstanceName,
                                    [&broker](net::un::stream::tls::config::ConfigSocketClient* config) {
                                        config->Remote::setSunPath(broker.getAddress()["path"]);

                                        config->setDisabled(broker.getDisabled() || broker.getBridge().getDisabled());
                                    });
#endif // CONFIG_MQTTSUITE_BRIDGE_UNIX_TLS
                            }
                        }
                    } else if (transport == "websocket") {
                        if (protocol == "in") {
                            if (encryption == "legacy") {
#if CONFIG_MQTTSUITE_BRIDGE_TCP_IPV4 && CONFIG_MQTTSUITE_BRIDGE_WS
                                startClient<web::http::legacy::in::Client>( //
                                    fullInstanceName,
                                    [&broker](net::in::stream::legacy::config::ConfigSocketClient* config) {
                                        config->setDisableNagleAlgorithm();

                                        config->Remote::setHost(broker.getAddress()["host"]);
                                        config->Remote::setPort(broker.getAddress()["port"]);

                                        config->setDisabled(broker.getDisabled() || broker.getBridge().getDisabled());
                                    });
#endif // CONFIG_MQTTSUITE_BRIDGE_TCP_IPV4 && CONFIG_MQTTSUITE_BRIDGE_WS
                            } else if (encryption == "tls") {
#if CONFIG_MQTTSUITE_BRIDGE_TLS_IPV4 && CONFIG_MQTTSUITE_BRIDGE_WSS
                                startClient<web::http::tls::in::Client>( //
                                    fullInstanceName,
                                    [&broker](net::in::stream::tls::config::ConfigSocketClient* config) {
                                        config->setDisableNagleAlgorithm();

                                        config->Remote::setHost(broker.getAddress()["host"]);
                                        config->Remote::setPort(broker.getAddress()["port"]);

                                        config->setDisabled(broker.getDisabled() || broker.getBridge().getDisabled());
                                    });
#endif // CONFIG_MQTTSUITE_BRIDGE_TLS_IPV4 && CONFIG_MQTTSUITE_BRIDGE_WSS
                            }
                        } else if (protocol == "in6") {
                            if (encryption == "legacy") {
#if CONFIG_MQTTSUITE_BRIDGE_TCP_IPV6 && CONFIG_MQTTSUITE_BRIDGE_WS
                                startClient<web::http::legacy::in6::Client>( //
                                    fullInstanceName,
                                    [&broker](net::in6::stream::legacy::config::ConfigSocketClient* config) {
                                        config->setDisableNagleAlgorithm();

                                        config->Remote::setHost(broker.getAddress()["host"]);
                                        config->Remote::setPort(broker.getAddress()["port"]);

                                        config->setDisabled(broker.getDisabled() || broker.getBridge().getDisabled());
                                    });
#endif // CONFIG_MQTTSUITE_BRIDGE_TCP_IPV6&&  CONFIG_MQTTSUITE_BRIDGE_WS
                            } else if (encryption == "tls") {
#if CONFIG_MQTTSUITE_BRIDGE_TLS_IPV6 && CONFIG_MQTTSUITE_BRIDGE_WSS
                                startClient<web::http::tls::in6::Client>( //
                                    fullInstanceName,
                                    [&broker](net::in6::stream::tls::config::ConfigSocketClient* config) {
                                        config->setDisableNagleAlgorithm();

                                        config->Remote::setHost(broker.getAddress()["host"]);
                                        config->Remote::setPort(broker.getAddress()["port"]);

                                        config->setDisabled(broker.getDisabled() || broker.getBridge().getDisabled());
                                    });
#endif // CONFIG_MQTTSUITE_BRIDGE_TLS_IPV6 && CONFIG_MQTTSUITE_BRIDGE_WSS
                            }
                        } else if (protocol == "un") {
                            if (encryption == "legacy") {
#if CONFIG_MQTTSUITE_BRIDGE_UNIX && CONFIG_MQTTSUITE_BRIDGE_WS
                                startClient<web::http::legacy::un::Client>( //
                                    fullInstanceName,
                                    [&broker](net::un::stream::legacy::config::ConfigSocketClient* config) {
                                        config->Remote::setSunPath(broker.getAddress()["path"]);

                                        config->setDisabled(broker.getDisabled() || broker.getBridge().getDisabled());
                                    });
#endif // CONFIG_MQTTSUITE_BRIDGE_UNIX &&  CONFIG_MQTTSUITE_BRIDGE_WS
                            } else if (encryption == "tls") {
#if CONFIG_MQTTSUITE_BRIDGE_UNIX_TLS && CONFIG_MQTTSUITE_BRIDGE_WSS
                                startClient<web::http::tls::un::Client>( //
                                    fullInstanceName,
                                    [&broker](net::un::stream::tls::config::ConfigSocketClient* config) {
                                        config->Remote::setSunPath(broker.getAddress()["path"]);

                                        config->setDisabled(broker.getDisabled() || broker.getBridge().getDisabled());
                                    });
#endif // CONFIG_MQTTSUITE_BRIDGE_UNIX_TLS && CONFIG_MQTTSUITE_BRIDGE_WSS
                            }
                        }
                    } else {
                        mqttsuite::log::bridgeLog().debug() << "    Transport '" << transport << "' not supported.";
                    }
                } else {
                    mqtt::bridge::lib::SSEDistributor::instance().brokerDisabled(bridgeName, fullInstanceName);
                }
            }
        } else {
            mqtt::bridge::lib::SSEDistributor::instance().bridgeDisabled(bridgeName);
        }
    }
}

int main(int argc, char* argv[]) {
    utils::Config::configRoot.newSubCommand<mqtt::bridge::ConfigBridge>()->setHtmlDir(MQTTSUITE_HTML_DIR);

    core::SNodeC::init(argc, argv);

    const express::Router router(express::middleware::JsonMiddleware());

    router.get("/api/bridge/config", [] APPLICATION(req, res) { // cppcheck-suppress unknownMacro
        res->set("Cache-Control", "no-store");
        res->json(mqtt::bridge::lib::BridgeStore::instance().getBridgesConfigJson());
    });

    router.patch("/api/bridge/config", [] APPLICATION(req, res) {
        req->getAttribute<nlohmann::json>(
            [&res](nlohmann::json& jsonPatch) {
                if (!restart) {
                    try {
                        mqtt::bridge::lib::BridgeStore::instance().patch(jsonPatch);
                        res->json({{"success", true}, {"persisted", true}, {"activation", "pending"}});

                        if (closeBridges()) {
                            restartBridges();
                        }
                    } catch (const std::invalid_argument& error) {
                        res->status(422).json({{"success", false}, {"message", error.what()}});
                    } catch (const nlohmann::json::exception&) {
                        res->status(422).json({{"success", false}, {"message", "Invalid JSON Patch or failed test"}});
                    } catch (const std::exception&) {
                        res->status(500).json({{"success", false}, {"message", "Cannot replace the bridge definition"}});
                    }
                } else {
                    res->status(409).send(
                        R"({"success": false, "message": "Bridge is in restarting state. Patch not applied"})"_json.dump());
                }
            },
            [&res](const std::string& key) {
                mqttsuite::log::bridgeLog().debug() << "Attribute type not found: " << key;

                res->status(400).send("Attribute type not found: " + key);
            });
    });

    router.get("/api/bridge/sse", [] APPLICATION(req, res) {
        if (web::http::ciContains(req->get("Accept"), "text/event-stream")) {
            res->set("Content-Type", "text/event-stream") //
                .set("Cache-Control", "no-cache")
                .set("Connection", "keep-alive");
            res->sendHeader();

            std::string data{"data"};
            mqtt::bridge::lib::SSEDistributor::instance().addEventReceiver(res, req->get("Last-Event-ID"));
        } else {
            res->redirect("/clients");
        }
    });

    router.get("/", [] APPLICATION(req, res) {
        res->redirect("/config");
    });

    router.get("/config", [] APPLICATION(req, res) {
        res->redirect("/config/index.html");
    });

    router.use("/config",
               express::middleware::StaticMiddleware(utils::Config::configRoot.getSubCommand<mqtt::bridge::ConfigBridge>()->getHtmlDir()));

    router.get("*", [] APPLICATION(req, res) {
        res->redirect("/config/index.html");
    });

    const auto adminServer = express::legacy::in::Server( //
        "admin-legacy",
        router,
        reportState, //
        [](net::in::stream::legacy::config::ConfigSocketServer* config) {
            config->Local::setHost("127.0.0.1")->setPort(8081);
            config->setRetry();
            config->setReuseAddress();
        });

    const auto adminTlsServer = express::tls::in::Server( //
        "admin-tls",
        router,
        reportState,
        [](net::in::stream::tls::config::ConfigSocketServer* config) {
            config->Local::setHost("127.0.0.1")->setPort(8082);
            config->setRetry();
            config->setReuseAddress();
        });

    const auto definition = utils::Config::configRoot.getSubCommand<mqtt::bridge::ConfigBridge>()->getDefinitionFile();
    const bool ready = !definition.empty() && mqtt::bridge::lib::BridgeStore::instance().loadAndValidate(definition);
    if (ready) {
        startBridges();
    }

    // SNode.C handles help and the required --definition option when no file was selected.
    return ready || definition.empty() ? core::SNodeC::start() : EXIT_FAILURE;
}
