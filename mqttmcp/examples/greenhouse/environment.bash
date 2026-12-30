# Shared by the local demo launchers.
set -euo pipefail
umask 077
cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")"

bootstrap="$PWD/bootstrap/bootstrap.sh"
if [[ ! -x $bootstrap ]]; then
    bootstrap="$PWD/../../bootstrap/bootstrap.sh"
fi

export PATH="/usr/local/bin:/usr/bin:/bin:$PATH"
unset LD_LIBRARY_PATH LD_PRELOAD
unset CODEX_HOME CODEX_THREAD_ID CODEX_SESSION_ID MCP_BEARER_TOKEN
unset OPENAI_API_KEY CODEX_API_KEY CODEX_ACCESS_TOKEN

private_home() {
    export HOME="$PWD/runtime/$1"
    mkdir -p "$HOME"
    export XDG_CONFIG_HOME="$HOME" XDG_STATE_HOME="$HOME" XDG_RUNTIME_DIR="$HOME" TMPDIR="$HOME"
}
