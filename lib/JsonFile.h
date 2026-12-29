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

#ifndef MQTTSUITE_LIB_JSONFILE_H
#define MQTTSUITE_LIB_JSONFILE_H

#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <nlohmann/json.hpp>
#include <stdexcept>
#include <string>
#include <unistd.h>

namespace mqtt::lib {

    // One writer per private directory. No reader can observe a partially written configuration.
    inline void replaceJsonFile(const std::filesystem::path& path, const nlohmann::json& document) {
        const auto status = std::filesystem::symlink_status(path);
        if (std::filesystem::exists(status) && (!std::filesystem::is_regular_file(status) || ::access(path.c_str(), W_OK) != 0)) {
            throw std::runtime_error("Expected a writable regular configuration file");
        }

        const std::string bytes = document.dump(4) + '\n';
        std::string temporary = path.string() + ".XXXXXX";
        const int file = ::mkstemp(temporary.data());
        if (file < 0) {
            throw std::runtime_error("Cannot create a private configuration file");
        }

        std::size_t offset = 0;
        bool success = true;
        while (success && offset < bytes.size()) {
            const auto written = ::write(file, bytes.data() + offset, bytes.size() - offset);
            success = written > 0;
            if (success) {
                offset += static_cast<std::size_t>(written);
            }
        }

        success = success && ::fsync(file) == 0;
        if (::close(file) != 0 || !success || std::rename(temporary.c_str(), path.c_str()) != 0) {
            std::remove(temporary.c_str());
            throw std::runtime_error("Cannot replace configuration file");
        }
    }

} // namespace mqtt::lib

#endif // MQTTSUITE_LIB_JSONFILE_H
