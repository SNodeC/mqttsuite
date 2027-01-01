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

#include "Mqtt.h"

#include "lib/Log.h"
#include "lib/MappingAdminRouter.h"
#include "lib/MqttMapper.h"

#include <iot/mqtt/Topic.h>
#include <iot/mqtt/packets/Connack.h>
#include <iot/mqtt/packets/Publish.h>

#ifndef DOXYGEN_SHOULD_SKIP_THIS

#include <algorithm>
#include <iomanip>
#include <tuple>

#endif

namespace mqtt::mqttintegrator::lib {

    std::set<Mqtt*> Mqtt::mqttInstances;

    struct Mqtt::ScheduledPublish {
        utils::Timeval when = 0;
        std::size_t seq = 0;
        iot::mqtt::packets::Publish publish;
        utils::Timeval delay;
    };

    Mqtt::Mqtt(const std::string& connectionName,
               std::shared_ptr<mqtt::lib::MqttMapper> mqttMapper,
               const std::string& sessionStoreFileName)
        : iot::mqtt::client::Mqtt(connectionName, //
                                  mqttMapper->getClientId(),
                                  mqttMapper->getKeepAlive(),
                                  sessionStoreFileName)
        , mqttMapper(mqttMapper)
        , currentSubscriptions(mqttMapper->extractSubscriptions())
        , delayedQueue(this) {
        mqttInstances.insert(this);
    }

    Mqtt::~Mqtt() {
        mqttInstances.erase(this);
    }

    mqtt::lib::admin::ReloadResult Mqtt::updateSubscriptions(bool mustReconnect) {
        mqtt::lib::admin::ReloadResult reloadResult;

        reloadResult.instances = mqttInstances.size();
        if (mustReconnect) {
            reloadResult.mode = "reconnect";
        } else {
            reloadResult.mode = "hot";
        }

        for (Mqtt* mqtt : mqttInstances) {
            if (mustReconnect) {
                mqtt->sendDisconnect();
            } else {
                auto [subscribeCount, unsubscribeCount] = mqtt->resubscribe();

                reloadResult.subscribed += subscribeCount;
                reloadResult.unsubscribed += unsubscribeCount;
            }
        }

        return reloadResult;
    }

    void Mqtt::onConnected() {
        const auto& [cleanSession, //
                     willTopic,
                     willMessage,
                     WillQoS,
                     willRetain,
                     username,
                     password] = mqttMapper->getConnectPayload();

        sendConnect(cleanSession, willTopic, willMessage, WillQoS, willRetain, username, password);
    }

    bool Mqtt::onSignal(int signum) {
        sendDisconnect();
        return Super::onSignal(signum);
    }

    void Mqtt::onConnack(const iot::mqtt::packets::Connack& connack) {
        if (connack.getReturnCode() == 0 && !currentSubscriptions.empty()) {
            if (sendSubscribe(currentSubscriptions).status != Submission::Status::Pending) {
                snode::log::application(mqttsuite::log::integrator).error()
                    << connectionName << " SUBSCRIBE rejected locally  Filters: " << currentSubscriptions.size();
            }
        }
    }

    void Mqtt::onPublish(const iot::mqtt::packets::Publish& publish) {
        const auto& [immediatePublishes, scheduledPublishes] = mqttMapper->getMappings(publish);

        for (const mqtt::lib::MqttMapper::ScheduledPublish& delayedPublish : scheduledPublishes) {
            delayedQueue.delayPublish(delayedPublish.delay, delayedPublish.publish);
        }

        for (const iot::mqtt::packets::Publish& immediatePublish : immediatePublishes) {
            submitMapping(immediatePublish);
        }
    }

    void Mqtt::submitMapping(const iot::mqtt::packets::Publish& publish) const {
        const auto topic = publish.getTopic();
        const auto result = sendPublish(topic, publish.getMessage(), publish.getQoS(), publish.getRetain());
        if (result.status != Submission::Status::Pending && result.status != Submission::Status::Submitted) {
            snode::log::application(mqttsuite::log::integrator).error()
                << connectionName << " Mapping rejected locally  Topic: " << std::quoted(topic);
        }
    }

    std::pair<std::size_t, std::size_t> Mqtt::resubscribe() {
        std::list<iot::mqtt::Topic> newSubscriptions = mqttMapper->extractSubscriptions();

        std::list<std::string> topicsToUnsubscribe;
        for (const auto& currentTopic : currentSubscriptions) {
            const bool existsInNew = std::any_of(newSubscriptions.begin(), newSubscriptions.end(), [&](const auto& newTopic) {
                return currentTopic.getName() == newTopic.getName() && currentTopic.getQoS() == newTopic.getQoS();
            });

            if (!existsInNew) {
                topicsToUnsubscribe.push_back(currentTopic.getName());
            }
        }

        if (!topicsToUnsubscribe.empty()) {
            if (sendUnsubscribe(topicsToUnsubscribe).status != Submission::Status::Pending) {
                snode::log::application(mqttsuite::log::integrator).error()
                    << connectionName << " UNSUBSCRIBE rejected locally  Filters: " << topicsToUnsubscribe.size();
            }
        }

        std::list<iot::mqtt::Topic> topicsToSubscribe;
        for (const auto& newTopic : newSubscriptions) {
            const bool existsInOld = std::any_of(currentSubscriptions.begin(), currentSubscriptions.end(), [&](const auto& currentTopic) {
                return currentTopic.getName() == newTopic.getName() && currentTopic.getQoS() == newTopic.getQoS();
            });

            if (!existsInOld) {
                topicsToSubscribe.push_back(newTopic);
            }
        }

        if (!topicsToSubscribe.empty()) {
            if (sendSubscribe(topicsToSubscribe).status != Submission::Status::Pending) {
                snode::log::application(mqttsuite::log::integrator).error()
                    << connectionName << " SUBSCRIBE rejected locally  Filters: " << topicsToSubscribe.size();
            }
        }

        currentSubscriptions = newSubscriptions;

        return {topicsToSubscribe.size(), topicsToUnsubscribe.size()};
    }

    bool Mqtt::DelayedQueue::EarlierFirst::operator()(const ScheduledPublish& a, const ScheduledPublish& b) const {
        if (a.when != b.when) {
            return a.when > b.when;
        }

        return a.seq > b.seq;
    }

    Mqtt::DelayedQueue::DelayedQueue(Mqtt* mqtt)
        : mqtt(mqtt) {
    }

    Mqtt::DelayedQueue::~DelayedQueue() {
        delayTimer.cancel();
    }

    void Mqtt::DelayedQueue::processDue() {
        const auto now = utils::Timeval::currentTime();

        while (!empty() && top().when <= now) {
            const iot::mqtt::packets::Publish duePublish = top().publish;
            pop();

            mqtt->submitMapping(duePublish);
        }
    }

    void Mqtt::DelayedQueue::armDelayTimer() {
        delayTimer.cancel();

        auto delay = top().when - utils::Timeval::currentTime();
        if (delay < utils::Timeval{}) {
            delay = utils::Timeval{};
        }

        delayTimer = core::timer::Timer::singleshotTimer(
            [this]() {
                processDue();

                if (!empty()) {
                    armDelayTimer();
                }
            },
            delay);
    }

    void Mqtt::DelayedQueue::delayPublish(const utils::Timeval& delay, const iot::mqtt::packets::Publish& publish) {
        minHeap.emplace(utils::Timeval::currentTime() + delay, nextSeq++, publish, delay);
        armDelayTimer();
    }

    bool Mqtt::DelayedQueue::empty() const {
        return minHeap.empty();
    }

    Mqtt::ScheduledPublish const& Mqtt::DelayedQueue::top() const {
        return minHeap.top();
    }

    void Mqtt::DelayedQueue::pop() {
        minHeap.pop();
    }

} // namespace mqtt::mqttintegrator::lib
