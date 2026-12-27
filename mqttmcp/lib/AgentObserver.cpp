/* SPDX-License-Identifier: GPL-3.0-or-later */
#include "AgentObserver.h"

#include "ConfigSections.h"
#include "MqttMcp.h"
#include "SubscriptionRegistry.h"
#include "lib/Log.h"

#include <ai/openai/codex/frontend/AutonomousController.h>
#include <ai/openai/codex/frontend/CodexBridge.h>
#include <ai/openai/codex/frontend/Observations.h>
#include <algorithm>
#include <climits>
#include <compare>
#include <cstdio>
#include <fcntl.h>
#include <filesystem>
#include <fstream>
#include <iot/mqtt/Topic.h>
#include <map>
#include <nlohmann/json.hpp>
#include <optional>
#include <ranges>
#include <stdexcept>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#include <utility>

namespace mqtt::mqttmcp::lib {
    using Json = nlohmann::json;
    using ai::openai::codex::frontend::AutonomousController;

    namespace {
        // At most 64 filters of 256 bytes, including JSON escaping and generated names.
        constexpr std::size_t storeBytes = 256 * 1024;

        std::string readFile(const std::string& path) {
            const auto size = std::filesystem::file_size(path);
            if (!std::filesystem::is_regular_file(path) || size > 1048576) {
                throw std::invalid_argument("Expected a regular agent file of at most 1 MiB");
            }
            std::ifstream input(path);
            std::string data(static_cast<std::size_t>(size), '\0');
            if (!input.read(data.data(), static_cast<std::streamsize>(data.size())) || input.peek() != EOF ||
                data.find_first_not_of(" \t\r\n") == std::string::npos || data.find('\0') != std::string::npos) {
                throw std::invalid_argument("Invalid agent file");
            }

            return data;
        }

        int number(const Json& value, const char* key, int fallback, int low, int high) {
            const auto v = value.value(key, Json(fallback));
            if (!v.is_number_integer() || v < low || v > high) {
                throw std::invalid_argument(std::string("Invalid agent setting ") + key);
            }

            return v.get<int>();
        }
    } // namespace

    bool AgentObserver::intersects(std::string_view left, std::string_view right) {
        std::optional<std::string_view> a(left), b(right);
        std::string witness;
        bool first = true;
        bool possible = iot::mqtt::isValidTopicFilter(left) && iot::mqtt::isValidTopicFilter(right);
        while (possible && a && b && (*a != "#" || *b != "#")) {
            const auto x = *a == "#" ? *a : iot::mqtt::takeTopicLevel(a);
            const auto y = *b == "#" ? *b : iot::mqtt::takeTopicLevel(b);
            if (!first) {
                witness += '/';
            }
            first = false;
            if (x != "+" && x != "#") {
                witness += x;
            } else if (y != "+" && y != "#") {
                witness += y;
            } else {
                witness += "x";
            }
            possible = x == y || x == "+" || y == "+" || x == "#" || y == "#";
        }
        if (witness.empty() && a && b && *a == "#" && *b == "#") {
            witness = first ? "x" : "/";
        }

        return possible && iot::mqtt::matchTopic(witness, left) && iot::mqtt::matchTopic(witness, right);
    }

    AgentObserver::AgentObserver(AutonomousController& controller, MqttMcp& server)
        : controller(controller)
        , server(server) {
    }

    AgentObserver::~AgentObserver() {
        deadline.cancel();
        controller.bridge().observations().onChange({});
        if (store) {
            ::munmap(store, storeBytes);
        }
    }

    void AgentObserver::configure(const ConfigMcp& config, const ConfigSession& session) {
        const auto settings = Json::parse(readFile(config.getAgentConfig()));
        transport = settings.value("transport", "unix");
        endpoint = settings.value("endpoint", "/codex");
        maxBackoff = number(settings, "maxBackoffSeconds", 60, 1, 3600);
        startupMs = number(settings, "startupMs", 30000, -1, 3600000);
        binding.conversation = settings.at("conversation");
        binding.workspace = settings.value("workspace", "");
        binding.policy = settings.value("policy", "display");
        binding.capacity = number(settings, "capacity", 1, 0, binding.maxCapacity);
        binding.intervalMs = number(settings, "intervalMs", 1000, binding.minInterval, binding.maxInterval);
        binding.maxAgeMs = number(settings, "maxAgeMs", 60000, binding.minAge, binding.maxAge);
        binding.maxBytes = number(settings, "maxBytes", 8192, binding.minSize, binding.maxSize);
        const auto path = settings.value("instructionsFile", "");
        if (!binding.valid() ||
            (binding.conversation == "new" && (!binding.workspace.starts_with('/') || !std::filesystem::is_directory(binding.workspace))) ||
            (binding.conversation != "new" && !path.empty())) {
            throw std::invalid_argument("Invalid agent binding, new requires an absolute workspace and only new accepts instructions");
        }

        outputs = config.getAllowPublish();
        const auto& grants = settings.at("allowSubscribe");
        if (!grants.is_array() || grants.size() > 64) {
            throw std::invalid_argument("Expected up to 64 agent grants");
        }
        for (const auto& item : grants) {
            const auto filter = item.get<std::string>();
            if (filter.size() > 256 || !iot::mqtt::isValidTopicFilter(filter)) {
                throw std::invalid_argument("Invalid agent grant");
            }
            server.subscriptions[filter].agent = true;
        }

        const auto load = [&](const Json& entries, bool configured) {
            if (!entries.is_array()) {
                throw std::invalid_argument("Expected a commission array");
            }
            for (const auto& entry : entries) {
                const auto filter = entry.at("filter").get<std::string>();
                const auto qos = number(entry, "qos", 0, 0, 2);
                const auto raw = configured ? number(entry, "rawBytes", binding.maxBytes, 0, binding.maxSize) : binding.maxBytes;
                const auto bytes = configured ? number(entry, "documentBytes", binding.maxBytes, 1, binding.maxBytes) : binding.maxBytes;
                if (!entry.at("source").is_number_unsigned()) {
                    throw std::invalid_argument("Expected unsigned source ID");
                }
                commission(filter,
                           {entry.at("source"),
                            entry.value("namespace", "mqttmcp"),
                            entry.at("name"),
                            static_cast<std::uint8_t>(qos),
                            configured && entry.value("retained", false),
                            static_cast<std::size_t>(raw),
                            static_cast<std::size_t>(bytes),
                            configured});
            }
        };
        load(settings.value("commissions", Json::array()), true);
        auto instructions = path.empty() ? "" : readFile(path);
        static_cast<void>(Json(instructions).dump());
        controller.configure(binding, std::move(instructions), number(settings, "readyFd", 0, 0, INT_MAX));
        if (session.getRetainSession()) {
            const auto file = session.getSessionStore() + ".commissions";
            const int fd = ::open(file.c_str(), O_RDWR | O_CREAT | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK, 0600);
            struct stat info{};
            if (fd >= 0 && ::fstat(fd, &info) == 0 && S_ISREG(info.st_mode) && info.st_nlink == 1 &&
                (info.st_size == storeBytes || (!info.st_size && ::posix_fallocate(fd, 0, storeBytes) == 0))) {
                auto* mapping = ::mmap(nullptr, storeBytes, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
                if (mapping != MAP_FAILED) {
                    store = static_cast<char*>(mapping);
                }
            }
            if (fd >= 0) {
                ::close(fd);
            }
            if (!store) {
                throw std::runtime_error("Cannot open private commission store");
            }
            if (info.st_size) {
                load(Json::parse(store, store + storeBytes), false);
            } else {
                save();
            }
        }
    }

    void AgentObserver::commission(const std::string& filter, Commission value) {
        if (!server.subscriptions.contains(filter) || !server.subscriptions.at(filter).agent) {
            throw std::invalid_argument("No exact agent grant for " + filter);
        }
        for (const auto& [other, record] : server.subscriptions) {
            if (record.commission && intersects(filter, other)) {
                throw std::invalid_argument("Overlapping commissions " + filter + " and " + other);
            }
        }
        for (const auto& output : outputs) {
            if (intersects(filter, output)) {
                throw std::invalid_argument("Commission " + filter + " intersects publication grant " + output);
            }
        }

        if (value.source == UINT64_MAX || value.nameSpace.size() > 256 || value.name.size() > 256 ||
            !controller.bridge().observations().addSource(value.source, {value.nameSpace, value.name})) {
            throw std::invalid_argument("Duplicate source ID or empty label");
        }
        nextSource = std::max(nextSource, value.source + 1);
        auto& record = server.subscriptions.at(filter);
        record.commission = std::move(value);
        record.withdrawing = false;
    }

    void AgentObserver::save() {
        if (store) {
            auto entries = Json::array();
            for (const auto& [filter, record] : server.subscriptions) {
                if (const auto& c = record.commission; c && !c->configured) {
                    entries.push_back(
                        {{"filter", filter}, {"qos", c->qos}, {"source", c->source}, {"namespace", c->nameSpace}, {"name", c->name}});
                }
            }
            const auto data = entries.dump();
            if (data.size() > storeBytes) {
                server.fail();
                throw std::runtime_error("Commission store overflow");
            }
            std::fill(std::copy(data.begin(), data.end(), store), store + storeBytes, ' ');
            if (::msync(store, storeBytes, MS_ASYNC) != 0) {
                server.fail();
                throw std::runtime_error("Cannot flush commission store");
            }
        }
    }

    std::string AgentObserver::change(const std::string& filter, bool desired, std::uint8_t qos) {
        auto& record = server.subscriptions.at(filter);
        auto& current = record.commission;
        std::string error;
        if (desired) {
            try {
                const auto limit = static_cast<std::size_t>(binding.maxBytes);
                std::string label = "source_" + std::to_string(nextSource);
                for (const char byte : filter) {
                    if (label.size() < 64) {
                        label +=
                            ((byte >= '0' && byte <= '9') || (byte >= 'A' && byte <= 'Z') || (byte >= 'a' && byte <= 'z')) ? byte : '_';
                    }
                }
                commission(filter, {nextSource, "mqttmcp", label, qos, false, limit, limit, false});
            } catch (const std::invalid_argument& failure) {
                error = failure.what();
            }
        } else if (!current || current->configured) {
            error = "Only an agent-owned commission may be removed";
        } else {
            controller.bridge().observations().removeSource(current->source);
            current.reset();
            record.withdrawing = !record.desired;
        }

        if (error.empty()) {
            save();
        }

        return error;
    }

    void AgentObserver::rejected(const std::string& filter) {
        ++rejectedCommissions;
        change(filter, false, 0);
    }

    void AgentObserver::offer(const Publication& publication) {
        bool withdrawing = false;
        const auto it = std::ranges::find_if(server.subscriptions, [&](const auto& entry) {
            const auto& [filter, record] = entry;
            const bool match = (record.commission || record.withdrawing) && iot::mqtt::matchTopic(publication.topic, filter);
            withdrawing |= match && record.withdrawing;

            return match && record.commission.has_value();
        });
        if (it != server.subscriptions.end()) {
            ++matched;
            const auto& c = *it->second.commission;
            if (publication.retained && !c.retained) {
                ++retainedSkipped;
            } else if (publication.payload.size() > c.rawBytes) {
                ++tooLarge;
            } else {
                try {
                    auto data = publication.document(publication.sequence).dump();
                    if (data.size() > c.documentBytes) {
                        ++tooLarge;
                    } else {
                        controller.bridge().observations().submit(
                            {c.source, publication.sequence, publication.receivedMs, publication.received, std::move(data)});
                    }
                } catch (const Json::exception&) {
                    ++encodingFailed;
                }
            }
        } else if (withdrawing) {
            ++matched;
            ++ineligible;
        }
    }

    void AgentObserver::connect() {
        deadline.cancel();
        if (auto start = std::exchange(connectBroker, {})) {
            start();
        }
    }

    void AgentObserver::start(std::function<void()> connectMqtt) {
        connectBroker = std::move(connectMqtt);
        controller.bridge().observations().onChange([this](const auto& state, const auto* observation) {
            if (controller.ready()) {
                if (!controller.notifyReady()) {
                    mqttsuite::log::mcpLog().error() << "Agent readiness notification failed";
                }
                connect();
            } else if (startupMs < 0 && connectBroker && state.state == "suspended" && !state.reason.empty()) {
                mqttsuite::log::mcpLog().error() << "Agent startup failed: " << state.reason;
                server.fail();
            }
            if (observation) {
                mqttsuite::log::mcpLog().info() << "Agent observation " << observation->content;
            }
        });
        if (startupMs == 0) {
            connect();
        } else if (startupMs > 0) {
            deadline = core::timer::Timer::singleshotTimer(
                [this] {
                    connect();
                },
                startupMs / 1000.0);
        }
    }

    Json AgentObserver::status() const {
        auto& sdk = controller.bridge();
        const auto& s = sdk.observations().status();

        return {{"controller", sdk.hasObservationControl()},
                {"providerReady", sdk.providerReady()},
                {"providerGeneration", sdk.providerGeneration()},
                {"bindingReady", controller.ready()},
                {"toolReachability", "unknown"},
                {"specialized", sdk.observations().specialized()},
                {"state", s.state},
                {"reason",
                 s.active() || !s.reason.empty() ? s.reason
                 : !sdk.hasObservationControl()  ? "waiting for controller"
                                                 : "waiting for provider"},
                {"generation", s.generation},
                {"conversation", s.binding.conversation},
                {"creationUnresolved", s.creationUnresolved},
                {"failedRefusals", controller.failedRefusals()},
                {"matched", matched},
                {"ineligible", ineligible},
                {"retainedSkipped", retainedSkipped},
                {"tooLarge", tooLarge},
                {"encodingFailed", encodingFailed},
                {"rejectedCommissions", rejectedCommissions},
                {"offered", s.offered},
                {"rejected", s.rejected},
                {"displaced", s.displaced},
                {"expired", s.expired},
                {"discarded", s.discarded},
                {"displayed", s.displayed},
                {"inserted", s.inserted},
                {"started", s.started},
                {"refused", s.refused},
                {"uncertain", s.uncertain},
                {"queued", s.queued},
                {"inFlight", s.inFlight},
                {"completed", s.completed},
                {"failed", s.failed},
                {"interrupted", s.interrupted},
                {"unresolved", s.unresolved},
                {"running", s.running}};
    }
} // namespace mqtt::mqttmcp::lib
