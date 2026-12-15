# Performance-simulation integration

The [usage guide](../../docs/uqu_guide.perfsim.md) covers tool setup, configuration sweeps, memory profiles, validation, diagnostics and host-cost measurements. The [specification](../../docs/uqu_spec.perfsim.md) defines supported behavior and limits.

| Location | Responsibility |
|---|---|
| `config_frontend.py`, `model.py`, `memory.py` | Shared core-YAML resolution, CorePerfDSL generation and external environments. |
| `models/` | Pipeline description and native frontend, BPU, hazard, memory and architectural-policy models. |
| `native/`, `map_explorer.py`, `block_schedule.py` | ETISS driver, block extraction/composition and scheduler bindings. |
| `patches/`, `dependencies.py`, `requirements-*.txt` | Pinned upstream integration and generator environments. |
| `rtl/`, `rtl.py`, `tests/`, `test_*.py` | RTL reference harness and component/model checks. |
| `calibrate.py`, `compare.py`, `compare_map.py`, `validate_platform.py` | Matched RTL accuracy workflows. |
| `benchmark_cost.py`, `accelerate.py` | Native host-cost comparisons, including explicit legacy reference modes. |

The Make entry point is `verif/sim/common/perfsim.py`. Generated models, traces, reports and study metadata belong under `build/`; investigation narratives are consolidated into the guides under `docs/`.

Generic WB forwarding now includes successful live load responses. The abstract
`queue` and `map_dse` models therefore reject effective `MUA_FORWARD_WB_TO_DE`
or `MUA_FORWARD_WB_TO_EX` routes, including the current `rv32i` default. They
also reject `MUA_LSU_RESPONSE_BUFFER=0`. Use native RTL simulation or benchmark
flows for these configurations; recording an option in YAML does not model it.

`rv32i_wb_none_buffered` can be used with `map_dse`: the fine forwarding model explicitly
removes both WB routes while retaining configured EX/MEM routes. The legacy
`queue` model supports only globally disabled forwarding with
`MUA_LSU_RESPONSE_BUFFER=1` until generic live WB timing is implemented. Historical accuracy matrices with enabled WB routes now
fail closed and require requalification; do not interpret their old accuracy
claims as coverage of the revised default.
