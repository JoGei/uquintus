#!/usr/bin/env bash
# Runs inside tumeda/eda-osic-tools. The host wrapper owns Docker and mounts.
set -Eeuo pipefail

fail() { printf 'CI: %s\n' "$*" >&2; exit 2; }
usage() { fail 'usage: scripts/ci/container.sh {lint SHARD|sim SHARD|syn|bench}'; }

[[ $# -ge 1 ]] || usage
action=$1
shard=
case "$action" in
  lint|sim)
    [[ $# -eq 2 && $2 =~ ^(0|[1-9][0-9]*)$ ]] || usage
    shard=$2
    ;;
  syn|bench) [[ $# -eq 1 ]] || usage ;;
  *) usage ;;
esac

repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
cd -- "$repo_root"
config=${UQU_CI_CONFIG:-rv32i}
benchmark=${UQU_CI_BENCHMARK:-coremark}
profile=${UQU_CI_PROFILE:-all}
mode=${UQU_CI_MODE:-fast}
jobs=${UQU_CI_JOBS:-2}
[[ $config =~ ^[a-z][a-z0-9_]*$ && -f config/$config.yml ]] || fail "unknown hardware preset: $config"
[[ $benchmark == coremark || $benchmark == embench/embench-iot ]] || fail "unsupported benchmark: $benchmark"
[[ $profile =~ ^[a-z0-9][a-z0-9_-]*(,[a-z0-9][a-z0-9_-]*)*$ ]] || fail "invalid benchmark profile: $profile"
[[ $mode == fast || $mode == checked ]] || fail "unsupported benchmark mode: $mode"
[[ $jobs =~ ^[1-9][0-9]*$ ]] || fail 'UQU_CI_JOBS must be a positive integer'
if [[ $benchmark == coremark && $profile != all && $profile != performance && $profile != validation ]]; then
  fail "unsupported CoreMark profile: $profile"
fi
host_uid=${UQU_CI_HOST_UID:-}
host_gid=${UQU_CI_HOST_GID:-}
if [[ -n $host_uid || -n $host_gid ]]; then
  [[ $host_uid =~ ^[0-9]+$ && $host_gid =~ ^[0-9]+$ ]] || fail 'host UID and GID must both be numeric'
fi

run_id=$action
case "$action" in
  lint|sim) run_id+="-$shard" ;;
  syn) run_id+="-$config" ;;
  bench) run_id+="-$config-${benchmark//\//_}-$profile-$mode" ;;
esac
mkdir -p build/ci
export PYTHON=/venv/bin/python

finish() {
  local result=$? report_result ownership_result
  trap - EXIT ERR
  set +e
  # Retain useful evidence even if installation, elaboration or a test failed.
  make report "PYTHON=$PYTHON"
  report_result=$?
  if (( result == 0 && report_result != 0 )); then result=$report_result; fi
  printf '%s\n' "$result" > "build/ci/status-$run_id.txt"
  if [[ -n $host_uid ]]; then
    for generated in build .bender; do
      if [[ -d $generated ]]; then
        chown -Rh -- "$host_uid:$host_gid" "$generated"
        ownership_result=$?
        if (( result == 0 && ownership_result != 0 )); then result=$ownership_result; fi
      fi
    done
  fi
  printf '%s\n' "$result" > "build/ci/status-$run_id.txt"
  exit "$result"
}
trap finish EXIT
trap 'printf "CI failed at line %s (status %s)\n" "$LINENO" "$?" >&2' ERR

[[ $(uname -m) == x86_64 ]] || fail 'the CI image and pinned tool archives require x86_64'
[[ -r /eda-osic-tools/env.sh && -r /eda-osic-tools/.env ]] || fail 'the eda-osic-tools environment is missing'
# Use the image-provided paths; the upstream README has an older Yosys path.
# shellcheck source=/dev/null
source /eda-osic-tools/env.sh /eda-osic-tools/.env
[[ -x $PYTHON ]] || fail 'the image Python environment is missing'
export PATH="$(dirname -- "$YOSYS_EXE"):$(dirname -- "$OPENROAD_EXE"):$PATH"
# Docker runs as root while the bind-mounted checkout belongs to the host UID.
# Trust only this explicit checkout in the disposable container's Git config.
git config --global --add safe.directory "$repo_root"
# Local reproduction may reuse host-owned Bender repositories. Fresh CI clones
# are root-owned; register only existing repositories in this checkout's cache.
for dependency in "$repo_root"/.bender/git/db/* "$repo_root"/.bender/git/checkouts/*; do
  if [[ -d $dependency && ( -f $dependency/HEAD || -e $dependency/.git ) ]]; then
    git config --global --add safe.directory "$dependency"
  fi
done

cache_dir=${UQU_CI_CACHE_DIR:-/ci-cache}
tool_dir=/opt/uquintus-ci
mkdir -p -- "$cache_dir" "$tool_dir"

download() {
  # Validate cached archives on every use. Only complete verified files are
  # renamed into the shared cache, so interrupted downloads are never reused.
  "$PYTHON" - "$cache_dir" "$1" "$2" <<'PY'
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import time
import urllib.request

directory, url, expected = sys.argv[1:]
archive = Path(directory) / url.rsplit('/', 1)[1]

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

if archive.is_file() and digest(archive) == expected:
    print(archive)
    raise SystemExit(0)
for attempt in range(3):
    temporary = None
    try:
        print(f'Downloading {url}', file=sys.stderr)
        with tempfile.NamedTemporaryFile(dir=directory, suffix='.partial', delete=False) as target:
            temporary = Path(target.name)
            with urllib.request.urlopen(url, timeout=120) as source:
                while block := source.read(1024 * 1024):
                    target.write(block)
        if digest(temporary) != expected:
            raise ValueError(f'SHA256 mismatch for {archive.name}')
        os.replace(temporary, archive)
        print(archive)
        break
    except Exception:
        if attempt == 2:
            raise
        time.sleep(2 * (attempt + 1))
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
PY
}

# Checksums published with the corresponding upstream release assets.
# https://github.com/pulp-platform/bender/releases/tag/v0.32.1
bender_archive=$(download \
  https://github.com/pulp-platform/bender/releases/download/v0.32.1/bender-x86_64-unknown-linux-gnu.tar.xz \
  59a36723b056a06b266dc68d4ceedcd0aa17a1c096e8c2ea512af264ff6a13f6)
mkdir -p "$tool_dir/bender-0.32.1"
tar -xJf "$bender_archive" -C "$tool_dir/bender-0.32.1" --strip-components=1
export BENDER=$tool_dir/bender-0.32.1/bender
[[ -x $BENDER ]] || fail 'Bender archive did not contain the expected executable'
export PATH="$(dirname -- "$BENDER"):$PATH"
# Resolve the locked dependencies before a runner parses a machine-readable
# Bender source list; first-checkout diagnostics otherwise mix with that list.
"$BENDER" checkout

if [[ $action == sim || $action == bench ]]; then
  # This multilib distribution includes the RV32 newlib/libm/libgcc used by
  # Embench, as well as the compiler needed by the ELF simulation smoke check.
  # https://github.com/xpack-dev-tools/riscv-none-elf-gcc-xpack/releases/tag/v14.2.0-3
  gcc_archive=$(download \
    https://github.com/xpack-dev-tools/riscv-none-elf-gcc-xpack/releases/download/v14.2.0-3/xpack-riscv-none-elf-gcc-14.2.0-3-linux-x64.tar.gz \
    f574415b63f12b09bdd3475223ab492a465d23810646c90c13a4c3b676c83503)
  export RISCV=$tool_dir/riscv-none-elf-gcc-14.2.0-3
  mkdir -p "$RISCV"
  tar -xzf "$gcc_archive" -C "$RISCV" --strip-components=1
  export RISCV_CC=$RISCV/bin/riscv-none-elf-gcc
  [[ -x $RISCV_CC ]] || fail 'GCC archive did not contain the expected executable'
  export PATH="$RISCV/bin:$PATH"
fi

"$PYTHON" -m pip install --disable-pip-version-check -r verif/requirements.txt
{
  printf 'action=%s\nconfig=%s\nbenchmark=%s\nprofile=%s\nmode=%s\n' "$action" "$config" "$benchmark" "$profile" "$mode"
  printf 'ORFS_ROOT=%s\nYOSYS_EXE=%s\nOPENROAD_EXE=%s\n' "$ORFS_ROOT" "$YOSYS_EXE" "$OPENROAD_EXE"
  "$PYTHON" --version
  "$PYTHON" -m pip freeze
  "$BENDER" --version
  verilator --version
  g++ --version
  "$YOSYS_EXE" -V
  "$OPENROAD_EXE" -version
  if [[ $action == sim || $action == bench ]]; then
    "$RISCV_CC" --version
    "$RISCV_CC" -print-multi-lib
  fi
} > "build/ci/tools-$run_id.txt" 2>&1
cat "build/ci/tools-$run_id.txt"

case "$action" in
  lint|sim)
    if [[ $action == lint && $shard == 0 ]]; then
      make test-runner test-report "PYTHON=$PYTHON"
    fi
    "$PYTHON" scripts/ci/regression.py run --action "$action" --shard "$shard"
    ;;
  syn)
    [[ -f $ORFS_ROOT/flow/platforms/ihp-sg13g2/config.mk ]] || fail 'the ORFS IHP platform is missing'
    make synth "PYTHON=$PYTHON" "CONFIG=$config" PLATFORM=ihp-sg13g2 TOP=core "JOBS=$jobs"
    ;;
  bench)
    make benchmark-fetch "PYTHON=$PYTHON" "BENCHMARK=$benchmark"
    make benchmark "PYTHON=$PYTHON" "CONFIG=$config" "BENCHMARK=$benchmark" \
      "BENCHMARK_PROFILE=$profile" "BENCHMARK_MODE=$mode" "JOBS=$jobs"
    ;;
esac
