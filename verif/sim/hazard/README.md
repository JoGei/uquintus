# Core-owned hazard and forwarding unit

[uqu_hazard.v](../../../src/uquintus/uqu_hazard.v) resolves DE and EX register
sources, plus the optional late-C operand in MEM/EX2. It owns no pipeline slots, instruction queue, architectural registers,
retirement logic or global stall/flush controller. The core supplies normalized
producer descriptors and consumer metadata from its pipeline registers.

```sh
make test COMPONENT=hazard CONFIG=rv32i
make test COMPONENT=hazard CONFIG=rv32i_retained
make lint COMPONENT=hazard CONFIG=rv32i
```

Select the local interpreter with `PYTHON=.venv/bin/python` if appropriate.
The [component manifest](../../../config/sim/hazard.yml) uses the shared runner;
no component-specific build helper is required. Complete YAML configurations
must explicitly include `MUA_DE_OPERAND_RETENTION`, including configurations
used by other components. Its default is zero in existing presets;
`rv32i_retained` enables it for comparison.

## Consumer interface

For each source slot n = 0, 1, 2:

| Input | Meaning |
| --- | --- |
| `de_rsN_addr_i[4:0]`, `de_rsN_i[31:0]` | Architectural address and current GPR read value. |
| `de_rs_used_i[2:0]` | Sources actually used by the current DE instruction. |
| `de_rs_need_now_i[2:0]` | Used sources consumed in DE, such as branch/JALR or XIF sources. |
| `ex_rsN_addr_i[4:0]`, `ex_rsN_i[31:0]` | Architectural address and operand payload carried with DE/EX. |
| `ex_rs_used_i[2:0]` | Sources actually used in EX, including store data. |
| `ex_rs_captured_i[2:0]` | Payloads already known to contain the correct operand value. An earlier guarantee does not set this bit. |

Resolved `de_rsN_o` and `ex_rsN_o` values are accompanied by
`de_rs_ready_o`, `de_rs_ex_guaranteed_o`, `de_rs_ex_deferred_o` and
`ex_rs_ready_o` masks. Deferred permission allows waiting for a load in EX;
it promises neither a value nor completion in the following cycle.
Unavailable data need not be zero: producer identity and enabled routes select
the candidate word independently of result availability/forwardability. Consume
it only with the corresponding ready bit; an unavailable youngest writer still
blocks older values. Unused, invalid and disabled-slot outputs remain zero.
Guarantees are zero for need-now sources and for already-ready sources.
Used x0 is ready with value zero. With `ISA_E=1`, used x16..x31 report
unavailable rather than aliasing a smaller address; the decoder/core remains
responsible for producing the illegal-instruction exception.

Slot 2 is implemented with Dadda MAC, Zfinx or `XIF=1, XIF_NUM_RS=3`. Both other
slots always exist. Source addresses/use remain associated with their current
instruction until it is cleared or replaced. This module assumes that an
asserted captured-valid bit identifies a value already checked for that source;
it does not overwrite a correct captured EX value with another producer.

Core integration gives captured EX words a direct path from the parent-owned
operand registers. If the configured DE routes require every used operand to
be captured before admission, the core omits the later EX bypass muxes. If
deferred operands are permitted, this module still resolves those sources;
correctly captured words use the direct path. The standalone module's ports,
qualification and captured-source behavior remain unchanged. This integration
optimization applies in both DE retention modes: retaining a ready value does
not capture an unavailable source admitted under a future-bypass guarantee.

## Producer interface

The EX descriptor uses `ex_valid_i`, shared with the EX consumer. MEM and WB
use `mem_valid_i` and `wb_valid_i`. Valid means occupancy, independent of a
stage's output-completion indication. Each stage prefix also has:

| Inputs | Meaning |
| --- | --- |
| `<stage>_pending_i[1:0]` | Potential pending writes, not just current GPR write pulses. |
| `<stage>_rd0_i[4:0]`, `<stage>_rd1_i[4:0]` | Primary/secondary architectural destinations. |
| `<stage>_result_available_i` | The primary architectural result is available now. |
| `<stage>_result_forwardable_i` | Success/commit/permission conditions permit forwarding it. |
| `<stage>_result_i[31:0]` | Candidate primary value; architectural only when available and forwardable. MEM LSU addresses are never qualified as destination results. |
| `<stage>_advance_i` | Actual outgoing instruction transfer on this edge. |

The core supplies correct pending enables, ignored-write normalization and
instruction-specific result qualifications. x0 destinations are ignored
defensively. Secondary destinations participate only when XIF paired writes
are configured and are never forwarded. A dependency on the secondary must
wait for storage visibility under the existing admission rules.

For DE, the youngest matching producer is EX, then MEM, then WB. For an
unresolved EX operand, it is MEM, then WB. An unavailable or non-forwardable
youngest writer blocks older values. No matching writer lets DE use the GPR
read; unresolved EX operands have no register-file reread and remain blocked.
`MUA_FORWARDING=0` disables all routes, including WB-to-DE. Individual path
switches remain independent beneath that master switch. `MUA_FORWARD_WB_TO_DE`
and `MUA_FORWARD_WB_TO_EX` both default to one and control every eligible
primary WB result, including live or retained LSU load responses. Their value
does not change LSU response storage or architectural load commitment.

An available result is forwardable only when its separate forwardable bit and
route enable also hold. Core integration must keep faulting producer hazards
visible until affected consumers are contained or flushed; removing a pending
writer must not expose stale data to a live dependent instruction.

## EX-entry guarantees

If DE cannot obtain a source now and does not need it in DE, a guarantee can
be supplied from its youngest primary writer when its result is qualified:

| Current producer | Condition for a future EX bypass |
| --- | --- |
| EX | Producer actually advances to MEM and MEM-to-EX is enabled. |
| MEM, staying | MEM-to-EX is enabled. |
| MEM, advancing to WB | WB-to-EX is enabled. |

The forwarding master must be enabled. There is no guarantee for an
unavailable load/offload, a secondary destination or a DE-consumed source.
WB already supplies current data through WB-to-DE when permitted.
The core separately qualifies DE transfer with EX capacity,
control and age rules. Guarantees do not authorize consuming stale DE payloads.

## Generic WB routes and EX waiting

`wb_result_i` is the single ordinary candidate for both WB routes. The parent
selects the result from boundary registers, retained LSU response state or
the live successful load response and supplies its availability/forwardability
qualifiers. `MUA_FORWARD_WB_TO_DE` and `MUA_FORWARD_WB_TO_EX` gate the whole
corresponding route, under `MUA_FORWARDING`. Constant disabled selectors remove
the route's candidate-data cone. The dedicated late-C descriptor remains
separate: `wb_registered_result_i`, `wb_registered_result_available_i` and
`wb_registered_result_forwardable_i` preserve its registered-result contract.

The parent supplies `ex_load_i`, `mem_load_i`, `wb_load_i` to identify load
owners; matching, pending writes, occupancy and source-use rules still apply.
When the WB-to-EX route is enabled, `de_rs_ex_deferred_o` may authorize a native
EX consumer to enter with an uncaptured source belonging to a pending load.
EX waits until that exact producer supplies a successful response and captures
the operand if another condition prevents its transfer. Arbitrarily delayed
grants/responses therefore do not turn an early admission into a stale use.

Branches, JALR, CSR and XIF operands require readiness in DE. MAC C does not
receive load deferral or a live response on its dedicated late-C route. A WB
load that advances on the current edge cannot authorize EX deferral: its
response would disappear before the newly admitted consumer reaches EX.
Such a consumer must capture through enabled DE forwarding or wait for GPR
visibility. Existing EX consumers can consume/capture the response on that edge.

## Retention lifecycle and integration

`MUA_DE_OPERAND_RETENTION=0` is entirely combinational operand resolution with
no retained operand state. In mode 1, each implemented source has a 32-bit
holding register and one valid bit. Only correct current values are captured,
including while DE waits. Values may be consumed immediately before capture.
An EX guarantee alone never fills a holding register.

Reset is active-low and synchronous for validity; data has no reset. At an
edge, reset, `de_clear_i`, or `!de_valid_i` clears validity before any capture.
`de_clear_i` does not suppress combinational operands during a successful
transfer. The core must assert it when the owning DE instruction transfers,
is replaced, or is flushed, including simultaneous transfer/replacement.
The controller separately prevents flushed instructions from acting.

There is no global `stall_o`. The parent/stages combine masks with used-source
requirements and local/global execution conditions. Native faults must not
wait for normal computation operands. Store data uses the same EX source
resolution independently of the ALU's immediate operand selection. EX operands
or completed results must still be preserved by their existing owning
registers/FUs after acceptance; the hazard unit adds no EX retention bank.
XIF protocol-required holding state is separate and remains mandatory in
continuous mode. The [core](../core/README.md) assembles producer descriptors
and connects this component to DE/EX; boundary ownership and global control
remain outside the hazard unit.

## Regression and synthesis

The pyuvm/cocotb tests compare against an independent model that searches
ordered producer transactions and predicts their next stages:

- `directed`: all producer qualification combinations, overlapping writers,
  x0/E bounds, captured EX values, paired writes and unused sources.
- `guarantees`: actual movement, need-now masking, unavailable results and
  producer/consumer transitions demonstrating the promised MEM/WB value.
- `live_load`: generic WB route controls for pipeline, retained-load and live-load
  candidates, independent availability/forwardability, youngest-writer conflicts,
  deferred EX admission, retiring-producer rejection, x0, captured operands,
  late-C exclusion and optional DE retention.
- `lifecycle`: held operands, WB retirement/GPR visibility, clear during
  transfer, replacement, invalid slots, reset and non-capture of guarantees.
- `randomized`: 500 instruction lifetimes with eight producer-state changes
  each, simultaneous DE/EX consumers and optional state checked at both sides
  of each clock edge. `SEED` controls reproducibility.

Sweep the five independent path booleans over all 32 combinations with both
retention modes using complete hardware YAMLs; also exercise the forwarding
master disabled, RV32E+Zfinx, and two-/three-source paired-XIF profiles.
Run metadata and configurations live under the usual per-config build paths.
Yosys `proc; opt; check -assert` yields zero storage bits in continuous mode,
66 bits with two retained sources, or 99 bits with three. No latches are
required. These are generic optimized storage counts, not mapped ASIC PPA.

The full contract is [architecture Sections 4.1 and 4.2](../../../docs/uqu_spec.arch.md#41-core-to-de-operand-availability-contract).

## Late-C MAC admission and resolution

`ISA_M=1` with `MUA_MUL: dadda_mac` enables the third source even when Zfinx/XIF are disabled. The parent supplies `de_late_c_i`/`ex_late_c_i` only for internal MAC, and `ex_primary_registered_i`/`mem_primary_registered_i` only for primary results that will reach WB as registered data. This excludes LSU, CSR and XIF producers in the core. For source two of a late-C MAC, the DE admission guarantee permits passing EX1 with C unavailable; it promises resolution by EX2 rather than ordinary EX consumption. A/B and all other consumers retain the ordinary admission rules above. Global forwarding must be enabled; otherwise DE waits for architectural RF capture.

EX does not capture C directly from MEM in this mode. A matching youngest MEM writer blocks an older matching WB writer, even if the MEM result is otherwise available. Registered WB can supply uncaptured C independently of `MUA_FORWARD_WB_TO_EX`. The MEM consumer interface is `mem_late_c_i`, `mem_c_addr_i[4:0]`, `mem_c_i[31:0]` and `mem_c_captured_i`, returning `mem_c_o[31:0]` and `mem_c_ready_o`. Captured payload takes priority, x0 resolves to zero, and an uncaptured source needs a matching usable primary WB result. No RF fallback or secondary-destination data bypass is provided. The parent captures ready data if a consumer is held, and owns clearing its capture/operation tags on flush or reset. `late_c` tests these routes and the [MAC pipeline fixture](../mac_pipeline/README.md) checks their lifecycle with real execution and register storage.
