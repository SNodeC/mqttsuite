/*
 * MQTTSuite - A lightweight MQTT Integration System
 * Copyright (C) Volker Christian <me@vchrist.at>
 *               2022, 2023, 2024, 2025, 2026
 *
 * This program is free software: you can redistribute it and/or modify it under
 * the terms of the GNU General Public License as published by the Free Software
 * Foundation, either version 3 of the License, or (at your option) any later
 * version.
 *
 * This program is distributed in the hope that it will be useful, but WITHOUT
 * ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS
 * FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License along with
 * this program. If not, see <http://www.gnu.org/licenses/>.
 */

#ifndef MQTTSUITE_LOG_H
#define MQTTSUITE_LOG_H

#include <Log.h> // IWYU pragma: export
#include <core/socket/SocketAddress.h>
#include <core/socket/State.h>
#include <iomanip>
#include <ios>
#include <iot/mqtt/packets/Suback.h>
#include <list>
#include <optional>
#include <string>

namespace mqttsuite::log {

    inline constexpr char broker[] = "mqttsuite.broker";
    inline constexpr char integrator[] = "mqttsuite.integrator";
    inline constexpr char bridge[] = "mqttsuite.bridge";
    inline constexpr char cli[] = "mqttsuite.cli";
    inline constexpr char store[] = "mqttsuite.store";
    inline constexpr char mcp[] = "mqttsuite.mcp";

    inline snode::log::Logger mappingLog() {
        return snode::log::application("mqttsuite.mapping");
    }

    inline snode::log::Logger bridgeLog() {
        return snode::log::application(bridge);
    }

    inline snode::log::Logger storeLog() {
        return snode::log::application(store);
    }

    inline snode::log::Logger mcpLog() {
        return snode::log::application(mcp);
    }

    inline void reportState(const char* component,
                            const std::string& instance,
                            const core::socket::SocketAddress& address,
                            const core::socket::State& state) {
        const auto log = snode::log::makeLogger(
            {.boundary = snode::log::Boundary::Instance, .component = component, .identity = {.instance = instance}});
        switch (state) {
            case core::socket::State::OK:
                log.debug() << "Endpoint active: " << address.toString();
                break;
            case core::socket::State::DISABLED:
                log.trace() << "Endpoint disabled";
                break;
            case core::socket::State::ERROR:
            case core::socket::State::FATAL:
                log.error() << "Endpoint failed: " << address.toString() << "  Reason: " << state.what();
                break;
        }
    }

    inline void
    reportSuback(const snode::log::Logger& log, const iot::mqtt::packets::Suback& suback, const std::list<std::string>& requests) {
        auto request = requests.begin();
        for (const auto code : suback.getReturnCodes()) {
            auto record = code == 0x80 ? log.warn() : log.info();
            record << "SUBACK received  Packet ID: 0x" << std::hex << std::setfill('0') << std::setw(4) << suback.getPacketIdentifier()
                   << std::dec;
            if (request != requests.end()) {
                record << "  Request: " << std::quoted(*request++);
            }
            record << (code == 0x80 ? "  Refused" : "  Granted QoS") << " (r: " << static_cast<unsigned>(code) << ")";
        }
    }

} // namespace mqttsuite::log

#endif // MQTTSUITE_LOG_H
