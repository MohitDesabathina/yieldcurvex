case "$(uname -m)" in arm64) arch=arm64;; x86_64) arch=x64;; *) exit 2;; esac
bin="$PWD/.tools/node-v24.22.3-darwin-$arch/bin"
[ -x "$bin/node" ] && [ "$("$bin/node" --version)" = v24.22.3 ] || exit 1
export PATH="$bin:$PATH" CI=true HARDHAT_DISABLE_TELEMETRY_PROMPT=true npm_config_cache="$PWD/.tools/npm"
