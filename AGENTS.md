# MQTTSuite versioning policy

MQTTSuite requires SNode.C 6.0.0 or a later 6.x release. The framework change is A-level; custom MQTT transports require source changes and consumers must rebuild against matching headers and libraries. Keep dependency discovery in the existing `find_package()` calls and package range `>=6.0.0,<7.0.0`. MQTTSuite retains its independent release version.

Use semantic release versions `MAJOR.MINOR.PATCH`:

- Increment **major** for a backward-incompatible public API or ABI change.
- Increment **minor** for API additions or new features that preserve both API
  and ABI compatibility.
- Increment **patch** for backward-compatible bug fixes that preserve API and ABI
  compatibility. Correcting observable buggy behaviour can be a patch change.

Assess source and binary compatibility separately. In C++, adding a data member
to a public class or changing its virtual interface can break ABI even when
existing application source still compiles. Such changes require a major release.
Use the highest required increment among the changes included in a release.

MQTTSuite has an independent release version from SNode.C. Its own libraries use
the complete MQTTSuite release as VERSION and its major number as SOVERSION.
SNode.C WebSocket plugins follow SNode.C's ABI major instead. Version numbering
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
- Follow the recorded owner requirements in `local/docs/readme-owner-findings.md` (local, untracked); do not mark pending changes complete merely because they have been recorded.

## Workspace and CI formatting

The controller acceptance uses `/home/voc/projects/snodec/build/codex/mqttsuite/mqttmcp-gcc`, `/home/voc/projects/snodec/build/codex/AISuite/observations/stage` and `/home/voc/projects/snodec/build/codex/CodexUI/observations`.

Canonical source: `/home/voc/projects/snodec/mqttsuite`. Persistent agent builds use `/home/voc/projects/snodec/build/codex/mqttsuite/<configuration>`; manual builds use `/home/voc/projects/snodec/build/qtcreator/mqttsuite/<configuration>`. Temporary builds use `/tmp/codex/build/mqttsuite/<task>`. Additional checkouts require owner approval. Existing CMake formatter discovery includes repository-owned `ci/` assets; ordinary builds never format sources.

MQTTMCP builds use the configurations `mqttmcp-gcc` and `mqttmcp-asan` under the persistent agent build root. The matching SNode.C stages are `/home/voc/projects/snodec/build/codex/snode.c/mqttmcp-79fcd5d-{gcc,asan}/stage`. The C++ formatter discovers the mqtt* application trees and lib, excluding the bundled JSON validator, inja.hpp and node_modules. CMake discovery also excludes the vendored validator and nlohmann_json files.
