# MQTTSuite versioning policy

MQTTSuite requires SNode.C 7.0.0 or a later 7.x release. Rebuild consumers against matching framework headers and libraries. Keep dependency discovery in the existing `find_package()` calls and package range `>=7.0.0,<8.0.0`. MQTTSuite retains its independent release version.

Use `vA.B.C` according to the action required of existing consumers:

- **A:** Consumers must rebuild and link, whether or not their sources change.
- **B:** Relinking alone is sufficient.
- **C:** Existing consumers require no action.

The highest required action wins. Use `VERSION` for the current source version. Classify a proposed release by testing existing consumers. A compatible API addition alone does not require A.

MQTTSuite has an independent release version from SNode.C. Its own libraries use
the complete MQTTSuite release as VERSION and its major number as SOVERSION.
SNode.C WebSocket plugins follow the framework's SOVERSION instead. Version numbering
does not automatically prove ABI compatibility.

Never create, move, or push a version tag without the user's explicit approval for that
tag and action. Approval to modify code, commit, push a branch, or run CI does not
authorize creating or pushing version tags. Do not infer release approval from
the versioning policy.

For an explicitly approved release, commit the matching VERSION file and create the
`vMAJOR.MINOR.PATCH` tag on that commit. Moving and force-pushing a release
tag also requires explicit approval for that tag and action. Ordinary development builds do not require a new version or tag.

## README documentation policy

- Never mention or link to the SNode.C book or its repository in any README or supporting README guide. This prohibition includes root links, deep links to examples (including WebSocket and Server-Sent Events), assets, raw-content URLs, reference-style or HTML links, alternate labels and redirects. Do not disguise or replace a direct book link with an indirect one.
- Include the required examples directly in the README collection, with the code, configuration, prerequisites, run instructions and expected results needed to follow them. Do not delegate required example content to the book repository.
- Check both link text and destinations before handing off README changes, including generated previews. Preserve one physical source line per prose paragraph.
- Use the tracked guidance in `docs/guides/development.md`. Verify changes in the generated editions before marking a review item complete.

## Workspace and CI formatting

The paths below record the owner’s workstation. Contributors can choose their own directories using the [portable build instructions](docs/guides/build-from-source.md).

The controller acceptance uses `/home/voc/projects/snodec/build/codex/mqttsuite/mqttmcp-gcc`, `/home/voc/projects/snodec/build/codex/AISuite/observations/stage` and `/home/voc/projects/snodec/build/codex/CodexUI/observations`.

The MQTTMCP standalone and agent configurations use `/home/voc/projects/snodec/build/codex/mqttsuite/standalone-v4` and `/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4`. The latter consumes the private AISuite `agent-v4/sdk` stage. Its `broker-stage/lib/snode.c/iot/mqtt` holds the matching MQTT server component for overlapping-filter tests.

Canonical source: `/home/voc/projects/snodec/mqttsuite`. Persistent agent builds use `/home/voc/projects/snodec/build/codex/mqttsuite/<configuration>`; manual builds use `/home/voc/projects/snodec/build/qtcreator/mqttsuite/<configuration>`. Temporary builds use `/tmp/codex/build/mqttsuite/<task>`. Additional checkouts require owner approval. Existing CMake formatter discovery includes repository-owned `ci/` assets; ordinary builds never format sources.

MQTTMCP builds use the configurations `mqttmcp-gcc` and `mqttmcp-asan` under the persistent agent build root. The matching SNode.C stages are `/home/voc/projects/snodec/build/codex/snode.c/mqttmcp-79fcd5d-{gcc,asan}/stage`. The C++ formatter discovers the mqtt* application trees and lib, excluding the bundled JSON validator, inja.hpp and node_modules. CMake discovery also excludes the vendored validator and nlohmann_json files.
