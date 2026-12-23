/* SPDX-License-Identifier: GPL-3.0-or-later */
#include "AgentObserver.h"

#include "ConfigSections.h"
#include "MqttMcp.h"
#include "lib/Log.h"

#include <ai/openai/codex/frontend/AutonomousController.h>
#include <ai/openai/codex/protocol/RuntimePaths.h>
#include <cerrno>
#include <cstdio>
#include <fcntl.h>
#include <filesystem>
#include <fstream>
#include <iot/mqtt/Topic.h>
#include <memory>
#include <sys/stat.h>
#include <system_error>
#include <unistd.h>
#include <utility>
#include <utils/Config.h>

namespace mqtt::mqttmcp::lib {
    using Json = nlohmann::json;
    using ai::openai::codex::frontend::AutonomousController;

    namespace {
        std::string readFile(const std::string& path) {
            const auto size = std::filesystem::file_size(path);
            if (!std::filesystem::is_regular_file(path) || size > 1048576) {
                throw std::invalid_argument("Expected a regular agent file of at most 1 MiB");
            }
            std::ifstream input(path);
            std::string data(size, '\0');
            if (!input.read(data.data(), data.size()) || input.peek() != EOF || data.find_first_not_of(" \t\r\n") == std::string::npos ||
                data.find('\0') != std::string::npos) {
                throw std::invalid_argument("Invalid agent file");
            }

            return data;
        }

        std::system_error fileError(const std::string& path, const char* operation, int code = errno) {
            return std::system_error(code, std::generic_category(), std::string(operation) + " " + path);
        }

        void removeStaleTemporary(const std::string& temporary) {
            if (::unlink(temporary.c_str()) == 0) {
                mqttsuite::log::mcpLog().warn() << "Removed stale commission store " << temporary;
            } else if (errno != ENOENT) {
                throw fileError(temporary, "unlink");
            }
        }

        void replaceStore(const std::string& path, std::string_view data) {
            const auto temporary = path + ".tmp";
            const auto directory = std::filesystem::path(path).parent_path();
            removeStaleTemporary(temporary);
            int fd = ::open(temporary.c_str(), O_WRONLY | O_CREAT | O_EXCL | O_TRUNC | O_NOFOLLOW | O_CLOEXEC, 0600);
            if (fd < 0) {
                throw fileError(temporary, "open");
            }

            try {
                while (!data.empty()) {
                    const auto written = ::write(fd, data.data(), data.size());
                    if (written > 0) {
                        data.remove_prefix(static_cast<std::size_t>(written));
                    } else if (written == 0 || errno != EINTR) {
                        throw fileError(temporary, "write", written == 0 ? EIO : errno);
                    }
                }
                if (::fsync(fd) < 0) {
                    throw fileError(temporary, "fsync");
                }
                if (::close(std::exchange(fd, -1)) < 0) {
                    throw fileError(temporary, "close");
                }
                if (::rename(temporary.c_str(), path.c_str()) < 0) {
                    throw fileError(path, "rename temporary commission store over");
                }
            } catch (...) {
                if (fd >= 0) {
                    ::close(fd);
                }
                if (::unlink(temporary.c_str()) < 0 && errno != ENOENT) {
                    mqttsuite::log::mcpLog().warn() << fileError(temporary, "unlink").what();
                }
                throw;
            }

            // Rename committed the new intent. Every subsequent change writes a complete snapshot.
            const int parent = ::open(directory.empty() ? "." : directory.c_str(), O_RDONLY | O_DIRECTORY | O_CLOEXEC);
            if (parent < 0 || ::fsync(parent) < 0) {
                const auto failure = fileError(path, parent < 0 ? "open directory for" : "fsync directory for");
                mqttsuite::log::mcpLog().error() << "Uncertain durability after rename: " << failure.what();
            }
            if (parent >= 0 && ::close(parent) < 0) {
                mqttsuite::log::mcpLog().warn() << fileError(path, "close directory for").what();
            }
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
    }

    bool AgentObserver::checkWorkspace(const std::string& path) {
        namespace fs = std::filesystem;
        bool accepted = true;
        try {
            const fs::path requested(path);
            if (!requested.empty()) {
                if (!requested.is_absolute() || !fs::is_directory(requested)) {
                    throw std::invalid_argument("Expected an existing absolute agent workspace");
                }
                const auto workspace = fs::canonical(requested);
                const auto separate = [&](const fs::path& resolved) {
                    const auto match = std::ranges::mismatch(workspace, resolved);
                    if (match.in1 == workspace.end() || match.in2 == resolved.end()) {
                        throw std::invalid_argument("Agent workspace overlaps private path " + resolved.string());
                    }
                };
                const auto home = std::getenv("HOME");
                const auto codex = std::getenv("CODEX_HOME");
                const auto directory = codex && *codex ? fs::path(codex) : fs::path(home ? home : "") / ".codex";
                separate(fs::weakly_canonical(fs::absolute(directory)));
                separate(fs::weakly_canonical(ai::openai::codex::protocol::runtimeDirectory()));
                for (const auto& file : utils::Config::configRoot.getOption("--config-file")->results()) {
                    const auto target = fs::canonical(file);
                    if (fs::is_regular_file(target)) {
                        if (fs::hard_link_count(target) > 1) {
                            throw std::invalid_argument("Cannot establish workspace separation for multiply linked " + file);
                        }
                        separate(fs::canonical(fs::absolute(file).parent_path()));
                        separate(target.parent_path());
                    }
                }
                for (const auto& file : privateFiles) {
                    if (!file.empty()) {
                        const auto name = fs::absolute(file);
                        separate(fs::weakly_canonical(name));
                        separate(fs::weakly_canonical(name.parent_path()) / name.filename());
                        if (fs::is_regular_file(name) && fs::hard_link_count(name) > 1) {
                            throw std::invalid_argument("Cannot establish workspace separation for multiply linked " + file);
                        }
                    }
                }
            }
        } catch (const std::exception& failure) {
            mqttsuite::log::mcpLog().error() << "Invalid agent workspace: " << failure.what();
            controller.stop();
            server.fail();
            accepted = false;
        }

        return accepted;
    }

    void AgentObserver::configure(const ConfigMcp& config, const ConfigSession& session, std::string endpoint) {
        waitForInferenceMs = config.getMqttWaitForInferenceMs();
        binding = config.getAgentBinding();
        const auto path = config.getAgentInstructionsFile();
        if (!binding.valid() || (binding.conversation == "new" && !binding.workspace.starts_with('/')) ||
            (binding.conversation != "new" && !path.empty())) {
            throw std::invalid_argument(
                "Agent requires --agent-conversation, new requires an absolute workspace and only new accepts instructions");
        }

        privateFiles = {config.getTokenFile(), config.getAgentTokenFile(), std::move(endpoint)};
        if (session.getRetainSession()) {
            privateFiles.push_back(session.getSessionStore());
            store = session.getSessionStore() + ".commissions";
            privateFiles.push_back(store);
        }
        if (!checkWorkspace(binding.workspace)) {
            throw std::invalid_argument("Agent workspace rejected");
        }
        outputs = config.getAllowPublish();
        const auto& grants = config.getAgentAllowSubscribe();
        if (grants.size() > 64) {
            throw std::invalid_argument("Expected up to 64 agent grants");
        }
        for (const auto& filter : grants) {
            if (filter.size() > 256 || !iot::mqtt::isValidTopicFilter(filter)) {
                throw std::invalid_argument("Invalid agent grant " + filter);
            }
            server.subscriptions[filter].agent = true;
        }

        const auto count = config.getAgentCommissionCount();
        for (std::size_t index = 0; index < count; ++index) {
            try {
                auto [filter, value] = config.getAgentCommission(index);
                commission(filter, std::move(value));
            } catch (const std::invalid_argument& error) {
                throw std::invalid_argument("--agent-commission #" + std::to_string(index + 1) + " " + error.what());
            }
        }

        auto instructions = path.empty() ? "" : readFile(path);
        try {
            static_cast<void>(Json(instructions).dump());
        } catch (const Json::type_error&) {
            throw std::invalid_argument("Expected UTF-8 agent instructions");
        }
        controller.configure(binding, std::move(instructions), config.getAgentReadyFd());
        if (!store.empty()) {
            restore();
        }
    }

    void AgentObserver::restore() {
        removeStaleTemporary(store + ".tmp");

        const int fd = ::open(store.c_str(), O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC);
        if (fd < 0) {
            if (errno != ENOENT) {
                throw fileError(store, "open");
            }
            save();
        } else {
            const auto closeInput = [](std::FILE* file) {
                std::fclose(file);
            };
            const std::unique_ptr<std::FILE, decltype(closeInput)> input(::fdopen(fd, "r"));
            if (!input) {
                const auto failure = fileError(store, "fdopen");
                ::close(fd);
                throw failure;
            }
            struct stat info{};
            if (::fstat(fd, &info) < 0) {
                throw fileError(store, "fstat");
            }
            if (!S_ISREG(info.st_mode) || info.st_nlink != 1) {
                throw std::invalid_argument("Cannot read private regular commission store " + store);
            }

            std::size_t keys = 0;
            const auto entries = Json::parse(
                input.get(),
                [&keys](int, Json::parse_event_t event, Json&) {
                    keys += event == Json::parse_event_t::key;

                    return true;
                },
                false);
            if (std::ferror(input.get())) {
                throw fileError(store, "read");
            }
            // A NUL stops the lexer before EOF. A duplicate key disappears from the DOM.
            if (!std::feof(input.get()) || !entries.is_array() || entries.size() > 64 || keys != 5 * entries.size()) {
                throw std::invalid_argument("Malformed commission store " + store + ", expected up to 64 entries");
            }

            bool dropped = false;
            const auto bytes = static_cast<std::size_t>(binding.maxBytes);
            for (const auto& entry : entries) {
                if (!entry.is_object() || entry.size() != 5 || !entry.contains("filter") || !entry["filter"].is_string() ||
                    !entry.contains("qos") || !entry["qos"].is_number_unsigned() || entry["qos"] > 2 || !entry.contains("source") ||
                    !entry["source"].is_number_unsigned() || entry["source"] == UINT64_MAX || !entry.contains("namespace") ||
                    !entry["namespace"].is_string() || !entry.contains("name") || !entry["name"].is_string()) {
                    throw std::invalid_argument("Malformed commission store " + store);
                }
                const auto& filter = entry["filter"].get_ref<const std::string&>();
                try {
                    commission(filter, {entry["source"], entry["namespace"], entry["name"], entry["qos"], false, bytes, bytes, false});
                } catch (const std::invalid_argument& failure) {
                    mqttsuite::log::mcpLog().warn() << "Dropping commission " << filter << " from " << store << ": " << failure.what();
                    dropped = true;
                }
            }
            if (dropped) {
                save();
            }
        }
    }

    void AgentObserver::commission(const std::string& filter, Commission value, bool persist) {
        if (!server.subscriptions.contains(filter) || !server.subscriptions.at(filter).agent) {
            throw std::invalid_argument("No exact agent grant for " + filter);
        }
        if (server.subscriptions.at(filter).commission) {
            throw std::invalid_argument("Duplicate filter " + filter);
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

        if (value.source == UINT64_MAX) {
            throw std::invalid_argument("Source ID exhausted");
        }
        if (value.nameSpace.empty() || value.name.empty()) {
            throw std::invalid_argument("Empty source namespace or name");
        }
        if (value.nameSpace.size() > 256 || value.name.size() > 256) {
            throw std::invalid_argument("Source namespace or name exceeds 256 bytes");
        }

        auto& observations = controller.bridge().observations();
        if (!observations.addSource(value.source, {value.nameSpace, value.name})) {
            throw std::invalid_argument("Duplicate source ID " + std::to_string(value.source) + " or invalid UTF-8 source label");
        }
        if (persist) {
            // No offer can see this label until the registry entry is active.
            try {
                save(filter, &value);
            } catch (...) {
                observations.removeSource(value.source);
                throw;
            }
        }

        if (persist || value.source >= nextSource) {
            nextSource = value.source + 1;
        }
        auto& record = server.subscriptions.at(filter);
        record.commission = std::move(value);
        record.withdrawing = false;
    }

    void AgentObserver::save(const std::string& changed, const Commission* replacement) const {
        if (!store.empty()) {
            auto entries = Json::array();
            for (const auto& [filter, record] : server.subscriptions) {
                const auto* c = filter == changed ? replacement : record.commission ? &*record.commission : nullptr;
                if (c && !c->configured) {
                    entries.push_back(
                        {{"filter", filter}, {"qos", c->qos}, {"source", c->source}, {"namespace", c->nameSpace}, {"name", c->name}});
                }
            }
            replaceStore(store, entries.dump());
        }
    }

    std::string AgentObserver::change(const std::string& filter, bool desired, std::uint8_t qos) {
        auto& record = server.subscriptions.at(filter);
        auto& current = record.commission;
        std::string error;
        try {
            if (desired) {
                const auto limit = static_cast<std::size_t>(binding.maxBytes);
                while (nextSource == UINT64_MAX || std::ranges::any_of(server.subscriptions, [this](const auto& entry) {
                           return entry.second.commission && entry.second.commission->source == nextSource;
                       })) {
                    nextSource = nextSource == UINT64_MAX ? 1 : nextSource + 1;
                }
                std::string label = "source_" + std::to_string(nextSource);
                for (const char byte : filter) {
                    if (label.size() < 64) {
                        label +=
                            ((byte >= '0' && byte <= '9') || (byte >= 'A' && byte <= 'Z') || (byte >= 'a' && byte <= 'z')) ? byte : '_';
                    }
                }
                commission(filter, {nextSource, "mqttmcp", label, qos, false, limit, limit, false}, true);
            } else if (!current || current->configured) {
                error = "Only an agent-owned commission may be removed";
            } else {
                save(filter);
                controller.bridge().observations().removeSource(current->source);
                current.reset();
                record.withdrawing = !record.desired;
            }
        } catch (const std::exception& failure) {
            error = failure.what();
        }

        return error;
    }

    std::string AgentObserver::rejected(const std::string& filter) {
        ++rejectedCommissions;
        const auto error = change(filter, false, 0);
        if (!error.empty()) {
            mqttsuite::log::mcpLog().error() << "Cannot remove rejected commission " << filter << ": " << error;
        }

        return error;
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
        mqttsuite::log::mcpLog().info() << "Starting agent with initial MQTT wait " << waitForInferenceMs << " ms";
        connectBroker = std::move(connectMqtt);
        controller.bridge().observations().onChange([this](const auto& state, const auto* observation) {
            if (state.state == "checking" || (state.active() && state.binding.workspace != binding.workspace)) {
                if (checkWorkspace(state.binding.workspace)) {
                    binding.workspace = state.binding.workspace;
                }
            }
            if (controller.ready()) {
                if (!controller.notifyReady()) {
                    mqttsuite::log::mcpLog().error() << "Agent readiness notification failed";
                }
                connect();
                if (observation) {
                    mqttsuite::log::mcpLog().info() << "Agent observation " << observation->content;
                }
            } else if (waitForInferenceMs < 0 && connectBroker && state.state == "suspended" && !state.recoverable()) {
                mqttsuite::log::mcpLog().error() << "Agent startup failed: " << state.reason;
                server.fail();
            }
        });
        if (waitForInferenceMs == 0) {
            connect();
        } else if (waitForInferenceMs > 0) {
            deadline = core::timer::Timer::singleshotTimer(
                [this] {
                    mqttsuite::log::mcpLog().warn() << "Initial inference deadline expired, connecting MQTT";
                    connect();
                },
                waitForInferenceMs / 1000.0);
        }
    }

    Json AgentObserver::status() const {
        auto& sdk = controller.bridge();
        const auto& s = sdk.observations().status();

        return {{"controller", sdk.isController()},
                {"providerReady", sdk.providerReady()},
                {"providerGeneration", sdk.providerGeneration()},
                {"bindingReady", controller.ready()},
                {"toolReachability", "unknown"},
                {"specialized", sdk.observations().specialized()},
                {"state", s.state},
                {"reason", s.reason},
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
                {"uncertainOperations", s.uncertainOperations},
                {"queued", s.queued},
                {"inFlight", s.inFlight},
                {"completed", s.completed},
                {"failed", s.failed},
                {"interrupted", s.interrupted},
                {"unresolved", s.unresolved},
                {"running", s.running}};
    }
} // namespace mqtt::mqttmcp::lib
