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
#include <iot/mqtt/Topic.h>
#include <iot/mqtt/packets/Connack.h>
#include <iot/mqtt/packets/Publish.h>
#include <iot/mqtt/packets/Suback.h>

#ifndef DOXYGEN_SHOULD_SKIP_THIS

#include "lib/Log.h"

#include <algorithm>
#include <cstring>
#include <list>
#include <sstream>
#include <stdexcept>
#include <string>
#include <string_view>
#include <sys/ioctl.h>
#include <termios.h>
#include <tuple>
#include <unistd.h>
#include <utils/system/signal.h>
#include <vector>

#endif

#include <nlohmann/json.hpp>

// get current terminal width, fallback to 80
static int getTerminalWidth() {
    int termWidth = 80;

    struct winsize w;
    if (ioctl(STDOUT_FILENO, TIOCGWINSZ, &w) == 0 && w.ws_col > 0) {
        termWidth = w.ws_col;
    }

    return termWidth;
}

// split one paragraph of text into lines of at most `width` characters
static std::vector<std::string> wrapParagraph(const std::string& text, std::size_t width) {
    std::istringstream words(text);
    std::string word, line;
    std::vector<std::string> lines;
    while (words >> word) {
        if (line.empty()) {
            line = word;
        } else if (line.size() + 1 + word.size() <= width) {
            line += ' ' + word;
        } else {
            lines.push_back(line);
            line = word;
        }
    }

    if (!line.empty()) {
        lines.push_back(line);
    }

    return lines;
}

///
/// Formats:
///   prefix ┬ headLine
///          ├ <first message line>
///          │ <middle lines>
///          └ <last message line>
///
/// If `message` parses as JSON, we pretty‐print it (indent=2).
/// Otherwise we wrap it to the terminal width.
///
/// Returns the whole formatted string (with trailing newline on each line).
///
std::vector<std::string> static myformat(const std::string& prefix,
                                         const std::string& headLine,
                                         const std::string& message,
                                         std::size_t initialPrefixLength = 0) {
    // how many spaces before the box‐drawing char on subsequent lines?
    const size_t prefixLen = prefix.size();
    const size_t indentCount = prefixLen + 1;
    const std::string indent(indentCount, ' ');

    std::vector<std::string> lines;

    const int termWidth = getTerminalWidth();

    const auto margin = indentCount + 2 + initialPrefixLength;
    const auto width = static_cast<std::size_t>(termWidth);
    const auto avail = width > margin ? width - margin : 20u;

    auto wrapped = wrapParagraph(prefix + " ┬ " + headLine, width);

    bool first = true;
    for (const auto& line : wrapped) {
        lines.emplace_back((first ? "" : indent + "│ ") + line);
        first = false;
    }

    // try parsing as JSON
    try {
        auto j = nlohmann::json::parse(message);
        // pretty‐print with 2-space indent
        std::string pretty = j.dump(2);
        // split into lines
        std::istringstream prettyIStringStream(pretty);

        for (auto [line, lineNumnber] = std::tuple{std::string(""), 0}; std::getline(prettyIStringStream, line); lineNumnber++) {
            if (lineNumnber == 0 && !prettyIStringStream.eof()) {
                lines.push_back(indent + "├ " + line);
            } else if (prettyIStringStream.eof()) {
                lines.push_back(indent + "└ " + line);
            } else {
                lines.push_back(indent + "│ " + line);
            }
        }
    } catch (const nlohmann::json::exception&) {
        // Plain text and out-of-range JSON numbers still carry an observable value.
        std::istringstream messageIStringStream(message);
        std::vector<std::string> allLines;
        for (std::string line; std::getline(messageIStringStream, line);) {
            wrapped = wrapParagraph(line, avail);

            if (wrapped.empty()) {
                wrapped.push_back("");
            }

            allLines.insert(allLines.end(), wrapped.begin(), wrapped.end());
        }

        if (!allLines.empty() && allLines.back().empty()) {
            allLines.pop_back();
        }

        // emit with ├, │ and └
        for (std::size_t lineNumber = 0; lineNumber < allLines.size(); ++lineNumber) {
            if (lineNumber == 0 && lineNumber + 1 != allLines.size()) {
                lines.push_back(indent + "├ " + allLines[lineNumber]);
            } else if (lineNumber + 1 == allLines.size()) {
                lines.push_back(indent + "└ " + allLines[lineNumber]);
            } else {
                lines.push_back(indent + "│ " + allLines[lineNumber]);
            }
        }
    }

    return lines;
}

// 2025-05-28 17:46:11 0000000014358
static const std::string formatAsLogString(const std::string& prefix, const std::string& headLine, const std::string& message) {
    std::ostringstream formatAsLogStringStream;

    for (const std::string& line : myformat(prefix, headLine, message, 34)) {
        formatAsLogStringStream << (formatAsLogStringStream.view().empty() ? "" : "                                  ") << line << "\n";
    }

    std::string formatStr = formatAsLogStringStream.str();

    formatStr.pop_back();

    return formatStr;
}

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
        mqttsuite::log::cliLog().debug() << "MQTT: On Exit due to '" << strsignal(signum) << "' (SIG" << utils::system::sigabbrev_np(signum)
                                         << " = " << signum << ")";

        sendDisconnect();

        return Super::onSignal(signum);
    }

    void Mqtt::onConnackRejected(const iot::mqtt::packets::Connack& connack) {
        mqttsuite::log::cliLog().error() << "CONNECT refused, code " << static_cast<int>(connack.getReturnCode());
        mqttContext->close();
    }

    void Mqtt::onConnack(const iot::mqtt::packets::Connack&) {
        try {
            const auto destination = mqtt::lib::splitTopic(pubTopic, qoSDefault);
            if (!pubTopic.empty() && !iot::mqtt::isValidTopicName(destination.getName())) {
                throw std::invalid_argument("Invalid publication topic");
            }

            if (!subTopics.empty()) {
                std::list<iot::mqtt::Topic> filters;
                for (const auto& value : subTopics) {
                    const auto& filter = filters.emplace_back(mqtt::lib::splitTopic(value, qoSDefault));
                    mqttsuite::log::cliLog().info() << "  t: " << static_cast<int>(filter.getQoS()) << " | " << filter.getName();
                }

                if (sendSubscribe(filters).status != Submission::Status::Pending) {
                    throw std::invalid_argument("SUBSCRIBE rejected locally, check the filters");
                }
            }

            if (!pubTopic.empty()) {
                const auto status = sendPublish(destination.getName(), pubMessage, destination.getQoS(), pubRetain).status;
                if (status != Submission::Status::Pending && status != Submission::Status::Submitted) {
                    throw std::invalid_argument("PUBLISH rejected locally");
                }
                mqttsuite::log::cliLog().info() << "PUBLISH submitted";
            }
        } catch (const std::invalid_argument& error) {
            refused = true;
            mqttsuite::log::cliLog().error() << error.what();
        }

        finishIfReady();
    }

    void Mqtt::onSuback(const iot::mqtt::packets::Suback& suback) {
        for (const auto code : suback.getReturnCodes()) {
            mqttsuite::log::cliLog().info() << "  r: " << static_cast<int>(code);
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
        std::string prefix = "MQTT Publish";
        std::string headLine = publish.getTopic() + " │ QoS: " + std::to_string(static_cast<uint16_t>(publish.getQoS())) +
                               " │ Retain: " + (publish.getRetain() != 0 ? "true" : "false") +
                               " │ Dup: " + (publish.getDup() != 0 ? "true" : "false");

        mqttsuite::log::cliLog().info() << formatAsLogString(prefix, headLine, publish.getMessage());
    }

    void Mqtt::onPuback(const iot::mqtt::packets::Puback&) {
        mqttsuite::log::cliLog().info() << "PUBACK received";
        finishIfReady();
    }

    void Mqtt::onPubcomp(const iot::mqtt::packets::Pubcomp&) {
        mqttsuite::log::cliLog().info() << "PUBCOMP received";
        finishIfReady();
    }

} // namespace mqtt::mqttcli::lib
