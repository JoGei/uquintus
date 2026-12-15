#!/usr/bin/env bash
# Host entry point: use the same container invocation locally and in Actions.
set -euo pipefail

case "${1:-}" in
  lint|sim|syn|bench) ;;
  *) echo "Usage: bash scripts/ci/docker.sh {lint|sim|syn|bench} [shard]" >&2; exit 2 ;;
esac
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
uqu_root=$(pwd -P)
uqu_image=${UQU_CI_IMAGE:-tumeda/eda-osic-tools:latest-default-ubuntu-latest}
uqu_cache=${UQU_CI_CACHE_DIR:-${RUNNER_TEMP:-/tmp}/uquintus-ci-downloads}
mkdir -p build/ci "$uqu_cache"
uqu_cache=$(cd "$uqu_cache" && pwd -P)
exec > >(tee -a build/ci/docker.log) 2>&1

case "${UQU_CI_PULL:-always}" in
  always) docker pull "$uqu_image" ;;
  never) docker image inspect "$uqu_image" >/dev/null ;;
  *) echo 'UQU_CI_PULL must be always or never' >&2; exit 2 ;;
esac
docker image inspect "$uqu_image" --format '{{json .}}' > build/ci/image.json
docker --version > build/ci/docker-version.txt
git rev-parse HEAD > build/ci/source-revision.txt
git status --porcelain > build/ci/source-status.txt

uqu_container="uquintus-ci-$$-$RANDOM"
cleanup() { docker rm -f "$uqu_container" >/dev/null 2>&1 || true; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
docker run --rm --init --name "$uqu_container" --entrypoint /bin/bash \
  --volume "$uqu_root:/work" --volume "$uqu_cache:/ci-cache" --workdir /work \
  --env "UQU_CI_HOST_UID=$(id -u)" --env "UQU_CI_HOST_GID=$(id -g)" \
  --env "UQU_CI_CONFIG=${UQU_CI_CONFIG:-rv32i}" \
  --env "UQU_CI_BENCHMARK=${UQU_CI_BENCHMARK:-coremark}" \
  --env "UQU_CI_PROFILE=${UQU_CI_PROFILE:-all}" \
  --env "UQU_CI_MODE=${UQU_CI_MODE:-fast}" \
  --env "UQU_CI_JOBS=${UQU_CI_JOBS:-2}" \
  "$uqu_image" scripts/ci/container.sh "$@"
