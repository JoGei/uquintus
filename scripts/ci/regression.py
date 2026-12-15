#!/usr/bin/env python3
"""Select and run bounded Verilator CI shards through the existing Make targets.

Every root hardware preset gets the native core's complete suite, except DEBUG=1:
the core deliberately rejects that unfinished integration at elaboration. Debug
coverage remains in the standalone DE, decoder, CSR and WB suites. Component
selection is representative, not the Cartesian product of presets and suites.
"""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shlex
import signal
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "verif/sim/common"))
from component_runner import load_component
from hw_config import load_configuration


SHARD_COUNT = 8
DEFAULT_TIMEOUT = 1800
BYPASS = "rv32imc_bimodal_idata_dadda_div1_ifbuf_redirect_ifetch_bypass"
PARALLEL = "rv32imc_bimodal_idata_dadda_mac_divparallel"

# Keep the chosen modes next to their owning suites. A new component manifest
# must receive an explicit selection, so an enabled-only test cannot accidentally
# be declared covered by the disabled default preset.
COMPONENT_CONFIGS = {
    "alu": ("rv32i", "rv32i_zicond"),
    "arith": ("rv32i",),
    "bpu": ("rv32i", "rv32i_bimodal", "rv32i_bimodal_idata", "rv32ic_bimodal_idata"),
    "bpu_monitor": ("rv32i_bimodal",),
    "branch": ("rv32i", "rv32ic"),
    "csregfile": ("rv32i_pmp", "rv32i_xif_debug", "rv32i_zfinx"),
    "daddamul": ("rv32im_dadda",),
    "daddamul_rows": ("rv32im_dadda_mac",),
    "de": ("rv32im_dadda_mac", "rv32e", "rv32i_xif_debug", "rv32i_zfinx",
           "rv32i_zifencei", "rv32i_zicond", "rv32ic", "rv32ic_decompress_de", "rv32ic_decoder_c"),
    "de_pipeline": ("rv32i_retained", "rv32ic", "rv32ic_decompress_de", "rv32ic_decoder_c"),
    "decode": ("rv32im", "rv32e", "rv32i_xif_debug", "rv32i_zfinx", "rv32i_zifencei", "rv32e_zicond"),
    "decode_c": ("rv32ic_decoder_c", "rv32e"),
    "decompressor": ("rv32i", "rv32ic", "rv32ic_decompress_de", "rv32ic_decoder_c"),
    "ex": ("rv32im_iterative", "rv32im_dadda", "rv32im_dadda_mac", "rv32i_zfinx", "rv32im_zicond"),
    "ex_pipeline": ("rv32im_iterative", "rv32im_dadda", "rv32im_dadda_mac", "rv32i_zfinx", "rv32im_zicond"),
    "exec_arith": ("rv32im_iterative", "rv32im_dadda", "rv32im_dadda_mac"),
    "fpu": ("rv32i_zfinx",),
    "gpregfile": ("rv32e", "rv32im_dadda_mac", "rv32i_xif_debug"),
    "hazard": ("rv32e", "rv32i_retained", "rv32im_dadda_mac", "rv32i_xif_debug"),
    "if": ("rv32i_bimodal_idata", "rv32ic_bimodal_idata", "rv32ic_decompress_de", "rv32ic_decoder_c", BYPASS),
    "if_aligner": ("rv32i", "rv32ic"),
    "if_buffer": ("rv32i",),
    "if_bypass": ("rv32i", BYPASS),
    "if_pipeline": ("rv32ic_bimodal_idata", "rv32ic_decompress_de", "rv32ic_decoder_c", BYPASS),
    "if_prefetch": ("rv32i", "rv32ic"),
    "ifetch": ("rv32i", BYPASS),
    "ifetch_pmp": ("rv32i_pmp",),
    "lsu": ("rv32i",),
    "mac_pipeline": ("rv32im_dadda_mac", "rv32i_retained"),
    "mem": ("rv32im_dadda", "rv32im_dadda_mac"),
    "mem_pipeline": ("rv32i_pmp",),
    "muldiv": ("rv32im_iterative", "rv32im_dadda", "rv32im_dadda_mac", PARALLEL,
               "rv32imc_bimodal_idata_unroll32", "rv32imc_bimodal_idata_dadda_div1"),
    "pipeline_ctrl": ("rv32i_zifencei",),
    "pipeline_ctrl_parent": ("rv32i_zifencei",),
    "pmp": ("rv32i_pmp",),
    "wb": ("rv32e", "rv32i_pmp", "rv32i_xif_debug", "rv32i_zfinx"),
    "wb_pipeline": ("rv32e", "rv32i_pmp", "rv32i_xif_debug", "rv32i_zfinx"),
    "xif_ctrl": ("rv32i", "rv32i_xif"),
}


def build_plan(root=ROOT):
    """Discover presets and manifests, validate selections, then balance shards."""
    root = Path(root)
    catalog = json.loads((root / "config/selectors.json").read_text())
    configurations = {
        path.stem: load_configuration(path, catalog)
        for path in sorted((root / "config").glob("*.yml"))
    }
    if not configurations:
        raise ValueError("no hardware presets found in config/*.yml")
    components = {
        path.stem: load_component(path.stem, root / "config/sim")
        for path in sorted((root / "config/sim").glob("*.yml"))
    }
    expected = set(COMPONENT_CONFIGS) | {"core", "core_elf"}
    if set(components) != expected:
        raise ValueError("component selection needs updating: "
                         f"unselected={sorted(set(components) - expected)}, "
                         f"missing={sorted(expected - set(components))}")

    cases = []
    excluded = []

    def add(component, config):
        if config not in configurations:
            raise ValueError(f"{component}: selected hardware preset does not exist: {config}")
        if components[component].get("requires_elf", False) != (component == "core_elf"):
            raise ValueError(f"{component}: ELF preparation policy needs updating")
        cases.append({"id": f"{component}--{config}", "component": component,
                      "config": config, "test": "all",
                      "tests": components[component]["tests"]})

    for config, parameters in configurations.items():
        if parameters["DEBUG"]:
            excluded.append({"component": "core", "config": config,
                             "reason": "DEBUG=1 is deliberately rejected by native core elaboration; "
                                       "standalone debug suites remain selected"})
        else:
            add("core", config)
    # The ELF loader, software build and completion protocol get a compiler-built
    # smoke check. Directed native core tests above do not need a compiler.
    add("core_elf", "rv32i")
    for component, presets in COMPONENT_CONFIGS.items():
        for config in presets:
            add(component, config)

    identities = [case["id"] for case in cases]
    if len(identities) != len(set(identities)):
        raise ValueError("duplicate CI component/configuration selection")

    def weight(case):
        # Approximate compilation effort only; these are not timing claims.
        if configurations[case["config"]]["ISA_ZFINX"] and case["component"] in {
                "core", "core_elf", "fpu", "ex", "ex_pipeline"}:
            return 12
        if case["component"] in {"core", "core_elf"}:
            return 6
        return 2 if "pipeline" in case["component"] else 1

    loads = [0] * SHARD_COUNT
    for case in sorted(cases, key=lambda case: (-weight(case), case["id"])):
        shard = min(range(SHARD_COUNT), key=lambda index: (loads[index], index))
        case["shard"] = shard
        loads[shard] += weight(case)
    cases.sort(key=lambda case: (case["shard"], case["id"]))
    return {"schema_version": 1, "shard_count": SHARD_COUNT,
            "counts": {"hardware_presets": len(configurations), "components": len(components),
                       "cases": len(cases), "core_presets": len(configurations) - len(excluded),
                       "excluded_core_presets": len(excluded)},
            "excluded": excluded, "cases": cases}


def make_commands(case, action):
    """Build argv directly; never interpret preset or tool paths in a shell."""
    if action not in {"lint", "sim"}:
        raise ValueError(f"unknown action: {action}")
    common = [f"PYTHON={sys.executable}", f"CONFIG={case['config']}"]
    command = ["make", "lint" if action == "lint" else "test", *common,
               f"COMPONENT={case['component']}", "SIM=verilator", "TEST=all",
               "SEED=1", "WAVES=0"]
    if action == "sim" and case["component"] == "core_elf":
        command += [f"ELF=build/uquintus-{case['config']}/sw/smoke/program.elf", "MAX_CYCLES=100000"]
        return [["make", "sw", *common, "SW=smoke"], command]
    return [command]


def run_command(command, root, log, timeout):
    """Keep compiler/simulator descendants within the same wall-clock limit."""
    with subprocess.Popen(command, cwd=root, stdout=log, stderr=subprocess.STDOUT,
                          start_new_session=True) as process:
        try:
            return process.wait(timeout=timeout), False
        except subprocess.TimeoutExpired:
            # Killing only Make would leave its compiler or simulator running.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
            return 124, True


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def print_failure_tail(path):
    # Read a bounded tail even when a compiler produces a very large log.
    with path.open("rb") as stream:
        stream.seek(0, os.SEEK_END)
        stream.seek(max(0, stream.tell() - 16000))
        print(stream.read().decode(errors="replace"), flush=True)


def run_cases(cases, action, root=ROOT, timeout=DEFAULT_TIMEOUT, output_dir=None):
    """Run every independent case, retaining diagnostics and all failing statuses."""
    if timeout <= 0:
        raise ValueError("timeout must be positive")
    root = Path(root)
    output_dir = Path(output_dir) if output_dir is not None else root / "build/ci" / action
    output_dir.mkdir(parents=True, exist_ok=True)
    summary = {"schema_version": 1, "action": action, "timeout_seconds": timeout,
               "started_at": datetime.now(timezone.utc).isoformat(), "results": []}
    for case in cases:
        started = time.monotonic()
        log_path = output_dir / f"{case['id']}.log"
        result = {"id": case["id"], "component": case["component"], "config": case["config"],
                  "status": "passed", "returncode": 0, "commands": [], "log": str(log_path)}
        print(f"START {action} {case['id']}", flush=True)
        with log_path.open("w") as log:
            for command in make_commands(case, action):
                print("$ " + shlex.join(command), file=log, flush=True)
                result["commands"].append(command)
                remaining = timeout - (time.monotonic() - started)
                try:
                    code, expired = run_command(command, root, log, max(0.001, remaining))
                except OSError as error:
                    print(str(error), file=log, flush=True)
                    code, expired = 127, False
                if code:
                    result.update(status="timeout" if expired else "failed", returncode=code)
                    # Do not execute a stale ELF after a failed software build.
                    break
        result["elapsed_seconds"] = round(time.monotonic() - started, 3)
        summary["results"].append(result)
        summary["failed"] = sum(row["status"] != "passed" for row in summary["results"])
        # Checkpoint after each case so workflow cancellation still leaves evidence.
        write_json(output_dir / "summary.json", summary)
        print(f"{result['status'].upper()} {case['id']} ({result['elapsed_seconds']}s)", flush=True)
        if result["status"] != "passed":
            print_failure_tail(log_path)
    summary["failed"] = sum(row["status"] != "passed" for row in summary["results"])
    summary["finished_at"] = datetime.now(timezone.utc).isoformat()
    write_json(output_dir / "summary.json", summary)
    print(f"{action}: {len(cases)} cases, {summary['failed']} failures; {output_dir / 'summary.json'}",
          flush=True)
    return int(bool(summary["failed"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("matrix", "list", "run"))
    parser.add_argument("--action", choices=("lint", "sim"), required=True)
    parser.add_argument("--shard", type=int, choices=range(SHARD_COUNT))
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT,
                        help="wall-clock seconds per case, including ELF preparation (default: 1800)")
    args = parser.parse_args(argv)
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    if args.command == "run" and args.shard is None:
        parser.error("run requires --shard")
    plan = build_plan()
    cases = [case for case in plan["cases"] if args.shard is None or case["shard"] == args.shard]
    if args.command == "matrix":
        print(json.dumps({"include": [{"shard": shard, "name": f"{args.action}-{shard}",
                                      "cases": sum(case["shard"] == shard for case in cases)}
                                     for shard in range(SHARD_COUNT)
                                     if args.shard is None or shard == args.shard]}))
        return 0
    if args.command == "list":
        for case in cases:
            print(f"{case['shard']}\t{case['component']}\t{case['config']}\tTEST=all")
        for skip in plan["excluded"]:
            print(f"EXCLUDED {skip['component']}/{skip['config']}: {skip['reason']}")
        print(json.dumps(plan["counts"], sort_keys=True))
        return 0
    output_dir = ROOT / "build/ci" / f"{args.action}-{args.shard}"
    output_dir.mkdir(parents=True, exist_ok=True)
    write_json(output_dir / "selection.json", dict(plan, action=args.action, selected_shard=args.shard,
                                                  selected_case_ids=[case["id"] for case in cases]))
    return run_cases(cases, args.action, timeout=args.timeout, output_dir=output_dir)


if __name__ == "__main__":
    raise SystemExit(main())
