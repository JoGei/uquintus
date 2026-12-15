# Generic WB forwarding and optional LSU response buffering

Lecture ID/EX1 correspond to RTL DE/EX. Generic WB forwarding replaces the
initial load-specific experiment on `feat/wb_bypasses` (2026-12-15).
Response storage is now a positive opt-in: the integrated core defaults to
`MUA_LSU_RESPONSE_BUFFER=0`, with no fallback response registers.

## Options and quick start

| Parameter | Default | Effect when enabled |
| --- | ---: | --- |
| `MUA_FORWARD_WB_TO_DE` | `1` | Forward any qualified WB primary destination result to DE; requires `MUA_FORWARDING`. |
| `MUA_FORWARD_WB_TO_EX` | `1` | Forward any qualified WB primary destination result to EX; requires `MUA_FORWARDING`. Permits explicit pending-load admission into EX, which waits for actual readiness. |
| `MUA_LSU_RESPONSE_BUFFER` | `0` | Retain LSU fallback response data/error/valid registers when set to `1`; needed if the parent may stall completion. With `0`, consume or discard every arriving response immediately. Independent of forwarding. |

WB selects the correct result from the MEM/WB payload, CSR/XIF result selection,
buffered LSU response, or live selected/sign-extended LSU response. The two WB
route switches select consumers, independently of the result's producer. Faults,
canceled instructions and invalid destinations never qualify. The global
`MUA_FORWARDING` switch disables operand forwarding but does not prevent
architectural GPR writes.

**Both LSU storage settings allow a live response to pass through WB.**
`MUA_LSU_RESPONSE_BUFFER` controls whether fallback storage exists; it does not
select the forwarding source or enable live response-to-GPR commitment.

| Complete preset | WB→DE | WB→EX | LSU response buffer |
| --- | ---: | ---: | ---: |
| `rv32i` / `rv32i_wb_both` | 1 | 1 | 0 |
| `rv32i_wb_none` | 0 | 0 | 0 |
| `rv32i_wb_de` | 1 | 0 | 0 |
| `rv32i_wb_ex` | 0 | 1 | 0 |
| `rv32i_lsu_response_buffer` | 1 | 1 | 1 |
| `rv32i_wb_none_buffered` | 0 | 0 | 1 |

Other forwarding routes remain enabled in these presets. Turning off a WB
route removes it for every producer, including arithmetic and XIF results;
these presets therefore do not reproduce the old load-only switches.

```sh
make test PYTHON=.venv/bin/python COMPONENT=core CONFIG=rv32i
make test PYTHON=.venv/bin/python COMPONENT=core CONFIG=rv32i_wb_none
make test PYTHON=.venv/bin/python COMPONENT=core CONFIG=rv32i_lsu_response_buffer
.venv/bin/python verif/sim/common/check_load_bypasses.py
```

The implementation follows Verilog-2005, explicit named connections,
synchronous reset, parent-owned pipeline state and separate candidate-data /
qualification conventions. Architecture decision D-319 supersedes the ordinary
registered-load restriction and load-specific controls from D-223/D-318. D-320
makes response buffering a positive opt-in, independent of those routes. The
new default enables live-load forwarding and omits the fallback buffer.
Abstract perfsim rejects
effective generic WB routes and LSU response-buffer removal until modeled;
use native RTL simulation/benchmarks for the default configuration. Its fine
`map_dse` model can represent disabled WB routes with the buffer retained
(`rv32i_wb_none_buffered`); legacy `queue` requires forwarding disabled globally
and `MUA_LSU_RESPONSE_BUFFER=1`.

## Checked response-acceptance invariant

The integrated core permanently enables commitment. An LSU instruction owns
WB before its earliest legal response (at least one cycle after grant), and
ordinary load/store owners cannot be blocked by fence acknowledgement. MEM
starts a request only with downstream capacity and permission from the older
WB owner. If grant is delayed, that reservation cannot be occupied by another
instruction. Interrupt entry waits for older stages and LSU transactions to
drain; external debug and WB flush are inactive in this integration.

Source inspection and regression assertions found no legal current-core case
that needs the fallback response buffer. The passive core monitor checks:

- Every data response has an outstanding transaction and is consumed or discarded.
- A live response has the ready WB owner; the integrated core never captures a fallback response.
- Successful loads with nonzero destinations commit to GPRs on the response edge.
- Faults, store acknowledgements and x0 writes do not qualify a load operand.

This is simulation evidence plus an integration argument, **not a formal proof**.
A standalone parent that can withhold `res_ready_i` after accepting a request
must explicitly enable `MUA_LSU_RESPONSE_BUFFER=1`. The standalone default is
also zero; it requires immediate consumption or discard. Request/pending/address/op
and cancellation state remain present in both modes.

## When is the buffer needed, including with XIF?

Native DMEM supplies a response without a ready handshake. Once a request has
been accepted, the core cannot ask memory to retain a response until WB becomes
available. Buffering is therefore needed if the integration may delay commitment
or arbitrate away its writeback capacity after a request is in flight. The
buffer preserves **data, error and validity** until the response owner consumes
them. With WB ready, it still permits same-cycle fall-through; it does not add a
mandatory pipeline cycle.

There is a concrete backpressure example in the
[controller-parent `FaultsTest`](../verif/sim/pipeline_ctrl_parent/test_uqu_pipeline_ctrl_parent.py).
It delivers a load-error response while `commit_enable=0`, verifies suppression
of younger effects immediately, and retires the fault later. That parent needs
the buffer. The integrated core instead ties commit permission high and reserves
WB ownership for the LSU transaction before its earliest response.

Connecting the **current XIF interface does not itself require the LSU buffer**:

- An older XIF instruction holding WB prevents a younger load from issuing.
- When the load owns WB, a younger coprocessor result cannot take its GPR write
  slot. `xif_result_ready_o` requires a live XIF WB owner; the coprocessor must
  retain an unaccepted result under its valid/ready contract.
- The LSU response then commits through its reserved WB slot. XIF result
  backpressure and native DMEM response acceptance are different contracts.

These rules are implemented by
[`uqu_pipeline_ctrl`](../src/uquintus/uqu_pipeline_ctrl.v),
[`uqu_stage_mem`](../src/uquintus/uqu_stage_mem.v), and
[`uqu_stage_wb`](../src/uquintus/uqu_stage_wb.v).
A future coprocessor hookup with independent writeback arbitration, relaxed
in-order ownership, or a separately stallable retirement interface must revisit
this guarantee. It may retain the optional LSU buffer or reserve equivalent
capacity elsewhere; adding more outstanding requests would require enough
capacity for all responses that can arrive.

## Operand handling

`result_o` / `result_valid_o` form WB's generic result interface. The independent
`registered_result_o` / `registered_result_valid_o` view preserves the dedicated
late-MAC-C contract; no raw response is added to that route. A C value captured
through an ordinary ready DE operand remains valid.

`de_rs_ex_deferred_o` is distinct from the existing next-stage bypass guarantee.
An eligible native instruction may enter EX with an uncaptured pending-load
source and wait for an arbitrary response latency. EX captures a newly ready
operand if another condition keeps the consumer stalled. Branch, JALR, CSR
and XIF sources still require current readiness in DE. A producer leaving WB
on this edge cannot authorize EX-only deferred admission for a consumer still
in DE, because the value would disappear before EX could use it.

Youngest-writer priority, source-use masks, x0, fault suppression, captured
operands and CSR/XIF restrictions remain in force. The core retains the EX
operand muxes whenever generic WB-to-EX forwarding is enabled.

## Previous generic-revision instruction timing

Let **R** denote the cycle in which the load response arrives and commits.
The previous generic implementation's directed adjacent-pair test used
deterministic instruction supply and independent memory ports. The table names
the measured WB routes and storage explicitly because preset defaults have
changed. These are response-relative timings, not a universal load penalty.

| Measured setup before positive buffer rename | Dependent ALU DE transfer | Dependent ALU EX execution | Dependent branch/JALR/CSR DE transfer |
| --- | --- | --- | --- |
| Neither WB route, buffer present | R+1 | R+2 | R+1 |
| WB→DE only, buffer present | R | R+1 | R |
| WB→EX only, buffer present | Before R | R | R+1 |
| Both WB routes, buffer present | Before R | R | R |
| Both WB routes, buffer absent | Before R | R | R |

The EX result assumes that the consumer has already entered EX; later-arriving
consumers still obey the admission rules above. The test also exercises long
responses and delayed grants. Buffer removal adds no cycle benefit here: both
modes already allow live architectural retirement and generic WB forwarding.
Each core run records `load-bypass-timing.json` with its exact parameters.

## Historical measurement scope

The following benchmark and physical figures belong to the **earlier
load-specific implementation**, before generic WB routing. “Original registered-load
default” identifies that old implementation, **not today's `rv32i`**. Ordinary
non-load WB forwarding stayed enabled in those old comparisons. They are
retained as provenance; current presets need fresh matched benchmark and physical
runs before these numbers can be attributed to the revised implementation.

## Historical workload measurements

CoreMark, performance profile, one iteration, 2000-byte dataset; independent
immediate-grant IMEM/DMEM ports with one-cycle responses. All four runs used the
same RV32I/Zicsr ILP32 ELF, xPack GCC 13.2.0 `-O2`, SHA-256
`4c4ef2e4680e15df1c6f2405fef046b5c27c4bb4cbe314ddc8f0633403c56f90`.
Every run passed its CRCs and retired 757,486 measured instructions.

| Configuration | Measured cycles | Cycles saved |
| --- | ---: | ---: |
| Original registered-load default | 1,502,085 | 0 |
| Both live routes, buffer retained | 1,457,586 | 44,499 (2.96%) |
| Buffer removal only | 1,502,085 | 0 |
| Both live routes and buffer removal | 1,457,586 | 44,499 (2.96%) |

This short run is a controlled cycle comparison, not a publishable CoreMark
score or a frequency-adjusted performance claim.

## Historical mapped synthesis and timing

ORFS mapped synthesis, `sky130hd` TT, 20 ns clock and the same default core SDC
(4 ns input delay), Yosys 0.63 and OpenROAD 26Q2. These are **preplacement**
estimates without extracted wiring, clock-tree synthesis or timing signoff.

| Configuration | Cell area (µm²) | Cells | Flops | Worst setup slack (ns) | Estimated Fmax (MHz) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original registered-load default | 133,545.58 | 11,815 | 2,656 | −14.215 | 29.23 |
| Both live routes, buffer retained | 137,151.54 | 12,430 | 2,668 | −6.256 | 38.09 |
| Buffer removal only | 131,770.13 | 11,717 | 2,622 | −11.522 | 31.72 |
| Both live routes and buffer removal | 135,317.28 | 12,265 | 2,634 | +1.186 | 53.15 |

Removal saves 34 flops in both matched pairs. The EX bypass retains source
identity/capture state that the original configuration optimizes away. Thus the
combined configuration has 22 fewer flops than the original default and about 1.33% more
cell area. Only the combined configuration has positive preliminary setup slack at 20 ns.
**None of these numbers establishes an achievable clock or a frequency ranking.**
Electrical violations remain in both the original and combined configurations:
respectively 2,246/2,167 slew violations and 43/42 capacitance violations.
The original critical NOR4 drives 276 loads (0.941 pF), far beyond its library's
approximately 0.037 pF characterized maximum. Its extrapolated cell delay is
26.32 ns and output slew 34.46 ns, versus roughly 1.49 ns allowed. The combined
configuration maps that final high-fanout control stage to an inverter with
5.35 ns delay, but also violates electrical limits. Mapping and uncorrected
fanout dominate this preliminary comparison. Matched buffering, resizing,
placement and timing repair are needed before interpreting a frequency difference.

The mapped critical path is control-dominated: the original configuration starts at
`dmem_rvalid_i` and ends at an EX operand-selector enable; both live routes
produce a reset-to-EX-operand-capture critical path. The changed Fmax estimates
reflect logic and mapping changes, not proof that adding a bypass inherently
improves frequency.

Targeted STA with both live routes and buffer removal gives setup slack of
+13.717 ns from DMEM data to GPRs, +9.728 ns to DE operand capture and
+10.072 ns to EX result capture. The worst DMEM-data-to-register path instead
passes through DE branch/fault control (+1.631 ns). Disabled live routes show
no DMEM-data-to-EX-result path. Combined IMEM redirect bypass options were not
included in this comparison and may extend the control path further.

Run a new mapped synthesis of the **current** generic implementation with externally installed compatible tools:

```sh
make synth PYTHON=.venv/bin/python TOP=core CONFIG=rv32i \
  PLATFORM=sky130hd CLOCK_PERIOD_NS=20 JOBS=4 \
  ORFS_ROOT=/path/to/OpenROAD-flow-scripts \
  YOSYS_EXE=/path/to/compatible/yosys OPENROAD_EXE=/path/to/openroad
```

The retained run manifests record exact tool identities, inputs and commands.
The system Yosys 0.33 handles the structural checker but lacks the
`read_liberty -unit_delay` option required by this installed ORFS flow; the
mapped comparisons used its existing Yosys 0.63 installation throughout.


## Response-buffer option verification

The positive option/default revision passed 88 RTL test executions: 63 core
(default, buffered and XIF suites), six LSU, ten MEM and nine parent-fixture
tests. LSU and MEM were tested with both buffer settings, including retained
successful and faulting responses. The three backpressurable parent fixtures
explicitly select `MUA_LSU_RESPONSE_BUFFER=1`.

Core lint and LSU/MEM lint in both modes passed. Configuration, runner and
perfsim checks ran 68 Python tests with one existing dependency skip. Yosys
confirms that both the omitted parameter and explicit zero elaborate 112 LSU
state bits; enabling the buffer elaborates 146, including exactly 34 fallback
bits. Existing WB-route cone checks also pass.

Evidence is retained in `build/response-buffer-option-20261215/`:
`validation.json` summarizes these runs, and `manifest.json` binds the patch,
source hashes and retained reports. These checks cover functional behavior and
storage removal; no new benchmark or physical timing result is claimed.

## Previous generic-revision verification and evidence

Before the positive buffer rename, the generic revision's structural checker confirms removal of exactly 34 LSU
state bits (32 data + error + valid), independent WB route selection, removal
of disabled candidate cones, and no live-data path into dedicated late MAC C.
The generic revision passed 149 core test executions: seven complete 21-test
suites plus focused master-off load and WB-routes-off XIF checks. The suites
cover both WB routes, either route alone, both disabled, response-buffer
removal, and combined M/PMP/Zifencei/retention/latch-GPR features. Another 66
hazard, 16 MAC-pipeline, 15 WB, six WB-pipeline and four DE-pipeline tests passed.
Core, WB, WB-pipeline and controller-parent lint checks passed.

Configuration/runner/perfsim Python checks ran 68 tests with one existing
dependency skip. The C++ hazard-window model matched RTL in 66 configurations
(66,000 admission scenarios), including the explicit WB-to-DE disable control.
The forwarding experiment generator's six-step ladder was checked to preserve
non-forwarding parameters while adding one explicit route per step.

Evidence from that prior generic revision is retained in `build/generic-wb-forwarding-20261215/`:
`validation.json` summarizes passing runs, and `manifest.json` binds the applied
patch/source hashes and copied artifacts. Original run paths remain beneath its
`build/` directory, including each `load-bypass-timing.json` and configuration
snapshot. The positive buffer rename/default validation is recorded above; these
prior runs are retained as provenance. No new benchmark or physical timing
claim follows from the renamed option or changed default.

Historical evidence from the original experiment remains in
`build/wb-bypass-experiment-20261215/`: its `manifest.json` identifies the tested
source hashes, preserved `build/...` run paths and original implementation
patch. Its 91 original core executions, component tests, benchmark and synthesis
reports do not substitute for validation of the current generic revision.
Build products are not source-controlled. Neither a formal response-acceptance
proof nor physical timing closure has been established by these experiments.
