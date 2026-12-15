# Continuous integration

GitHub Actions runs the existing Make entry points in
`tumeda/eda-osic-tools:latest-default-ubuntu-latest`. The CI scripts provision
their environment; the Makefile still neither installs tools nor manages
containers. Pages deployment is deferred. Reports are retained as downloadable
artifacts.

## Flows and coverage

| Workflow | Trigger | Scope |
| --- | --- | --- |
| `lint.yml` | Pull request into `main`, manual | Verilator lint across the regression selection; Python runner/report/CI tests in shard 0. |
| `sim.yml` | Pull request into `main`, manual | Verilator and cocotb/pyuvm complete suites, including a compiler-built RV32I ELF smoke test. |
| `syn.yml` | Pull request into `main`, manual | Selected presets: initially `rv32i`, `TOP=core`, `PLATFORM=ihp-sg13g2`, synthesis and preplacement timing. |
| `bench.yml` | Manual only | CoreMark or Embench, selected hardware preset/workloads, fast or checked Verilator execution. |

Automatic lint, simulation and synthesis run when a pull request targeting
`main` is opened, reopened, or updated with new commits (`synchronize`). The
branch filter refers to the PR's target branch; its source may be any branch.
Draft PRs follow the same policy. Ordinary branch/tag pushes and direct pushes
to `main` do not start a run; pushing commits to an open PR into `main` does.
This avoids duplicate push and PR runs. A newer run cancels an older run of
the same workflow for the same PR.

All four entry workflows retain `workflow_dispatch` for manual runs. GitHub
requires the workflow to exist on the default branch before it can be manually
launched. The automatic PR filter explicitly names `main`; update it if the
default branch is renamed. See the
[GitHub event reference](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request).

The shared `eda-job.yml` executes jobs, records the image identity, and retains
artifacts even when a check fails. Lint and simulation each have eight shards
with at most four running concurrently. A failing shard does not cancel other
shards; within a shard, independent cases continue after failures. Each case
has a 30-minute timeout, and the job has an overall timeout.

`scripts/ci/regression.py` discovers complete root `config/*.yml` presets for
the native core. At introduction this covers 29 of 30 presets. Core elaboration
deliberately rejects `DEBUG=1`, so `rv32i_xif_debug` is excluded there; standalone
decoder, DE, CSR and WB tests still exercise the supported debug interfaces.
Exclusions and their reasons appear in the selection artifact.

The component matrix explicitly selects appropriate configurations for all
40 `config/sim/` manifests. It includes RV32E, compressed decoding choices,
prediction/replay and fetch bypasses, PMP, XIF, Zifencei, Zfinx, multiplier/divider
choices, operand retention and pipeline integrations. These selections and the
core/ELF cases total 130 full-suite invocations per action. This is representative
component coverage, rather than every possible component/configuration pair.
New root presets are discovered automatically; a new component manifest fails
selection until its intended CI configuration is declared.

```sh
python3 scripts/ci/regression.py list --action sim
python3 scripts/ci/regression.py matrix --action sim
```

The existing runner validates the complete expected test list; a skipped or
missing required test fails the regression. Simulator seeds remain fixed at 1
for reproducibility. The ELF smoke check uses the project instruction/RVFI
checks; an external Spike installation is not required by these workflows.
Python checks retain their declared optional skips for separately provisioned
backends, native drivers and Node.js report checks; the logs list each reason.

## Image, tools and runners

The container entry point explicitly sources
`/eda-osic-tools/env.sh /eda-osic-tools/.env`. This supplies ORFS/tool/PDK paths
and activates the image's Python environment. The bootstrap installs the
repository's pinned `verif/requirements.txt`, a checksum-pinned Bender binary,
and, for simulation/benchmarks, a checksum-pinned xPack RISC-V GCC toolchain.
The latter supplies RV32 runtime libraries, including the C/math libraries
required by Embench. Bender selects the dependencies in `Bender.lock`.

Synthesis checks for the ORFS IHP platform and uses the image's `YOSYS_EXE` and
`OPENROAD_EXE`. It invokes `make synth`, not the placement/routing flow.
Successful synthesis establishes mapping and structural/reporting checks;
preplacement slack is not a timing-closure or routed Fmax claim. See the
[implementation guide](uqu_guide.impl.md).

The image is pulled for each job and its resolved identity is saved in
`build/ci/image.json`. The requested `latest` tag can change independently of
the repository. Set the repository variable `UQU_CI_IMAGE` to a digest-qualified
image reference when a fixed tool/PDK baseline is required. Downloaded tool
archives are verified before extraction, including cached downloads.

Jobs use `ubuntu-24.04` by default. `UQU_CI_RUNNER` may override the runner as a
JSON string or label array, for example `"ubuntu-24.04"` or
`["self-hosted", "linux", "x64", "eda"]`. The image and pinned tool binaries
target Linux x86-64. The inspected image occupies approximately 6 GB unpacked;
allow additional space for the pull, compiler, dependencies and build outputs.
Only disposable runners should run untrusted pull-request code.

Image provisioning follows the upstream
[environment script](https://github.com/tum-ei-eda/eda-osic-tools/blob/main/env.sh)
and [tool defaults](https://github.com/tum-ei-eda/eda-osic-tools/blob/main/.env).

## Local reproduction and artifacts

From the repository, with a working Docker installation:

```sh
bash scripts/ci/docker.sh lint 0
bash scripts/ci/docker.sh sim 0
bash scripts/ci/docker.sh syn
UQU_CI_CONFIG=rv32im UQU_CI_BENCHMARK=coremark \
  bash scripts/ci/docker.sh bench
```

Select another shard with `0` through `7`. Set `UQU_CI_PULL=never` to reuse an
already installed image. This only disables the image pull; Python, tool and
Bender dependency provisioning can still need network access. The optional
`UQU_CI_CACHE_DIR` selects a host directory for checksum-verified tool archives.
The wrapper mounts the repository and cache, and the container restores
ownership of generated `build/` and `.bender/` files to the invoking user.

To launch benchmarks in GitHub, select **Actions → Benchmark → Run workflow**.
Choose a preset name without `.yml`, the suite, profile/workloads, and execution
mode. Fetching uses each benchmark's existing source lock. These are cycle-only
RTL measurements; the workflow neither assumes a core clock frequency nor
publishes an official benchmark score. See the
[CoreMark](../verif/sw/benchmark/coremark/README.md) and
[Embench](../verif/sw/benchmark/embench/embench-iot/README.md) guides.

Each job uploads `ci-results.tar.gz`, containing its `build/` reports, logs,
JUnit results, configuration/source metadata, and synthesis or benchmark outputs.
Generated compiler `obj/` directories and dependency source caches are excluded.
Artifacts are retained for 14 days. Extract the archive and open
`build/report/index.html`; no Pages publication is configured.

## Extending CI

Update `COMPONENT_CONFIGS` in `scripts/ci/regression.py` for component coverage.
Update the configuration matrix in `syn.yml` independently for synthesis.
Keep the shard lists in `lint.yml`/`sim.yml` aligned with `SHARD_COUNT` and run
the CI selection tests. Preserve complete suites and explicit exclusions;
do not hide a failure by silently dropping a required test.

```sh
python3 -m unittest discover -s scripts/tests -p 'test_ci*.py' -v
```
