# uquintus Architecture

**Status:** First specification draft finalized, 2026-10-20

ISA and microarchitecture requirements for the configurable RV32 core.

[Specification index](uqu_spec.md) · [Architecture](uqu_spec.arch.md) · [Interfaces](uqu_spec.interfaces.md) · [Verification](uqu_spec.verif.md) · [Build](uqu_spec.build.md) · [Style](uqu_spec.style.md)

Agreed requirements remain binding. Explicit proposals retain their status, and
TBD items remain implementation or integration follow-ups. Finalizing this draft
does not imply that the documented hardware or build infrastructure exists.

## 1. Fixed 32-bit architecture

**Status:** Agreed

The core shall implement a 32-bit RISC-V architecture (RV32), with the integer
register width fixed at `XLEN = 32`. Supporting RV64 or selecting between RV32
and RV64 through an RTL parameter is outside the scope of the core.

The core shall support RV32I as the default base ISA and RV32E as an optional
base selected through `ISA_E`. ISA configuration is defined in [architecture, Section 2](uqu_spec.arch.md#2-isa-and-microarchitecture-configuration-parameters).
Memory interface widths are defined separately in [interfaces, Section 1](uqu_spec.interfaces.md#1-external-instruction-and-data-memories).

The normative ISA baseline shall be the **20260120 editions** of the RISC-V
Unprivileged and Privileged Architecture manuals, available in the
[versioned ISA manuals](https://docs.riscv.org/reference/isa/v20260120/index.html).
The applicable base ISA, selected extensions, and privilege features shall follow
those editions. Additional extensions and changes to the pinned baseline shall
require an explicit design decision; publication of a newer edition shall not
automatically change the core's requirements. Separately pinned interface and
debug specifications shall retain their agreed versions.

## 2. ISA and microarchitecture configuration parameters

**Status:** Agreed

The default integer base shall be RV32I. Every configuration shall implement
**Zicsr version 2.0**, including the six standard CSR instructions (`CSRRW`,
`CSRRS`, `CSRRC`, and their immediate variants). Zicsr shall not have an optional
RTL parameter or YAML selector. Its accesses shall follow the privilege and
register-specific rules and the serialized WB implementation in [architecture, Section 18](uqu_spec.arch.md#18-native-csr-instruction-execution).
See the [Zicsr specification](https://docs.riscv.org/reference/isa/unpriv/zicsr.html).

The default software ISA string shall be `rv32i_zicsr`. An RV32E configuration
without optional instruction extensions shall use `rv32e_zicsr`. Software
builds and verification shall include mandatory Zicsr when describing the
implemented instruction set. These software ISA strings shall not prescribe
hardware configuration filenames, which remain user-selected identifiers under
[build, Section 2](uqu_spec.build.md#2-shared-core-configuration-and-separate-build-targets).

Base selection and optional extensions shall be selected through RTL parameters
at elaboration/synthesis time:

| Parameter | Default | ISA selection | Capability when enabled |
| --- | --- | --- | --- |
| `ISA_E` | `0` (disabled) | E base instead of I | Select RV32E with 16 integer registers (`x0`–`x15`) instead of RV32I's 32. |
| `ISA_M` | `0` (disabled) | M | Hardware integer multiplication and division. |
| `ISA_C` | `0` (disabled) | C | Compressed instructions. |
| `ISA_ZFINX` | `0` (disabled) | Zfinx 1.0 | Single-precision floating-point computation using integer registers; selected floating-point implementation goal. |
| `ISA_F` | `0` (disabled) | F, deferred | Future floating-point support with a separate register file; enabled setting unsupported until implemented. |
| `ISA_A` | `0` (disabled) | A, planned | Future configurable atomic instructions and corresponding memory-interface support; implementation and detailed profile deferred. |
| `ISA_ZIFENCEI` | `0` (disabled) | Zifencei | Instruction-fetch synchronization through `FENCE.I`. |
| `ISA_PMP` | `0` (disabled) | Privileged PMP feature | Internal physical memory permission checks and PMP configuration CSRs ([architecture, Section 8.1](uqu_spec.arch.md#81-internal-pmp-and-memory-fault-boundary)). |

The default integer base shall therefore be RV32I, with
`ISA_E = ISA_M = ISA_C = ISA_ZFINX = ISA_F = 0`.
The separate integration parameter `HART_ID` is an unsigned 32-bit constant,
default zero, explicitly set in every complete hardware configuration. It does
not change the ISA. Its `mhartid` and CV-X-IF uses are defined in
[interfaces, Section 9](uqu_spec.interfaces.md#9-hart-identification-parameter).
`ISA_ZIFENCEI` shall also default to `0`; user-mode configuration is defined in
[architecture, Section 8](uqu_spec.arch.md#8-bare-metal-execution-with-configurable-user-mode). CV-X-IF integration is selected separately through `XIF`
([interfaces, Section 5](uqu_spec.interfaces.md#5-cv-x-if-custom-extension-interface)); enabling that interface does not itself define a software ISA
extension.

`ISA_ZFINX` shall select ratified Zfinx version 1.0 under the pinned ISA
baseline. It shall provide the floating-point computation instructions using
integer registers and the standard `fcsr`, `frm`, and `fflags` CSRs. Floating-point
values shall use ordinary integer loads and stores; separate FP-register
loads/stores and integer/FP register-transfer instructions shall not be added.
The target shall support both RV32I and RV32E configurations. Examples are
`rv32i_zicsr_zfinx` and `rv32e_zicsr_zfinx`; the default configuration shall remain
`rv32i_zicsr`. See the
[Zfinx specification](https://docs.riscv.org/reference/isa/v20260120/unpriv/zfinx.html).

Zfinx shall not require XIF to be enabled. Its blocking-EX integration is
defined in [architecture, Section 3.3](uqu_spec.arch.md#33-native-zfinx-execution-and-fpu-implementation); its arithmetic implementation, latencies, and detailed
status-update sequencing remain TBD. As with other planned features, enabling
it shall be rejected until its implementation is supported by a documented
milestone.

Full F support shall be deferred in favor of Zfinx to avoid a separate 32-by-32-bit
floating-point register file in the targeted edge processor. `ISA_F` shall remain
in the configuration catalog for future work; all configurations shall explicitly
set it to zero until implemented. An enabled setting shall fail configuration
validation. `ISA_F` and `ISA_ZFINX` shall be mutually exclusive configuration
choices. Earlier F-specific register-file and reset decisions shall remain
historical design intent, not requirements for the Zfinx implementation.

`ISA_A` shall provide a configuration path for future native atomic-extension
support. Its enabled implementation, detailed ISA dependencies, and memory
ordering/reservation contract remain TBD. Until implemented and verified for a
supported milestone, only `ISA_A = 0` shall be accepted; enabling it shall fail
configuration validation rather than silently provide non-atomic behavior or
advertise an unimplemented extension. Hardware configurations shall explicitly
set this planned parameter to zero in the meantime.

`ISA_E` shall select an alternative base ISA rather than add an extension to RV32I.
Both bases retain `XLEN = 32`; `x0` remains hardwired to zero. Encodings that name
`x16`–`x31` as integer registers are reserved in RV32E. With `ISA_E = 1`, an
instruction that uses any unavailable integer source or destination register
shall raise an illegal-instruction exception, without executing or being
offloaded through CV-X-IF. The check shall use the instruction's actual integer
register operands; immediate fields and unused register fields shall not cause
false faults. Invalid register indices shall not alias `x0`–`x15` through
truncation. With `ISA_ZFINX = 1`, floating-point instructions shall use the same
available integer registers: `x0`–`x31` with RV32I or `x0`–`x15` with RV32E.
Unavailable-register checks shall include each used Zfinx source, including
`rs3`, and its destination. These distinctions follow the
[RISC-V RV32E specification](https://docs.riscv.org/reference/isa/unpriv/rv32e.html).

Each enabled parameter shall provide the corresponding architectural feature,
including its required behavior and dependencies. Supported combinations shall
account for interactions between enabled extensions. The selected ISA shall be
documented for software builds and verification.

Unsupported parameter values or combinations shall cause a build failure with
a clear diagnostic identifying the offending parameters and violated constraint.
The build shall not silently change requested settings or omit requested
features. Configuration checks shall run before simulation or synthesis
proceeds with an unsupported design. The shared hardware configuration helper
validates inputs, and RTL configuration guards reject unsupported elaborations.
These checks preserve the language rules for project-owned RTL and imported IP
in the [style guide](uqu_spec.style.md#2-language-and-source-files).

The documented supported configuration set may expand across implementation
milestones. A feature planned in this specification but not yet implemented
shall not be accepted as an active configuration. Documented inactive settings,
such as XIF subparameters when `XIF = 0`, may remain accepted and have no effect
as specified; inactivity alone shall not make such a configuration invalid.

For example, leaving `ISA_E`, `ISA_M`, `ISA_C`, `ISA_ZFINX`, and `ISA_F` at zero selects
`rv32i_zicsr`; enabling `ISA_M` alone selects `rv32im_zicsr`; enabling `ISA_M`
and `ISA_C` selects `rv32imc_zicsr`. Enabling `ISA_E` alone selects
`rv32e_zicsr`, and enabling `ISA_E` and `ISA_M` selects `rv32em_zicsr`.

The extension meanings follow the standard
[RISC-V ISA extension naming conventions](https://docs.riscv.org/reference/isa/unpriv/naming.html).
The implemented extension combinations, arithmetic algorithms, latency and
pipeline handling are defined below. Additional extensions and their acceptance
milestones remain open. The baseline acceptance focus and existing optional
implementations are distinguished in [overview, Section 3](uqu_spec.md#3-first-implementation-milestone).

### 2.1. Hardwired ISA identification

**Status:** Agreed

The `misa` CSR shall return a hardwired 32-bit value derived from the supported
RTL configuration. It shall not require writable ISA-selection state or permit
runtime extension switching. Its value shall remain constant through reset and
execution for a given elaborated configuration.

| Field | Required value |
| --- | --- |
| `MXL` | `1`, identifying RV32. |
| `I`, `E` | `I = 1, E = 0` for the default base; `I = 0, E = 1` when the RTL parameter `ISA_E = 1`. |
| `M`, `C` | Reflect the corresponding implemented and enabled `ISA_M` and `ISA_C` parameters. |
| `F`, `D`, `Q` | `0` for Zfinx configurations; full F support is deferred, so `F` shall remain zero until a future supported F implementation. |
| `A` | `0` until atomic support is implemented; subsequently reflect supported, enabled `ISA_A`. A planned configuration parameter alone shall not advertise the extension. |
| `U` | Reflect the RTL parameter `ISA_UMODE`; the `M` extension bit shall not represent machine privilege mode. |
| `S` | `0`; supervisor mode is not supported initially. |
| Other bits | Follow the selected ISA's encoding; unimplemented and reserved feature bits shall read zero. |

The presence of Zicsr, Zfinx, Zifencei, and other multi-letter extensions shall not be encoded
by inventing additional `misa` bits. The `X` bit shall identify actual
non-standard ISA extensions, not merely the presence of an enabled CV-X-IF
connection. Custom-extension identification and its integration configuration
remain TBD.

Hardwired fields shall ignore otherwise permitted M-mode CSR writes and retain
their configured value. The implementation shall not classify such a write as
illegal solely because the value is constant: `misa` occupies a read-write CSR
address and may implement constant WARL fields. Normal CSR privilege and access
checks shall still apply. See the
[RISC-V machine-level specification](https://docs.riscv.org/reference/isa/priv/machine.html).

### 2.2. Microarchitecture configuration parameters

**Status:** Selectors and current microarchitecture options implemented;
hardening and additional predictors remain future work

The following elaboration-time parameters select microarchitecture while
preserving the configured ISA's behavior. Their naming conventions are defined
in the [RTL style guide](uqu_spec.style.md#3-identifiers-and-symbols).

| Parameter | Choices | Default |
| --- | --- | --- |
| `MUA_FORWARDING` | `0`: stall-only dependencies; `1`: enable forwarding subject to individual path controls. | `1` |
| `MUA_FORWARD_EX_TO_DE` | `0`: disable same-cycle EX-result forwarding to DE; `1`: enable it when the producer result is available; inactive when `MUA_FORWARDING = 0`. | `1` |
| `MUA_FORWARD_MEM_TO_DE` | `0`: disable MEM-result forwarding to DE; `1`: enable it when the producer result is available; inactive when `MUA_FORWARDING = 0`. | `1` |
| `MUA_FORWARD_MEM_TO_EX` | `0`: disable MEM-result forwarding to EX; `1`: enable it when the producer result is available; inactive when `MUA_FORWARDING = 0`. | `1` |
| `MUA_FORWARD_WB_TO_EX` | `0`: disable WB-result forwarding to EX; `1`: forward any qualified WB result, including live or buffered loads, and permit native EX consumers to wait for pending loads; inactive when `MUA_FORWARDING = 0`. | `1` |
| `MUA_FORWARD_WB_TO_DE` | Forward any qualified WB destination result to DE, including successful live or buffered load responses; requires `MUA_FORWARDING`. | `1` |
| `MUA_LSU_RESPONSE_BUFFER` | `0`: omit fallback LSU response storage and require immediate consumption/discard; `1`: retain response data/error/valid if the parent stalls. Independent of operand forwarding. | `0` |
| `MUA_DE_OPERAND_RETENTION` | `uqu_hazard` option: `0`: continuously resolve DE sources; `1`: retain correctly resolved DE operands while their instruction waits. | `0` |
| `MUA_C_IMPL` | `decompress`: expand into base instructions, then use the main decoder; `decode_compressed`: directly decode compressed instructions in parallel with the main decoder. Inactive when `ISA_C = 0`. | `decompress` |
| `MUA_C_DECOMPRESS_STAGE` | `if`: expansion before IF/DE; `de`: expansion after IF/DE and before the main decoder. Inactive when `ISA_C = 0` or `MUA_C_IMPL = decode_compressed`. | `if` |
| `MUA_BRANCH_PREDICTOR` | `none`, `static_not_taken`, `bimodal` (tagged target table and two-bit direction counters). | `none` |
| `MUA_BP_ENTRIES` | Power-of-two direction-counter capacity from `2` through `1024`; inactive unless `MUA_BRANCH_PREDICTOR = bimodal`. | `16` |
| `MUA_BTB` | `none` or `direct_mapped`, independently selected target storage; inactive with prediction mode `none`. | `none` |
| `MUA_BTB_ENTRIES` | Power-of-two target-table capacity from `2` through `1024`, independent of direction capacity; inactive when the BTB is disabled. | `16` |
| `MUA_BTB_IDATA_HWORDS` | Halfwords of payload per target entry, `0` through `2048`; zero disables payload/fill/replay state. Must be even without C. C automatically packs original encodings; retained instruction count varies. Inactive without prediction and BTB. | `0` |
| `MUA_REGFILE_IMPL` | `ff`: flip-flop storage; `latch`: latch storage. | `ff` |
| `MUA_IF_BUFFER_WORDS` | Integer capacity of at least `2` in 32-bit fetch words; non-power-of-two capacities supported. | `2` |
| `MUA_REDIRECT_BYPASS` | `none` or canonical `+` combinations of `if_buffer`, `redirect_request`, and `ifetch_result`: independently select word-FIFO fall-through, same-cycle target requests, and empty-result-queue response fall-through. All eight choices are defined in Section 15.4. | `none` |
| `MUA_HARDENED` | `0`: no OBI parity/checksum generation/checking requirement; `1`: planned hardened implementation including OBI parity/checksum generation and checking on both ports; enabled setting unsupported until implemented. | `0` |
| `MUA_MUL` | `dadda_mac`: canonical PP/Dadda/BK across EX1 and MEM/EX2 with late C; `dadda`: EX1-only product; `iterative`: shared radix-2 baseline. Inactive when `ISA_M = 0`. | `dadda_mac` |
| `MUA_DIV` | `iterative` or `parallel`; unrolling applies only to the iterative implementation; inactive when `ISA_M = 0`. | `iterative` |
| `MUA_MULDIV_ITERUNROLL` | Integer factor 1, 2, 4, 8, 16, or 32 for the shared iterative chain; 1 means no unrolling; inactive when `ISA_M = 0`. | `8` |
| `MUA_FPU_PIPE_REGS_FMA` | Nonnegative register count for the FP32 add/multiply/fused-operation group. | `2` |
| `MUA_FPU_PIPE_REGS_DIVSQRT` | Nonnegative extra register count around the iterative divide/square-root unit. | `0` |
| `MUA_FPU_PIPE_REGS_NONCOMP` | Nonnegative register count for sign injection, min/max, comparison and classification. | `0` |
| `MUA_FPU_PIPE_REGS_CONV` | Nonnegative register count for FP32/integer conversions. | `1` |
| `MUA_FPU_PIPE_CONFIG` | `before`, `after`, `inside`, or `distributed`; register placement within the backend. | `distributed` |
| `MUA_FPU_DIVSQRT` | `th32` or `thmulti`; `pulp` reserved pending qualification. CVFPU divide/square-root implementation. | `th32` |

Enumerated selectors use readable YAML labels translated into integer RTL
values through the canonical definition in [build, Section 2](uqu_spec.build.md#2-shared-core-configuration-and-separate-build-targets); their exact numeric
encodings are defined for MUL/DIV, compressed decoding, branch prediction and
the register file in `config/selectors.json`. Predictor encodings are
`none = 0` and `static_not_taken = 1`.
`MUA_MULDIV_ITERUNROLL` is an integer factor passed to RTL
unchanged. Every hardware configuration shall explicitly set all parameters,
including inactive ones, under [build, Section 2](uqu_spec.build.md#2-shared-core-configuration-and-separate-build-targets).

`MUA_DE_OPERAND_RETENTION` is implemented by the standalone hazard unit in
Section 4.2 and accepted as an explicit integer boolean by the component runner.
All hardware presets shall set it; existing presets use zero, and
`config/rv32i_retained.yml` selects one for comparison. The core connects the
hazard unit to DE/EX and assembles its producer descriptors from pipeline state.

Compressed-decode selectors shall also be set explicitly when inactive. Their
labels shall still be validated and mapped through the canonical catalog.
`MUA_C_IMPL` uses `decompress = 0`, `decode_compressed = 1`;
`MUA_C_DECOMPRESS_STAGE` uses `if = 0`, `de = 1`. The three effective C-enabled
paths and parent payload rules are defined in Section 15.1. Presets
`rv32ic`, `rv32ic_decompress_de` and `rv32ic_decoder_c` select them respectively.
All three paths are implemented in IF/DE with parent-register tests in
Section 15.5 and integrated core regressions under Section 3.13.

`MUA_HARDENED` is a planned future feature. Every hardware configuration shall
explicitly set it to zero until its implementation is supported. An enabled
setting shall fail validation before simulation or synthesis until then.
Its agreed OBI-integrity scope and remaining details are defined in [interfaces, Section 1](uqu_spec.interfaces.md#1-external-instruction-and-data-memories);
the parameter shall not imply a completed or fully specified hardened core.

## 3. Classical five-stage pipeline

**Status:** Agreed

The core shall follow the classical five-stage RISC pipeline described by David
Patterson.

The core shall be single-issue and in-order: at most one instruction shall issue
per cycle, and instructions shall issue and execute in program order.

The pipeline stages shall be arranged in this order:

| Stage | Name | Responsibility |
| --- | --- | --- |
| IF | Fetch | Fetch instructions through the instruction memory interface. |
| ID | Decode | Decode instructions, read source registers, resolve conditional branches, and calculate `JAL`/`JALR` jump targets. |
| EX / EX1 | First execute | Perform arithmetic/logic and effective-address calculation; compress split products. |
| MEM / EX2 | Memory and second execute | Issue load/store requests; complete split multiplication and late-C MAC. |
| WB | Write back | Await memory responses, handle faults and retire/write results. |

MEM shall present a permitted native load/store request combinationally and
advance on grant. WB shall retain that instruction until its response arrives;
stores shall also wait for a response before retirement. A successful older WB
response may overlap a younger MEM request and grant, sustaining one memory
operation per cycle with next-cycle responses and no other stalls. An older
fault or unresolved completion shall block younger memory effects. Custom
shared-LSU access remains deferred under [interfaces, Section 5.1](uqu_spec.interfaces.md#51-initial-standard-only-scope-and-deferred-memory-features);
initial XIF offloads pass through MEM and await their standard results in WB.

Base integer ALU operations shall complete in one EX execution cycle once their
operands are available. This shall include addition/subtraction, bitwise logic,
signed and unsigned comparisons, and immediate and register-controlled logical
and arithmetic shifts for both the RV32I and RV32E bases. Hazards and downstream
backpressure may still hold the instruction in EX; they shall not require
additional ALU execution steps.

The [multiplication specification](uqu_spec.mul.md) defines the detailed arithmetic, payload and late-C requirements. When `ISA_M = 1`, `MUA_MUL` selects one of three implementations at elaboration. MEM is canonically the combined memory/second-execute region (MEM/EX2), retaining the LSU and allowing an older multiplication to finish alongside a younger instruction in EX1. The five pipeline stages and core-owned register boundaries are unchanged. No multiplication passes WB retirement or an older unresolved memory operation.

| `MUA_MUL` | Arithmetic and availability | RTL encoding |
| --- | --- | ---: |
| `dadda_mac` (default) | Ordinary partial products and Dadda compression to two aligned 64-bit rows in EX1; late C through a 3:2 compressor and one BK-mapped final addition in MEM/EX2. Native MUL uses C=0. The result is first available in MEM/EX2; independent operations have initiation interval one when downstream is ready. | 13 |
| `dadda` | The same PP/Dadda product with its final addition in EX1, through `uqu_muldiv`. Product-only MUL/MULH completes in one EX computation cycle. | 3 |
| `iterative` | Shared radix-2 arithmetic chain with `F = MUA_MULDIV_ITERUNROLL`; all native multiply forms take exactly `32/F` EX computation cycles. | 2 |

`config/selectors.json` is authoritative. Removed encodings are not reassigned or accepted as aliases. The Booth, Wallace, explicit Sklansky, inferred `*`, internally registered parallel, early-C MAC, product-only split and optional three-row-cut experiments are historical. `MUA_MUL_SPLIT` is removed: the canonical split always carries two product rows and separate C. See the [arithmetic selection guidance](uqu_guide.impl.md#evaluate-arithmetic-and-storage-changes).

All three choices implement MUL, MULH, MULHSU and MULHU with their architectural signedness and half selection. Structural products integrate signed correction into the partial-product heap and preserve lower-column carries for high-half results. `uqu_daddamul` returns the full 64-bit product; `uqu_daddamul_rows` exposes the same two weighted rows without a final carry-propagate adder. Both checked-in Verilog files come from one canonical Dadda generator. The behavioral final `+` uses the established Yosys Brent–Kung mapping; ABC and physical repair may restructure it. BK describes that mapping, not a guaranteed immutable gate topology.

The core supplies multiplication/division with resolved RS1 and RS2 through `uqu_stage_ex.muldiv_a_i` and `muldiv_b_i`, bypassing the ALU PC/immediate selectors. ALU and iterative MDU still share the EX-owned first arithmetic slice; structural multiplication uses its own datapath. DIV/REM always retain the blocking iterative EX path.

For `dadda_mac`, `uqu_stage_ex` owns the stateless compressor and `uqu_stage_mem` owns the stateless `uqu_mul_finish`. The core owns the EX1→MEM/EX2 payload: row A reuses `mem_data_q` and `mem_store_data_q`, and row B adds 64 bits. Phase/half tags travel with the owning instruction. EX completion allows transfer but does not advertise a usable GPR result; compressor rows must never enter ordinary forwarding. MEM/EX2 produces the architectural result, using existing MEM forwarding controls. A/B-dependent consumers conservatively wait for that result; independent multiplications may enter EX1 every cycle.

The internal MAC control `UQU_MDU_MAC` (8) computes `d = (a*b+c) mod 2^32`, writing one integer destination. Only `dadda_mac` accepts this control. EX1 compresses A×B; MEM/EX2 inserts zero-extended C through a 3:2 layer before a single final carry-propagate addition. Native MUL/MULH always ignore the C payload. There is no hidden accumulator, MUL/ADD fusion, or MAC architectural opcode yet; the native decoder does not emit MAC. A future encoding must identify its three sources and enable the specified late-C consumer contract. The third GPR read port is enabled for M plus `dadda_mac`, independently of the existing Zfinx and three-source XIF enables.

Late C travels through parent-owned payload registers: 128 product-row bits plus 32 C bits, a five-bit source address, a captured flag and an accumulate tag, alongside the existing phase/high metadata. C is never reread through an arbitrated DE GPR port. A captured C value is authoritative and retained through stalls. An uncaptured C is supplied only by its matching registered WB producer; a younger matching MEM producer blocks an older matching WB value. The hazard unit owns resolution, while the core owns payload state and its flush/reset lifecycle. C readiness gates EX2 completion, not EX1 multiplication. A/B are still required for EX1. Known exceptions drain without waiting for unused C.

With `MUA_FORWARDING=1`, the late-C WB route is independent of the ordinary `MUA_FORWARD_WB_TO_EX` selector because it supplies the EX2 operand. Late DE admission is permitted only for matching primary result producers that will reach WB with registered data. Loads, CSR instructions and XIF results retain conservative ordinary admission; secondary XIF destinations do not receive a late guarantee. With global forwarding disabled, DE waits until C can be captured architecturally. Ordinary captured-source and x0 rules still apply.

For consecutive `MAC x3,x1,x2,x3` internal operations, cycle k may hold MAC1 in EX1; cycle k+1 holds MAC1 in EX2 and MAC2 in EX1; cycle k+2 holds MAC1's registered WB result and MAC2 in EX2. WB→EX2 supplies MAC2's C, permitting initiation interval one. A dependency through either multiplicand still waits for the preceding EX2 result before EX1. This operation remains an internal FU control without an assigned architectural encoding; software-visible MAC decoding is deferred. The [MAC pipeline fixture](../verif/sim/mac_pipeline/README.md) verifies the recurrence with the actual hazard, GPR, EX and MEM blocks.

The integer parameter `MUA_MULDIV_ITERUNROLL` shall select the shared iterative
unroll factor `F`, with supported values `1`, `2`, `4`, `8`, `16`, and `32` and
a default of `8`. Factor one shall mean no unrolling. Selecting `iterative`
shall use this parameter; it shall not implicitly select factor one. Iterative
MUL and DIV shall not have independent unroll settings or embedded
`+unroll+<factor>` selector suffixes.

For iterative multiplication, the arithmetic iteration count shall be `32 / F`;
factor 32 shall fully unroll those iterations. Operand preparation and sign
handling shall be integrated
combinationally into the first iteration, and final accumulation, sign
correction, and result selection into the last iteration. There shall be no
additional setup or completion cycles. All four multiplication instructions
shall therefore execute in exactly `32 / F` EX cycles once operands are
available, including one cycle at factor 32. Unroll factor shall describe
multiplier bits processed per iteration, not a Booth radix or a count of
internal register stages. The initial iterative implementation sign-extends
the multiplicand as needed and subtracts its selected contribution at the signed
multiplier's final bit; the combined accumulator/multiplier state is right-shifted
after each step. Full unrolling shall not prescribe a particular parallel
reduction tree. Generate constructs may implement the selected unroll factor.

All multiplier configurations shall have operand-independent execution
latency, with the same fixed cycle count for all four multiplication
instructions within a selected implementation. No operand-dependent early
completion shall be permitted. Multi-cycle multiplication shall retain EX under
the blocking policy below; internal registers shall not add architectural
pipeline stages or permit younger instructions to pass it. Hazards and downstream
backpressure may still extend the instruction's residence in EX without
requiring additional multiplication work. `MUA_MUL` defaults to `dadda_mac`; selecting `iterative` retains shared-chain multiplication as the size-oriented baseline.

Multiply instructions shall execute independently. The core shall not fuse a
`MULH`/`MULHU`/`MULHSU` instruction with a following `MUL`, or reuse a previous
instruction's product to satisfy a later multiplication. Each instruction shall
perform its own multiplication using the selected implementation and retain
its specified fixed execution latency and separate architectural retirement.

`MUA_DIV` shall independently select `iterative` (default, encoding 0) or
`parallel` (encoding 1) for `DIV`, `DIVU`, `REM`, and `REMU`. The iterative
implementation uses `F = MUA_MULDIV_ITERUNROLL` for the unroll factor.

`parallel` shall infer combinational quotient/remainder logic using Verilog
`/` and `%`, with one EX computation cycle for every operand pattern. Signed
and unsigned operands shall share one signed 33-bit operand representation;
truncation supplies the required RV32 signed-overflow result. Division by zero
shall explicitly produce an all-ones quotient and the original dividend as
remainder. This datapath shall not borrow the EX ALU arithmetic slice. A
blocked result shall be retained until accepted, and reset/flush shall cancel
it under the existing MUL/DIV handshake. The unroll parameter affects only
iterative arithmetic; it is inactive when MUL and DIV both select other
implementations. One-cycle latency is a scheduling contract; achievable clock
period and area must be measured on the complete core.

The following setup/iteration/completion schedule applies to `iterative`.

The unroll factor shall specify how many successive binary division steps
are implemented combinationally per iteration. Factor one shall reuse one
step per iteration; factor 32 shall fully unroll the 32 division steps.
Division shall use a magnitude-based setup phase of `ceil(2 / F)` EX cycles,
followed by `32 / F` iteration cycles and one completion cycle for sign
correction and result selection. The total execution latency, once operands
are available, shall be exactly `ceil(2 / F) + 32 / F + 1` EX cycles.
The ceiling is mathematical ceiling division; an RTL integer expression may
use `(2 + F - 1) / F` for this setup count.

With `F = 1`, the EX-owned shared arithmetic instance shall prepare the dividend
and divisor magnitudes sequentially in two setup cycles. With `F >= 2`, two
existing arithmetic slices shall prepare those independent magnitudes in
parallel during one setup cycle. Setup steering shall supply each slice's
operand independently and capture both results and the original operand signs;
it shall not instantiate additional data adders or negation units. The
completion cycle shall correct the sign of the selected quotient or remainder,
or pass through the selected unsigned result, using shared arithmetic.

| Unroll factor F | Setup | Iterations | Completion | Total EX cycles |
| --- | --- | --- | --- | --- |
| 1 | 2 | 32 | 1 | 35 |
| 2 | 1 | 16 | 1 | 18 |
| 4 | 1 | 8 | 1 | 10 |
| 8 | 1 | 4 | 1 | 6 |
| 16 | 1 | 2 | 1 | 4 |
| 32 | 1 | 1 | 1 | 3 |

For iterative division, architectural special-case results, including division
by zero and signed overflow, shall use the same setup, iteration, and completion schedule as other
operands. Unsigned instructions and cases requiring no sign correction shall
also reserve these phases. Hazards and downstream backpressure may still
extend the instruction's residence in EX. All four
division/remainder instructions shall take exactly the configured number of
execution cycles, independent of operand values, signedness, or special cases.
No early termination or early result-availability indication shall be exposed,
including for division by zero, zero dividends, or signed overflow. Multi-cycle
execution shall retain the blocking EX policy below.

Division and remainder instructions shall execute independently. The core
shall not fuse a `DIV`/`DIVU` instruction with a `REM`/`REMU`, or reuse a
previous instruction's quotient or remainder to satisfy a later instruction.
Each instruction shall perform its own computation and retain the specified
fixed execution latency and separate architectural retirement.

The defaults `MUA_DIV = iterative` and `MUA_MULDIV_ITERUNROLL = 8` shall give
a fixed divider execution latency of six EX cycles when `ISA_M = 1`.
Selecting `MUA_MUL = iterative` gives four multiplication cycles at factor eight, sharing the divider slices. The default `dadda_mac` instead uses EX1 compression and MEM/EX2 completion; the unroll factor continues to configure division independently.

Iterative multiplication and division shall reuse the EX ALU's add/sub
datapath. With `MUA_MULDIV_ITERUNROLL = 1`, all iterative data arithmetic,
including operand preparation, accumulation, subtraction, and any arithmetic
sign correction, shall use that shared datapath. No dedicated MUL/DIV data
adder, subtractor, multiplier, or arithmetic negation unit shall be instantiated
for that iterative configuration. Intermediate registers, operand/result
multiplexers, fixed-shift wiring, bit manipulation, and iteration/control logic
may remain in MUL/DIV. The shared ALU interface shall provide the carry/borrow
and guard bits needed by the selected algorithms; an ordinary truncated
32-bit result alone shall not constrain the implementation.

For an unroll factor greater than one, the first iterative arithmetic step
shall use the EX-owned arithmetic instance shared with the ALU. One chain of
`F - 1` additional configurable
add/sub-and-fixed-shift slices shall implement the remaining steps. With
`MUA_MUL = iterative` and `MUA_DIV = iterative`, both operations shall use this
same chain and the same unroll factor. Separate chains shall not be generated
for MUL and DIV. Factor one shall generate no additional arithmetic slices.

With `MUA_MUL = dadda` or `dadda_mac` and `MUA_DIV = iterative`,
only division shall use the shared iterative chain; multiplication shall use
its separate parallel datapath and retain its selected stage-count contract.
The initial shared chain uses the 33-bit `uqu_arith` primitive, with
MUL/DIV-specific state, fixed shifts, and input selection in `uqu_muldiv`.

ALU sharing shall preserve the fixed execution latencies specified above.
The initial divider uses magnitude-based restoring division, while iterative
multiplication handles signs in its conditional add/subtract steps. Operand
preparation and final correction shall not silently introduce
dedicated data adders at factor one or cycles beyond the specified MUL and DIV
schedules. Only the
instruction occupying EX shall own the shared datapath during native MUL/DIV
execution; older MEM/WB instructions shall remain able to drain under the
existing pipeline rules.

These constant-time requirements shall govern native multiply/divide execution
from the start of EX computation to result availability. Operand waits,
downstream backpressure, and retirement waits remain governed by the existing
pipeline contracts. Completed results shall remain available and stable until
accepted, without repeating the operation.

Configuration translation shall validate the family labels, stage count, and
shared unroll factor and supply
integer RTL settings, consistently with [build, Section 2](uqu_spec.build.md#2-shared-core-configuration-and-separate-build-targets). Verilog generate
constructs instantiate the selected number of arithmetic steps. The implemented
selector encodings are recorded in `config/selectors.json`. Both
selectors shall affect
microarchitecture without changing the software-visible M-extension behavior.
With `ISA_M = 0`, `MUA_MUL`, `MUA_DIV`, and `MUA_MULDIV_ITERUNROLL` shall have
no active hardware effect; every hardware configuration shall still explicitly
set all three parameters, including when inactive. Floating-point operations
and custom-operation timing remain separately defined or TBD.

A native multi-cycle execution instruction shall remain in EX until its result is
ready and MEM can accept it. While EX is occupied, backpressure shall hold
younger instructions in decode and propagate toward fetch as needed. EX being
busy shall not itself stall older instructions in MEM or WB; those stages shall
continue subject to their own readiness and dependencies. The execution unit
shall continue the work needed to finish the held instruction.

When a successor stage drains while its predecessor cannot supply a new
instruction, its instruction-valid state shall become empty. A held instruction
shall transfer to its successor only once per accepted transfer; holding a stage
shall not duplicate execution, writeback, or memory requests. Accepted memory
responses shall remain serviceable while EX is busy.
Offloaded instructions shall retain their normal pipeline slots through WB;
WB shall wait if an offloaded instruction's result is late ([interfaces, Section 5](uqu_spec.interfaces.md#5-cv-x-if-custom-extension-interface)).
CV-X-IF issue and operand delivery shall occur together in DE, and commit
permission shall be granted at WB, as defined in [interfaces, Section 5](uqu_spec.interfaces.md#5-cv-x-if-custom-extension-interface). Interrupt entry shall
wait for executing operations to finish, as defined in [interfaces, Section 4](uqu_spec.interfaces.md#4-external-machine-interrupt-sources).

Operand forwarding shall be configurable as defined in [architecture, Section 4](uqu_spec.arch.md#4-configurable-operand-forwarding). Branches and
`JAL`/`JALR` jumps shall resolve in decode as defined in [architecture, Section 6](uqu_spec.arch.md#6-resolve-branches-and-jumps-in-decode). Hazard detection
implementation details remain open; the operand admission, forwarding paths,
and dependency-stall behavior are specified in [architecture, Section 4](uqu_spec.arch.md#4-configurable-operand-forwarding).

Pipeline instruction state shall use the priority reset > flush > stall > normal
update. A flush shall invalidate the affected instruction and disable its future
side effects even when that stage is stalled. Invalid payload registers may
retain their values. Flush generation shall identify the instructions to discard;
a younger branch redirect shall not discard an older instruction in MEM.

Flushing pipeline instruction state shall not cancel an accepted memory
transaction. The core shall retain the transaction tracking needed to handle its
completion, discarding a stale instruction-fetch result when appropriate.

### 3.1. Common native execution-unit handshake

**Status:** Request/result handshake and immediate affected-operation flush
cancellation implemented for ALU/MUL/DIV and native CVFPU execution

Native arithmetic execution units connected to EX shall use the common
request/result interface and handshake rules in the
[RTL style guide](uqu_spec.style.md#6-handshakes-and-control-events).
Once a computation has started, the unit shall continue toward completion
despite downstream backpressure and
retain its completed result until accepted.

EX shall track request acceptance so a held instruction starts computation
only once. The blocking EX policy permits at most one native instruction in EX at a time; with the canonical `dadda_mac` multiplier, an older multiply may concurrently finish in MEM. An accepted result shall be transferred or retained by
the pipeline exactly once; result acceptance shall not itself be architectural
retirement. Reset shall prevent stale results from being associated with another
instruction.

Split multiplication uses stateless phase-one/phase-two leaves governed by the existing stage-slot transfers rather than a second blocking request/result controller. EX completion and final-result availability are distinct: compression completes without forwarding a product, and MEM finishes the product before normal WB retirement. The core-owned boundary retains intermediate rows under backpressure and invalidates their instruction on reset/flush. Combinational reevaluation while held is harmless; instruction transfers and architectural effects still occur once.

A flush that discards the instruction owning a native ALU/MUL/DIV/FPU operation
shall cancel that operation immediately at the active clock edge, following
`reset > flush > stall > normal update`. Cancellation shall take priority over
computation progress and request/result acceptance, including while the pipeline
is stalled or a completed result is blocked. The unit shall clear its busy or
active state, pending-result validity, and associated request tracking, releasing
the arithmetic resources without waiting for computation to finish. Arithmetic
payload registers need not be cleared once their validity is removed.

Request and result handshakes for the affected instruction shall be suppressed
while its flush is asserted, so neither `req_fire` nor `res_fire` occurs for it
on the cancellation edge. At and after cancellation, it shall produce no
accepted result, forwarding event, or architectural side effect, and no delayed
result shall be attributed to a later request. After the cancellation edge the
unit shall be idle and able to
accept a new operation under the normal handshake rules. Where specified for
native ALU/MUL/DIV, fixed-latency requirements shall apply to operations that
survive without cancellation; FPU latency shall follow [architecture, Section 3.3](uqu_spec.arch.md#33-native-zfinx-execution-and-fpu-implementation).
Flush routing shall identify the actual owning instruction; a redirect or
flush affecting only younger instructions shall not cancel an older EX operation.

This native arithmetic cancellation shall preserve the existing contracts for
accepted memory transactions, CV-X-IF commit/kill, and interrupt entry. A pending
interrupt shall continue to wait for executing operations under [interfaces, Section 4](uqu_spec.interfaces.md#4-external-machine-interrupt-sources).
The FPU shall follow this same cancellation contract, including suppression
of its result and accrued exception flags. Any imported FPU or adapter shall
clear the affected operation's busy state and pending-result validity and
release EX at the cancellation edge, without waiting for the computation to
finish. No stale result or status shall be attributed to a later instruction.

A single-cycle unit shall support request and result transfer on the same
clock edge, with combinational result availability during that EX cycle. The
interface shall not require an extra request or result register stage.
Execution latency shall continue to count EX computation cycles as specified
in [architecture, Section 3](uqu_spec.arch.md#3-classical-five-stage-pipeline), including the first request cycle; handshake plumbing shall
not add setup or completion cycles. Fixed result availability and later
acceptance under backpressure shall remain distinct.

ALU and iterative MUL/DIV use of EX-owned shared arithmetic shall use internal operand/result
connections for each arithmetic step; it shall not create a new instruction
request or add a handshake cycle for every iteration. The implemented unit
interfaces and component guides define payload widths and status fields; an
imported FPU backend is connected through the adapter in Section 3.3. OBI and CV-X-IF shall retain their
separately specified interface contracts.

### 3.2. Control organization

**Status:** Central controller integrated with the core, stages and initial XIF
lifecycle; core debug adapter remains open

The core shall use the following division of control responsibilities:

| Block | Responsibility |
| --- | --- |
| Central controller | Arbitrate global control events, select the accepted redirect, determine affected-instruction flushes, and coordinate trap/interrupt entry and required pipeline draining. Optional debug events shall join this arbitration under their selected debug contract. |
| Local stage and unit controllers | Manage normal valid/ready transfers, stage occupancy, arithmetic progress, and memory request/response tracking; apply the central controller's applicable flush and drain controls. |
| Hazard/forwarding block | Determine operand dependencies, result availability, bypass selections, and required dependency stalls under the configured forwarding policy. |
| CSR module | Own architectural CSR storage and update logic, decode accesses, enforce access checks, provide CSR read/modify/write behavior, and report exceptions; expose state and accept explicit update events ([architecture, Section 18](uqu_spec.arch.md#18-native-csr-instruction-execution)). |

Stages and units shall report relevant events and readiness to the central
controller. Global event priority and redirect selection shall have one
authoritative arbitration point. Event detection and target computation may
remain local: branch comparison and `JAL`/`JALR` target calculation shall remain
in DE, and the central controller shall permit a combinationally selected DE
redirect without requiring an additional pipeline stage or registered
arbitration cycle.

Arbitration shall preserve precise exceptions and instruction age. A younger
DE branch shall not override recovery for a known older MEM fault, and its
redirect shall not discard older EX/MEM/WB instructions. Trap entry shall wait
for the older work required by [architecture, Section 9](uqu_spec.arch.md#9-precise-synchronous-exceptions) and finalize synchronous trap entry
at WB under [architecture, Section 9.2](uqu_spec.arch.md#92-early-exception-containment-and-wb-trap-entry); interrupt entry shall follow the completion policy
in [interfaces, Section 4](uqu_spec.interfaces.md#4-external-machine-interrupt-sources). Detailed eligibility and priority rules for
simultaneous native events are implemented in Section 3.2.1. XIF ID/kill
sequencing is connected under D-301; optional core debug-cause arbitration
remains open.

Local backpressure shall hold predecessor stages while allowing older stages
to drain. Central drain or flush control shall identify the affected stages
and instructions, preserving accepted-memory completion tracking and the
native arithmetic cancellation contract. The hazard/forwarding block shall
remain separate from global event arbitration; arithmetic and memory protocol
state machines shall remain within their respective units. The native controller
bindings are defined below; full-core payload and producer wiring is implemented
in Section 3.13.

#### 3.2.1. Core-owned pipeline control implementation

`src/uquintus/uqu_pipeline_ctrl.v` shall generate stage permits/readiness,
accepted transfers, parent slot enables/replacement validity, age-qualified
flushes, memory effect permission, fence synchronization and accepted redirects.
The [controller guide](../verif/sim/pipeline_ctrl/README.md) defines exact ports
and the parent update example. Its only configuration parameter shall be
`ISA_ZIFENCEI`; no independent copy of ISA, forwarding or pipeline state shall
be introduced. Its only state shall be two fence-handshake control bits.
Boundary payload/valid registers, current privilege, architectural resume PC,
hazards, PMP, native execution and bus state machines shall remain elsewhere.

Parent slot occupancy shall be supplied separately from local completion.
Successful transfer shall permit simultaneous successor drain/replacement, and
a draining slot without replacement shall become empty. Stalled younger work
shall not hold older stages. Each parent shall reset validity explicitly, then
apply controller enable/replacement-valid and capture payload only for accepted
incoming tokens. A fault or redirect flush shall invalidate the affected
younger slot even when it is stalled; invalid payload need not be cleared.

An older fault shall flush only younger DE/EX/MEM slots and block new IF work.
Its owner shall survive and advance toward WB; DE faults shall likewise advance
unless preempted at the EX-entry interrupt boundary. EX/MEM/WB serialization
metadata shall block younger DE admission through actual WB acceptance, without
a separate serializer register. The following cycle shall observe updated
CSR state before admission. The instruction's accepted WB event shall consume
its parent slot through normal movement and shall never flush that same WB
unit. WB commitment permission shall have no combinational dependency on WB
completion, accepted WB redirects or coprocessor result fields.

The MEM request permit shall cover loads and stores. It shall require a live
nonfaulting MEM instruction, no known older WB fault/recovery, and either empty
WB or an explicit proof that its older instruction cannot subsequently fault.
Such a proof may release the request before WB retirement. A younger fault
shall not deny older MEM progress. The local LSU shall continue to enforce
persistent requests and response servicing after presentation.

Machine interrupt eligibility shall use live CSR state and current privilege,
with external/software/timer priority (causes 11/3/7), and a supplied mask for
debug/step. Pending state shall not be latched in the controller. Eligibility
shall stop DE issue/admission while allowing EX/MEM/WB to finish. Entry shall
require those slots already be empty and external drain readiness true;
it shall not depend on WB completion in that same cycle. Thus completing
CSR/MRET changes are observed before entry or resumed DE admission. Eligibility
withdrawal shall release a preserved DE instruction, including its fault.
The saved PC shall be the waiting DE PC, otherwise the supplied architectural
resume PC. `mtvec` shall retain full-width Direct/Vectored arithmetic, including
32-bit wraparound, and interrupt tval shall be zero. This follows the
[machine interrupt rules](https://docs.riscv.org/reference/isa/priv/machine.html).

Accepted WB recovery (including successful FENCE.I) shall have priority over
younger events. At an empty executing boundary the normalized higher-priority
drain endpoint shall precede machine interrupt entry; a permitted DE taken
branch shall be lowest priority and shall redirect without flushing its own
accepted DE transaction. No wrong-path IF token shall transfer on that branch
edge. The optional drain requester shall own eligibility/cause capture; the
controller shall own its acceptance and redirect priority. If an older fault
traps during a requested drain, WB recovery shall occur first and a still-live
drain request shall subsequently save the post-trap handler PC.

The core shall supply normalized admission and drain-readiness conditions for
optional debug stepping and standard XIF DE-only kill cleanup. XIF ID ownership,
commit-kill arbitration and replay after canceled eviction are implemented under
D-301. Debug Mode, debug cause selection and external-DM request/step sequencing
remain future core adapters.
No additional coprocessor signal is defined by these core-internal hooks.
Unfinished cleanup shall block admission and entry, and its owner shall arrange
replay of an evicted instruction if entry is canceled.

For a live WB FENCE/FENCE.I, relevant prior data work shall finish before its
external request starts. Once started, the matching request shall persist until
acknowledged independently of ordinary commitment stalls. If acknowledged while
WB is held, the controller shall remember completion, suppress duplicate
requests and allow exactly one later retirement. The other fence interface's
acknowledgement shall not count. A WB fault shall bypass synchronization and
take its normal exception path. FENCE.I shall stop new fetches while present
and redirect to the original sequential successor on successful retirement;
ordinary FENCE shall not invalidate IF.

The [controller parent fixture](../verif/sim/pipeline_ctrl_parent/README.md)
shall keep actual boundary registers outside the controller and connect real
MEM/LSU and WB/CSR units. It verifies stalled older-safety permission, actual
memory and CSR faults, younger cancellation with older progress, IRQ
re-evaluation across CSR/MRET, DE-fault preemption, post-trap drain priority,
and retained fence acknowledgements. Standalone age/protocol tests and
flattened combinational-loop checks complement this integration. The native
`uqu_core` integration is defined in Section 3.13; optional adapters remain
implementation work.

### 3.3. Native Zfinx execution and FPU implementation

**Status:** Blocking EX integration and immediate flush cancellation agreed;
CVFPU adapter, EX/core integration and scalar simulation checks implemented under D-304

Native Zfinx operations shall execute through an FPU attached to EX,
independently of CV-X-IF. The owning instruction shall remain in EX until its
result and associated status are ready and MEM can accept them. EX occupancy
shall hold younger instructions through normal predecessor backpressure;
older MEM/WB instructions shall continue to drain, and accepted memory
responses shall remain serviceable. Internal FPU registers shall not add
architectural pipeline stages or permit another native operation to bypass
the held instruction.

The FPU integration shall use the common native request/result handshake in
[architecture, Section 3.1](uqu_spec.arch.md#31-common-native-execution-unit-handshake), with an adapter if needed. An instruction shall start once;
completed result data and status shall be retained together until accepted.
Operands shall follow the three-read-port and common hazard/forwarding rules
in [architecture, Section 17](uqu_spec.arch.md#17-integer-register-file-implementation) and [architecture, Section 4](uqu_spec.arch.md#4-configurable-operand-forwarding). Dependent instructions shall wait until a qualified
result is available through an enabled route or register-file storage.

The integer destination write and accrued floating-point exception flags
shall update architectural state only when the instruction retires in WB.
Result data and flags shall remain associated with the instruction through
MEM/WB. Faulting or flushed instructions shall produce no destination or
FP CSR updates. The CSR module shall retain ownership of `fcsr` and its
aliases under [architecture, Section 18](uqu_spec.arch.md#18-native-csr-instruction-execution). An owning-instruction flush shall immediately
cancel the FPU operation under [architecture, Section 3.1](uqu_spec.arch.md#31-common-native-execution-unit-handshake), even while stalled or holding a
completed result.

FPU computation latency shall be defined by the selected backend and its
configuration and may depend on operand values. The core shall not require
operand-independent FPU timing or pad early completion to a fixed cycle count.
Request/result handshaking and pipeline backpressure shall govern progress:
start the operation once, wait for its valid result and status, and retain
them until accepted. EX shall advance only when that instruction's result and
status are available and MEM can accept them. Downstream stalls shall not
restart the operation or lose a completed result. No fixed-latency prediction
shall substitute for the actual result-valid/readiness checks.

Actual operation latencies, backend-control mapping and implementation-specific
reset/cancellation wiring shall be validated with the selected CVFPU revision
and configuration. The native integer MUL/DIV fixed-latency contract
in [architecture, Section 3](uqu_spec.arch.md#3-classical-five-stage-pipeline) shall remain applicable to those units.

The current floating-point scope shall be scalar Zfinx with single-precision
FP32 operands and the required 32-bit integer conversions. Packed SIMD
operations and additional FP formats, including FP8 and FP16, shall be deferred.
An imported FPU's broader capabilities shall not imply additional supported
instructions or require extra format/lane hardware in the initial integration.

**Selected backend for integration:** OpenHW's
[CVFPU / FPnew](https://github.com/openhwfoundation/cvfpu) provides configurable
floating-point arithmetic and Bender support. Its
[interface documentation](https://github.com/openhwfoundation/cvfpu/blob/develop/docs/README.md)
describes three operand inputs, rounding-mode input, result/status outputs,
and input/output valid/ready handshakes. The EX adapter connects these
handshakes; the core retains instruction decoding, register access, and
architectural CSR updates.

CVFPU is written in synthesizable SystemVerilog, including packages and typed
parameters. Imported IP and its dependencies may retain SystemVerilog under
the exception in the [RTL language rules](uqu_spec.style.md#2-language-and-source-files);
project-owned RTL, including the FPU adapter, shall remain plain Verilog-2005.
The adapter samples external reset at the rising edge before driving the
imported asynchronous reset. Requests remain blocked through that sampled reset's
release; normal frontend startup absorbs this initialization interval. Raw reset
and flush suppress both channels immediately, and flush clears backend work at
the edge. The exact revision is pinned through Bender under build Section 1.3;
settings and backend restrictions are defined in Section 3.3.2. Simulation
qualification does not establish ASIC frontend compatibility, timing or area.

#### 3.3.1. FPU adapter interface

`src/uquintus/uqu_fpu.v` instantiates `fpnew_top` when `ISA_ZFINX = 1`, using
a plain-Verilog adapter. It has the common native request/result handshake,
clock, synchronous active-low reset, and owning-instruction flush ports. The
public interface remains independent of backend controls:

| Payload | Port | Meaning |
| --- | --- | --- |
| Request | `req_op_i[4:0]` | Decoded scalar operation selected in DE, using the internal encoding below. |
| Request | `req_a_i[31:0]`, `req_b_i[31:0]`, `req_c_i[31:0]` | Up to three scalar FP32 or integer source values from the integer register file. |
| Request | `req_rm_i[2:0]` | Effective rounding mode; the caller resolves dynamic rounding through `frm` where applicable. Ignored by operations that do not round. |
| Result | `res_data_o[31:0]` | Destination value for integer-register writeback. |
| Result | `res_fflags_o[4:0]` | Per-instruction exception flags in architectural `fflags` bit order, valid together with result data. |

The adapter shall retain result data and flags together under
backpressure and discard both on owning-instruction flush. EX shall carry flags
to WB for retirement-qualified CSR accrual; the FPU shall not own `fcsr` storage.
DE shall recognize the instruction and produce `req_op_i`; the FPU
adapter shall translate that selector into backend controls without decoding
instruction bits again. The scalar FP32 operation encoding is independent of
the backend and of the architectural instruction encoding:

| `req_op_i` | Operation | `req_op_i` | Operation |
| --- | --- | --- | --- |
| `5'd0` | FADD.S | `5'd11` | FSGNJX.S |
| `5'd1` | FSUB.S | `5'd12` | FMIN.S |
| `5'd2` | FMUL.S | `5'd13` | FMAX.S |
| `5'd3` | FDIV.S | `5'd14` | FEQ.S |
| `5'd4` | FSQRT.S | `5'd15` | FLT.S |
| `5'd5` | FMADD.S | `5'd16` | FLE.S |
| `5'd6` | FMSUB.S | `5'd17` | FCLASS.S |
| `5'd7` | FNMSUB.S | `5'd18` | FCVT.W.S |
| `5'd8` | FNMADD.S | `5'd19` | FCVT.WU.S |
| `5'd9` | FSGNJ.S | `5'd20` | FCVT.S.W |
| `5'd10` | FSGNJN.S | `5'd21` | FCVT.S.WU |

Values 22 through 31 are reserved. The instruction names identify the scalar
computation; source and destination values use integer registers under
[Zfinx](https://docs.riscv.org/reference/isa/v20260120/unpriv/zfinx.html).
The three operands and effective rounding mode remain separate payload fields.
The adapter translates the decoded selector to FPnew's operation, modifier,
operand positions and rounding controls. ADD/SUB use operand slots 1/2;
fused operations use all three. Sign injection, min/max and comparisons use
backend-specific control encodings independently of the instruction rounding
field. Dynamic rounding is resolved in DE; reserved controls cannot issue.

Only one native operation is admitted at a time. A completed result and flags
remain in the backend until EX/MEM accepts them; no additional result bank or
operation queue is introduced. Zero configured pipeline registers permit a
same-cycle request/result handshake. A flush discards held or executing work.
Invalid operations report NV alone. Preserve the backend's IEEE tininess-after-
rounding flags. Tininess uses destination precision with unbounded exponent
range; a result encoded as minimum normal can still raise UF together with NX.
Do not infer underflow solely from the final encoded exponent. See the
[SoftFloat explanation](https://www.jhauser.us/arithmetic/SoftFloat-3/doc/SoftFloat-FAQ.html).

With `ISA_ZFINX = 0`, the backend is absent and both channels/data/flags are
constant inactive outputs. Enabled Zfinx is supported by the `rv32i_zfinx`
preset and the conditional dependency selection in the shared runner. Packed
parameter layouts and numeric backend constants follow the pinned `fpnew_pkg`
ABI; this is the explicit language boundary between owned Verilog-2005 and
imported SystemVerilog.

The Bender `fpu` target selects the adapter. The [FPU regression guide](../verif/sim/fpu/README.md)
defines arithmetic/flags, backpressure, reset and cancellation coverage. EX and
core regressions additionally cover instruction ownership, three GPR sources,
retirement-qualified FP state and precise cancellation. This is simulation
evidence, not a formal proof or mapped timing claim.

#### 3.3.2. CVFPU implementation configuration

The six `MUA_FPU_*` settings in Section 2.2 shall be explicit in every hardware
YAML, inactive when `ISA_ZFINX = 0`, validated even when inactive, encoded through the shared selector catalog,
and forwarded through `uqu_core` → `uqu_stage_ex` → `uqu_fpu`. The four counts
shall be integers from zero through `2^31 - 1`, matching the portable RTL guard.
They count backend registers, not additional architectural stages or promised
total instruction latency. Defaults are initial exploration settings, without
a mapped timing or area claim. `ISA_ZFINX` enables the real backend; counts
remain inactive for integer-only configurations.

CVFPU's `Implementation.PipeRegs` entries for FP32 shall receive the four counts
for `ADDMUL`, `DIVSQRT`, `NONCOMP` and `CONV`, respectively. One
`Implementation.PipeConfig` selects `BEFORE`, `AFTER`, `INSIDE` or `DISTRIBUTED`.
The selector encodings in `config/selectors.json` match the pinned package.
Zero means no additional configured registers; a divide/square-root operation
still uses its iterative engine and handshake. Placement is backend-specific:
`INSIDE` does not split the iterative division recurrence, and its wrapper uses
output staging. Increasing the divide/square-root register count shall not be
described as increasing the iteration unroll factor or reducing its iteration
count. Actual request-to-result behavior must be checked for each supported
configuration and cancellation path.

`MUA_FPU_DIVSQRT` maps to upstream `DivSqrtSel`: `PULP = 0`, `TH32 = 1`,
`THMULTI = 2`. TH32 is an FP32-only alternative; THMULTI's additional formats
shall remain disabled by the scalar FP32 feature mask. TH32 is the default;
TH32 and THMULTI have scalar arithmetic/flags and cancellation simulation coverage.
The `pulp` label is reserved but rejected for enabled Zfinx: the pinned wrapper
has a zero-input-register indexing defect, and its arithmetic tests report
incorrect exception flags (for example OF on `0.0 / +infinity`). It must not be
selected merely because its label exists. No backend has physical qualification.

The initial feature contract shall fix width to 32, FP format to FP32, integer
conversion width to 32, and vector/SIMD operation to disabled. All required
Zfinx operations and rounding modes remain available; denormals and required
exception behavior shall not be configurable approximations. `UnitTypes`
shall initially use one FP32 format-specific ADDMUL unit, one NONCOMP unit,
and merged DIVSQRT/CONV groups. `PARALLEL` versus `MERGED` selects format-slice
organization, not separate add/multiply pipelines or another core issue slot;
it is not exposed as a generic arithmetic-sharing option for this one-format
integration. ADD, MUL and fused operations use the ADDMUL unit.

No additional request queue, tag-width, format-mask or operation-disable
parameter is needed for the one-live-operation blocking EX contract. Result
data/flags must remain held together, flush must cancel immediately, and
interrupts must wait for completion under the existing contracts. Those
requirements are not tuning options.

Upstream references: [configuration and pipelining](https://github.com/openhwgroup/cvfpu/blob/77811635cb7e8649f1d9484733ee6a0bdb44a0e6/docs/README.md),
[configuration types](https://github.com/openhwgroup/cvfpu/blob/77811635cb7e8649f1d9484733ee6a0bdb44a0e6/src/fpnew_pkg.sv)
and [top-level interface](https://github.com/openhwgroup/cvfpu/blob/77811635cb7e8649f1d9484733ee6a0bdb44a0e6/src/fpnew_top.sv).

### 3.4. Shared extended arithmetic primitive

The shared combinational add/sub component shall be named `uqu_arith`, in
`src/uquintus/uqu_arith.v`. The parent EX stage shall own one instance shared
by the ALU and the first iterative MUL/DIV step; additional unrolled steps shall
use further instances of the same primitive inside MUL/DIV. Physical sharing shall follow Section 3.

The initial implementation has two 33-bit operands, a subtraction selector,
and a raw carry input. It supplies the low 33 result bits, carry-out beyond
bit 32, and a borrow output. Addition computes `A + B + carry_i`; subtraction
computes `A - B - (1 - carry_i)`, so ordinary subtraction uses `carry_i = 1`.
In subtraction mode, carry-out means no borrow; the borrow output is zero
during addition. These are datapath signals, not architectural condition flags.

The primitive has no clock, reset, state, or instruction handshake. Native
execution handshakes belong to the enclosing execution unit. Bitwise ALU
operations, variable shifts, and comparison/result selection remain in the ALU;
MUL/DIV-specific fixed-shift wiring, operand steering, state, and iteration
control belong to the surrounding MUL/DIV logic. For a signed RV32 operand,
the enclosing logic can compute its magnitude by selecting `a_i = 0`,
`b_i = {operand[31], operand}`, and driving both `sub_i` and `carry_i` with
`operand[31]`. Nonnegative values pass through addition with zero; negative
values are negated by subtraction from zero. Unsigned operands shall instead
be zero-extended and passed through addition with zero. The 33-bit result
represents `abs(-2^31) = 2^31` without signed overflow. Magnitude computation
requires operand/control steering around the existing primitive, with no new
absolute-value operation or dedicated negation datapath. The initial
`uqu_muldiv` implementation uses this steering for divider setup and completion; the divider phase counts are fixed in Section 3.

See the [arithmetic component guide](../verif/sim/arith/README.md) for ports,
carry conventions, and standalone verification scope.

### 3.5. Native MUL/DIV component interface

`src/uquintus/uqu_muldiv.v` shall use the native request/result handshake in
Section 3.1. Its request carries two 32-bit operands and the three-bit
M-instruction `funct3`; its response carries one 32-bit destination value.
The unit shall own at most one accepted instruction, retain a blocked result,
and suppress transfers during reset or owning-instruction flush. It shall
accept no requests when `ISA_M = 0`.

The first arithmetic instance shall remain outside both MUL/DIV and ALU, owned
by their shared parent EX stage.
The parent selects MUL/DIV's two 33-bit operands, subtraction control, and
carry-in from the registered instruction's FU selection; the result and carry-out
return combinationally. `arith_use_o` reports actual use, independently of the
candidate arithmetic, and shall not gate that datapath.
This connection shall have no separate ready/valid handshake. EX shall reserve
the resource for the owning instruction so that individual arithmetic steps
cannot stall. MUL/DIV shall instantiate only the additional `F - 1` instances.
The standalone test wrapper supplies slice zero. A separate shared-parent
fixture connects ALU and MUL/DIV around that instance. The EX component also
integrates both units, with boundary registers owned by its parent.

See the [MUL/DIV component guide](../verif/sim/muldiv/README.md) for the complete
port contract, operation encoding, algorithms, timing table, and test commands.

### 3.6. Base ALU and parent-owned arithmetic integration

`src/uquintus/uqu_alu.v` implements base RV32I/E addition, subtraction, logic,
signed/unsigned set-less-than, and all three variable shifts. Every operation
shall offer its result in the request cycle under Section 3.1, with retained
results under backpressure and immediate owning-instruction cancellation.
Its request carries two 32-bit selected operands and a normalized four-bit
operation code; its response carries one 32-bit result. The low operation bits
follow `funct3`, with bit three selecting SUB or SRA. Decode shall normalize
this modifier rather than blindly forwarding an immediate's bit 30. See the
[ALU component guide](../verif/sim/alu/README.md) for the encoding table.

EX shall own the shared `uqu_arith` instance and input mux, with ALU and MUL/DIV
as sibling units. Both units shall expose the same combinational arithmetic
operand/control and result/carry connection. EX shall issue only the owning
unit and retain resource selection throughout computation; return signals may
fan out to both units. Neither ALU nor MUL/DIV shall instantiate slice zero.
MUL/DIV shall retain its `F - 1` additional instances. There shall be no
per-step arithmetic arbitration or handshake and no additional execution cycle
from the mux. A held result shall no longer require the arithmetic instance.

The ALU shall sign-extend operands for signed comparison and examine the 33-bit
subtraction's sign. Unsigned comparison shall zero-extend operands and use the
subtraction's no-borrow carry. ADD/SUB shall return the low 32 result bits.
Logic and shifts shall remain inside ALU, with B[4:0] selecting shift amount.
The initial implementation shares one right barrel shifter using fixed input
and output bit reversal for left shift. Branch comparison and targets remain
in DE; upstream operand selection may use ADD for address, AUIPC, and LUI work.

Standalone wrappers and the
[shared-parent fixture](../verif/sim/exec_arith/README.md) supply the external
arithmetic instance for verification. That fixture demonstrates the module
boundary. The EX component implements ownership tracking and is connected to
the full processor pipeline in Section 3.13.

### 3.7. EX stage and parent-owned pipeline registers

`src/uquintus/uqu_stage_ex.v` shall own local execution control, ALU/MUL/DIV/FPU
selection, the first shared arithmetic instance, and its operand mux. It shall
not own DE/EX or EX/MEM pipeline registers, instruction-valid storage, or
instruction-identity/destination metadata. Its parent shall retain the current
instruction and capture EX outputs together with the corresponding metadata.

The stage shall expose `valid_i` for the parent-owned live EX slot, `ready_o`
for permission to fill/replace that slot, and `valid_o`/`ready_i` for transfer
into the parent-owned EX/MEM register. An empty EX slot may accept an instruction
even when EX/MEM is occupied. An occupied slot shall transfer only when its
output is valid and the parent can capture it. Older EX/MEM work shall drain
independently of a busy EX, becoming empty when EX has no new output to supply.

EX may accept a native-unit request before the parent can capture its result.
One local tracking bit shall prevent reissue until transfer or cancellation;
private execution-unit state and retained results shall remain in the units.
Qualified pass-through readiness shall also be retained until transfer.

EX result/store words and MEM pass-through result words shall remain unmasked
candidate data. Completion, operand readiness and exceptions shall qualify
transfer and forwarding consumption separately; invalid or faulting words need
not be zero and shall never authorize effects. The arithmetic mux shall use the
instruction's retained FU selection, rather than a request/ready-dependent
arithmetic-use indication. No execution or pipeline cycle is added by this
separation.

No additional instruction payload pipeline register shall be introduced in EX.
Parent-owned controls and metadata shall remain associated with the instruction
through stalls. Owning flush/reset shall cancel EX and its units; a younger-only
flush shall not affect older EX work, and an EX-only flush shall not invalidate
an older parent-owned EX/MEM instruction.

The separate forwarding/hazard block and parent shall present decoded controls
and selected operands. Operand readiness shall include store data, independent
of the ALU's address-offset operand. The parent/hazard logic shall retain
correct operands once resolved until transfer or cancellation; EX shall not
add another operand pipeline register. The existing DE admission rule remains
binding: native operands shall be captured or guaranteed available through an
enabled bypass on EX entry. Existing exception tokens shall bypass
operand waits without starting computation. Unsupported unit routing or invalid
normalized ALU/MUL/DIV control codes shall report illegal-instruction cause 2;
an existing exception's cause/tval shall retain priority. EX reports exception
metadata for the normal precise WB path and performs no trap-entry side effects.

Stage completion shall not itself qualify a destination-register bypass. The
parent and forwarding block shall distinguish computed addresses from load
results and recognize that CSR/XIF results become available later. FPU flags
shall remain associated with their instruction until retirement-qualified WB
updates; the configured CVFPU adapter executes native Zfinx under D-304.

See the [EX interface guide](../verif/sim/ex/README.md) for ports, functional-unit
codes, parent-register handshake details, operand retention, and pass-through
semantics. The [parent fixture](../verif/sim/ex_pipeline/README.md) verifies both
boundary registers outside EX, including throughput, metadata, stalls, older
MEM draining, and EX cancellation. Full-core pipeline control and forwarding
remain separate implementation work.

### 3.8. MEM-owned load/store unit

`src/uquintus/uqu_lsu.v` owns data-bus request/response tracking. The LSU remains
instantiated in MEM; its independent response channel is routed by the core to
WB. EX/MEM and MEM/WB payload/validity registers remain parent-owned.

A legal, aligned, permitted request with reserved WB capacity shall assert OBI
request in the same cycle it is presented by MEM. Grant shall acknowledge the
native request and transfer instruction ownership to WB at that edge. A stalled
request shall capture and retain its payload until grant, including through
permission changes or request-side flush. The bus address is word-aligned;
original effective address, operation and offset remain associated with the
response for byte extraction/sign extension and precise fault reporting.

Illegal normalized controls, misalignment and access denial shall report local
request exceptions in that priority order without issuing OBI. MEM transfers
these exceptions directly to WB; no response is expected for a local fault.
The core-owned PMP supplies denial before first request presentation.

There is one accepted outstanding transaction. A successful response consumed
by WB may overlap the next request/grant. A fault response shall suppress a
younger request immediately. External response backpressure is not supported:
with `MUA_LSU_RESPONSE_BUFFER=1`, LSU captures an unconsumed selected result and
status once and holds them until consumption. `res_registered_o` distinguishes
this buffered response from the live external response. `res_forward_data_o`
exposes the retained result without validity/error masking for the dedicated
registered late-MAC-C route. The separate `res_load_data_o` candidate
selects buffered data when present, otherwise the live byte-selected/extended
load result. Availability, ownership and fault checks qualify consumption.
Stores return zero architectural data and still require acknowledgement.
No timeout/retry is added.

With default `MUA_LSU_RESPONSE_BUFFER=0`, generate-time specialization omits the
response data, error and valid registers, including their capture logic. The
parent must consume every live response or drain it as canceled; it cannot
backpressure the unbuffered response. Request/pending, operation/address and
cancellation metadata remain. `res_registered_o` stays false and the registered
candidate is tied off; live data is never relabeled as registered.

The integrated core meets this contract because first request presentation
requires WB capacity, grant transfers ownership to WB, the response cannot
arrive in the grant cycle, and ordinary load/store WB commitment is always
enabled. Fences are distinct tokens. Interrupts and recovery wait for the older
memory owner, rather than blocking its completion. A parent that can stop WB
commitment must explicitly select `MUA_LSU_RESPONSE_BUFFER=1`. Buffering is
independent of live operand forwarding and does not change successful direct
response-to-GPR commitment.

The current XIF integration does not invalidate this acceptance contract. MEM
starts a data request only when its WB slot can be reserved; an older XIF owner
must complete before a younger load can issue. Once the load owns WB, a younger
XIF result cannot consume the GPR write port: `xif_result_ready_o` requires a
live XIF WB owner, whereas `lsu_res_ready_o` requires the LSU owner. The
coprocessor retains its unaccepted result under the XIF valid/ready contract.
A future integration with independently arbitrated writeback or retirement
backpressure after data-request acceptance must retain response capacity or
provide another complete immediate-consumption guarantee. Native DMEM cannot
hold a response using a ready signal. The optional buffer preserves error and
validity as well as data; it is not an extra fixed pipeline stage.

`flush_i` cancels the MEM-side request owner, without revoking an older accepted
WB transaction. A presented canceled request shall finish grant/response and
discard its result. `res_flush_i` explicitly cancels accepted response ownership
and drains any remaining bus obligation. The core never flushes its own oldest
WB memory operation; it waits for completion before trap/debug/interrupt entry.
`busy_o` includes held requests, pending responses and buffered completions,
including killed work. Reset abandonment requires coordinated system reset.

See the [LSU guide](../verif/sim/lsu/README.md) for the exact ports and tests.

### 3.9. MEM stage and parent-owned pipeline storage

`src/uquintus/uqu_stage_mem.v` is the canonical MEM/EX2 region. It owns the optional split-MAC finisher, one LSU and private issue/cancellation control,
without duplicating pipeline-boundary payloads or the core-owned PMP block.
The parent retains EX/MEM inputs until `valid_o && ready_i`, then captures the
instruction's identity and pending-memory marker in MEM/WB. Before initially
presenting OBI, MEM requires both precise-effect permission and WB capacity.
If a previously presented request is granted after capacity is withdrawn, a
local issued bit prevents reissue until the parent can accept the token.

Pass-through tokens and existing exceptions need no LSU transaction. Incoming
exceptions suppress PMP queries and take priority over local LSU exceptions.
MEM's combinational PMP query supplies effective address, access size, read/write
requirement and effective privilege. The core resolves MPRV/MPP and returns
permission; MEM stores no PMP configuration.

MEM output for a granted memory token is its effective-address metadata, never
a load-result producer. `load_result_valid_o` remains tied low; the core excludes
all MEM LSU tokens from destination forwarding. Memory response data, error,
cause, tval, registered-status and valid/ready travel through the independent
`lsu_res_*` channel to WB. Memory tokens propagate no FP flag update.

A MEM-only flush leaves older WB response ownership intact. A canceled request
already presented to the bus must drain; an accepted-but-not-transferred MEM
request is canceled through private registered control. A replacement memory
request waits for capacity; independent non-memory/exception tokens may still
advance. Killed responses cannot become replacement results. `lsu_busy_o`
remains visible to fence and drain control even with no live MEM token.

The [MEM guide](../verif/sim/mem/README.md) and
[parent fixture](../verif/sim/mem_pipeline/README.md) cover grants, response
routing, local faults, WB backpressure, order/identity and age-qualified flushes.

### 3.10. WB stage, commitment, and owned CSR state

`src/uquintus/uqu_stage_wb.v` owns one `uqu_csregfile`, native/CSR result
selection, GPR write generation, and acceptance-qualified architectural events.
It shall own no MEM/WB payload/valid registers. With XIF enabled, one local
bit records that commit permission has been sent for the current WB token;
otherwise all state belongs to the CSR unit. The core parent shall own MEM/WB, the GPR file, current privilege,
global arbitration/serialization, redirects, and the one shared PMP block.
The [WB component guide](../verif/sim/wb/README.md) defines the initial bindings.

A pending-memory token sets `lsu_i` and waits for `lsu_res_valid_i`. Successful
load data may feed the architectural GPR write at the response/retirement edge;
a successful store retires at that edge without a destination write. Error
responses report load/store access-fault with the original address and WB PC,
without normal write or retirement. `lsu_res_ready_o` depends on WB ownership
and retirement authorization, independently of response validity/data.

The generic `result_o`/`result_valid_o` channel selects the qualified WB
destination result from the MEM/WB payload, CSR/XIF selection, or the selected
live-or-buffered LSU response. WB-to-DE and WB-to-EX apply their destination
route switches to this common interface; producer-specific forwarding switches
are not needed. Load results require successful retirement of the owning load,
including destination, cancellation and fault checks. With both ordinary WB
routes disabled, live responses may still retire directly into GPRs; consumers
use another enabled source or wait for register-file visibility.

The separate `registered_result_o`/`registered_result_valid_o` view preserves the
previous registered-load qualification for the dedicated late-MAC-C route.
It must never relabel a live external response as registered.

`kind_i[2:0]` selects ordinary result/token (`0`), native CSR (`1`), MRET (`2`),
XIF (`3`), DRET (`4`), or EBREAK (`5`). Disabled XIF/DRET classes are illegal. A live token may wait in
the parent while WB reports its legality. `valid_o && ready_i` shall authorize
either successful retirement or synchronous fault entry. The parent shall
consume that instruction once; a held token shall cause no repeated effects.
An empty slot may fill while the controller withholds commitment. Normal
instructions may retire on consecutive cycles without a local result buffer.
Fence and other serialization requirements shall constrain controller readiness,
not add instruction decoding or independent event arbitration inside WB.

On successful acceptance, native GPR writes, required CSR updates, committed
FP flags, and retirement counting shall belong to that same instruction/edge.
x0 shall never write; actual E-mode destinations x16..x31 shall fault without
aliasing. Unused destination fields shall not fault. A successful CSR returns
its architectural pre-update read value. Ordinary primary destination data may
be advertised through `result_valid_o` while held, but CSR data shall become
forwardable only on successful commitment, since counter read values can change
while waiting. The existing hazard/forwarding block still owns matching and
configured path selection.

The full core shall exclude CSR instructions from both WB candidate forwarding
data and result availability, using the registered WB kind. Their potential
destination shall remain pending until retirement; younger consumers obtain
the committed value from GPR storage after that edge. Existing CSR serialization
already blocks younger admission through the retirement cycle, so this adds no
stall cycle. Standalone WB may still advertise its retirement-time CSR result
to other parents; architectural CSR/GPR writeback remains unchanged. Raw CSR
read data, including live `mip`, shall not enter the core's speculative operand
datapath merely because forwarding readiness is separately blocked.

`result_o` shall carry unmasked candidate forwarding data, independently of
`result_valid_o`. For loads, it shall use `lsu_res_load_data_i`, the LSU's selected
live-or-buffered candidate; architectural writeback uses `lsu_res_data_i` on
successful response retirement. The separate `registered_result_o` uses
`lsu_res_forward_data_i`, the LSU's registered candidate, for the dedicated late
MAC-C route. Readiness, faults and commitment qualify consumption and effects
rather than zeroing either candidate word. Keeping the registered view separate
prevents that dedicated route from selecting an external response.

Existing exceptions take priority over malformed normalized controls and CSR
access failures. The live `exception_valid_o` report and its PC/cause/tval shall
not depend on controller readiness or accepted external trap input. A reported
fault shall update trap state only when acknowledged through
`exception_fire_o`; it shall not retire or update an ordinary GPR/CSR/FP result.
The controller shall redirect from this accepted event without echoing it
through the external trap input. Legal MRET acceptance shall restore CSR state
and retire once; the parent shall sample pre-edge MPP/mepc for mode/PC changes.

External `trap_i` denotes a previously arbitrated precise architectural event,
normally an interrupt at a drained boundary, not a raw pending interrupt. It
suppresses WB acceptance and updates CSR trap state even while the owning WB
token is canceled. The controller shall prioritize older WB faults before
asserting such an external event and provide a valid current privilege even
with no live MEM/WB token. `priv_m_i` shall carry the owning WB instruction's
saved privilege for CSR access/return checks; `event_priv_m_i` shall independently
carry current privilege for external trap/debug entry. WB shall select the
appropriate context only for the CSR unit's event-state updates: synchronous
faults and local EBREAK entry use the owner, external events use the current
context. The CSR unit's own `event_priv_m_i` shall update MPP/DCSR.prv without
feeding access permission checks. There shall be no empty-WB privilege fallback
on the CSR access path. Reset dominates all events. WB's own accepted
fault/MRET shall consume the token and clear/block younger parent slots; it
shall not be fed combinationally back into its own `flush_i`, which would cancel
the acceptance or form a control loop.

With `XIF=1`, WB sends one standard CV-X-IF commit notification independently
of result/controller readiness, then holds the parent slot until a matching
hart/ID result can be accepted. A result may complete on the notification edge, including a combinational
coprocessor response to permission. Result-ready must be independent of all
incoming result fields/validity, including through parent readiness control.
No result queue is needed under the in-order coprocessor profile. Result
acceptance, both enabled paired writes, and retirement share one edge; only the
primary destination is forwardable. A core-internal younger-kill input shares
the standard commit channel with WB notifications, with WB priority and a ready
signal back to the parent. This adds no coprocessor sideband. Owning flush before
permission sends a kill; an offload already allowed to commit must drain and
shall not be flushed. Issue/ID allocation and younger flush tracking remain
parent responsibilities. Malformed/unmatched result packets cannot retire or
write architectural state; they may handshake/discard because readiness cannot
depend on packet fields. Protocol violations require integration-level recovery
and do not create coprocessor execution exceptions.

With `DEBUG=1`, the CSR unit implements debug-only DCSR/DPC and one dscratch0.
WB accepts already-arbitrated debug-entry events, handles serialized DRET and
EBREAK, and reports debug exceptions without changing machine trap state.
The parent owns Debug Mode, drain/step sequencing and debug address redirects.
DCSR.stepie=0, stopcount=1, stoptime=0, mprven=1; unsupported mode/trigger fields
are zero. EBREAK can enter debug under the M/U controls or end debug code when
already in Debug Mode. DRET restores privilege/PC from pre-edge DCSR/DPC and
clears MPRV on return to U. Full-F/atomic configurations still fail elaboration;
Zfinx arithmetic is provided by the EX adapter in Section 3.3.

The [WB parent fixture](../verif/sim/wb_pipeline/README.md) verifies a real
MEM/WB slot, sibling FF/latch GPR storage, privilege transitions, delayed XIF
results, paired writes and debug execution through the normal datapath.
Synthesis checks retain zero/one local WB state bits with XIF disabled/enabled,
respectively, and no boundary payload storage. Full-core arbitration/draining
and initial DE offload tracking are integrated under Section 3.13 and D-301.
RVFI/CSR observations, ELF execution and scoped Spike comparison are implemented
in the verification specification. Core debug and external-DM integration remain
open.


### 3.11. Native decoder and DE ownership

`src/uquintus/uqu_decoder.v` is the combinational native decoder owned by the
DE stage implemented in Section 3.12. It extracts immediate values and register-use/destination
intent, validates encoding/configuration and E-register constraints, and emits
normalized EX, LSU, WB, branch and system controls. Architectural encodings
come from uqu_isa.vh; internal selectors come from uqu_ctrl.vh and are also used
by the relevant EX/WB/ALU consumers. It owns no instruction,
architectural state, operands or handshake. The
[decode guide](../verif/sim/decode/README.md) defines selectors and integration.

DE shall own this decoder, operand selection and branch/target computation,
plus its XIF issue handling. GPR storage shall remain core-owned, read by DE
and written by WB. The core shall also retain IF/DE and DE/EX registers,
instruction identity, shared hazards/forwarding, current privilege/Debug Mode,
and global control. A parent-register fixture is a verification environment,
not a replacement for the production core hierarchy.

Native encoding recognition shall remain distinct from E-register legality:
a recognized native instruction using an unavailable GPR remains a native
exception, not an extension override. Unknown instructions may still be claimed
by XIF through parallel recognition; the decoder shall not own offload acceptance.
Runtime privilege/WFI/rounding checks and branch alignment belong in DE/core;
CSR address/access checks remain at WB. The DE-owned `uqu_decoder_select`
adapter applies the compressed-decode strategy from Section 15.1, supplying
expanded instructions to the main decoder or selecting direct compressed
controls. The parent preserves original bits/length for faults and links.

The decoder supports the base ISA, mandatory Zicsr and system/fence classes,
optional M, Zfinx, Zifencei and debug DRET. Native FPU execution is
implemented through the adapter in Section 3.3. Tests cover legal and reserved fields, immediate layouts,
actual versus ignored register fields, optional configurations and all control
outputs; synthesis shall retain no decoder state.

### 3.12. Decode stage and parent-pipeline integration

`src/uquintus/uqu_stage_de.v` owns the native decoder and compressed-decode
adapter, branch unit, runtime
legality, operand/control selection and optional CV-X-IF issue state. Its
[component guide](../verif/sim/de/README.md) defines concrete ports, normalized
controls, exception priorities, standard offload fields and integration rules.
GPR storage, the shared hazard unit, IF/DE and DE/EX registers, instruction
identity/original bits/length, current privilege, serialization and global
event/redirect arbitration remain core-owned.

Native DE is combinational around the parent-held instruction. A transfer
requires decoder/runtime legality or a contained exception, the agreed
operand readiness/guarantee contract, downstream capacity and `permit_i` from
central control. Early serialization and exception outputs remain visible
while transfer is blocked; they request containment without architectural
updates. Incoming IF exceptions take priority. Illegal instructions report
original bits, ready taken-target misalignment reports its target, and ECALL
reports the originating privilege's cause. EBREAK remains a WB debug/breakpoint
decision. CSR accesses remain serialized with address/access checks at WB.

DE exports used source addresses and current-use/EX-use masks independently
of branch comparison results and live XIF responses. It accepts resolved values
and readiness from the hazard unit. The core shall retain raw source identities,
values, captured-valid bits and operand selectors with DE/EX; a future EX
guarantee does not validate a stale selected DE operand. Store data remains
separate from the ALU's immediate operand. Dynamic Zfinx rounding is checked
against frm without requiring FS state; native FPU execution remains deferred.

`branch_resolve_o` shall identify only the accepted nonfaulting branch/jump
transfer and qualify taken/next-PC information for the central frontend
controller. An untaken branch also resolves once. Prediction/BTB, fetch resume,
redirect/misprediction arbitration and target PMP checking remain outside DE.

Optional XIF implements coupled issue/register channels and local stable
operand capture, including when hazard-unit DE retention is disabled. An
issue response is sampled once; accepted offloads may wait in DE and then
pass through EX/MEM without reissue or waiting for WB results. Parent-reserved
three-bit IDs and the WB commit/kill arbiter retain their existing ownership.
Rejected or defensively invalid accepted transactions shall receive standard
kill notification through core-internal cleanup arbitration before their fault
token transfers. No proprietary coprocessor channel or execution trap is added.
Flush/drain handling must notify outstanding accepted work and retain ID
lifetime association before discarding parent-owned metadata.

IF may identify an extension-expanded compressed instruction through
`xif_force_i`; DE then re-offloads its expanded instruction even when that
encoding resembles a native instruction. The origin flag is only valid with
C-enabled compressed metadata. Frontend expansion/offload logic itself remains
pending. RV32E-aware coprocessor rejection and defensive core kill semantics
are defined by D-281 in the interface specification.

The [native parent fixture](../verif/sim/de_pipeline/README.md) combines real
IF/DE and DE/EX storage, GPRs and hazard logic around DE, with external EX
computation/MEM/WB producer stubs. It verifies guaranteed EX bypass admission,
held EX operands, register-file fallback, store-data selection, one-time
branch resolution, fault identity and flush. It does not replace the production
core controller or implement XIF ID/kill arbitration.

The initial standalone suites pass across twelve native/optional profiles; the
initial two fixture suites pass across ten forwarding/retention/ISA/GPR profiles. Lint and synthesis
checks infer no latches. Generic optimized native DE state is zero; paired XIF
adds 72 bits with two sources or 105 with three, only local protocol/operand
state. Netlist reachability checks confirm no combinational path from standard
issue/register response inputs to standard issue/register outputs. Full-core
integration, RVFI/Spike and frontend/global event sequencing remain follow-ups.

The compressed-strategy regression adds six DE suites across all three
strategies with I, E+Zfinx and two-/three-source XIF, C-disabled selector cases
and a direct-decoder inactive-placement alias. Exhaustive selected-control and
leaf decoder checks cover all halfwords, and a parent fixture suite verifies
held compressed calls, ALU controls and original fault identity. The fixture
instantiates real IF-mode expansion before IF/DE or real DE expansion/direct
decoding after it, consuming raw compressed inputs in all modes. A mixed-length
stream scoreboard checks both parent registers under backpressure and permission
stalls, with original bits/length, PC wraparound and call links preserved. All native
strategies remain combinational; synthesis confirms that unselected compressed
units are removed and invalid selector encodings fail elaboration.

### 3.13. Native core integration

`src/uquintus/uqu_core.v` connects the actual five stage modules and owns all
four boundary registers, the GPR file, shared hazard logic, one dual-port PMP
checker, the pipeline controller, current privilege and architectural resume PC.
WB retains ownership of CSR storage; MEM retains ownership of the LSU. The
[core guide](../verif/sim/core/README.md) defines exact connections and runnable
program regressions.

Parent boundary registers shall obey controller enables and replacement
validity. Payload storage shall remain unreset. Original instruction bits, PC,
length and token privilege shall remain associated through retirement/trap.
EX shall retain an operand obtained while held so a disappearing WB bypass
cannot corrupt a consumer admitted under an availability guarantee. LSU
addresses and uncommitted CSR placeholders shall not become register producer
values; loads become forwardable after successful response registration.

The core shall connect WB's live non-faulting proof to younger MEM request
permission. WB's own accepted exception/MRET shall redirect and clear the
boundary without feeding back into its own local flush. Current privilege
shall change on accepted machine entry or MRET; MEM shall apply MPRV/MPP
before its shared-PMP query while IF uses current execution privilege.

The integration supports native RV32I+Zicsr/M/U, implemented E/M/C/PMP/Zifencei
and microarchitecture options, and initial standard-channel XIF issue/ID/kill
tracking under D-301. Native Zfinx is integrated under D-304. Enabling F, A,
debug or hardening still fails core elaboration until its implementation exists. Disabled standard
XIF declarations remain inactive. Compressed offload, shared-LSU custom access
and coprocessor execution traps remain deferred. No proprietary coprocessor
signals or synthesizable trace outputs are introduced by this integration.

Initial retirement-program tests use a Python instruction interpreter and
independent variable-latency instruction/data agents. The
[native RVFI testbed](../verif/common/README.md) now supplies architectural
observations, per-CSR state channels and SV JSONL tracing. Native ELF/riscv-tests
Spike comparison includes scoped trap, interrupt and counter/MIP support under
verification D-297 through D-300. XIF uses a separate behavioral oracle and
companion trace; Spike custom comparison remains unsupported. Formal core
binding/proofs are deferred pending toolchain selection.

## 4. Configurable operand forwarding

**Status:** Agreed

Operand forwarding shall be supported as an optional microarchitecture feature
selected through the RTL parameter `MUA_FORWARDING` at elaboration/synthesis
time. It shall default to `1` (enabled); `0` shall select stall-only handling
of data dependencies.

With forwarding enabled, dependent instructions may use available results
before register writeback. Hazard detection shall still stall instructions when
a required result is not yet available or cannot be forwarded.

With forwarding disabled, data dependencies shall be resolved by stalling until
the required operands can be read correctly from the register file. Both
settings shall preserve the behavior required by the configured ISA.

Same-cycle WB-to-DE dependencies shall be handled in the pipeline forwarding
and hazard logic, outside the register-file storage module. With forwarding
enabled, an available WB result may supply a matching DE source before the
register-file write takes effect. With forwarding disabled, DE shall stall
until the required value can be read correctly from storage. This shall cover
native instruction operands, including all three Zfinx FMA sources, decode-stage
branch/jump operands, and all configured XIF sources. Both write destinations of a paired XIF result shall
participate in hazard tracking when dual writeback is enabled, but only its
primary destination shall be forwardable under the XIF rule below; `x0`
shall always supply zero.

Forwarding shall use valid, available producer results. If multiple older
instructions target a source register, the youngest preceding writer shall
determine the operand; an unavailable newer value shall not be replaced by an
older available value. Both register-file backends shall rely on this common
policy and shall not add an independent write-through bypass.

Two additional elaboration-time parameters shall independently control early
forwarding into DE:

| Parameter | Enabled behavior |
| --- | --- |
| `MUA_FORWARD_EX_TO_DE` | Forward an available result from the instruction currently in EX into a dependent DE operand in the same cycle, including the combinational EX-result path. |
| `MUA_FORWARD_MEM_TO_DE` | Forward an available result from the instruction currently in MEM into a dependent DE operand. |

Both parameters shall accept `0` or `1`. `MUA_FORWARDING` shall remain the
master switch: with it disabled, both paths shall be inactive regardless of
their individual settings. Every hardware YAML configuration shall explicitly
set the two parameters, including when inactive. Both shall default to `1`.
All four combinations of the individual path controls shall be supported.
Disabled paths shall be excluded at elaboration or eliminated by synthesis.

With the master switch enabled, DE shall use an enabled EX-to-DE path when
the youngest older writer is in EX and its result is available. Otherwise,
an operand needed in DE shall wait for that same writer to reach an enabled
forwarding source with an available result. If EX-to-DE is disabled, the
consumer may obtain the value when the writer reaches MEM, provided MEM-to-DE
is enabled. If that path is also disabled or the result is unavailable there,
DE shall stall until the writer reaches WB and enabled WB-to-DE forwarding
can supply the value, or until the value can be read correctly from storage.
An enabled path shall never bypass the youngest-writer availability rule by
selecting a stale value from a different, older writer in another stage.

This policy shall cover operands consumed by DE branch comparison, `JALR`
target calculation, and configured XIF source delivery, and shall govern any
other operand forwarding into DE. Merely enabling a path shall not make an
unfinished or faulting result available; in particular, a load's computed
address shall not be forwarded as its loaded data. These selectors shall not
move branch resolution out of DE or require a fixed dependency-stall count
when execution or memory has variable latency. Older stages shall continue
to drain under the existing local backpressure rules.

The independent boolean parameter `MUA_FORWARD_MEM_TO_EX` shall control
forwarding from the instruction currently in MEM to dependent operands
consumed in EX. It shall default to `1` and shall be inactive when the
`MUA_FORWARDING` master switch is zero, regardless of its individual setting.
Every hardware YAML configuration shall explicitly set it, including when
inactive. A disabled path shall be excluded at elaboration or eliminated by
synthesis. Its setting shall be independent of both DE-path controls.

With MEM-to-EX enabled and the required producer result available, adjacent
dependent native ALU instructions shall be able to use that path without an
additional data-dependency stall, even with EX-to-DE disabled. The same
MEM-to-EX operand-selection policy shall apply to native load/store address
calculation in EX. Hazard logic shall distinguish operands needed in DE from
those needed in EX: disabling an early DE path shall not by itself force an
EX consumer to stall when an enabled path can supply the correct value in
time. Other pipeline stalls and result-availability constraints shall still
apply.

With MEM-to-EX disabled, the consumer shall obtain the required value through
another enabled path in time for its use, or stall until it can do so. The
youngest-writer rule and result-validity checks above shall also apply to this
path. An unfinished load shall not supply its effective address as a data
result, and a faulting producer shall not supply a usable result.

The independent boolean parameter `MUA_FORWARD_WB_TO_EX` shall control
forwarding of an available destination-register result from the instruction
currently in WB to dependent operands consumed in EX. It shall default to `1`
and shall be inactive when `MUA_FORWARDING = 0`, regardless of its individual
setting. Every hardware YAML configuration shall explicitly set it, including
when inactive. A disabled path shall be excluded at elaboration or eliminated
by synthesis. Its setting shall be independent of MEM-to-EX and all DE-path
controls; it shall not disable the independent WB-to-DE path.

`MUA_FORWARD_WB_TO_DE` shall independently control WB results supplying DE.
It defaults to `1`, requires `MUA_FORWARDING=1`, and shall be explicit in every
hardware YAML. Both WB route switches apply to the same qualified result,
regardless of its producer or whether LSU response storage is present.

WB-to-EX shall use the correct available destination value and preserve the
youngest-writer and result-validity rules above. Hazard checks shall include
both destinations of a paired XIF write when enabled, with forwarding limited
to its primary destination under the rule below. An unavailable younger matching writer
shall prevent use of an older matching WB result. With this path disabled,
hazard logic shall use another enabled route that supplies the correct value
in time or stall the consumer until it can do so. Disabling an earlier DE
path shall not by itself require a dependency stall when WB-to-EX can supply
the correct value at EX use.

For example, with forwarding enabled, MEM-to-DE disabled, and no unrelated
stalls, the sequence `add x3, x1, x2; addi x6, x0, 1; sub x4, x3, x5` shall
be able to supply `x3` from the first instruction in WB to the third instruction
in EX through WB-to-EX. The intervening instruction in MEM does not produce
`x3`. The consumer's earlier DE register-file read may still contain the old
value, which shall not be used for the EX computation.

A matching, valid result for the live XIF instruction in WB shall be eligible
for forwarding before the register-file write, once that instruction has
received commit permission and the existing validity/fault checks permit use.
WB-to-DE shall require `MUA_FORWARDING && MUA_FORWARD_WB_TO_DE`; WB-to-EX
shall require `MUA_FORWARDING && MUA_FORWARD_WB_TO_EX`. Forwarding shall select the result belonging
to the WB instruction's identifier and its declared, enabled destination.
It shall not require waiting for register-file write visibility or adding an
extra result-register cycle solely for this bypass.

For a single-destination XIF result, the forwardable value shall be its 32-bit
`rd` result. For a paired result, only the primary destination, the even
register `rd` receiving result bits `[31:0]`, shall be forwardable. The second
destination, `rd + 1` receiving result bits `[63:32]`, shall have no operand
bypass. A consumer of that second destination shall wait until the correct
value can be read from register-file storage and captured under the existing
operand-readiness rules. Its pending write shall still participate in
youngest-writer checks, preventing use of an older matching result or stale
register-file data while that value is pending. The existing ignored-write
rules for `x0` and the `x0`/`x1` pair shall remain applicable.

Native integer stores shall resolve their store-data operand in EX through
the same configured forwarding and hazard policy as other EX operands.
Store data shall be selected independently of the address ALU's immediate
operand: `rs1` supplies the address base, while the used `rs2` supplies the
value to store. Enabled MEM-to-EX and WB-to-EX paths shall cover store data,
and a value already obtained correctly in DE may also be carried into EX.
If the required store data is unavailable, the store shall wait rather than
advance to MEM with an unresolved register dependency.

Before an EX-to-MEM transfer, both the effective address and correct store
data shall be ready and retained with the store. MEM shall use this retained
value for the existing byte-lane and bus-request handling; it shall not wait
for a late register producer or require a separate store-data forwarding path
into MEM. This shall preserve the existing request-permission, precise-fault,
and stable OBI payload rules. With forwarding disabled, ordinary dependency
stalls shall supply the same correct value through register-file reads.

A native load becomes eligible for generic WB forwarding when its successful
selected/sign-extended response is available, whether live or buffered. WB
ownership, validity, the pending primary destination and successful retirement
authorize it; x0, stores, canceled responses and faults cannot supply load data.
The youngest older matching writer still wins, even if a different older writer
has a ready response. The dedicated late MAC-C route retains its
registered-primary-result contract; a C value already captured through a ready
DE operand remains valid. Disabled WB routes must remove the corresponding
result-data path, rather than only deasserting readiness.

With a WB route enabled, the corresponding consumer may consume a successful
load response during response cycle R. Without a usable forwarding path, its
GPR write becomes visible in cycle R+1. No fixed load-use stall count follows:
grants, response latency, pipeline capacity and the consumer's use point determine
the schedule. Architectural load commitment is independent of operand forwarding
and remains available with `MUA_FORWARDING=0`.
`MUA_LSU_RESPONSE_BUFFER` independently controls fallback response storage as
specified in Section 3.8. Both settings support a live response reaching WB;
the default-zero setting omits the buffer and requires immediate consumption
or cancellation. Selecting one retains fallback capacity without a mandatory
response cycle. Generic WB forwarding does not itself select storage.

Once a consumer has captured operands for execution or consumed them in a
completed computation, backpressure shall preserve the required operands or
completed result. A producer retiring or moving out of an enabled forwarding
stage shall not make that executing consumer lose its value or fall back to
a stale operand. Each operand shall be resolved using the existing
youngest-writer and availability checks; a captured stale value shall not be
treated as ready merely because it is retained. Waiting DE instructions shall
instead use the selectable continuous-resolution or retention policy in
Section 4.2; continuous resolution may temporarily withdraw source readiness
and stall until a correct value becomes available again.

Stalling instruction movement shall not suppress operand capture needed to
preserve an available value while older instructions drain. Such capture
shall preserve the held instruction's identity and shall not issue it again,
repeat a completed operation, or cause an architectural update. An
implementation may retain a completed result instead of duplicating operand
storage when that result is sufficient for subsequent progress. Reset or a
flush of the owning instruction shall invalidate the associated retained
operand/result validity under the existing priority rules. The rule shall
apply to native operands and preserve the already agreed XIF stable-operand
and one-time-issue contracts.

Normal native DE-to-EX admission requires each actually used EX operand to be
correctly captured or guaranteed through an enabled path on EX entry. An
available EX producer advancing to MEM can satisfy this through MEM-to-EX,
allowing adjacent ALU operations without EX-to-DE forwarding. Guarantees
require actual producer movement and qualified results; an outstanding load
with unknown response latency never provides a next-cycle guarantee.

The live WB-to-EX load option adds an explicit, separate permission to wait in
EX for an older load's primary destination. `de_rs_ex_deferred_o` describes this
permission; it is not current readiness or an EX-entry guarantee. A native EX
consumer may enter the available EX slot with that source uncaptured, then hold
until the matching successful WB response arrives. A load already in WB may
provide this deferred permission only while it is not advancing: a consumer
still in DE cannot enter EX after the response owner has departed without
capturing the value. Older stages and accepted memory transactions continue progressing. EX must not issue its functional unit
or advance until all used operands are ready, and a response resolved while EX
is held is captured in the existing parent-owned operand register. Faulting
older loads flush the consumer instead of making stale data usable.

DE-consumed operands, including branch/JALR, register CSR and XIF operands,
continue requiring current readiness. The explicit deferred permission does not
apply to the special late MAC-C source or to an unavailable XIF result. Faulting
instructions retain the separate exception-progress rules. EX capacity and
central control/serialization qualify all admissions.

Detailed placement/routing of retained load results and physical operand/result
storage remain implementation details. Floating-point and custom memory operand
profiles shall retain their separately specified or open integration requirements.

### 4.1. Core-to-DE operand availability contract

**Status:** Implemented by DE and the core-owned hazard unit

DE shall expose its source-register addresses and use information to the
core-owned hazard/forwarding logic. The core shall resolve the youngest older
writer and supply operand values and availability through the following DE
inputs; DE shall not independently match individual EX/MEM/WB producers.

| Port | Meaning |
| --- | --- |
| `rs0_i[31:0]`, `rs1_i[31:0]`, `rs2_i[31:0]` | Resolved values for the first, second and third source slots. A value is usable in DE only when its corresponding `rs_ready_i` bit is set. |
| `rs_ready_i[2:0]` | Bit n indicates that source slot n contains the correct value now, from storage, an enabled forwarding path, or a correctly retained operand. |
| `rs_ex_guaranteed_i[2:0]` | Bit n indicates that the correct value for source slot n is guaranteed through an enabled EX bypass when this instruction enters EX. This does not validate the current `rsN_i` value. |
| `rs_ex_deferred_i[2:0]` | Bit n permits an EX-consumed source to wait in EX for an older load under the live WB-to-EX option. It promises neither current readiness nor a next-cycle result. |

Slot numbers are zero-based interface positions: native architectural rs1,
rs2 and rs3 use slots 0, 1 and 2 respectively. The third slot shall retain the
instruction-specific selection already defined for Zfinx and XIF sources.

For each actually used source, DE shall apply its operand-use point:

- A source consumed in DE, including branch comparison, JALR target calculation
  or XIF source delivery, shall require its `rs_ready_i` bit. An EX guarantee
  alone shall not permit that DE action.
- A native source consumed in EX, including integer store data, shall require
  its `rs_ready_i`, `rs_ex_guaranteed_i`, or explicit `rs_ex_deferred_i` permission
  before DE-to-EX transfer. Deferred operands block execution until actually
  ready. Unused sources shall not block transfer.

The masks express operand availability only. EX capacity, serialization and
central event arbitration shall still qualify transfer and any redirect or
offload action. Faulting instructions shall retain their existing exception
progress rules without waiting for ordinary computation operands.

For example, consider these adjacent instructions:

```asm
add x3, x1, x2
sub x4, x3, x5
```

With `MUA_FORWARDING = 1`, `MUA_FORWARD_EX_TO_DE = 0` and
`MUA_FORWARD_MEM_TO_EX = 1`, the following transfer shall be possible without
an additional dependency stall, provided the other operands and stages are
ready:

| Cycle | Producer `add` | Consumer `sub` |
| --- | --- | --- |
| T | In EX with a successful result available; able to advance to MEM. | In DE; source slot 0 may have `rs_ready_i[0] = 0` and `rs_ex_guaranteed_i[0] = 1`. |
| T+1 | In MEM with its result retained. | In EX; obtain x3 through MEM-to-EX forwarding. |

The core shall assert a guarantee only when actual producer movement, valid
results and enabled paths establish it for the accepted DE-to-EX transfer.
An unfinished load or offload with an unavailable result shall not establish
such a guarantee. The masks shall be re-evaluated while DE is held.

When transfer relies on a guarantee without current readiness, the parent
shall preserve the source identity and operand-validity/bypass information
with the DE/EX instruction so EX cannot consume the stale DE value. Subsequent
backpressure shall preserve the correct operand or completed result under the
existing retention rules. A guarantee shall not mark stale operand storage as
valid. DE operand retention, when selected, shall be owned by the core's
hazard unit as defined in Section 4.2. Execution/result retention shall remain
with its existing owning pipeline registers or functional unit.

### 4.2. Core-owned hazard unit and selectable DE operand retention

**Status:** Component and core/stage integration implemented

The core shall instantiate `uqu_hazard` to centralize source dependency checks,
youngest-writer selection and configured forwarding for both DE and EX. It
shall implement the DE availability contract in Section 4.1 and resolve EX
source values/readiness through the enabled MEM-to-EX and WB-to-EX paths.
It shall consume source addresses/use information, GPR read values, captured
operand values/validity and producer destination, availability and movement
information from the core-owned pipeline slots. Both destinations of paired
XIF results shall participate in hazards, with only the primary destination
forwardable under the existing XIF policy. No separate scoreboard table is
required by this organization.

#### 4.2.1. Consumer stages and control boundaries

One hazard-unit instance shall serve the following stage responsibilities:

| Stage | Hazard/forwarding responsibility |
| --- | --- |
| DE | Resolve used GPR sources from storage and enabled EX/MEM/WB forwarding, optionally retain resolved values, and provide current-readiness, EX-guarantee and explicit load-deferred masks. DE-consumed branch/JALR/XIF sources shall require current readiness. |
| EX | Resolve used execution sources from correctly captured operands or enabled MEM/WB forwarding; supply operand values and readiness for first execution acceptance. Cover ALU, MUL/DIV and FPU sources, including a configured third source, and integer store data independently of the address ALU's immediate operand. |
| MEM | Supply producer metadata/results to the hazard unit. No late register-operand forwarding into MEM shall be introduced; the effective address and store data shall already be resolved and retained before EX-to-MEM transfer. |
| WB | Supply pending destination, forwardable result and writeback information. Retirement, GPR/CSR updates and commit/result protocol handling shall remain WB/core responsibilities. |

Producer selection shall be relative to the consumer's age. A DE source shall
consider older writers in EX, MEM and WB, in that order of youngest precedence.
An EX source shall consider older writers in MEM and WB, with MEM taking
precedence. The EX instruction shall not forward from itself or depend on a
younger DE instruction. For any unresolved source, an unavailable youngest
matching writer shall block use of an older matching result or stale storage
value. Unused sources shall not block execution, and x0 shall always supply
zero without a producer dependency.

Pipeline-slot validity and destination intent shall be distinct from result
availability and forwarding eligibility. An outstanding load shall remain a
pending writer without making its effective address forwardable as load data.
Faulting or discarded instructions shall not supply usable values; an older
fault shall follow containment/flush sequencing rather than let a dependent
consumer fall back to stale data. CSR and XIF results shall retain their
existing commitment and result-validity qualifications, including the paired
XIF secondary-destination forwarding restriction.

The parent shall carry the EX consumer's source identities/use information
and captured operand validity with DE/EX. If admission relied on an EX
guarantee, the hazard unit shall resolve that source through the promised
enabled path before execution consumes it. Correctly captured operands may
be used directly. If an operand is unavailable, execution shall not accept
stale data. An explicitly deferred load source may wait in EX under the optional
live WB-to-EX policy, preserving source identity and allowing older memory work
to finish. This permission never turns an unavailable source into ready data.

Core integration shall use captured EX operand words directly from the
parent-owned operand registers, independently of slot/reset and producer
readiness qualification. These unqualified candidate words shall authorize no
execution without the existing slot, operand-readiness and fault checks.
When the forwarding configuration cannot supply an EX-entry guarantee, every
used operand must be captured at DE transfer, unless live-load EX waiting is
enabled. The core retains EX bypass muxes when forwarding is enabled and either
`(!MUA_FORWARD_EX_TO_DE && MUA_FORWARD_MEM_TO_EX)`,
`(!MUA_FORWARD_MEM_TO_DE && (MUA_FORWARD_MEM_TO_EX || MUA_FORWARD_WB_TO_EX))`, or
`MUA_FORWARD_WB_TO_EX` holds. Otherwise it omits
the late EX muxes. A resolved source is captured if EX is held; no extra operand
register bank or disabled-route override is introduced.

The hazard unit shall supply source values, bypass selections as needed,
per-source readiness and dependency-blocking information. The core shall
connect these to stage operand inputs and the existing EX
`operands_ready_i` qualification. ALU operand selection between register,
immediate, PC and zero shall retain its decoded meaning; forwarding a source
shall not overwrite an immediate or PC operand. Local execution tracking shall
ensure that a held instruction does not issue its functional-unit request again
after its operands have been accepted.

Each stage shall retain ownership of its valid/ready handshake, functional-unit
busy state and local progress. A dependency wait shall hold the consumer and
apply backpressure to its predecessors while permitting older instructions
and accepted-response handling to progress. LSU bus waits and downstream
capacity shall not become additional hazard-unit state machines. The central
controller shall retain serialization sequencing, trap/interrupt/debug drains,
redirect arbitration and flush generation; the hazard unit shall consume the
resulting affected-slot invalidation and movement information. Exact wiring
shall avoid combinational cycles between dependency decisions and transfer
qualification.

#### 4.2.2. Selectable DE operand retention

The elaboration-time boolean `MUA_DE_OPERAND_RETENTION` shall select two
implementations behind the same resolved-value and readiness-mask interface:

| Setting | DE source handling |
| --- | --- |
| `0` (default) | Continuously reevaluate storage and enabled forwarding sources each cycle. Allocate no additional DE operand-retention data or validity registers. If a correct value is temporarily unavailable, withdraw readiness and stall the consumer as required by its operand-use point. |
| `1` | Retain each correctly resolved, used DE source in `uqu_hazard`, with per-source validity associated with the current IF/DE instruction. Once retained, keep that value available while the instruction waits. |

For example, a branch `beq x3, x4, target` may wait for a load producing x4
while x3 is available through WB-to-DE forwarding. In continuous mode, once
the x3 producer retires, its value can be read from the GPR file; no extra
capture is needed for correctness. In retention mode, the hazard unit may
capture x3 before WB drains and continue supplying that retained value.

Retention may also bridge an availability gap: with EX-to-DE enabled and
MEM-to-DE disabled, a source can be forwardable in EX, unavailable while its
producer occupies MEM, and available again in WB. Continuous mode shall wait
if the consumer needs that source during the gap; retention mode may avoid
that wait by keeping the previously obtained value. Neither mode may use a
stale value or bypass a younger matching writer.

In retention mode, source capture shall remain possible while DE is stalled.
Current values shall also be usable without an extra capture cycle. A mere
EX-bypass guarantee shall not validate or capture an unavailable current
value. Retained validity shall be cleared on reset and invalidated when the
owning instruction is flushed, transferred out or replaced; a replacement
instruction shall not inherit the previous instruction's retained operands.
Operand data shall not require reset. A third retention slot shall be omitted
when neither enabled Zfinx nor three-source XIF requires it.

The policy shall be independent of the forwarding master/path parameters;
retention shall never enable a disabled forwarding route. Retention stores a
ready DE value without requiring all other operands to be ready. It shall not
turn an EX-bypass guarantee into a captured operand or force an extra admission
cycle. Therefore the EX capture/bypass specialization above shall apply equally
to both retention policies. Both policies shall
preserve the same architectural behavior and Section 4.1 contract, while
allowing different stall counts and implementation cost. The core shall retain
ownership of the IF/DE and DE/EX boundary registers and global event control;
the hazard unit's optional retention registers are local state associated with
the IF/DE instruction, not a second instruction queue.

This option shall not remove ordinary DE/EX operand storage, retention required
by executing units, or stable-payload requirements of CV-X-IF handshakes. Any
protocol-required XIF holding state shall be implemented even in continuous
mode. Consumer/lifecycle ports are defined in Section 4.2.4; producer bindings
are documented in the [hazard guide](../verif/sim/hazard/README.md).
XIF holding-state placement remains an integration follow-up.
Verification shall exercise both policies, producer movement through disabled
paths, stalled consumers, flush/replacement, youngest-writer conflicts and
the unchanged EX-bypass guarantees. It shall also cover simultaneous DE/EX
consumers, EX MEM-versus-WB priority, unavailable younger matching writers,
store-data forwarding, configured third sources, and preservation of operands
or results while EX is held. The retention parameter shall affect only DE's
optional source storage; EX forwarding and execution-retention obligations
shall apply in both modes.

#### 4.2.3. Normalized producer descriptors

The core shall supply one normalized producer descriptor for each occupied
EX, MEM and WB slot. Descriptors shall use flattened plain-Verilog inputs;
the hazard unit shall not decode native instruction classes or interpret
LSU, CSR or XIF completion protocols to determine whether a result is usable.
The core shall assemble descriptors from parent-owned pipeline metadata and
the owning stage's qualified completion/result outputs.

Each descriptor shall contain the following independent information:

| Field | Width | Meaning |
| --- | --- | --- |
| Slot valid | 1 | The corresponding pipeline slot holds a live instruction. This is occupancy, not a stage's completed-output-valid indication. |
| Pending destinations | 2 | Per-destination potential write intent while the instruction is pending, independent of its eventual writeback pulse or result availability. Native single-destination operations use only destination 0. |
| Destination 0/1 addresses | 5 each | Architectural GPR addresses whose pending writes participate in matching. The parent normalizes optional paired XIF writes into these two destinations. |
| Result available | 1 | The primary destination's actual architectural result is available now, rather than an intermediate execution value. |
| Result forwardable | 1 | Instruction-specific success, permission and commitment conditions permit forwarding the primary result. Forwarding still requires availability and an enabled route. |
| Result data | 32 | Unmasked candidate value; architectural and usable only when both result qualifications hold. |
| Load identity | 1 | Native load producer, supplied independently as `ex_load_i`, `mem_load_i`, or `wb_load_i`; permits optional EX waiting without implying result availability. |
| Stage advance | 1 | The instruction actually transfers out of its current slot on this edge. EX/MEM advances move the producer to the next stage; WB advances remove the instruction. |

An invalid slot shall not participate in matching. Pending destination enables
shall exclude ignored writes, including x0 and the ignored XIF x0/x1 pair
under the existing paired-result policy. Destination 1 shall remain
non-forwardable; when unused its pending enable shall be zero. Supplying both
addresses explicitly keeps paired-destination normalization in the core and
avoids instruction-specific destination derivation in the hazard unit.

For a pending matching writer, lack of availability, instruction-specific
forwardability or an enabled route shall block an unresolved consumer; it
shall not make the writer disappear from youngest-writer selection. In
particular, pending destination intent shall not be derived solely from the
WB register-file write pulse or any stage's completed-output-valid signal.
Fault containment and affected-slot invalidation shall retain their existing
priority and shall prevent stale fallback while a dependent instruction
remains live.

For example, an outstanding `lw x3, 0(x1)` in MEM shall report a valid slot
and pending primary destination x3, but no available/forwardable load result.
Its effective address shall not qualify as result data. When a successful
response becomes available, the ordinary `wb_result_i` candidate and its
available/forwardable qualifiers advertise the selected and extended load value,
including in its live response cycle. The separate
`wb_registered_result_i`/`wb_registered_result_available_i`/
`wb_registered_result_forwardable_i` view preserves the late-MAC-C contract. The `ex_load_i`, `mem_load_i`, and `wb_load_i`
producer identity flags permit explicit load-deferred admission without
misclassifying an address as result data. A failed response supplies no usable
result on either view. Similarly, the core shall
withhold CSR and XIF result qualifications until their documented WB
conditions hold.

Stage-advance information shall describe actual movement rather than raw
downstream readiness. Together with available/forwardable results and the
configured routes, it shall support the EX-entry guarantees in Section 4.1.
No additional producer table or result storage is implied by the descriptors;
the pipeline slots remain their source of identity and age. Producer inputs
use stage-prefixed `pending_i`, `rd0_i`, `rd1_i`, `result_available_i`,
`result_forwardable_i`, `result_i` and `advance_i`, with `ex_valid_i`,
`mem_valid_i` and `wb_valid_i` identifying occupancy. The EX validity input is
shared between the producer and consumer roles. The
[hazard guide](../verif/sim/hazard/README.md) defines exact names and behavior;
consumer and lifecycle bindings are defined in Section 4.2.4.

#### 4.2.4. Consumer ports, readiness and retained-operand lifecycle

The hazard unit shall use three explicitly named source slots for each DE
and EX consumer, with zero-based slot numbering as in Section 4.1. Consumer
inputs shall use the following flattened plain-Verilog bindings:

| Input port(s) | Width each | Meaning |
| --- | --- | --- |
| `clk_i`, `rst_ni` | 1 | Core clock and synchronous active-low reset for optional retention validity. Retained data shall not require reset. |
| `de_valid_i` | 1 | The current IF/DE instruction is valid. |
| `de_clear_i` | 1 | Invalidate retention associated with the current DE instruction at the active edge. The core asserts this for transfer out, flush or replacement of that instruction. |
| `de_rs0_addr_i`, `de_rs1_addr_i`, `de_rs2_addr_i` | 5 | Architectural addresses of the DE source slots. |
| `de_rs0_i`, `de_rs1_i`, `de_rs2_i` | 32 | GPR read values for those slots, before hazard-unit forwarding/optional retention selection. |
| `de_rs_used_i` | 3 | Bit n identifies a source actually used by the DE instruction. |
| `de_rs_need_now_i` | 3 | Subset of the used-source mask identifying sources consumed in DE; other used native sources may rely on an EX guarantee or explicit load-deferred permission. |
| `ex_valid_i` | 1 | The DE/EX instruction is valid; it is also the instruction described by the EX producer descriptor. |
| `ex_rs0_addr_i`, `ex_rs1_addr_i`, `ex_rs2_addr_i` | 5 | Architectural addresses retained with the EX consumer. |
| `ex_rs0_i`, `ex_rs1_i`, `ex_rs2_i` | 32 | Source values carried with DE/EX. A value is already resolved only when its captured-valid bit is set. |
| `ex_rs_used_i` | 3 | Bit n identifies a source actually used by the EX instruction. |
| `ex_rs_captured_i` | 3 | Bit n identifies a correctly captured EX source value; an earlier EX guarantee alone shall not set it. |

The source values and per-source availability outputs shall be:

| Output port(s) | Width each | Meaning |
| --- | --- | --- |
| `de_rs0_o`, `de_rs1_o`, `de_rs2_o` | 32 | Resolved DE source values, connected to the corresponding DE operand inputs in Section 4.1. |
| `de_rs_ready_o` | 3 | Current readiness, connected to DE's `rs_ready_i`. |
| `de_rs_ex_guaranteed_o` | 3 | EX-entry guarantees, connected to DE's `rs_ex_guaranteed_i`. |
| `de_rs_ex_deferred_o` | 3 | Explicit permission to wait in EX for a matching older load, connected to DE's `rs_ex_deferred_i`; never asserts current readiness. |
| `ex_rs0_o`, `ex_rs1_o`, `ex_rs2_o` | 32 | Resolved EX source values for execution and store-data operand selection. |
| `ex_rs_ready_o` | 3 | Current readiness for EX consumption. |

DE source addresses/use masks and its next-PC candidate shall describe the parent-owned instruction independently of live reset, slot-valid, flush, permission and downstream-ready controls. Instruction-local legality/fetch faults and stored XIF lifecycle state may still affect those candidates. The hazard unit shall qualify slot occupancy and retention capture separately; unqualified candidate values shall authorize no execution, redirect or offload. Branch resolution, stage transfer and all architectural effects shall retain their existing valid/readiness/fault qualifications. This separation shall keep late WB fault/flush decisions out of candidate-address and next-PC arithmetic.

Readiness shall be per source so branches, XIF source delivery and execution
can apply their own actual use requirements. For DE, every used source marked
need-now shall require current readiness; every other used native source shall
require current readiness or an EX guarantee. EX shall require current
readiness for each source it is about to consume. Unused slots shall not
block progress. Source data without corresponding readiness shall not be
consumed as valid data.

There shall be no general `stall_o` output that controls pipeline movement.
DE and EX shall combine operand availability with local execution conditions;
the core shall qualify transfers with downstream capacity and global control.
Dependency blocking shall therefore remain distinguishable from a stage's
other reasons for waiting. Per-source masks shall not be collapsed into a
single readiness bit before consumers have applied their source-use rules.

When DE retention is enabled, reset shall clear retained validity. Otherwise,
`de_clear_i` or an invalid DE slot shall invalidate the retained operands at
the active edge, taking priority over source capture. Only a valid, uncleared
held instruction may capture newly available used sources; an already retained
correct value shall remain unchanged. When the old instruction transfers and
a replacement arrives on the same edge, clear shall prevent the replacement
from inheriting any old operand validity. The new instruction shall still be
able to use live resolved values without waiting for a capture cycle.

`de_clear_i` shall be a retention-state update condition, not a combinational
operand-output disable. In particular, asserting it for a successful transfer
shall not suppress the current instruction's values or readiness before the
edge. The controller shall separately prevent actions by flushed instructions
and qualify live-slot validity. This separation shall avoid a feedback loop
between readiness, transfer and clearing retained state.

The hazard unit shall contain no additional EX source-retention bank. Existing
parent-owned pipeline storage and functional-unit acceptance/result state shall
preserve EX operands or completed results as required by Section 4.2.1. With
DE retention disabled, retention-specific capture/clear logic and state shall
be omitted; forwarding/readiness behavior and all protocol-required XIF
holding obligations shall remain in force.

#### 4.2.5. Standalone implementation and verification

`src/uquintus/uqu_hazard.v` implements these contracts in plain Verilog with
the shared component runner and `config/sim/hazard.yml`. Its
[component guide](../verif/sim/hazard/README.md) defines source-slot behavior,
normalized producer ports, retention lifecycle and regression commands.
Unavailable source data is not consumable and need not be zero. Candidate
selection follows the youngest matching producer and configured route,
independently of its result availability/forwardability; these qualifiers affect
readiness and guarantees only. An unavailable younger writer still blocks all
older values. Used x0 is ready with value zero, and RV32E-invalid source
addresses remain unavailable without aliasing. Unused/disabled outputs remain
tied off in this implementation. The core remains responsible for converting
illegal-register cases and native faults into their appropriate exception/control paths.

EX guarantees are emitted only when a used source is not currently ready and
is not needed in DE. An EX producer must advance to MEM with a qualified result
and MEM-to-EX enabled. A MEM producer may stay in MEM with MEM-to-EX enabled,
or advance to WB with WB-to-EX enabled. WB supplies current operands only through enabled WB-to-DE forwarding;
it does not add a next-cycle guarantee when that route is disabled.
`wb_advance_i` prevents load-deferred admission after the producer leaves WB. No guarantee
establishes current operand validity or replaces downstream capacity checks.
`de_rs_ex_deferred_o` separately permits waiting in EX for a matching primary
load when its live WB-to-EX route is enabled. It excludes DE-needed operands
and late MAC C, preserves youngest-writer priority and asserts no readiness.

The component regression supports sweeps over all 32 combinations of the five
independent forwarding-path controls in both retention modes, plus the master
disabled and RV32E/Zfinx/two-/three-source paired-XIF profiles. The historical
four-path, forty-profile sweep passed 160 directed, guarantee, lifecycle and
randomized suites before the independent WB-to-DE selector was introduced;
that result does not qualify the expanded configuration space. The independent
model evaluates ordered producer transactions and predicted movement; tests
include both sides of retention clock edges and the promised
producer-to-EX-consumer transitions.

Yosys optimization retains no storage in continuous mode, 66 bits with two
retained sources or 99 bits with three. No latches are inferred. These counts
measure generic optimized state rather than mapped ASIC PPA. Unsupported
parameter settings fail elaboration through an unresolved configuration-guard
cell. Parent pipeline wiring, DE, central controller sequencing and initial
XIF issue/holding-state integration are implemented in the core under
Section 3.13 and D-301.

## 5. Configurable branch prediction

**Status:** None/static-not-taken and tagged bimodal prediction implemented

Branch prediction shall be optional. The RTL parameter `MUA_BRANCH_PREDICTOR`
shall select whether prediction is enabled and which predictor implementation
is used, at elaboration/synthesis time.

The default prediction mode shall be `none`. This means no branch prediction:
once decode recognizes an unresolved conditional branch or jump, the core shall pause
issuing further instruction fetch requests until the branch resolves. Fetching
shall then proceed along the resolved control flow.

Continuing sequentially past an unresolved branch is static prediction, named
`static_not_taken`, and shall be treated as a distinct predictor choice rather
than as prediction being disabled. In this mode, a taken branch requires
discarding younger instructions on the sequential path.

Even in `none` mode, an instruction fetch may already have been accepted before
decode recognizes the branch. The frontend shall continue to handle its response
and retain its data until consumed or invalidated. An accepted redirect shall
discard buffered old-path data and drain any old transaction as in Section 15.5.

All settings shall preserve the behavior required by the configured ISA.
Misprediction recovery shall redirect instruction fetch and prevent discarded
instructions from changing architectural state. With prediction disabled, the
pipeline shall still handle control hazards correctly.

The two baseline modes and the bimodal frontend described below are implemented
in Section 15.5. Branch and jump resolution
in decode is defined in [architecture, Section 6](uqu_spec.arch.md#6-resolve-branches-and-jumps-in-decode).

Prediction and resolution are distinct: a BTB-based implementation can predict
a target in the fetch frontend and verify it later when the branch resolves.
Early resolution is therefore not a prerequisite for early target prediction.
See [CVA6 PC generation](https://docs.openhwfoundation.org/projects/cva6-user-manual/03_cva6_design/pcgen_stage.html)
for an example of frontend prediction and later correction.

### 5.1. Independent direction prediction and target storage

`uqu_bpu` shall compose two separately configured IF-owned
components. `MUA_BRANCH_PREDICTOR: bimodal` shall select `uqu_bp_bimodal`, a tagged
table of two-bit saturating direction counters with capacity `MUA_BP_ENTRIES`.
`MUA_BTB: direct_mapped` shall independently select `uqu_btb`, a tagged target
table with capacity `MUA_BTB_ENTRIES`. Its entries shall contain target and
conditional/unconditional classification, without direction counters. Both
capacities shall default to 16 and may differ. All four parameters shall remain
explicit in every hardware YAML. Canonical selector encodings are
`bimodal = 2` / `UQU_BP_BIMODAL` and BTB `none = 0` / `UQU_BTB_NONE`,
`direct_mapped = 1` / `UQU_BTB_DIRECT_MAPPED`. The
[component guide](../verif/sim/bpu/README.md) defines ports and tests.

| Direction mode | BTB | Frontend behavior |
| --- | --- | --- |
| `none` | Either selection (inactive) | Preserve the no-prediction branch hold; no target steering. |
| `static_not_taken` | `none` | Continue sequentially until DE resolves control flow. |
| `static_not_taken` | `direct_mapped` | Conditional branches predict not taken; cached unconditional jumps predict taken. |
| `bimodal` | `none` | No target source is available to this PC-only frontend; follow sequential fetch and correct in DE. Unobservable direction state may be removed by synthesis. |
| `bimodal` | `direct_mapped` | A conditional target hit requires a matching taken direction prediction to steer; unconditional target hits always steer. |

Index by word PC with C disabled and halfword PC with C enabled, checking every
remaining PC tag bit separately in each table. A missing target or conditional
direction entry shall follow sequential flow.
An allocated conditional entry shall start weakly toward the first observed
outcome; subsequent outcomes saturating-increment/decrement its counter.
An unconditional control transfer shall invalidate its direction-table slot
without allocating a counter. JAL/JALR target entries shall predict taken to
the last observed target. Reset and
retired FENCE.I shall clear validity; payload arrays shall not require reset.
Ordinary redirects shall preserve learned state. No return-address stack or
global history is part of this initial implementation.

Train once for an accepted nonfaulting DE instruction, never while it is held
or flushed. A matching entry on a non-control instruction shall be invalidated.
`uqu_bpu` shall register each accepted update together with that edge's IF
capture and ordinary stream-flush event. The tables and replay bookkeeping
shall consume this bundle on the following clock edge, accepting a new bundle
every cycle. Lookup shall remain combinational, without forwarding pending
training into prediction. An event accepted at edge N changes stored state
at edge N+1; lookups before that latter edge still see the preceding state.
Reset and FENCE.I invalidation shall suppress lookup immediately, clear stored
validity and discard both pending and same-edge incoming events. Ordinary
flushes shall stay in the ordered bundle: preserve earlier accepted captures,
then stop the old fill stream, allowing a simultaneous new taken update to
start collection under the existing rule. No event registers are needed when
the effective BTB is disabled, and capture fields are omitted at zero payload.
Lookup/update collisions shall use the pre-edge table. Training in DE does not
imply retirement: a subsequently discovered older fault may discard an already
trained instruction without architectural effect from its prediction state.

The core shall generate FENCE.I predictor invalidation only when `ISA_ZIFENCEI=1`. With the extension disabled, WB retirement shall not drive predictor invalidation.

IF shall look up the aligned instruction and carry its predicted next PC into
the core-owned IF/DE payload. A stalled token shall retain that prediction
despite table updates. A taken prediction shall steer IF only on the token's
accepted transfer, synchronously discarding sequential buffered words and
canceling/draining old fetch work under the existing OBI contract. Target
fetches shall use ordinary alignment and core-owned PMP checking. External
redirects and flushes shall retain priority over predicted steering.

On successful DE transfer, compare the resolved next PC to the carried
prediction. Correct only mismatches, including predicted-taken/actually-untaken
branches, changed indirect targets and stale hits on ordinary instructions.
Correct predictions shall not flush IF. The pipeline controller shall consume
DE correction intent/address through `de_redirect_i`/`de_redirect_addr_i`,
retaining transfer qualification and older-event priority. Modes without an
active BTB shall retain their accepted-taken-branch redirect behavior.

### 5.2. Per-entry target instruction-data sequences

**Status:** Packed BTB/IF replay and core-owned shared PMP implemented. Physical tradeoffs require matched configuration/workload/implementation measurements; see the [implementation guide](uqu_guide.impl.md#explore-frontend-and-forwarding-tradeoffs).

The elaboration parameter `MUA_BTB_IDATA_HWORDS` is propagated through core,
IF and BPU into the BTB. Its integer value (`0` through `2048`) shall count
16-bit halfwords per BTB entry, giving exactly `16 * H` payload bits for capacity
`H`. Zero disables storage and replay (the default). Without C, `H` must be
even: reject byte budgets that are not multiples of four, even when the BTB is
inactive. With C, any integer in range is allowed, including one halfword.
This preserves the preceding design's maximum 4096-byte per-entry budget.
The setting is inactive without an enabled target predictor
and BTB. Zero depth shall elaborate without payload arrays or fill/replay state.
The parameter shall be explicit in hardware presets and the
active halfword capacity included in configuration labels and artifact fingerprints.

The payload contains contiguous original instruction encodings starting at
the branch target, without padding to memory-word boundaries. With C enabled,
packing is automatic: C16 occupies one halfword and C32/I32 two, including a
32-bit encoding assembled across two memory words. A stored 32-bit instruction
may start at an odd halfword offset and straddle storage words. Without C,
elaborate ordinary 32-bit word storage and word-indexed fill/replay; omit
halfword alignment/length-selection logic.

Only complete instructions belong to the retained prefix. If the next encoding
does not fit, stop filling and leave the prefix unchanged; never retain a
partial 32-bit encoding or skip it to cache later instructions. For example,
`H=6` provides 96 bits and can hold three I32, six C16, or four instructions
with lengths 32/16/32/16. It does not guarantee four instructions. In increasing
storage offset, that mixed sequence occupies:

```text
word 0: [ I0.low16, I0.high16 ]
word 1: [ I1,       I2.low16 ]
word 2: [ I2.high16, I3      ]
```

For supported 16-/32-bit encodings, infer length from `ISA_C` and the original
instruction's low two bits, with no per-instruction length bitmap. Track a valid
prefix length in halfwords; its continuation PC is `target + 2 * valid_hwords`.
Return C16 zero-extended to the existing 32-bit instruction interface. Replay
joins after ordinary memory-word assembly and before
optional IF expansion; the storage format is independent of compressed-decode
placement or implementation:

| Compressed configuration | Processing of a replayed original encoding |
| --- | --- |
| `decompress/if` | Feed the IF expander; retain original bits/length alongside the expanded instruction through IF/DE. |
| `decompress/de` | Carry original bits/length through IF/DE, then feed the DE expander and base decoder. |
| `decode_compressed` | Carry original bits/length through IF/DE and select the parallel compressed decoder's controls for a C instruction. |

This keeps original bits available for traps/RVFI. Storing expanded instructions
would additionally require original bits/length and explicit expansion status
to avoid processing the cached representation as a raw compressed instruction;
memory-aligned raw words would require ordinary fetch alignment on replay.
The packed prefix is relative to the branch target and adds no bus transaction
or misaligned memory access.

Each entry shall have a fixed sequence origin: halfword zero corresponds to its
stored branch target. A valid-prefix count shall identify populated halfwords.
The sequence shall be retained across hits. On each accepted predicted-taken
hit that starts replay, reset the active replay index to zero; advance it only
on successful instruction transfer. IF shares one active replay index
across entries instead of storing a persistent read pointer in every entry.
The active replay snapshot shall use the same `16 * H`-bit packed format as
the entries, preserving held instructions across replacement. Replay shall read
existing encodings without removing or rotating their data. Advance the replay
offset by one/two halfwords with C, or one word without C, only on transfer.
An interrupted or partial replay shall leave the prefix and its origin intact
for the next hit, subject to ordinary entry/context invalidation.

Filling and replay may proceed concurrently using separate fill and replay
indices. When revisiting a partial entry, skip already retained positions and
append newly observed complete sequential instructions at the first unused halfword.
Replayed instructions shall not require writes merely to retain their data.
Simultaneous fill/read must preserve the currently presented instruction and
the existing pre-edge lookup semantics. The implementation tracks
one active fill stream. A newly allocated/replaced entry or a changed target
starts with an empty prefix; an ordinary update retaining the same branch tag
and target must not erase a useful prefix on every loop iteration.

Start collection from an accepted nonfaulting DE branch/jump with an actual
taken outcome and its resolved target. Observe subsequent successful IF-to-DE
transfers, including a target transfer on the same edge that starts collection.
The first captured PC must equal the resolved target; each later PC must equal
the previous PC plus its original instruction length. Capture each accepted
instruction once, with no writes from held tokens or fault responses. Complete
when capacity is exhausted or the next whole instruction does not fit, or
retain the existing prefix and stop on a stream discontinuity,
flush, invalidation or replacement by another fill stream. Never append
nonsequential dynamic-path instructions to the same linear sequence. Capturing
in IF is speculative metadata collection and does not establish retirement.

A predicted-taken BTB hit with a usable prefix should replay through a direct
IF instruction source before optional decompression, starting with offset zero
in the cycle after the branch transfers. Every replayed instruction retains
its own PC and participates in normal direction/target lookup, DE validation,
hazards, exceptions and retirement. A nested control transfer may terminate
that replay and start a different sequence or ordinary fetching. Downstream
stalls must retain the current instruction and prediction, and advance replay
only on an accepted transfer. Replacement or target changes during a held
replay must not mutate the presented token or skip missing instructions.

Fetch the uncached continuation in parallel, starting at the PC immediately
after the usable prefix, and merge back into normal delivery without duplicates
or gaps. C-enabled continuation may share a containing word with the cached
prefix, so the instruction PC and aligned fetch pointer must be tracked
separately. Partial prefixes may be replayed. One cached 32-bit instruction
can remove the initial target-delivery delay while leaving three refill bubbles
under the existing ideal-memory timing; four cached instructions can cover
that interval if replay and continuation fetching overlap without extra stages.
Directed IF latency tests validate one remaining refill gap of three cycles
with one retained I32 (`H=2`), two with two (`H=4`) and one with three (`H=6`),
with no refill bubble at four (`H=8`), under the stated ideal timing. The uncached continuation retains
the ordinary engine/FIFO latency.

Every replayed instruction shall be checked against the core's current PMP
configuration and execution privilege before it can transfer. Retained bytes
shall not carry a reusable execute-permission result. Permission denial shall
produce an ordinary instruction-access-fault token, following existing fault
containment and precise-event arbitration; the instruction shall not execute.
Held replay must not retain permission across a relevant protection/privilege
change without rechecking or the normal serialized frontend recovery.

Rechecking shall preserve ordinary instruction-fetch protection granularity:
check the aligned four-byte word containing the instruction PC. A 32-bit
instruction beginning in a word's upper half with C enabled shall additionally
check its second containing word. If the first word fails, tval shall be the
instruction PC; if only the second fails, tval shall identify that faulting
portion at PC+2. Do not substitute a single unaligned four-byte range check
across two PMP entries, which can differ from the normal split-word fetch
outcome. Both checks shall use current execute privilege and permissions.

PMP ownership and CSR region decoding remain in the existing core-owned
checker. The ordinary IF query lane checks continuation fetches concurrently
with MEM and added replay comparison banks: one for C-disabled instruction
words, two with C enabled. All banks share the same decoded regions; no
arbitration stalls continuation prefetch. IF supplies `replay_pmp_addr_o`
(the aligned containing word), `replay_pmp_priv_m_o` and consumes two allow
bits. The second bank checks the next aligned word with 32-bit address wrap;
IF uses that result only for a crossing C32 instruction. Inactive/disabled
banks return allow and elaborate without comparison logic. No PMP logic or
privilege signals move onto OBI.

`uqu_if_replay` snapshots the usable prefix on an accepted predicted redirect.
Its single active copy costs `16*H` payload bits, independent of BTB capacity,
plus count/index/control. This protects a held token and the remainder of its
sequence from concurrent entry replacement or target changes without pinning
the BTB entry. Snapshot payload, BTB instruction arrays and counts are unreset;
valid bits establish their usability. Zero effective halfword capacity removes all these
arrays and replay/fill state. A new predicted redirect replaces the active
snapshot; global recovery cancels it without destroying retained table entries.

A retiring permitted PMP CSR write triggers a frontend recovery at that CSR's
architectural next PC when instruction-data replay and PMP are enabled. This
flushes younger permission contexts and rechecks them under the new state.
Privilege transitions already use normal core recovery. FENCE.I invalidates
both table bytes and the active snapshot; standalone predictor invalidation
with replay enabled refetches the current instruction PC as well.

Reset, FENCE.I, replacement and changed targets shall invalidate their cached
bytes. Live PMP rechecking removes the need to discard payloads solely because
PMP permissions or execution privilege changed. Ordinary recovery shall cancel
active replay/fill while otherwise preserving valid cached prefixes. A future
address-translation extension would need its own mapping/context policy.

Verification should cover zero-capacity equivalence, single-halfword C capacity,
non-power-of-two capacities, odd-halfword C32 reconstruction, complete-prefix
overflow and partial extension, and rejection of odd capacities without C.
Also cover concurrent prefix extension/replay, repeated replay
from offset zero after partial/interrupted traversal, all compressed
strategies, target/entry replacement during holds, nested branches, late faults,
FENCE.I/self-modifying code and protection/privilege changes. Count cached
instruction transfers separately from memory-fetched instructions in benchmark
observation, retaining the existing retirement-scoped BPU measurement contract.

## 6. Resolve branches and jumps in decode

**Status:** Agreed

Conditional branch target calculation and condition comparison shall both occur
in the decode stage (ID, also referred to as DE). Decode shall contain branch
comparison logic and target-address arithmetic separate from the main EX ALU.

A conditional branch shall resolve in decode once its operands are available
and pipeline control permits it. Hazard handling shall stall decode when a
required operand is unavailable, including when forwarding is disabled.
EX-to-DE and MEM-to-DE forwarding shall follow their independent path controls
in [architecture, Section 4](uqu_spec.arch.md#4-configurable-operand-forwarding); WB-to-DE requires both `MUA_FORWARDING` and `MUA_FORWARD_WB_TO_DE`. Disabling an earlier path shall make the branch wait for
the required producer value at a later enabled source.

`JAL` and `JALR` shall also resolve in decode. `JAL` uses a PC-relative target;
`JALR` uses `rs1 + immediate`, with the least significant target bit cleared as
required by the ISA. Jump resolution shall follow the same configurable
forwarding and hazard-stall policy as conditional branches. In particular,
`JALR` shall wait when its source register value is not yet available through
the register file or an enabled forwarding path.

A surviving, nonfaulting conditional branch, `JAL`, or `JALR` shall finalize
its DE resolution only when all required operands are ready and the
instruction can make its accepted DE-to-EX transfer. Any required DE
resolution redirect shall be accepted in that same transfer cycle, subject
to central event arbitration and older-instruction fault priority. The
comparison and target logic may evaluate earlier, but shall not redirect
fetch while the instruction remains held in DE. If EX cannot accept the
instruction, DE shall wait, retaining required operand values under [architecture, Section 4](uqu_spec.arch.md#4-configurable-operand-forwarding). On transfer, resolution and any required redirect shall occur once.
No early-redirect bookkeeping shall be required for a branch held in DE.

A fault detected for the instruction shall instead follow the existing early
containment and WB trap-entry rules, without a normal branch redirect. This
DE resolution rule shall preserve optional earlier frontend predictions and
the separate WB trap/return and debug event contracts. It shall not change
the XIF rule that remembers an issue already accepted while its instruction
remains held in DE.

Optional frontend prediction may steer instruction fetch before decode resolves
the branch. Decode resolution shall check any prediction and request correction
when necessary. Discarded instructions shall not change architectural state.

The decode logic's timing shall be evaluated during implementation; no fixed
branch penalty or clock frequency is assumed. Redirect sequencing, persistent
instruction-fetch tracking and hazard/controller wiring are implemented in the
core. Physical timing evaluation remains open; the agreed stall, forwarding and
request-persistence rules remain applicable. Behavior with
prediction disabled is defined by `none` mode in [architecture, Section 5](uqu_spec.arch.md#5-configurable-branch-prediction).


### 6.1. Branch resolution component

`src/uquintus/uqu_branch.v` is the stateless branch/target component owned by
the DE stage. Its [guide](../verif/sim/branch/README.md) defines the
normalized interface and tests. Decoder branch kind/funct3/immediate connect
directly; PC/original length and available source values come from the parent.
The unit implements all six branch comparisons, PC-relative branch/JAL targets,
JALR target formation with bit-zero clearing, and original-length jump links.
All address arithmetic wraps at 32 bits. ISA_C selects IALIGN and permits a
two-byte original-length flag; a 32-bit instruction still increments by four.

Target alignment is checked only for a taken, non-illegal control transfer.
The resolved target remains visible for diagnostic tval even when misaligned,
while successful next-PC/link candidates are suppressed. Reserved conditional
funct3 and compressed-length metadata with C disabled report illegal control.
The enclosing DE stage creates the precise exception metadata and coordinates
its WB handling; the unit generates no architectural event or write itself.

One magnitude comparison serves signed/unsigned conditions, and separate target
and link/fallthrough addition paths avoid borrowing the concurrently active EX
ALU. No clock, pipeline state, predictor or BTB belongs to this component.
Prediction/target buffers belong in the IF frontend and feed carried prediction
metadata; DE/core owns comparison with actual next PC and accepted recovery.
Combinational outputs may remain asserted while DE waits, so transfer and
redirect qualification remain in the parent/stage controller as specified above.

The component regression includes a direct instance and a decoder-fed sibling,
with C disabled/enabled, negative offsets, signed boundaries, PC wraparound,
JALR alignment and two-/four-byte links. Synthesis checks retain no storage.

## 7. Trap on misaligned data accesses

**Status:** Agreed

The baseline shall require naturally aligned loads and stores. The effective
address shall be checked before issuing any `dmem` request for the instruction.

| Access size | Natural alignment |
| --- | --- |
| 8 bits | Any byte address. |
| 16 bits | Address divisible by 2. |
| 32 bits | Address divisible by 4. |

A misaligned load shall raise a load-address-misaligned exception. A misaligned
store shall raise a store-address-misaligned exception. Neither shall issue a
data-memory request, and a misaligned store shall not perform any partial write.
The baseline shall not split misaligned accesses into multiple transactions.
Zfinx software shall transfer floating-point bit patterns through ordinary
integer loads and stores, which follow this same alignment policy. Separate
F-extension loads and stores remain deferred with full F support.

For a native load or store, an address-misaligned exception shall take priority
over an access fault from a PMP permission denial on the same instruction.
The core may reject the misaligned effective address without evaluating PMP
permissions. No bus request shall be asserted for that instruction, and trap
metadata shall retain its original effective byte address. This priority
choice shall not override an older instruction's fault or the applicable
ISA priority of other exceptions. It is permitted by the
[RISC-V synchronous exception priority rules](https://docs.riscv.org/reference/isa/priv/machine.html).

The execution environment may provide software emulation; it is outside the
core. Precise exception handling and the implemented exception ordering are
defined in [architecture, Section 9](uqu_spec.arch.md#9-precise-synchronous-exceptions)
and the stage/controller contracts.

The ISA permits this policy; see the
[RV32I load/store specification](https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html#_load_and_store_instructions).

## 8. Bare-metal execution with configurable user mode

**Status:** Agreed

The core shall always support machine mode for bare-metal software. The `ISA_UMODE` RTL
parameter shall select user-mode support at elaboration/synthesis time:

| `ISA_UMODE` | Privilege modes |
| --- | --- |
| `0` | Machine mode only. |
| `1` (default) | Machine and user modes. |

The default configuration shall support both M-mode and U-mode. Mandatory
machine-mode support is independent of the `ISA_M` parameter that selects integer
multiplication and division. Supervisor mode and page-based virtual memory are
outside the initial scope; the initial design shall use physical addressing.

M-mode shall provide privileged system control and trap handling. U-mode shall
restrict access to privileged instructions and control/status registers as
required by the selected privileged ISA version when `ISA_UMODE = 1`. With no supervisor
mode, traps from U-mode shall be handled in M-mode. With `ISA_UMODE = 1`, the core shall
support entering U-mode and returning from traps through the standard M-mode
mechanisms. CSR behavior and advertised privilege support shall match the selected
configuration.

`MRET` shall serialize execution and perform its architectural state updates
and return redirect in WB, as defined in [architecture, Section 18.1](uqu_spec.arch.md#181-serialized-mret-at-wb).

The following `mstatus` field reset values shall apply under [interfaces, Section 3](uqu_spec.interfaces.md#3-active-low-synchronous-reset):

| Field | Reset value | Meaning |
| --- | --- | --- |
| `MIE` | `0` | Machine interrupts disabled. |
| `MPIE` | `0` | Saved machine interrupt-enable state cleared. |
| `MPP` | M-mode (`2'b11`) | Initial return-privilege state is M-mode. |
| `MPRV` | `0` | Explicit data accesses use the current privilege mode. |
| `TW` | `0` | User-mode WFI interception initially disabled ([architecture, Section 11](uqu_spec.arch.md#11-wfi-as-a-no-op)). |
| `FS`, with `ISA_ZFINX = 1` | Off (`2'b00`), hardwired | Zfinx instructions and FP CSR accesses are not gated by FS. |
| `FS`, without floating-point support | Off (`2'b00`), hardwired | No implemented floating-point state. |

`mstatus.MPP` shall use the following WARL behavior on otherwise permitted
software writes:

| Configuration | Written MPP | Stored/read-back MPP |
| --- | --- | --- |
| `ISA_UMODE = 1` | U (`2'b00`) | U (`2'b00`) |
| `ISA_UMODE = 1` | M (`2'b11`) | M (`2'b11`) |
| `ISA_UMODE = 1` | Unsupported S/reserved (`2'b01` or `2'b10`) | M (`2'b11`) |
| `ISA_UMODE = 0` | Any value | M (`2'b11`), hardwired |

Unsupported written MPP values shall not themselves raise an exception, and
the mapping shall not depend on the previous MPP value. Normal CSR access
checks shall remain applicable. Trap entry and `MRET` shall retain their
architectural privilege-state updates; the software-write mapping shall not
prevent trap entry from recording U-mode or `MRET` from setting MPP to the
least-privileged supported mode in an M+U configuration ([architecture, Section 18.1](uqu_spec.arch.md#181-serialized-mret-at-wb)).

With `ISA_ZFINX = 1`, `fcsr` shall reset to `32'h00000000`:
`frm = 3'b000` (round to nearest, ties to even) and `fflags = 5'b00000`
(no accrued exceptions). The `frm` and `fflags` CSR aliases shall reflect the
same state. `mstatus.FS` shall remain hardwired to Off and shall not cause Zfinx
instructions or otherwise permitted `fcsr`, `frm`, or `fflags` accesses to trap.
Normal CSR privilege/access checks shall still apply. See the
[Zfinx privileged-architecture rules](https://docs.riscv.org/reference/isa/v20260120/unpriv/zfinx.html).

Zfinx shall add no separate floating-point registers and shall not require
initializing integer registers to `+0.0`. Integer register storage shall retain
the minimal-reset policy in [interfaces, Section 3](uqu_spec.interfaces.md#3-active-low-synchronous-reset), with `x0` hardwired to zero. Earlier
requirements for reset FS = Initial and zero-initialized `f0`–`f31` apply only
to the deferred full-F design intent (D-185 through D-187); they shall not
apply to Zfinx. Any future implementation of full F shall revisit that profile.

PMP shall be selected through `ISA_PMP`, defaulting to `0`, and follow the
internal structure defined in [architecture, Section 8.1](uqu_spec.arch.md#81-internal-pmp-and-memory-fault-boundary).
The enabled profile, CSR state and concurrent IF/MEM checks are integrated in
the core. Other memory protection features remain future design choices.
U-mode support alone shall not be described as providing memory isolation without an implemented protection
mechanism.

The privileged ISA baseline is fixed in [architecture, Section 1](uqu_spec.arch.md#1-fixed-32-bit-architecture).
CSR behavior, trap delivery, reset values and PMP follow the topic requirements
below, with implemented field mappings and update priorities in Section 18.2.
Native FPU execution is integrated under D-304; core debug sequencing remains open.
The reset contract is defined in [interfaces, Section 3](uqu_spec.interfaces.md#3-active-low-synchronous-reset).
Precise synchronous exception behavior is defined in [architecture, Section 9](uqu_spec.arch.md#9-precise-synchronous-exceptions).
The agreed machine interrupt inputs are defined in [interfaces, Section 4](uqu_spec.interfaces.md#4-external-machine-interrupt-sources).

### 8.1. Internal PMP and memory-fault boundary

**Status:** Internal placement, bus boundary, disabled default, fixed sixteen-entry
capacity, four-byte granularity, all standard address modes, zeroed
configuration bytes and unreset address registers, and zero-valued disabled PMP CSRs agreed;
enabled profile and core integration implemented; broader verification and
physical validation remain open

PMP shall be a core-internal feature. Its configuration CSRs, effective-privilege
evaluation, and permission checks shall reside within the core. The external
memory interfaces shall not require privilege attributes, PMP rules, or PMP
status to perform these checks on the core's behalf.

The CSR module shall own PMP configuration/address storage and CSR update
semantics under [architecture, Section 18](uqu_spec.arch.md#18-native-csr-instruction-execution).
The pipeline-stage parent, at core scope, shall own one stateless `uqu_pmp`
block. It shall connect CSR-owned PMP state to this block once and route IF and
MEM request addresses/control into its two independent check ports. Each stage
shall consume its corresponding permission result before presenting a memory
request. Neither stage nor the PMP block shall duplicate architectural PMP
storage.

The PMP block shall decode the sixteen regions' bounds/masks once and share
them between independent IF and MEM comparison, priority, and permission logic.
Both checks shall be combinational and concurrent, without arbitration,
request handshakes, or coupling between the requesters. IF/MEM shall not each
instantiate a complete PMP block.

The standalone checker is implemented in `src/uquintus/uqu_pmp.v`. Its packed
inputs carry sixteen eight-bit configuration entries and sixteen 32-bit address
entries, with entry zero in the least significant bits. The IF port consumes
`if_addr_i`, `if_size_i` (log2 bytes), and `if_priv_m_i`, and checks execution
permission implicitly. The MEM port consumes `mem_addr_i`, `mem_size_i`,
`mem_access_i` (R/W/X requirement mask), and `mem_priv_m_i`. Byte addresses and
byte/halfword/word sizes describe the original accesses before bus alignment.
The block produces `if_allow_o` and `mem_allow_o`; each stage qualifies its
result with a live access and generates the appropriate access-fault metadata.
In MEM, `!mem_allow_o` shall feed the LSU's
`req_access_fault_i` before native request acceptance. It shall not replace the
independent precise-effect `request_permit_i` input.

Effective-privilege selection remains outside the checker: IF uses current
execution privilege, while MEM accounts for `MPRV`/`MPP`. CSR write legalization,
lock enforcement on CSR writes (including the preceding TOR bound), and reset
remain CSR-unit responsibilities. The checker uses `L` only to determine whether
matching permissions also constrain M-mode accesses. Full IF/MEM/CSR integration
remains implementation work; standalone checker availability does not establish
complete architectural PMP support. The [PMP component guide](../verif/sim/pmp/README.md)
defines the ports, permission rules, and component regressions.

The elaboration-time parameter `ISA_PMP` shall enable this feature and default
to `0`. With `ISA_PMP = 0`, PMP permission-checking and writable PMP-entry
storage shall be excluded at elaboration or eliminated by synthesis; PMP shall
not deny memory accesses in that configuration. Other core access checks and
external bus-error handling shall remain applicable. With `ISA_PMP = 1`, the
core shall provide the selected PMP CSR and permission-checking profile. Every
hardware YAML configuration shall explicitly set `ISA_PMP`.

With `ISA_PMP = 1`, the core shall implement exactly sixteen configurable PMP
entries, numbered zero through fifteen, preserving the standard priority order.
Their configuration bytes shall occupy RV32 `pmpcfg0` through `pmpcfg3`, with
address state in `pmpaddr0` through `pmpaddr15`. All sixteen entries shall
provide the address modes and permissions specified below.

PMP capacity shall be fixed rather than an external configuration choice.
No external region-count parameter shall appear in the RTL parameter
catalog or shared hardware configuration schema. The optional `ISA_PMP` enable shall remain unchanged. With it
disabled, no writable PMP-entry storage shall be required and the existing
constant-zero CSR behavior shall remain applicable.

When PMP is enabled, its granularity shall be fixed at `G = 0`, corresponding
to `2^(G + 2) = 4` bytes under the standard PMP encoding. All configured
entries shall use this granularity. No externally configurable granularity
parameter is required.

Every configured PMP entry shall support all four standard address-mode
encodings in its `pmpcfg.A` field:

| `A` | Mode | Address matching |
| --- | --- | --- |
| `0` | OFF | Disable address matching for this entry. |
| `1` | TOR | Match a range whose lower bound comes from the preceding PMP address register and whose exclusive upper bound comes from this entry; entry zero uses a lower bound of zero. |
| `2` | NA4 | Match one naturally aligned four-byte region. |
| `3` | NAPOT | Match a naturally aligned power-of-two region of at least eight bytes. |

The standard PMP address encoding and range rules shall apply, as defined in
the [RISC-V machine-level specification](https://docs.riscv.org/reference/isa/priv/machine.html).
Address-mode support shall not require separate hardware configuration
parameters.

With `ISA_PMP = 1`, the core reset defined in [interfaces, Section 3](uqu_spec.interfaces.md#3-active-low-synchronous-reset) shall clear every
implemented PMP configuration byte to zero. Each entry shall therefore start
with `A = OFF`, `L = 0`, and `R = W = X = 0`. Reset shall also clear any
previously set lock bits. The `pmpaddr*` storage shall not be reset and shall
have no guaranteed reset value. Firmware shall initialize every address bound
used by an entry before enabling that entry. For TOR, this includes the
preceding address register supplying the lower bound, even if the preceding
entry is OFF; entry zero instead has an implicit lower bound of zero.
Verification shall not assume zero-valued address registers after reset.

With `ISA_PMP = 0`, the standard `pmpcfg*` and `pmpaddr*` CSRs shall remain
accessible to M-mode as constant-zero registers. Reads shall return zero and
otherwise permitted writes shall be ignored without allocating writable entry
storage. Their fields shall behave as constant WARL-zero fields at their
normal read-write CSR addresses; writes shall not trap solely because PMP is
disabled. Normal privilege checks shall still apply, so U-mode accesses shall
raise illegal-instruction exceptions. These native CSR instructions shall
follow the uniform serialization policy in [architecture, Section 18](uqu_spec.arch.md#18-native-csr-instruction-execution).

When PMP is implemented, instruction fetches and LSU accesses shall undergo
the applicable permission checks before an external request is issued. The
checks shall use the access address, size, type, and effective privilege under
the selected privileged ISA. Data accesses shall account for applicable
`mstatus.MPRV`/`MPP` semantics; instruction fetch privilege shall follow the
current execution mode. See the
[RISC-V machine-level specification](https://docs.riscv.org/reference/isa/priv/machine.html).

A denied access shall produce a local instruction/load/store access fault
under the precise-exception rules, without issuing the denied bus access,
creating an outstanding bus transaction, or waiting for an external response.
Speculative fetch fault indications shall follow the buffered fault and flush
rules in [architecture, Section 15](uqu_spec.arch.md#15-aligned-instruction-fetch-and-internal-assembly).

The core shall remain the producer of external memory requests and consumer
of external completion/error responses. A bus error shall be handled as an
access failure reported by the memory system; it shall not substitute for the
core's internal PMP check. Internally detected faults shall remain effective
when bus-side error reporting is absent and the error inputs are tied low.

Custom shared-LSU access shall be deferred under [interfaces, Section 5.1](uqu_spec.interfaces.md#51-initial-standard-only-scope-and-deferred-memory-features). Any future
integration of such accesses shall preserve the same internal permission
checks. Protection of an independently connected coprocessor memory path
shall be a system-integration responsibility outside this initial profile.
The checker follows the standard lowest-numbered any-byte match rule. That
entry must cover the entire access; partial coverage fails even in M-mode with
`L = 0`, without falling back to another entry. A complete match allows M-mode
when unlocked; otherwise all requested permission bits must be set. An unmatched
access succeeds in M-mode and fails in U-mode when PMP is enabled, including
when all entries are OFF. `ISA_PMP = 0` instead permits every access through
the checker and removes its checking logic at elaboration.

The PMP CSR field implementation is defined in Section 18.2 and connected
to the shared core-owned checker under Section 3.13.

## 9. Precise synchronous exceptions

**Status:** Agreed

Ordinary synchronous instruction exceptions shall be precise. Before entering
the trap handler, all older instructions shall have completed without an
exception. The faulting instruction shall commit no ordinary architectural
result, and younger instructions shall be discarded without architectural
effects. Trap-entry updates to privileged state are required and are distinct
from ordinary instruction results.

The initial standard-only XIF profile shall defer coprocessor-generated
execution traps and the earlier multi-access custom partial-effects-on-trap
policy ([interfaces, Section 5.1](uqu_spec.interfaces.md#51-initial-standard-only-scope-and-deferred-memory-features)). That deferred policy shall not relax the baseline
precise-exception rules. Native instruction behavior and external bus-error
guarantees shall remain governed by their existing contracts.

If multiple in-flight instructions encounter exceptions, the oldest faulting
instruction shall take priority. An exception detected in an earlier pipeline
stage shall not bypass an older instruction whose exception status is unresolved.
Exceptions detected on a discarded execution path shall not be taken.

For synchronous exceptions handled in M-mode, `mepc` shall identify the faulting
instruction and `mcause` shall record the cause. Trap entry shall update the
other required privileged state and redirect execution according to the selected
privileged ISA. Detection shall remain local to the appropriate stage; the
core shall contain the exception immediately and finalize architectural
synchronous trap entry at WB as defined in [architecture, Section 9.2](uqu_spec.arch.md#92-early-exception-containment-and-wb-trap-entry). See the
[RISC-V machine-level specification](https://docs.riscv.org/reference/isa/priv/machine.html).

External bus-error side effects require a separate memory-interface contract.
Precise exception reporting shall not imply that the core can undo an external
write or device side effect. The core retains already presented/accepted
transactions under the OBI persistence and drain contract in the interface
specification. External fault side-effect guarantees remain system-specific;
separate asynchronous bus-error reporting is outside the current interface. The agreed pre-request rejection of misaligned accesses in [architecture, Section 7](uqu_spec.arch.md#7-trap-on-misaligned-data-accesses) is unchanged.

### 9.1. Informative machine trap value

**Status:** Agreed

Trap entry shall write informative values to the 32-bit `mtval` CSR for
address-misalignment, access-fault, and illegal-instruction exceptions:

| Exception | Value written to `mtval` |
| --- | --- |
| Instruction address misaligned | The instruction target address that violates the configured instruction alignment. |
| Instruction access fault | The address of the faulting portion of the instruction, retaining its byte offset within the aligned instruction-fetch word. |
| Load or store address misaligned | The effective byte address of the attempted data access. |
| Load or store access fault | The effective byte address of the faulting native data access. |
| Illegal instruction | The original faulting instruction bits, right-justified with unused upper bits cleared, subject to the ISA's instruction-length limit for this value. |

For example, with `ISA_C = 1`, if a 32-bit instruction starts at `0x1002` and the
fetch of its second halfword at `0x1004` fails, `mepc` shall contain `0x1002`
and `mtval` shall contain `0x1004`. If the fetch containing its first halfword
fails instead, `mtval` shall contain `0x1002`, although the bus request address
was word-aligned to `0x1000`.

For an illegal 16-bit instruction when `ISA_C = 1`, `mtval` shall contain the
original 16-bit encoding zero-extended to 32 bits, rather than a decompressed
replacement. For a 32-bit instruction it shall contain the original 32-bit
encoding. Unsupported longer instruction encodings shall follow the ISA's
rule to report the shortest of the actual instruction length, ILEN, and XLEN.
This diagnostic policy shall not imply support for executing longer
instructions.

For the baseline's other traps, including interrupts, environment calls, and
`EBREAK` breakpoint exceptions, trap entry shall write zero to `mtval`.
Future extensions that define additional trap-value semantics shall specify
their behavior separately. Outside trap entry, only an explicit CSR write
shall change `mtval`, apart from reset under the documented reset contract.

Fault information shall remain associated with its instruction until trap
arbitration. Discarded instructions and fetches shall not update `mtval`.
These rules follow the
[RISC-V machine-level specification](https://docs.riscv.org/reference/isa/priv/machine.html);
custom-operation memory fault details remain subject to [interfaces, Section 5](uqu_spec.interfaces.md#5-cv-x-if-custom-extension-interface).

### 9.2. Early exception containment and WB trap entry

**Status:** Native exception containment and memory-effect permission integrated
through the core controller and WB

Once a synchronous exception is recognized for a live instruction, the central
controller shall establish a pending-exception barrier at that instruction.
Younger instructions shall immediately be blocked from normal issue or
discarded; affected younger arithmetic operations shall be canceled under
[architecture, Section 3.1](uqu_spec.arch.md#31-common-native-execution-unit-handshake). New fetch requests and younger-instruction admission shall stop
while the barrier remains active. Older instructions shall continue to execute,
complete memory work, and retire under their normal readiness rules. The
barrier shall not impose a blanket stall on older EX/MEM/WB instructions.

For an instruction still held in DE, this barrier shall remain subject to
interrupt-first arbitration at the EX-entry boundary in [interfaces, Section 4](uqu_spec.interfaces.md#4-external-machine-interrupt-sources). A
recognized DE exception shall not block an eligible interrupt from starting
or completing its drain. If interrupt entry discards the DE instruction, its
exception metadata and barrier shall also be discarded; it shall be fetched
again at the saved PC after return. An exception token already in EX/MEM/WB
shall retain priority over interrupt entry under the rules below.

The faulting instruction shall carry valid exception metadata, including its
PC, selected cause, and required trap-value information, through the remaining
pipeline stages to WB. It shall perform no further ordinary execution or
side-effecting work: no normal register/CSR write, new data-memory request, or
new offload shall be generated for the exception-marked instruction. Already
accepted memory transactions shall still receive their required completion
handling. Exception metadata shall remain associated with its instruction
during stalls, and the marked instruction shall be allowed to advance as
older stages drain.

For an ECALL recognized in DE, instructions already in EX/MEM/WB are older and
shall finish. Younger instructions shall not follow the ECALL into normal
execution. For a fault recognized in MEM, younger EX/DE/IF work shall be
discarded or prevented from progressing immediately, rather than waiting for
the fault to reach WB.

At WB, once all older instructions have completed successfully, the faulting
instruction shall cause one trap-entry event. The controller shall coordinate
the required privileged-state updates and handler redirect using the recorded
metadata. The faulting instruction shall not retire normally or increment
`minstret`. A younger fault shall never override an older fault. An older
redirect or exception that discards a pending faulting instruction shall also
discard its metadata and barrier. Buffered speculative fetch errors shall not
activate this policy merely because a bus response reports an error; their
association with live instructions and wrong-path removal shall follow
[architecture, Section 15](uqu_spec.arch.md#15-aligned-instruction-fetch-and-internal-assembly).

Before asserting a new `dmem` request, the core shall ensure that every older
instruction has either completed successfully or is proven unable to raise a
subsequent synchronous exception. A younger MEM instruction shall wait if an
older WB instruction still has unresolved fault status, including an offloaded
instruction awaiting required completion. A known older exception shall block
the request immediately, including on the cycle the exception becomes known.
An older instruction's successful resolution may permit the younger request
in that same cycle when the interface timing requirements are met; retirement
alone shall not be required for an instruction already proven fault-free.

This permission gate shall cover both reads and writes, since a data read may
access a device with side effects. It shall be based on instruction age: a
younger pending fault shall not prevent an older memory instruction from
finishing. The core shall prevent unsafe requests before external acceptance;
a later flush shall not be treated as a way to undo an accepted store or
device access. Error-side-effect guarantees for the faulting transaction itself
remain subject to the memory-system contract in [architecture, Section 9](uqu_spec.arch.md#9-precise-synchronous-exceptions).

Any future custom shared-LSU accesses shall preserve the same permission gate;
that feature shall be deferred under [interfaces, Section 5.1](uqu_spec.interfaces.md#51-initial-standard-only-scope-and-deferred-memory-features). Independently connected
coprocessor memory paths shall preserve equivalent protection against effects
from younger or killed instructions through their system-integration contract,
without additional core/CV-X-IF signals. Speculative custom computation may
continue under the existing standard commit/kill rules.

Verification shall cover early ECALL/illegal-instruction containment, a MEM
fault with younger EX work, older WB fault resolution while a younger memory
instruction waits, stores and side-effecting reads, and removal of wrong-path
exception metadata without trap entry.

## 10. Direct and vectored trap dispatch

**Status:** Agreed

The machine trap-vector CSR `mtvec` shall support both standard modes:

| `mtvec.MODE` | Mode | Synchronous exception entry | Interrupt entry |
| --- | --- | --- | --- |
| `0` | Direct | `BASE` | `BASE` |
| `1` | Vectored | `BASE` | `BASE + 4 * cause` |

Here, `cause` is the interrupt cause number, excluding the interrupt flag in
`mcause`. Vectored entries are spaced four bytes apart, including when the C
extension is enabled. Both modes shall support every four-byte-aligned 32-bit
BASE address: all BASE bits (`mtvec[31:2]`) shall be writable, with no additional
Vectored-mode alignment restriction. The implementation shall compute the full
`BASE + 4 * cause` interrupt target rather than constrain BASE to simplify the
target calculation. This support does not add interrupt sources beyond those
specified in [interfaces, Section 4](uqu_spec.interfaces.md#4-external-machine-interrupt-sources).

`mtvec` shall reset to `32'h00000000`: Direct mode with BASE zero, independently
of the reset entry address input. Firmware shall install its desired trap-vector
address before enabling interrupts. Synchronous exceptions occurring before
that initialization shall enter at address zero.

For an otherwise permitted CSR write, MODE values `0` and `1` shall be retained.
Unsupported MODE values `2` and `3` shall be mapped to Direct (`0`), while the
written BASE bits shall be accepted unchanged. The resulting stored value shall
be returned by subsequent reads; this mapping shall not depend on the previous
MODE. An unsupported MODE value shall not itself cause an exception. Normal CSR
privilege and access checks shall remain applicable.

This defines trap entry addresses without prescribing software handler layout
beyond the architectural entry requirements. See the
[RISC-V `mtvec` specification](https://docs.riscv.org/reference/isa/priv/machine.html#machine-trap-vector-base-address-mtvec-register).

## 11. WFI as a no-op

**Status:** Agreed

When permitted by the applicable privilege rules, `WFI` shall execute as a no-op
in the baseline implementation. It shall retire normally and advance execution
to the following instruction without entering a wait state, pausing fetch for
sleep, or requesting clock gating. Normal pipeline hazards and trap handling
shall still apply.

`mstatus.TW` (Timeout Wait) shall reset to zero. With `ISA_UMODE = 1`, M-mode
software shall be able to write it to either zero or one. With `ISA_UMODE = 0`, it
shall be hardwired to zero and otherwise permitted writes shall be ignored.

| Execution privilege | `mstatus.TW` | Required WFI behavior |
| --- | --- | --- |
| M-mode | Either value | Execute as a no-op. |
| U-mode, when enabled | `0` | Execute as a no-op. |
| U-mode, when enabled | `1` | Raise an illegal-instruction exception immediately, without a timeout counter or normal retirement. |

A trapped U-mode `WFI` shall follow the normal early exception containment and
WB trap-entry policy in [architecture, Section 9.2](uqu_spec.arch.md#92-early-exception-containment-and-wb-trap-entry). `TW` shall not affect M-mode `WFI`.
This U-mode permission and immediate-interception policy is permitted by the
selected privileged ISA. The ISA also permits a no-op implementation; see the
[RISC-V WFI specification](https://docs.riscv.org/reference/isa/priv/machine.html).

## 12. Machine cycle and instruction-retirement counters

**Status:** Agreed

The core shall implement the standard machine-mode performance counters:

| Counter | Meaning | RV32 CSR access |
| --- | --- | --- |
| `mcycle` | Core clock cycles, including pipeline stall cycles when counting is enabled. | `mcycle` for bits 31:0; `mcycleh` for bits 63:32. |
| `minstret` | Instructions retired when counting is enabled. | `minstret` for bits 31:0; `minstreth` for bits 63:32. |

Both counters shall have 64-bit precision and support machine-mode writes under
the selected privileged ISA's rules. Faulting and discarded instructions shall
not count as retired; a successfully completed custom instruction shall count
once. See the
[RISC-V hardware performance monitor specification](https://docs.riscv.org/reference/isa/priv/machine.html).

Both 64-bit counters shall reset to zero. The core shall implement the machine
counter-inhibit CSR `mcountinhibit` with M-mode-writable `CY` and `IR` bits:

| Inhibit bit | Value `0` | Value `1` |
| --- | --- | --- |
| `CY` | `mcycle` increments each core clock cycle. | Freeze automatic cycle counting. |
| `IR` | `minstret` increments for successfully retired instructions. | Freeze automatic retirement counting. |

Both inhibit bits shall reset to zero, so counting shall be enabled after reset.
`CY` (bit 0) and `IR` (bit 2) shall be the only writable bits in
`mcountinhibit`. All other bits, including the unused `HPM3` through `HPM31`
controls and bit 1, shall read zero and ignore otherwise permitted writes.
These constant fields shall require no writable storage.
Inhibition shall control automatic counting, without disabling otherwise
permitted explicit counter reads or writes. Counter writes and changes to
inhibit control shall follow the pinned ISA's update-ordering rules and the
serialized WB CSR execution policy in [architecture, Section 18](uqu_spec.arch.md#18-native-csr-instruction-execution).

These machine counters and inhibit controls shall remain implemented with either
value of `ISA_UMODE`. Performance monitoring in the first specification draft shall
be limited to cycle and retired-instruction counts. Additional event counters,
such as branch or stall counters, shall be deferred to a later revision; no
additional event-counting storage, selection logic, or configuration parameters
shall be required by this draft.

The unused machine HPM counter CSRs `mhpmcounter3` through `mhpmcounter31`,
their RV32 high halves `mhpmcounter3h` through `mhpmcounter31h`, and event
selectors `mhpmevent3` through `mhpmevent31` shall return zero on permitted
reads. Otherwise permitted writes shall be ignored without raising an exception
solely because these registers are hardwired to zero. They shall require no
counter or event-selector storage. Normal CSR privilege and access checks shall
still apply. This is the constant-zero implementation permitted by the
[RISC-V hardware performance monitor specification](https://docs.riscv.org/reference/isa/priv/machine.html).
Read-only counter views and U-mode access control are defined in [architecture, Section 13](uqu_spec.arch.md#13-user-visible-counters-and-firmware-emulated-time).

## 13. User-visible counters and firmware-emulated time

**Status:** Counter aliases and access policy agreed; firmware time-source details TBD

With either value of `ISA_UMODE`, the core shall provide the read-only
`cycle`/`cycleh` and `instret`/`instreth` CSR aliases of the corresponding machine
counters. These aliases shall refer to the same underlying counter storage, not
independent counters. M-mode reads shall remain permitted in both M-only and
M+U configurations, independently of `mcounteren`. Writes to these read-only
aliases shall follow the normal CSR access checks; M-mode software shall use
the writable machine-counter CSRs to change counter values.

With either value of `ISA_UMODE`, the read-only `hpmcounter3` through
`hpmcounter31` aliases and their RV32 high halves, `hpmcounter3h` through
`hpmcounter31h`, shall be mapped. M-mode reads shall return zero, matching
the constant-zero machine HPM counters in [architecture, Section 12](uqu_spec.arch.md#12-machine-cycle-and-instruction-retirement-counters), without requiring
additional storage. With `ISA_UMODE = 1`, U-mode reads shall raise an
illegal-instruction exception because the corresponding `mcounteren.HPMn`
permissions are hardwired to zero. Any access requesting a write to these
read-only aliases shall raise an illegal-instruction exception. Normal CSR
privilege checks and Zicsr read/write suppression shall apply.

With `ISA_UMODE = 0`, `mcounteren` (`12'h306`) shall be absent. Explicit CSR
accesses to that address shall raise an illegal-instruction exception under
the unmapped-CSR policy in [architecture, Section 18](uqu_spec.arch.md#18-native-csr-instruction-execution). This shall not remove or inhibit the
machine counters, `mcountinhibit`, or the read-only counter aliases available
to M-mode software.

With `ISA_UMODE = 1`, M-mode shall control U-mode reads through `mcounteren.CY` and `.IR`. A U-mode read
whose corresponding enable bit is clear shall raise an illegal-instruction
exception. These permission bits control access, rather than whether the
underlying counters advance.

With `ISA_UMODE = 1`, `mcounteren.CY` and `.IR` shall reset to zero and shall be
writable by M-mode software. After reset, U-mode reads of `cycle`/`cycleh` and
`instret`/`instreth` shall therefore trap until firmware enables the corresponding
permission bit. This reset state shall not inhibit the underlying counters;
automatic counting shall follow `mcountinhibit` as defined in [architecture, Section 12](uqu_spec.arch.md#12-machine-cycle-and-instruction-retirement-counters).

With `ISA_UMODE = 1`, `CY` (bit 0) and `IR` (bit 2) shall be the only writable
bits in `mcounteren`. All other bits, including `TM` and the unused `HPM3`
through `HPM31` permissions, shall read zero and ignore otherwise permitted
writes. These constant fields shall require no writable storage. U-mode
accesses governed by the hardwired-zero HPM permissions shall therefore trap
as illegal instructions. Normal CSR privilege checks shall remain in effect.

The baseline shall omit hardware `time` and `timeh` CSR support and shall not
require a dedicated timer-value input. Reads of these unimplemented CSRs shall
raise an illegal-instruction exception. With `ISA_UMODE = 1`, `mcounteren.TM`
shall be read-only zero.
M-mode firmware may emulate time reads using the external memory-mapped timer;
that firmware is outside the core and is optional. The machine timer interrupt
input remains supported independently of time-CSR implementation.

Full Zicntr includes `time` as well as `cycle` and `instret`. The core shall
therefore not claim complete hardware Zicntr support. An execution environment
may provide the missing time behavior through emulation, as permitted by the
[RISC-V counter-access rules](https://docs.riscv.org/reference/isa/priv/machine.html).
See also the [Zicntr definition](https://docs.riscv.org/reference/isa/unpriv/counters.html).

Since `ISA_UMODE` defaults to `1`, the default configuration shall include M-controlled
U-mode access to cycle and instruction-retirement counters. Firmware time-source
details remain TBD. Disabling U-mode shall retain the read-only aliases for
M-mode software.

## 14. Little-endian byte ordering

**Status:** Agreed

The core shall support little-endian data accesses only, in both M-mode and
U-mode when implemented. There shall be no selectable big-endian mode. Any
implemented architectural endianness-control fields shall be read-only zero.
Instruction parcels shall also follow the RISC-V little-endian encoding rules.

For a 32-bit bus word with aligned byte address `A`, data bits `[7:0]` correspond
to address `A`, `[15:8]` to `A + 1`, `[23:16]` to `A + 2`, and `[31:24]` to
`A + 3`. `dmem` byte-enable bit `i` shall select the corresponding eight-bit data
lane `i`. This defines lane ordering without requiring every data request's
effective byte address to be word-aligned. The external `dmem` address shall
always be word-aligned as defined in [interfaces, Section 1](uqu_spec.interfaces.md#1-external-instruction-and-data-memories); natural alignment of the
instruction's effective address is defined in [architecture, Section 7](uqu_spec.arch.md#7-trap-on-misaligned-data-accesses).

Let `offset = effective_addr[1:0]`. Native loads and stores shall use these
byte enables on the containing word:

| Access size | Allowed offset | `dmem` byte enables |
| --- | --- | --- |
| Byte | `0`, `1`, `2`, or `3` | `4'b0001 << offset` |
| Halfword | `0` or `2` | `4'b0011 << offset` |
| Word | `0` | `4'b1111` |

For stores, the source value's low byte, halfword, or word shall be placed in
the enabled lanes, shifted left by `8 * offset` bits. Only enabled lanes shall
be written. For loads, the selected bytes shall be returned in their normal
lanes within the 32-bit response, and the LSU shall extract and sign- or
zero-extend the value as required by the instruction. Unselected response lanes
shall not contribute to the architectural load result. Zfinx software shall
use ordinary `LW`/`SW` for single-precision floating-point bit patterns, following
the same word-access convention. Full-F `FLW`/`FSW` support remains deferred.

For example, a byte store of `8'hAA` to effective address `32'h00001001` shall
use bus address `32'h00001000`, byte enables `4'b0010`, and `8'hAA` in write-data
bits `[15:8]` (for example, `32'h0000AA00`). The original effective address
`32'h00001001` shall remain available for the instruction's fault reporting.

For example, storing the word `32'h11223344` at aligned address `A` shall place
bytes `44`, `33`, `22`, and `11` at increasing byte addresses. See the
[RISC-V load/store byte-ordering rules](https://docs.riscv.org/reference/isa/unpriv/rv32.html#load-and-store-instructions).

## 15. Aligned instruction fetch and internal assembly

**Status:** Agreed

Every `imem` request shall use a four-byte-aligned address (`addr[1:0] = 0`) and
return one 32-bit word. The external memory system shall not be required to
return an assembled instruction starting at a non-word-aligned address.

The core shall include an internal prefetch/alignment buffer that retains fetched
words or unused halfwords for instruction assembly and reuse. Instruction PCs
shall obey the configured ISA alignment: four bytes with `ISA_C = 0`, or two bytes
with `ISA_C = 1`. When C is enabled, the buffer shall select 16-bit instructions and
assemble 32-bit instructions that begin in the upper halfword of a fetched word
using the lower halfword of the next word. If that next word is not yet
available, instruction delivery shall wait for it.

For example, a 32-bit instruction at `0x1002` shall be assembled from the upper
halfword of the word fetched at `0x1000` and the lower halfword of the word
fetched at `0x1004`. Already fetched instruction data shall be reusable without
issuing a separate memory request for each instruction.

The microarchitecture parameter `MUA_IF_BUFFER_WORDS` shall select the buffer
capacity in 32-bit fetched words and shall default to `2`. The default shall
provide two word slots for instruction delivery, reuse, and compressed-instruction
assembly. Any integer capacity of at least two shall be supported, including
non-power-of-two values, with either value of `ISA_C`. Values below two and
non-integer settings shall fail configuration validation before simulation or
synthesis. Buffer indexing, occupancy, capacity reservation, and wraparound
shall work for the selected capacity without assuming a power-of-two depth.
Each supported hardware YAML configuration shall set its value explicitly.
Engine request/completion storage is additional to this FIFO capacity, as
defined in Section 15.4.

Buffering shall preserve the baseline limit of two outstanding `imem` requests,
independently of the selected depth. Requests shall reserve response capacity
as required in [interfaces, Section 1](uqu_spec.interfaces.md#1-external-instruction-and-data-memories). Increasing buffer depth shall not increase the
number of permitted outstanding requests. The buffer shall preserve the
instruction PC, length, and fault information needed for correct execution and
tracing. Compressed decoding is defined in [architecture, Section 15.1](uqu_spec.arch.md#151-configurable-compressed-instruction-decoding).
Selected-word assembly and fault portions are defined in Section 15.3; the
fetched-word buffer and prefetch fixture are defined in Section 15.4. Production
IF and accepted redirect handling are defined in Section 15.5; full-core event
arbitration is connected in Section 3.13.

Fetch shall continue filling available buffer space during downstream pipeline
stalls. A downstream stall alone shall not suppress new instruction requests:
request generation shall instead depend on reserved/free buffer capacity, the
two-outstanding-request limit, and applicable control-flow and synchronization
restrictions. Without a predicted redirect, prefetch shall follow sequential
word addresses. Buffer filling shall not advance stalled decode or execution
instructions.

With `MUA_BRANCH_PREDICTOR` set to `none`, recognizing an unresolved branch or
jump in DE shall stop further requests until resolution, as required in
[architecture, Section 5](uqu_spec.arch.md#5-configurable-branch-prediction). This shall prevent starting further requests, without withdrawing
one already asserted. Redirects and flushes shall invalidate affected buffered
data; an asserted request awaiting grant shall retain its payload and finish
the handshake under [interfaces, Section 1](uqu_spec.interfaces.md#1-external-instruction-and-data-memories). Accepted requests shall still complete and stale
responses shall be accepted and discarded. Fetch shall resume along the corrected
stream when capacity and transaction state permit. A stale request awaiting
grant or completion can therefore delay issuing the corrected fetch.

Prefetched error status shall remain associated with its fetched data. An
error on discarded or unused speculative data shall not by itself cause an
architectural trap; precise fault handling shall follow [architecture, Section 9](uqu_spec.arch.md#9-precise-synchronous-exceptions) and [architecture, Section 9.1](uqu_spec.arch.md#91-informative-machine-trap-value). Integration shall ensure that speculative instruction reads, including
reads beyond instructions ultimately executed, do not cause device read side
effects. Such accesses may return errors under the agreed memory contract.

An existing reference is the
[CV32E40P instruction-fetch design](https://docs.openhwgroup.org/projects/cv32e40p-user-manual/en/latest/instruction_fetch.html),
which uses word-aligned prefetches and internal handling of halfword-aligned
instructions. Its buffer depth and outstanding-request count do not prescribe
those choices for uquintus.

### 15.1. Configurable compressed-instruction decoding

**Status:** Three strategies implemented in IF/DE, checked across actual
parent-owned boundary storage and integrated into the core

`ISA_C` selects the software-visible extension. Two independent elaboration
selectors configure its implementation without changing the ISA:

| `MUA_C_IMPL` | `MUA_C_DECOMPRESS_STAGE` | Datapath |
| --- | --- | --- |
| `decompress` | `if` (default) | IF selection/assembly → decompressor → IF/DE → main decoder. |
| `decompress` | `de` | IF selection/assembly → IF/DE → decompressor → main decoder. |
| `decode_compressed` | Inactive, but explicitly set | IF selection/assembly → IF/DE → parallel native/compressed decoders → control selection. |

Both selectors shall be inactive when `ISA_C = 0`, with no compressed-decode
hardware retained. Inactive labels shall still be valid and explicitly set in
hardware configurations. Numeric values and defaults are defined in Section 2.2
and `config/selectors.json`. Selecting a strategy shall not add a pipeline stage
or inherently add an instruction cycle. Timing/area evaluation shall compare
complete paths and boundary register costs rather than assume a winner.

`uqu_decompressor` shall remain a separate stateless Verilog-2005 module,
independent of placement. It expands supported 16-bit instructions into 32-bit
base instructions and passes native words unchanged. Its initial/default
placement is IF, after instruction selection/assembly and before IF/DE.
DE placement puts expansion ahead of decoding, register reads, hazard resolution
and branch computation; it may reduce duplicated instruction storage at IF/DE
by registering original bits and deriving the expanded word combinationally.
The prefetch buffer shall store fetched words, not expanded instructions.

`uqu_decoder_c` shall decode supported integer RV32C encodings directly into
the same register-use, immediate, FU, LSU, branch, WB and system controls as
`uqu_decoder`. It shall not construct an intermediate base instruction or
instantiate the decompressor/main decoder. In this strategy, the two full
recognition paths operate in parallel in DE and `uqu_decoder_select` selects
controls from the compressed path for a native compressed token. Selection
shall depend on original length metadata, not an XIF acceptance response.
Operand selection, hazards, runtime checks, branch computation and retirement
remain shared. Recognized compressed instructions using unavailable RV32E
registers shall remain native illegal instructions, never extension overrides.

The IF/DE payload shall follow the selected strategy:

- With `decompress/if`, IF shall preserve the normalized instruction alongside
  original bits, length and fetch/expansion fault metadata. It shall convert an
  unsupported compressed encoding into a cause-2 token with original bits as
  tval, unless an earlier fetch fault applies.
- With `decompress/de` or `decode_compressed`, IF shall retain the original selected
  instruction and fetch metadata. The DE adapter consumes `original_instr_i`
  for native compressed decoding; `instr_i` can share the same parent storage.
  DE shall generate compressed legality faults. IF still determines original
  two-/four-byte length from the prefix for selection and sequential fetching.

All strategies shall preserve original PC, bits and length through the pipeline.
Downstream links and sequential PCs shall use original length: compressed calls
link to PC+2, ordinary calls to PC+4. Original compressed bits shall be
zero-extended for `mtval` and tracing. Fetch faults take priority over compressed
legality; unsupported compressed words shall not execute or be sent raw over
XIF's 32-bit issue channel. A compressed-marked token presented to either DE
compressed path with a native 32-bit prefix shall fault rather than execute.

The decompressor's interface is `instr_i[31:0]` to `instr_o[31:0]`,
`original_instr_o[31:0]`, `compressed_o`, `illegal_o` and advisory `hint_o`.
It owns no clock, reset, handshake, PC or pipeline storage. Unsupported
compressed words yield zero normalized bits and assert `illegal_o`; with C
disabled, both words pass unchanged and all flags are zero. Native 32-bit
legality belongs to the main decoder.

Both implementations shall support integer RV32C and its HINT encodings under
[C version 2.0](https://docs.riscv.org/reference/isa/v20260120/unpriv/c-st-ext.html).
HINT register fields shall retain their corresponding base-operation meaning
for RV32E checks; a HINT annotation shall not bypass register legality.
Canonical C.NOP shall expand normally without setting the decompressor's
noncanonical HINT flag. RV64-only forms, reserved encodings, RV32 custom shifts
with shamt[5]=1 and compressed FP transfers remain unsupported. Zfinx does not
enable compressed FP transfers. The direct decoder need not emit an expanded
instruction or a HINT annotation.

DE shall retain the native/XIF ownership rules in
[interfaces, Section 5](uqu_spec.interfaces.md#5-cv-x-if-custom-extension-interface).
An extension-expanded compressed token marked `xif_force_i` shall bypass the
native compressed paths in every strategy and offer its supplied 32-bit
`instr_i` to XIF, preserving the original bits and length. This remains
core-internal origin metadata, with no added coprocessor signals. The standard
compressed XIF channel and frontend translation/ownership integration are still
pending; these native decoding choices do not implement that channel.

The [decompressor/strategy guide](../verif/sim/decompressor/README.md),
[direct decoder guide](../verif/sim/decode_c/README.md) and
[DE guide](../verif/sim/de/README.md) define concrete ports and regressions.

### 15.2. Instruction-word fetch engine and core-owned PMP

`src/uquintus/uqu_ifetch.v` is the IF-owned, read-only word transaction engine.
Its [component guide](../verif/sim/ifetch/README.md) defines exact ports and
timing. It owns a private request holding register with a combinational bypass,
two ordered outstanding transactions and two shared completion reservations,
with optional empty-queue result fall-through. It does not own the prefetch
buffer, instruction aligner or core-parent IF/DE register. It has no ISA, prediction,
PMP or compressed-decode parameters.

The requester shall present a containing-word address through `req_addr_i`;
the engine shall capture `{req_addr_i[31:2],2'b00}` and ignore the low bits.
This operation shall not replace instruction-PC alignment checking. The core
shall check that same aligned four-byte word for execute permission using the
IF port of its existing shared `uqu_pmp`, with fetch privilege derived by IF/core.
The resulting denial shall reach `req_access_fault_i` before native acceptance.
The MEM parent shall independently use the other checker port for LSU address,
size, R/W access and effective privilege. PMP configuration/address state shall
connect only to the core-owned checker; neither engine shall instantiate PMP
or expose privilege attributes on the memory bus.

With the request slot empty, an allowed request shall reach OBI in its first
eligible cycle, without a mandatory request-register edge. Permission, protection
and reserved completion capacity must be available before presentation. An older
transaction need not have responded before another request is presented.
Immediate grant shall create one pending transaction without duplicating it in the request slot.
A delayed grant shall retain the presented request/address. Other accepted work
may queue privately until permission/capacity is available. Native frontend
acceptance remains distinct from OBI grant and from instruction retirement.

This aligns imem and dmem request presentation: both support combinational
request/grant and retain stalled payloads through ordinary flush. IF keeps its
registered redirect/fetch pointer, registered response slots and downstream word
FIFO. Section 15.4 optionally bypasses the redirect pointer and word storage,
and optionally forwards an arriving response around an empty result queue. The idle imem address is unspecified and shall not be forced to zero by
request masking. Interface timing shall account for the new combinational
address/protection/request path.

A denied request shall produce a registered error word without asserting the
bus. An allowed request may wait privately for `request_permit_i`, separately
from protection. Once presented on OBI, request/address shall remain stable
through stalls, permission changes and flush until grant. One response slot
shall be reserved, grant/response waits shall have no timeout, and each response
shall be captured regardless of consumer readiness. `res_valid_o`, aligned
`res_addr_o`, `res_data_o` and `res_error_o` shall retain the completion until
consumed or discarded. Bus errors shall be sampled only with response valid;
response-data fall-through shall be enabled only by the `ifetch_result` policy
in Section 15.4. Data shall be zero on
an error, and all result fields zero while invalid.

Flush shall cancel private permission waits or retained results, but an already
presented request shall still finish its handshake and drain its response.
Discarded words, including their errors, shall produce no result or trap.
Reset shall clear only transaction control under the coordinated bus-reset
contract. IF/core shall own redirect targets, invalidation and request holds.
The buffer/aligner shall associate each word error with a surviving
instruction and its faulting byte portion before generating cause 1; a word
error alone shall not perform architectural trap entry.

The [shared-PMP fixture](../verif/sim/ifetch_pmp/README.md) connects exactly one
core checker to the real ifetch and LSU engines, checking execute versus R/W
permissions, independent privilege, concurrent bus progress, retained outcomes
and discarded IF error responses. Standalone ifetch tests cover permission,
bus waits/errors, backpressure, killed drains and reset. The aligner is defined
in Section 15.3 and buffering in Section 15.4. The prefetch fixture combines
them; production IF is defined in Section 15.5 and full-core integration in
Section 3.13.

### 15.3. Stateless instruction aligner

`src/uquintus/uqu_if_aligner.v` shall select one original instruction from the
word containing `pc_i` and its consecutive successor. Its sole parameter shall
be `ISA_C`, default zero. The [component guide](../verif/sim/if_aligner/README.md)
defines its exact interface, consumption rules and byte-window regression.
The module shall own no state, buffer, PMP checker, bus transaction or decoder.
The parent shall guarantee the supplied words' address association and retain
PC, word data/errors and pipeline storage until their applicable transfers.

With C disabled, valid aligned PCs shall select a complete 32-bit word without
using prefix or successor inputs. With C enabled, low prefix bits shall select
two or four original bytes. A 32-bit instruction at an upper-halfword PC shall
join that halfword with the next word's lower halfword; delivery shall wait if
the successor is unavailable. Short instructions shall be zero-extended and
shall not require a second word. Compressed legality and all expansion/direct
decode strategy choices remain downstream. Unsupported longer prefixes shall
deliver the core's first 32-bit instruction window, not enable longer execution.

The aligner shall expose candidate validity, original bits, compressed status,
sequential next PC, whether the head word can be released and whether a second
word is needed. The parent shall apply PC/word-consumption suggestions only on
an accepted transfer. Low-halfword compressed instructions shall retain their
word; all other successful selections shall release exactly one head word,
retaining an unused upper halfword of a successor when applicable. Sequential
PC arithmetic shall wrap at 32 bits.

A valid first-word error shall immediately yield an instruction-access-fault
token with cause 1 and tval equal to the original PC, without trusting its data
or waiting for a successor. A successor error shall matter only for a crossing
instruction, with tval equal to PC+2, including wraparound. Invalid-word error
inputs and errors on unused successor data shall be ignored. Incomplete inputs
shall wait without producing a valid instruction/fault token. Instruction bytes
and sequential next PC shall remain unqualified lookahead from the supplied
window, independent of availability, validity and errors. They shall be consumed
only for a successful transfer. Faults shall clear compressed status and propose
no word consumption; the parent shall retain PC and supply zero architectural
instruction/length placeholders while preserving fault metadata. After fault transfer the
parent shall contain it and prevent repeated delivery until redirect/flush.

Misaligned input PCs shall assert a diagnostic and suppress output validity;
the aligner shall not create a replacement architectural misalignment trap.
Branch/jump alignment exceptions remain with their originating DE instruction,
and boot/return/debug PC validation retains its existing ownership. No clock,
reset, ready input or internal acceptance tracking belongs to the aligner.

The implementation and regressions cover C-disabled/enabled selection, all
16-bit prefixes at both halfword positions, missing/error word combinations,
informative fault portions, wraparound, and mixed-length stream consumption
under stalls. Fetch/buffer/aligner integration is covered in Section 15.4;
production IF is implemented in Section 15.5. Core RVFI, ELF and scoped Spike
regressions add architectural observations as described in the verification
specification; formal proofs remain deferred.

### 15.4. Fetched-word buffer and prefetch integration

`src/uquintus/uqu_if_buffer.v` shall store raw aligned fetched words in FIFO
order, retaining address, data and word-level error. Its sole parameter shall
be `MUA_IF_BUFFER_WORDS`, with the capacity rules in Section 15. The same storage
shall serve C-disabled and C-enabled configurations and all compressed-decoding
strategies. The [component guide](../verif/sim/if_buffer/README.md) defines ports
and cycle behavior. The FIFO shall expose its oldest two entries independently
of new input data; it shall not provide an empty combinational bypass.

An input valid/ready handshake shall insert one word. A parent-qualified pop
shall release at most one existing head. Empty pops shall do nothing, including
when an input is accepted on that edge. Full queues shall support simultaneous
head removal and tail insertion. Head/tail pointers shall wrap explicitly at
the configured depth, including non-power-of-two depths. Invalid read windows
shall expose zero address/error fields, while data remains unqualified stored-byte
lookahead; error words shall expose zero data. Reset and flush
shall invalidate control only, without resetting payload arrays. During reset
or flush, input readiness and output validities shall be suppressed.

The FIFO shall not own an instruction PC, fetch-address generator, redirect
policy, instruction decoder, PMP checker or bus interface. IF control shall
ensure the oldest word contains the current instruction PC and the second word
is its consecutive successor before supplying the aligner. The parent shall
pop only when an instruction transfer consumes the old head according to
the aligner's suggestion; a low-half compressed instruction shall retain it.
Fault words shall remain associated with their original addresses until used
or discarded. Only the aligner shall turn selected fetch errors into tokens.

IF shall offer native fetches while enabled and the word FIFO has capacity,
including space released by a qualified simultaneous pop. Engine readiness
shall allow acceptance while earlier work is busy. The engine shall reserve
its own completion capacity before presenting each non-backpressurable OBI
request; it shall retain registered results when the word FIFO is full.
`MUA_IF_BUFFER_WORDS` shall configure only the word FIFO, with up to three
additional accepted words retained across engine request, transaction and
completion roles. Native acceptance shall not promise an unavailable FIFO slot.
This supersedes the initial implicit single-slot reservation scheme.

The engine shall track up to two outstanding granted requests in order,
retaining their word addresses and killed status. Granted transactions plus
registered results shall occupy at most two reservations; a presented ungranted
request shall reserve another available place within that same limit. Current
response validity shall not feed request admission or its occupancy decision.
A stored result consumed on this edge may release capacity for a new request.
The response of an older transaction may overlap a new request's grant.
Completion storage shall remain registered; `ifetch_result` may forward a live
response only when that storage is empty. Under immediate grants, one-cycle
responses, permission
and continuous delivery, IF shall sustain one fetched word per cycle after
startup. Initial fetch latency and variable-latency memory behavior remain
separate from this throughput requirement. Fetch request turnover shall not
require a combinational response-valid-to-request dependency. Optional combined
response/word-buffer fall-through can still expose an indirect path through
alignment, decoding, prediction or fault containment; integration timing shall
cover the selected policy.

`MUA_REDIRECT_BYPASS` shall select these independently combinable policies:

| YAML selector | RTL encoding | Word-FIFO bypass | Same-cycle redirect request | Result bypass |
| --- | --- | --- | --- | --- |
| `none` | 0 | Disabled | Disabled | Disabled |
| `if_buffer` | 1 | Enabled | Disabled | Disabled |
| `redirect_request` | 2 | Disabled | Enabled | Disabled |
| `if_buffer+redirect_request` | 3 | Enabled | Enabled | Disabled |
| `ifetch_result` | 4 | Disabled | Disabled | Enabled |
| `if_buffer+ifetch_result` | 5 | Enabled | Disabled | Enabled |
| `redirect_request+ifetch_result` | 6 | Disabled | Enabled | Enabled |
| `if_buffer+redirect_request+ifetch_result` | 7 | Enabled | Enabled | Enabled |

Default to `none` and reject other values. Numeric encodings and Verilog macros
shall come from the shared selector catalog. Bit 0 enables the word bypass,
bit 1 the request bypass, and bit 2 the result bypass. Canonical YAML ordering
is `if_buffer`, then `redirect_request`, then `ifetch_result`; absent policies
are omitted. Modes 4–7 enable the result bypass independently of the other two.
The IF-owned `uqu_if_bypass` shall wrap the unchanged FIFO; its policy bit
exposes an ifetch completion directly
when the first word window is empty. With exactly one stored word, the incoming
completion may also supply the second window for a crossing RV32C instruction.
The word-delivery policy shall be independent of C and predictor settings and
apply to every eligible gap including boot/refill.

A live head consumed on the current edge shall not also be inserted into the
FIFO. A live head that is not fully consumed shall be retained with its
address/data/error, including a low-half C instruction or a downstream stall.
A live second word shall be stored even when the old head is removed, retaining
its remaining halfword after a crossing instruction. Input readiness shall
remain the FIFO's capacity/qualified-pop handshake; bypass must not overrun a
full queue. Reset/global flush shall mask live outputs, while synchronous
prediction clear shall allow the transferring token to remain visible before
discarding old stream state at the edge. Error words shall expose zero data.
The wrapper shall add no sequential state or FIFO slots.

The fetch engine shall distinguish global `flush_i`, which immediately masks
result validity, from local synchronous `clear_i`, which cancels
old work at the edge while leaving the current stored or live result visible.
IF shall assert that clear for an accepted predicted redirect. This breaks a
potential valid→prediction→flush→valid combinational loop when the instruction
uses a live word window. Both invalidations shall preserve presented requests
through grant and discard killed responses; reset shall retain highest priority.
With `ifetch_result` enabled, an arriving response from the live, non-killed
pending transaction shall supply result validity, address, data and error in the
same cycle when the registered result queue is empty. It shall not overtake a
stored head, even when that head is popped now. A live result consumed on the
edge shall not be stored or advance queue pointers; a blocked live result shall
be captured once and remain stable until consumption. Bus errors shall zero
data. PMP-generated denials remain registered and shall never touch OBI.

Global flush/reset shall suppress live validity, and killed old responses shall
never be offered. Local clear shall not combinationally mask a live head: that
head may cause its own prediction clear. At the edge, clear cancels old storage
and responses while `replace_i` separately identifies new-stream requests.
An old live response may be consumed/discarded while a new target is granted on
the same edge, preserving generation ownership and the two-reservation limit.
The new target may also be granted before the old response arrives, if capacity
is available; killed transactions remain tracked until their ordered responses
are drained, including across repeated redirects.
Reservation/count updates shall subtract only stored pops and enqueue only
responses not consumed live. Backpressure shall never require holding OBI's
unbackpressurable response externally or add result storage slots.

With `redirect_request` enabled, IF shall offer the aligned target during an
accepted redirect, rather than waiting for the fetch pointer's register edge.
Local accepted IF predictions use their predicted target, or the aligned
continuation following an available replay prefix. External redirects require
`redirect_request_permit_i` from the parent. The core shall assert it only for
accepted DE corrections with unchanged privilege/PMP state, excluding older
WB recovery, traps and predictor invalidation. Trap, MRET, FENCE.I and PMP-write
recovery retain the registered route, so new state is visible before the check.
An accepted external redirect authorizes the replacement independently of the
old stream's `fetch_enable_i`; `request_permit_i` and target alignment still
apply. Misaligned targets shall produce the normal contained alignment fault,
without issuing a target-word request on this path.

The core-owned PMP shall check the replacement word with current fetch privilege
before bus presentation. `uqu_ifetch.replace_i`, together with flush/clear,
identifies `req_*` as new-stream work: cancel private old requests and old
completions, but never replace an old presented request before grant. An old
request granted on the redirect edge may free the holding slot for the new
request; its response must drain before the new bus transaction. A granted old
response may overlap a new target grant. A new ungranted request must retain
its address and protection decision through later redirects. Denied targets
shall queue registered errors and never assert a bus request. The fetch pointer
advances past a bypassed target only on native acceptance, avoiding duplicate
requests; if the slot is unavailable, normal post-redirect fetching retries it.

For an empty frontend, unchanged privilege/PMP, immediate grants, next-cycle
responses and no old transaction to drain, count the accepted redirect as cycle
0. Measured one-word target availability at IF/DE is:

| Policy | Target grant | Response arrival | Target available |
| --- | --- | --- | --- |
| `none` | 1 | 2 | 4 |
| `if_buffer` | 1 | 2 | 3 |
| `redirect_request` | 0 | 1 | 3 |
| `if_buffer+redirect_request` | 0 | 1 | 2 |
| `ifetch_result` | 1 | 2 | 3 |
| `if_buffer+ifetch_result` | 1 | 2 | 2 |
| `redirect_request+ifetch_result` | 0 | 1 | 2 |
| `if_buffer+redirect_request+ifetch_result` | 0 | 1 | 1 |

A crossing C32 target needs the second word and adds one cycle under continuous
next-cycle responses. Compressed halfword targets do not. Memory waits, an old
presented request, or a state-changing redirect can extend these timings.
The request bypass adds a path through DE resolution/target selection, PMP and
OBI request qualification. This requires mapped and physical timing assessment;
it does not promise unchanged frequency. With result bypass alone, the live
external response terminates at the registered word FIFO. Combining result and
word bypasses extends that input path through alignment, optional decompression
and prediction to IF/DE; adding request bypass may extend control to a new OBI
request. IF/DE remains an architectural pipeline boundary in every mode.
BTB replay may hide some or all refill latency, so its halfword budget should
be measured again rather than reduced unconditionally.
The [implementation guide](uqu_guide.impl.md#explore-frontend-and-forwarding-tradeoffs) describes controlled bypass/replay comparisons and their timing tradeoffs; measurements remain in generated flow reports.

The fetch address shall advance by four only on native acceptance; the
instruction PC shall advance only on accepted instruction transfer. Consumer
stalls alone shall not stop bounded prefetch filling. Already accepted younger
words may exist when a fetch fault becomes visible; they shall not create
architectural effects or survive invalidation.

On an accepted invalidation/redirect, the parent shall flush both engine and
FIFO, replace the instruction PC and sequential fetch pointer, and prevent any
discarded response from refilling the FIFO. Presented OBI requests shall still
finish and drain under Section 15.2. A replacement address may queue privately, but its bus request shall wait
until old granted work drains; a presented ungranted request shall retain its
address and be granted/drained before replacement work starts. A transferred fault shall be contained until redirect;
it shall not be delivered repeatedly or advance the instruction PC.

The [prefetch fixture](../verif/sim/if_prefetch/README.md) connects real fetch,
buffer and aligner RTL to a verification-only controller. Deque/byte-window
scoreboards check reservation, address association, independent fetch and
instruction progression, mixed-length reuse, response errors, discarded
transactions and repeated flushes. Capacities 2, 3, 4, 5 and 8 are exercised,
with C disabled/enabled for integration. This does not implement the production
IF stage or IF/DE storage. Production IF, expansion placement and the two
baseline prediction modes are implemented in Section 15.5. The core connects
privileged control and FENCE.I arbitration in Section 3.13; debug remains open.
PMP remains the one core-owned checker.

### 15.5. Instruction-fetch stage and parent boundary

`src/uquintus/uqu_stage_if.v` shall own the frontend instruction PC, sequential
word-fetch pointer, run state, fault-delivery containment and instances of
`uqu_ifetch`, `uqu_if_bypass` (owning `uqu_if_buffer`), `uqu_if_aligner`, `uqu_bpu` and, when selected, the IF
decompressor. It shall not own the IF/DE register, current privilege, PMP state
or checker, global event arbitration, architectural trap entry or DE branch
execution. The [stage guide](../verif/sim/if/README.md) defines exact ports and
tests. Its parameters shall be `ISA_C`, both compressed strategy selectors,
`MUA_BRANCH_PREDICTOR`, `MUA_BP_ENTRIES`, `MUA_BTB`, `MUA_BTB_ENTRIES`,
`MUA_BTB_IDATA_HWORDS`, `MUA_IF_BUFFER_WORDS` and `MUA_REDIRECT_BYPASS`. Optional `uqu_if_replay`
provides the protected cached instruction source defined in Section 5.2.

Stored instruction bytes, alignment/length arithmetic and read-only prediction
lookup shall run independently of late delivery/flush qualification. Replay
presence shall describe the stored head until its synchronous cancellation edge;
global IF validity shall suppress delivery immediately. The shared replay PMP
query shall continuously describe the current aligned PC and privilege, with its
decision consumed only for live replay. Token transfer, prediction retention,
redirects, replay starts, training and architectural fault/payload observations
shall retain their validity and fault checks. These lookahead paths shall add no
pipeline stage, storage or bus transaction and shall not authorize effects.

Each active reset edge shall establish a running frontend at the aligned
`boot_addr_i` under the core boot contract. Later boot-input changes shall not
redirect it. An accepted `redirect_valid_i` shall immediately suppress old
delivery and old-stream native acceptance, invalidate the buffer/fetch engine and
install `redirect_addr_i` as the instruction PC with its containing word as
the fetch pointer (advanced by four if its new-stream request was accepted
on that edge under Section 15.4). Repeated redirects shall replace that target while old bus
work drains. A plain `flush_i` shall invalidate and stop until a redirect, so
it cannot resume an unspecified old stream. Reset shall take priority over
redirect, redirect over plain flush, and all over ordinary transfers. A
presented request shall still retain its address through grant and drain under
Section 15.2; replacement native acceptance shall wait for engine readiness.

`fetch_enable_i` shall control ordinary new native acceptance and presentation of private
requests, independently of downstream readiness. An explicitly authorized
external redirect-request bypass is the Section 15.4 exception. `request_permit_i` shall add
private bus-presentation permission, without preventing native PMP denial.
Neither shall retract a presented request. In `none` mode, `branch_pending_i`
shall likewise stop new requests/private presentation for a recognized unresolved
DE branch/jump. `static_not_taken` shall ignore that branch hold and continue
sequential prefetch unless an active BTB predicts an unconditional jump target. Both modes shall retain already fetched words/completions
until consumption or invalidation. `bimodal` shall likewise ignore the branch
hold and may steer the frontend according to Section 5.1.

`permit_i` shall independently gate token delivery. `valid_o && ready_i` shall
be the sole instruction/fault transfer. A successful transfer shall advance PC
by the original length unless an accepted prediction selects a target. Without
a predicted redirect, release a head word only when the aligner indicates it
is fully consumed; a predicted redirect shall clear the sequential queue.
`next_pc_o` shall retain the sequential successor, while
`predicted_next_pc_o` shall carry the selected frontend successor. Prefetch
shall fill bounded FIFO/engine capacity during delivery stalls. The engine's
private request and completion storage shall be additional to the FIFO slots
selected by `MUA_IF_BUFFER_WORDS`, under Section 15.4. `fetch_busy_o` shall report
engine ownership, including private waits, retained results and killed drains;
it shall not be used as the inverse of native request readiness, and it
shall not report buffered instructions or architectural pipeline occupancy.

IF shall expose original PC/bits/length and normalized instruction separately.
`decompress/if` shall expand after alignment; unsupported compressed encodings
shall yield cause 2 with original bits as tval. `decompress/de` and
`decode_compressed` shall carry raw bits and leave compressed legality to DE.
Fetch faults shall take priority, preserve the aligner's fault-portion address,
and use zero instruction/length placeholders. Native legality and RV32E register
legality shall remain in DE. Invalid/faulting normalized instructions shall be
zero; an expansion fault shall retain original compressed identity.

A transferred IF fault shall hold PC, release no word, block new work and emit
no further token until invalidation/restart. This is local containment, not
trap arbitration; an older redirect shall be able to discard it. Misaligned
current PCs shall raise a diagnostic and suppress selection/new fetches without
reattributing an originating branch/return/debug alignment exception.

For each native acceptance, IF shall issue a combinational core-PMP query with
aligned address, size 2 (four bytes) and supplied current fetch privilege.
`pmp_allow_i` shall not affect query validity/address. The fetch engine shall
capture its denial before any bus presentation. No PMP instance or CSR storage
shall appear inside IF, and no privilege information shall cross OBI. Core
privilege/protection transitions and required invalidations remain externally
controlled.

The [IF/DE fixture](../verif/sim/if_pipeline/README.md) shall register actual IF
outputs in parent-owned storage and feed real DE. It shall test held boundary
metadata, original-length links, taken/not-taken branches and wrong-path faults
in all three compressed strategies. A DE branch accepted for transfer shall
redirect IF in that cycle without echoing a flush into its own DE transaction.
External core events shall retain priority. Full-core trap/FENCE.I arbitration
uses the supplied hold, permit, flush and redirect ports under Section 3.13.
Core debug and the standard CV-X-IF compressed channel remain deferred.

## 16. Optional instruction-fetch fence

**Status:** DE serialization, WB completion/restart, and request/acknowledgement
interface agreed; system-specific synchronization requirements TBD

The `ISA_ZIFENCEI` RTL parameter shall enable the Zifencei extension and its
`FENCE.I` instruction, and shall default to `0` (disabled). When enabled,
`FENCE.I` shall synchronize subsequent
instruction fetching with preceding writes to executable memory visible to this
hart, according to the selected ISA specification. See the
[RISC-V Zifencei specification](https://docs.riscv.org/reference/isa/unpriv/zifencei.html).

`FENCE.I` shall reuse DE serialization and WB completion control. Once recognized
in DE, it shall block younger execution and stop starting new instruction-fetch
requests while allowing older instructions and relevant native/custom memory
activity to finish. It shall advance through EX/MEM subject to readiness without
an ordinary ALU or LSU data operation. Fetch shall remain held until the required
instruction/data synchronization completes.

At WB, after the preceding work and required external synchronization complete,
the core shall retire `FENCE.I`, invalidate stale prefetched instruction state
and younger pipeline instructions, and redirect fetch to the sequential successor
of the fence (`PC + 4`). Fetch shall restart when the memory-port state permits.
Completion shall count as one retired instruction and release serialization.

An instruction-fetch request already asserted before the hold shall keep its
payload stable and finish its grant handshake under [interfaces, Section 1](uqu_spec.interfaces.md#1-external-instruction-and-data-memories). Accepted
transactions shall still complete; stale responses shall be accepted and
discarded without refilling the buffer, executing, or causing an architectural
trap. A stale request awaiting grant/completion may delay the corrected fetch.
Flushing `FENCE.I` because of an older event shall release its barrier without
normal retirement or its successor redirect; unrelated flushes shall not release
a surviving fence's barrier.

The external request/acknowledgement contract is defined in
[the interface specification](uqu_spec.interfaces.md#82-instruction-fetch-fence-handshake).

## 17. Integer register-file implementation

**Status:** Both flip-flop and latch backends with combinational DE reads agreed;
flip-flop default agreed; initial portable write timing and encoding below,
technology mapping and physical timing closure open

The integer register-file design shall provide both flip-flop and latch
backends, selected at elaboration time through `MUA_REGFILE_IMPL`, with
flip-flop storage as the default.
Both shall provide combinational reads in DE. SRAM-backed implementation
support shall no longer be required. Each backend shall preserve the configured logical
port requirements, including the third read port specified below and simultaneous
paired writes in [interfaces, Section 5](uqu_spec.interfaces.md#5-cv-x-if-custom-extension-interface), and provide the same architectural behavior.
The initial implementation encodes `ff` as `UQU_RF_FF = 0` and `latch` as
`UQU_RF_LATCH = 1`, generated from `config/selectors.json`.

A third 32-bit combinational integer read port shall be implemented when
`ISA_ZFINX = 1` or (`XIF = 1` and `XIF_NUM_RS = 3`). It shall supply three source
values in the same DE cycle without an additional operand-collection cycle,
subject to the normal dependency and downstream-capacity rules. When neither
feature requires it, the extra port and its unused logic shall be excluded at
elaboration or eliminated by synthesis. No new port-count parameter is required.

For native Zfinx fused multiply-add variants (`FMADD.S`, `FMSUB.S`, `FNMSUB.S`,
and `FNMADD.S`), the third read address shall come from the standard independent
`rs3` field at instruction bits `[31:27]`. For three-source custom instructions,
it shall come from `rd` at `[11:7]` under [interfaces, Section 5](uqu_spec.interfaces.md#5-cv-x-if-custom-extension-interface). Source-address selection
shall follow the decoded instruction. All three Zfinx sources shall participate
in the common hazard, forwarding, and retained-operand rules in [architecture, Section 4](uqu_spec.arch.md#4-configurable-operand-forwarding);
register aliases among sources or with the destination shall be allowed.
RV32E availability checks shall cover all used source and destination indices.
The third read port shall not add a write port; optional paired XIF writeback
shall retain its independent configuration.

Register-file storage shall be isolated behind a common interface, with any
technology-specific cells or clock-control implementation kept separate from
the processor datapath and pipeline control. Edge-triggered storage shall follow
the [RTL assignment conventions](uqu_spec.style.md#7-assignments-and-combinational-completeness).
An intentional latch-based register file is permitted as an explicit exception to the prohibition on
unintended latches; its enable phase, write-data timing, and clock control shall
be documented and verified against the core clock. Any explicit clock control
required for this backend shall follow the isolation policy in [interfaces, Section 2](uqu_spec.interfaces.md#2-single-clock-domain).

Writes shall be controlled by WB. Register-file reads shall expose the currently
stored contents, with `x0` supplying zero. Neither backend shall include a
separate combinational bypass from incoming WB write data to its read outputs.
Same-cycle WB-to-DE dependencies shall instead use the common pipeline
forwarding/stall policy in [architecture, Section 4](uqu_spec.arch.md#4-configurable-operand-forwarding).
The initial portable implementations accept writes on rising edges. The latch
backend captures write data in rising-edge flip-flops and per-word enables in
low-phase latches, then updates high-phase data latches. Read outputs reflect
the updated storage after propagation; there is no pre-edge write-data bypass.
Nonzero GPR storage is unreset, and synchronous reset suppresses writes without
clearing stored contents. Physical timing closure and technology mapping remain
open. See the [register-file component guide](../verif/sim/gpregfile/README.md)
for the initial port contract, defensive address/collision behavior, and tests.

### 17.1. IHP SG13G2 macro findings

**Status:** Reference findings checked 2026-10-20 against the published PDK
`main` sources; retained as rationale for selecting flip-flop or latch storage

The [published SRAM catalog](https://github.com/IHP-GmbH/IHP-Open-PDK/tree/main/ihp-sg13g2/libs.ref/sg13g2_sram/verilog)
contains single-port (`1P`) and true dual-port (`2P`) macros. Examples include
`RM_IHPSG13_1P_64x64_c2_bm_bist` and `RM_IHPSG13_2P_64x32_c2`.

The [64x32 dual-port datasheet](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/main/ihp-sg13g2/libs.ref/sg13g2_sram/doc/RM_IHPSG13_2P_64x32_c2.txt)
specifies one-cycle access with rising-edge address/control sampling and
clocked read outputs. Each of the two independent ports supports read, write,
and write-through at its own address. The two ports are two total access ports,
not two independent reads plus two additional writes. The datasheet states that
conflict handling is not included. Same-address cross-port hazards therefore
need an explicit integration contract; same-port write-through is not a
cross-port bypass guarantee. `A_DLY` and `B_DLY` must be tied high.

The [single-port behavioral model](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/main/ihp-sg13g2/libs.ref/sg13g2_sram/verilog/RM_IHPSG13_1P_core_behavioral_bm_bist.v)
likewise implements rising-edge reads/writes, with bit-masked writes and
same-address write-through. These reviewed macros do not provide asynchronous
reads in response to a changing address.

An SRAM implementation would require explicit operand-read scheduling. A single
reviewed macro cannot directly supply the required two or three independent
reads alongside one or two writes in a cycle; replication, banking, or another
timing arrangement would need evaluation. These findings motivated the initial
flip-flop/latch implementation choice. No SRAM register-file mapping is required
by the current specification.

## 18. Native CSR instruction execution

**Status:** CSR instruction read/modify/write in WB and uniform serialization
agreed for the baseline

The Zicsr 2.0 instruction set shall be mandatory in every configuration under
[architecture, Section 2](uqu_spec.arch.md#2-isa-and-microarchitecture-configuration-parameters); it shall not be independently disabled.

Native CSR instructions shall perform their architecturally required CSR read
and update in WB. Any returned GPR value and CSR update shall belong to the same
retiring instruction. ISA-defined read/write suppression and access checks shall
be preserved; faulting or discarded instructions shall not update the CSR or
destination GPR. This stage choice applies to explicit native CSR instructions;
implicit counter advancement and trap/debug state updates shall follow their
own specified contracts.

A dedicated CSR module shall implement CSR address decoding, access checks,
and register-specific read/write behavior, and shall own architectural CSR
storage and its update logic. This ownership shall include machine counters,
implemented PMP configuration/address registers, and floating-point CSR state
when enabled. Read-only aliases shall share their underlying state; constants
and integration constants such as parameter-backed `mhartid` shall not require duplicated storage.

CSR storage shall be implemented as explicitly decoded architectural state,
with registers only for fields that can change in the selected hardware
configuration. The CSR address space shall not be implemented as a general
address-indexed array of writable 32-bit words. Full-width registers remain
appropriate where all bits carry state, such as `mscratch` and the implemented
counters. Fields that are temporarily read-only because of runtime locking
shall retain their required state; locking shall not be confused with an
elaboration-time constant.

Each CSR's implementation shall identify its stored fields, read-value sources,
write permissions, reset behavior, and WARL/ignored-write rules. Combinational
read decoding shall assemble the architectural 32-bit value from stored fields,
constants, derived values, integration inputs, or aliases of existing state.
Explicit CSR writes and implicit architectural events shall update only their
applicable state fields. Read/modify/write instructions shall operate on the
architectural read value before applying the destination field's write and
legalization rules; omitting constant-bit storage shall not change CSR semantics.
CSR address legality shall remain independent of whether an address requires
storage.

In particular, only CY and IR require storage in `mcountinhibit` and, when
present, `mcounteren`; their other bits are hardwired zero. Hardwired `misa`,
parameter-backed `mhartid`, and supported constant-zero disabled PMP/HPM
registers shall allocate no CSR payload storage. Counter aliases shall reuse
the underlying counter state. Disabled optional-feature state shall be excluded
at elaboration or eliminated by synthesis, preserving its specified mapped or
unmapped CSR behavior. Existing reset and architectural update requirements
remain binding.

The implementation shall expose constants and field write restrictions directly
in RTL rather than rely on synthesis to infer them from software usage.
Representative synthesized CSR configurations shall be inspected for retained
storage: hardwired/reserved fields and disabled features shall not retain
payload flops or memory bits, aliases shall not duplicate state, and every
architecturally mutable field shall remain implemented. Optimization shall
preserve required access checks, side effects, and update arbitration.

Other blocks shall consume the required CSR state through explicit module
outputs and request architectural updates through explicit event connections.
These events shall include the applicable trap/interrupt entry, `MRET`, cycle
and retirement counting, and floating-point exception/status updates. Event
acceptance and update arbitration shall preserve the existing instruction-age,
commitment, reset, and precise-exception rules. The central controller shall
continue to arbitrate global events, and the core-owned shared PMP block shall
consume the CSR module's PMP state. The module may use internal submodules while
retaining this ownership boundary. The standalone module's initial port/event
contract is defined in Section 18.2 and integrated with WB/core control in
Section 3.13.

The CSR module shall be able to report an exception for an invalid access.
An explicit CSR instruction targeting an
address outside the documented CSR map shall raise an illegal-instruction
exception. Insufficient privilege, a prohibited write to a read-only CSR, and
other documented CSR access violations shall likewise report the applicable
illegal-instruction exception in the baseline M/U architecture.

The module shall respect Zicsr read/write suppression when determining which
accesses an instruction actually requests. Supported constant-zero registers,
including disabled PMP CSRs and unused machine HPM counters/selectors, shall
remain valid mapped registers with their agreed read/write behavior. Constant
WARL or read-only fields inside a writable CSR shall not make the entire CSR
an illegal write target; the specified ignored-write or WARL mapping shall
apply. Normal privilege checks shall still apply to these mapped registers.

A reported CSR access exception shall suppress the instruction's ordinary CSR
update and destination-register write and shall prevent normal retirement.
The pipeline shall retain its PC and original instruction bits, using those
bits as `mtval` for an illegal-instruction trap under [architecture, Section 9.1](uqu_spec.arch.md#91-informative-machine-trap-value). The
central controller shall arbitrate the exception and finalize architectural
trap entry at WB under [architecture, Section 9.2](uqu_spec.arch.md#92-early-exception-containment-and-wb-trap-entry), including the resulting trap-state CSR
updates. Thus the CSR module's local fault report shall feed the same precise
exception path as faults from other units. Discarded instructions shall have
no CSR access side effects. The initial module ports, fault report, and local
update priorities are defined in Section 18.2; global-event arbitration is
connected through the core controller and WB.

Native CSR instruction processing shall complete within one WB processing cycle
once the instruction is eligible to commit. The CSR module shall provide the
read value, access-legality result, and required write-value calculation
combinationally; it shall not add internal wait states or an extra access
pipeline stage. A successful access shall commit its ordinary CSR update and
any destination-register result together on the active clock edge, subject to
the Zicsr read/write suppression rules.

Pipeline backpressure or higher-priority control events may delay commitment.
A held instruction shall not repeatedly update a CSR, and no ordinary CSR write
shall occur for a stalled, flushed, reset, or faulting access. Read/check
evaluation before commitment shall have no architectural access side effects;
the result used shall correspond to the state observed for the actual
commitment. Implicit counter progression shall continue according to its own
rules during pipeline stalls. A fault shall use the existing WB trap path
without an additional CSR-unit wait phase. This timing requirement shall not
remove the DE serialization barrier or change the separate trap/debug event
contracts.

`mscratch`, `mepc`, `mcause`, and `mtval` shall each reset to `32'h00000000`
under the synchronous reset contract in [interfaces, Section 3](uqu_spec.interfaces.md#3-active-low-synchronous-reset). These values shall be
independent of the reset entry address input. Subsequent explicit CSR accesses
and trap entry shall follow the applicable register semantics and privilege
checks; zero initialization shall not suppress the informative trap updates
defined in [architecture, Section 9.1](uqu_spec.arch.md#91-informative-machine-trap-value). Firmware shall initialize scratch and return state as
needed before using it.

`mepc` shall retain all upper address bits on otherwise permitted CSR writes,
with low-bit handling derived from the elaborated `ISA_C` setting:

| Configuration | Writable address bits | Hardwired-zero bits |
| --- | --- | --- |
| `ISA_C = 0` | `mepc[31:2]` | `mepc[1:0]` |
| `ISA_C = 1` | `mepc[31:1]` | `mepc[0]` |

Writes to hardwired-zero bits shall be ignored without an exception solely for
their values. Explicit CSR reads and the implicit read by `MRET` shall observe
the same aligned value. These rules shall also apply to the stored trap PC;
the actual offending target address for an instruction-address-misaligned
exception shall instead be reported through `mtval` under [architecture, Section 9.1](uqu_spec.arch.md#91-informative-machine-trap-value).
The alignment setting shall not change at runtime because `ISA_C` is an
elaboration-time option and `misa` is hardwired ([architecture, Section 2.1](uqu_spec.arch.md#21-hardwired-isa-identification)). See the
[RISC-V mepc specification](https://docs.riscv.org/reference/isa/priv/machine.html).

Every native CSR instruction shall act as a pipeline serialization point,
including read-only accesses. Once such an instruction is recognized in DE,
younger instructions shall be prevented from advancing beyond DE until it
retires or its exception/flush is handled. Older instructions shall continue
draining, and the CSR instruction shall progress through the normal pipeline
subject to readiness. Its read/modify/write shall occur in WB after older
instructions complete. Normal younger execution shall resume with the updated
architectural state. Flushing the CSR instruction shall release its pending
barrier under the existing reset/flush/stall priority rules; an unrelated flush
shall not release the barrier of a surviving CSR instruction.

This policy avoids CSR-state forwarding and per-CSR pipeline hazard
classification, at the cost of stalling even independent younger instructions
behind CSR accesses. CSR-specific register semantics and privilege checks remain
required. Optimization of individual CSR classes shall be deferred.

The baseline shall provide the following constant-valued machine CSRs:

| CSR | Address | Presence | Behavior |
| --- | --- | --- | --- |
| `mstatush` | `12'h310` | All configurations | Read zero; ignore otherwise permitted writes. |
| `mconfigptr` | `12'hF15` | All configurations | Read-only zero, indicating that no configuration discovery structure is provided. |
| `menvcfg` | `12'h30A` | `ISA_UMODE = 1` only | Read zero; ignore otherwise permitted writes. |
| `menvcfgh` | `12'h31A` | `ISA_UMODE = 1` only | Read zero; ignore otherwise permitted writes. |

The constant-zero `mstatush` profile shall reflect the selected RV32,
little-endian M/U architecture and its absence of the extensions controlled
by the corresponding high status fields. The zero environment-configuration
CSRs shall select no additional lower-privilege environment behavior. These
constants shall require no writable storage.

Normal CSR privilege checks and Zicsr read/write suppression shall apply.
An access that requests a write to the read-only `mconfigptr` shall raise an
illegal-instruction exception. With `ISA_UMODE = 0`, `menvcfg` and `menvcfgh`
shall be absent, and accesses to their addresses shall raise an
illegal-instruction exception under the unmapped-CSR policy above. Future
extensions that require nonzero or writable fields shall explicitly revise
this baseline profile. See the
[RISC-V machine-level CSR specification](https://docs.riscv.org/reference/isa/priv/machine.html).

### 18.1. Serialized MRET at WB

**Status:** Serialized DE-to-WB sequencing, CSR updates and redirect implemented

`MRET` shall be a serialization point. Once recognized in DE, it shall block
younger normal execution and new sequential fetch requests while allowing
older instructions to finish. It shall advance through the pipeline subject
to readiness, performing no ordinary ALU or data-memory operation in EX/MEM.
The core shall read the return state and finalize a legal `MRET` in WB after
all older instructions have completed successfully, including earlier CSR
writes. `MRET` shall not require a speculative CSR read or CSR forwarding path.

At WB, a successful `MRET` shall coordinate the architectural return-state
updates and redirect to `mepc` as one retiring instruction. Under the baseline
M/U profile, it shall restore the privilege mode from the old `mstatus.MPP`,
set `MIE` from the old `MPIE`, set `MPIE` to one, and set `MPP` to the
least-privileged supported mode (U with `ISA_UMODE = 1`, otherwise M). When
returning below M-mode it shall also clear `MPRV`. The selected privileged ISA
shall govern any additional applicable return semantics. Interrupt eligibility
shall be re-evaluated immediately after `MRET` using the restored state. See
the [RISC-V machine-level specification](https://docs.riscv.org/reference/isa/priv/machine.html).

The central controller shall discard younger sequential-path instructions and
buffered fetch state at the return redirect. Accepted old-path fetch requests
shall retain completion tracking and have their stale responses discarded.
Return-target fetching and execution shall use the restored privilege state
and the applicable internal PMP checks. If an older exception discards `MRET`,
it shall perform no return-state update, return redirect, or retirement; its
serialization barrier shall be released under the normal flush rules.

An illegal `MRET`, including one attempted in U-mode, shall follow early
exception containment and WB trap entry under [architecture, Section 9.2](uqu_spec.arch.md#92-early-exception-containment-and-wb-trap-entry) instead of
performing a return. A legal, surviving `MRET` shall retire normally and count
as one instruction for `minstret`, subject to applicable counter controls.

Ordinary `ret`, encoded as `JALR`, shall retain DE resolution under [architecture, Section 6](uqu_spec.arch.md#6-resolve-branches-and-jumps-in-decode)
and shall not acquire this serialization policy. With no pipeline stalls, the
WB return redirect occurs three pipeline cycles later than DE resolution for
an otherwise ready `ret`. Older-operation waits, memory latency, and pending
fetch completion may extend the observed return penalty. This timing cost is
accepted to keep privilege-state updates and return control explicit at WB.

Verification shall cover M-mode and U-mode returns where supported, preceding
CSR writes to return state, pending interrupts after state restoration, older
faults discarding `MRET`, and illegal U-mode attempts with no return side effects.

### 18.2. Standalone CSR register-file implementation

`src/uquintus/uqu_csregfile.v` implements the decoded architectural state and
CSR access checks described above. Its [component guide](../verif/sim/csregfile/README.md)
defines the complete implemented CSR map, ports, state budget, event priorities,
and regression scope. It does not own WB pipeline registers, current execution
privilege, trap selection, or redirect arithmetic. The WB stage in Section 3.10
now supplies qualified CSR commitment, retirement and trap/MRET/FP events.
The core parent still serializes instructions, retains current privilege,
arbitrates global events and owns redirects.

A live CSR query returns its required pre-update read value or an
illegal-instruction report combinationally. Explicit writes require a legal
live access and a commitment pulse, with no owning flush. The interface retains
source/destination encoding information so Zicsr suppression is independent of
a register operand's numeric value. There is no extra CSR transaction buffer or
access wait cycle. Synchronous reset has highest priority; accepted trap entry
wins over MRET, and either event suppresses ordinary explicit CSR writes.
Counters and independently committed floating-point events retain their own
qualified updates. A write to either counter half suppresses that counter's
whole implicit increment for the edge; inhibit changes use the old inhibit
state on the write edge. The controller remains responsible for never counting
a faulting or discarded instruction as retired.

The implementation stores MPP as one M/U selector bit, `mtvec.MODE` as one
Direct/Vectored selector, and `mcause` as its interrupt flag plus four low cause
bits. All baseline exception/interrupt causes fit this representation; upper
cause bits read zero, and unsupported WLRL software-write codes deterministically
retain only their low four bits. New causes numbered sixteen or higher shall
require an explicit width/profile revision. PMP configuration stores six bits
per entry with bits 6:5 hardwired zero. Reserved R=0/W=1 writes map to R=0/W=0,
preserving the written A/L/X fields. PMP address payloads remain 32 bits and
unreset; configuration reset clears their locks and leaves every entry OFF.

State allocation is `265 + ISA_C + 5*ISA_UMODE + 8*ISA_ZFINX + 608*ISA_PMP + DEBUG*(67 + ISA_C + 2*ISA_UMODE)`
bits, with no CSR payload memory or duplicated alias state. Representative
Yosys checks confirm the widths and reset coverage, including only 270 state
bits for the default M+U configuration. Tests cover all sixteen combinations
of U/C/Zfinx-CSR/PMP state, with representative I/E/M identification settings.
Pipeline/CSR/PMP and native Zfinx integration are implemented in the core;
core debug sequencing remains open. At component level with `DEBUG=1`,
debug-only DCSR/DPC/dscratch0 state and counter freezing follow the
[WB interface guide](../verif/sim/wb/README.md); disabled debug outputs are zero
and debug CSR accesses trap. Full-F and atomic configurations remain unsupported.

## 19. Conservative data-memory fence

**Status:** Full barrier, DE serialization, WB completion, and external
request/acknowledgement interface agreed; system-specific ordering details TBD

The base ISA's `FENCE` instruction shall prioritize minimal implementation effort
over fence throughput or selective ordering. The implementation shall
conservatively order all preceding memory and device-I/O accesses before all
subsequent memory and device-I/O accesses, irrespective of the encoded
predecessor and successor sets. It may apply the same stronger ordering to
`FENCE.TSO` as permitted by the
[RISC-V base integer specification](https://docs.riscv.org/reference/isa/unpriv/rv32).
Selective ordering logic and special fence performance optimizations are not
required for the baseline.

The core shall finish relevant older memory activity before permitting younger
memory accesses to proceed past the barrier. `FENCE` shall reuse the DE
serialization and WB completion control used for native CSR instructions and
`MRET`: once recognized in DE, it shall block younger execution while allowing
older instructions and memory activity to finish. It shall advance through
EX/MEM subject to readiness without an ordinary ALU or LSU data operation, then
retire at WB only after the required memory-ordering conditions are satisfied.

The ordering condition shall cover both native loads/stores and relevant
custom-operation memory activity, including separately connected custom memory
paths. If the integration requires explicit external synchronization, `FENCE`
shall wait for that condition before retirement. Successful completion shall
release the barrier and count as one retired instruction. Flushing a fence
shall remove its barrier without normal retirement, following the existing
age and reset/flush rules; an unrelated flush shall not release a surviving
fence's barrier. Recognition shall not itself initiate any CSR update.

`FENCE` shall not require instruction-prefetch invalidation or provide the
instruction-fetch synchronization of `FENCE.I`. Optional `FENCE.I` support
remains governed by [architecture, Section 16](uqu_spec.arch.md#16-optional-instruction-fetch-fence) and `ISA_ZIFENCEI`.
The external request/acknowledgement contract is defined in
[the interface specification](uqu_spec.interfaces.md#81-dataio-fence-handshake).

## 20. Initial processor identification values

**Status:** Agreed

The initial implementation shall provide the standard identification CSRs with
hardwired zero values:

| CSR | Initial value |
| --- | --- |
| `mvendorid` | `32'h00000000` |
| `marchid` | `32'h00000000` |
| `mimpid` | `32'h00000000` |

These CSRs shall be readable in M-mode and require no writable storage. They
occupy read-only CSR addresses; instructions that attempt to write them shall
raise an illegal-instruction exception under the normal CSR access rules.
Zero identification values are permitted by the
[RISC-V machine-level specification](https://docs.riscv.org/reference/isa/priv/machine.html).

Project-specific vendor, architecture, and implementation identification values
may be defined in a later revision. This initial choice shall not change the
configured ISA reported by `misa` or the integration-supplied hart identity
reported by `mhartid`.

## 21. Implementation follow-ups and deferred scope

The architectural contracts above are agreed. The following details remain to
be resolved when their implementation milestone is undertaken:

| Area | Remaining work |
| --- | --- |
| Execution/control | Full uqu_core pipeline/control, shared hazards and initial standard-channel XIF issue/ID/kill integration are implemented; core debug sequencing and physical timing evaluation remain. |
| Memory access | IF/MEM, CSR-owned PMP state, the shared checker, precise-effect permissions and fences are connected in the core. Broader system integration and physical validation remain; XIF shared-LSU access stays deferred. |
| Integer arithmetic | ALU, MUL/DIV, shared arithmetic and EX control are integrated in the core. Preserve fixed execution latencies and physical sharing during synthesis/timing validation. |
| Zfinx | Real CVFPU adapter, EX/core execution and RVFI FP CSR channels implemented. Default synthesis frontends qualified under build D-306. Extend simulation/synthesis matrices and qualify physical flows; PULP remains blocked on known flag failures. Retain backend-defined latency and scalar FP32 scope. |
| Register file | Physical timing closure and technology mapping for the initial portable FF/latch backends; preserve logical ports, rising-edge write visibility, and the common pipeline bypass policy. |
| ISA/CSR/PMP | WB CSR state/access checks, counters, trap/MRET updates, core control/PMP and initial XIF tracking are integrated. Broader architectural verification and core debug integration remain; FPU state awaits its backend. |
| Frontend | Full-core event arbitration, expansion placement, prefetch/fault association, redirects and none/static_not_taken behavior are connected. Independent direction prediction and target storage are connected; more advanced predictors and the standard XIF compressed channel remain future work. |
| Milestones | Complete baseline formal/physical acceptance, broaden verification of implemented optional configurations, and define remaining FPU/debug and future-feature milestones. |

Full F and its separate register file are deferred in favor of Zfinx. `ISA_A`
and `MUA_HARDENED` are future options whose enabled settings remain unsupported
until implemented. Additional event counters, supervisor mode/virtual memory,
RV64, and packed/additional floating-point formats are outside the initial
implementation scope. Deferred settings do not advertise implemented ISA support.

## 22. Decision record

Decision IDs are shared across the [specification set](uqu_spec.md#document-index).
Superseded and deferred rows preserve history; current topic requirements and
later decisions determine the active contract.

| ID | Decision | Rationale | Status |
| --- | --- | --- | --- |
| D-002 | Use the classical five-stage pipeline: fetch, decode, execute, memory, write back. | Follow the classical RISC architecture described by David Patterson. | Agreed |
| D-010 | Support RV32 only, with fixed `XLEN = 32`. | Select a single architectural width rather than supporting parameterized RV32/RV64 configurations. | Agreed |
| D-011 | Make hardware integer multiplication and division optional together through the `ISA_M` parameter. | Select the software-visible M extension as a unit. | Agreed |
| D-012 | Use RV32I as the default base and organize configuration by software-visible ISA features, using `ISA_E`, `ISA_M`, `ISA_C`, and `ISA_F`. | Make configuration reflect the instruction set available to software. | Agreed; floating-point target changed to Zfinx under D-235 |
| D-013 | Use single-issue, in-order execution. | Define the execution model for the classical five-stage pipeline. | Agreed |
| D-017 | Support optional operand forwarding through an RTL parameter, with correct hazard stalls in both settings. | Allow experimentation with forwarding while preserving the configured ISA's behavior. | Agreed |
| D-018 | Make branch prediction optional and its implementation selectable through RTL parameters. | Allow experimentation with predictor implementations while preserving the configured ISA's behavior. | Agreed |
| D-019 | Resolve conditional branches in decode (ID/DE), including comparison and target calculation. | Place branch resolution ahead of EX; evaluate the resulting decode timing during implementation. | Agreed |
| D-020 | Default branch prediction to `none`, pausing further fetch requests for a recognized unresolved branch; treat `static_not_taken` as a separate predictor choice. | Distinguish no prediction from speculative sequential fetching. | Agreed |
| D-021 | Resolve `JAL` and `JALR` in decode using the existing configurable forwarding and hazard-stall policy. | Keep jump resolution in decode while handling register-dependent `JALR` targets correctly. | Agreed |
| D-022 | Trap on misaligned loads and stores before issuing any data-memory request; do not split them in hardware. | Keep baseline memory access handling simple and leave any emulation to the execution environment. | Agreed |
| D-023 | Target bare-metal software with mandatory M-mode, configurable U-mode, and physical addressing; defer PMP and other memory protection choices. | Provide privileged runtime and optional unprivileged application execution without requiring supervisor mode or virtual memory. | Agreed |
| D-038 | Give pipeline instruction state priority reset > flush > stall > normal update. | Ensure a stalled instruction can be discarded without losing a flush; preserve handling of accepted memory transactions. | Agreed |
| D-045 | Default ISA extension parameters to `ISA_M = 0`, `ISA_C = 0`, and `ISA_F = 0`. | Provide RV32I as the default ISA configuration. | Agreed |
| D-046 | Add `ISA_E`, defaulting to `0`, to select RV32E instead of RV32I when enabled. | Allow a reduced 16-register integer base while keeping `XLEN = 32` and RV32I as the default. | Agreed |
| D-047 | Enable operand forwarding by default while retaining the option to disable it. | Use available results before writeback in the default configuration and support stall-only experiments. | Agreed |
| D-048 | Hold native multi-cycle instructions in EX and apply backpressure to predecessor stages; allow older instructions in successor stages to complete. | Keep execution in order while avoiding unnecessary downstream stalls and preserving memory-response handling; custom operation integration remains TBD. | Agreed; native EX policy implemented; initial XIF lifecycle under D-234 and D-301 |
| D-049 | Make ordinary synchronous instruction exceptions precise and prioritize the oldest faulting instruction; define external bus-error side effects separately in the memory-interface contract. | Provide a defined architectural state at trap entry while distinguishing core precision from external transaction guarantees. | Agreed |
| D-055 | Support both standard `mtvec` Direct and Vectored modes. | Allow shared trap dispatch or interrupt-specific vector entries while synchronous exceptions always enter at BASE. | Agreed |
| D-056 | Execute permitted `WFI` instructions as no-ops in the baseline implementation. | Avoid a dedicated sleep/wakeup state while preserving architectural privilege checks and normal instruction retirement. | Agreed |
| D-057 | Implement standard 64-bit machine counters `mcycle` and `minstret`, with RV32 low/high CSR access. | Provide architectural cycle and retired-instruction measurements using standard RISC-V CSRs. | Agreed |
| D-058 | Select user-mode support through `ISA_UMODE`; when enabled, provide cycle/instret CSR views with U-mode reads controlled by M-mode through `mcounteren`. | Make user-mode support configurable while providing standard counter access and privilege controls in M+U builds; full hardware Zicntr support is excluded by D-060. | Agreed |
| D-059 | Default `ISA_UMODE` to `1`. | Retain M+U execution and controlled U-mode cycle/instret counter access in the default configuration. | Agreed |
| D-060 | Omit hardware `time`/`timeh`; trap their reads and leave optional time emulation to M-mode firmware using an external timer. | Avoid a dedicated timer-value input; retain timer interrupts and cycle/instret counters without claiming complete hardware Zicntr support. | Agreed |
| D-062 | Support little-endian data accesses only, with increasing byte addresses mapped to increasing byte lanes of a 32-bit bus word. | Fix byte ordering across supported privilege modes and define consistent memory-port lane numbering. | Agreed |
| D-063 | Use word-aligned 32-bit `imem` requests and an internal prefetch/alignment buffer to select and assemble instructions, including C-enabled word-crossing instructions. | Keep external fetch accesses aligned while supporting compressed instruction streams and reuse of fetched words; retain at most two outstanding fetches with reserved response capacity. | Agreed |
| D-064 | Support Zifencei through the `ISA_ZIFENCEI` parameter, with internal fetch-state invalidation and an explicit external-memory synchronization contract. | Allow software to synchronize instruction execution after code writes while preserving the external memory/cache boundary. | Agreed; external handshake defined by D-207 |
| D-065 | Default `ISA_ZIFENCEI` to `0` (disabled). | Keep instruction-fetch fencing optional in the default ISA configuration. | Agreed |
| D-099 | Complete all base integer ALU operations, including shifts, in one EX execution cycle, subject to operand availability and pipeline backpressure. | Keep base integer execution latency uniform in the five-stage pipeline. | Agreed; optional execution-unit latencies remain separate |
| D-100 | Support an SRAM-backed integer register file with technology-specific macro integration isolated from common core logic. | Allow SRAM storage while retaining the configured logical port requirements. | Superseded by D-101; SRAM-backed support no longer required |
| D-101 | Use flip-flop or latch storage with combinational DE reads for the initial integer register file. | Preserve the required operand-read timing and logical ports without an SRAM macro mapping. | Agreed; both backends and default defined in D-103 |
| D-103 | Support both flip-flop and latch register-file backends, selected at elaboration time, with flip-flops as the default. | Provide a portable default and a latch implementation option under the same architectural contract. | Implemented FF/latch backends; encodings in config/selectors.json; physical mapping/timing open |
| D-104 | Handle WB-to-DE bypassing in pipeline forwarding logic, with dependency stalls when forwarding is disabled; do not add an independent write-through bypass to either register-file backend. | Keep dependency handling centralized and consistent for native operands, decode-stage control flow, and XIF sources and paired destinations. | Agreed; paired XIF forwarding limited to the primary destination by D-230 |
| D-106 | Perform the architecturally required read/modify/write of native CSR instructions in WB, with returned GPR data and CSR updates tied to the same retiring instruction. | Keep explicit CSR execution precise without speculative architectural CSR updates; implicit updates retain their own contracts. | Agreed; uniform baseline serialization defined in D-107 |
| D-107 | Uniformly serialize all native CSR instructions, including read-only accesses: allow older instructions to drain and block younger progression beyond DE until CSR retirement or exception/flush handling. | Avoid CSR-state forwarding and per-CSR pipeline hazard classifications in the baseline. | Agreed |
| D-113 | Implement base-ISA `FENCE` as a conservative full barrier for memory and device-I/O accesses rather than selectively interpreting predecessor/successor sets. | Minimize implementation effort; fence performance is not a priority for the intended use. | Agreed; stage control and interface defined by D-205 and D-208; system-specific ordering details TBD |
| D-115 | Fail builds for unsupported parameter values or combinations, with clear diagnostics identifying the invalid settings and constraint. | Detect configuration mistakes before simulation or synthesis and prevent silent configuration changes or missing requested features. | Implemented shared configuration validation and RTL elaboration guards; Section 2 |
| D-117 | Report faulting addresses in `mtval` for instruction/data misalignment and access faults, and original instruction bits for illegal-instruction traps; write zero for the baseline's other traps. | Provide useful software trap diagnostics while preserving precise instruction and fault-address association. | Agreed; custom-memory fault details remain separate |
| D-118 | Hardwire `misa` to a constant derived from the implemented RTL configuration; ignore permitted writes and provide no runtime ISA switching. | Identify the configured ISA without writable extension-selection state. | Agreed; custom-extension identification details TBD |
| D-119 | Initially hardwire `mvendorid`, `marchid`, and `mimpid` to zero as standard read-only identification CSRs. | Use permitted initial values while deferring project-specific identifiers. | Agreed |
| D-139 | Configure instruction-fetch buffer capacity through `MUA_IF_BUFFER_WORDS`, defaulting to two 32-bit word slots while retaining at most two outstanding fetch requests. | Support instruction reuse and assembly with an adjustable buffer size independent of bus concurrency. | Agreed; supported capacities defined by D-217, prefetch policy defined by D-140 |
| D-140 | Continue filling available instruction-buffer space during downstream stalls, subject to capacity, two outstanding fetch requests, and control-flow/synchronization restrictions. | Overlap fetch latency with pipeline stalls while retaining precise fault handling and correct redirect recovery. | Implemented in IF and integrated core; Sections 15.4–15.5 and 3.13 |
| D-141 | Implement compressed-instruction expansion in a separate module, initially in IF before the IF/DE register, retaining original encoding, PC, length, and fault metadata. | Reuse the native DE decoder and keep decompression placement easy to revisit after timing evaluation. | Implemented standalone, IF/DE and full-core paths under D-282/D-283/D-287/D-289; timing evaluation open |
| D-142 | Keep PMP CSRs and permission checks inside the core before memory requests; expose no privilege/PMP attributes for external enforcement, and consume external bus faults through the normal error responses. | Make protection a core responsibility while keeping the memory interface independent of PMP implementation. | Implemented internal PMP/CSR/core boundary; enabled profile in Section 8.1 and storage in Section 18.2 |
| D-143 | Select internal PMP through `ISA_PMP`, defaulting to `0`; omit permission-checking logic and writable PMP-entry storage when disabled. | Keep PMP optional and preserve the default implementation scope. | Agreed; disabled CSR behavior defined by D-144; fixed sixteen-entry enabled capacity by D-251 |
| D-144 | When `ISA_PMP = 0`, keep standard PMP CSRs accessible in M-mode with reads returning zero and permitted writes ignored; retain normal CSR privilege checks. | Allow software probing without writable PMP-entry storage. | Agreed |
| D-145 | Configure the enabled internal PMP entry count through `ISA_PMP_REGIONS`, with consecutive entries starting at zero; ignore the setting when `ISA_PMP = 0`. | Allow hardware configurations to select PMP capacity while retaining the standard priority structure. | Superseded by D-251: fixed sixteen-entry capacity and no count parameter |
| D-146 | Default `ISA_PMP_REGIONS` to `8`, including as an explicitly set inactive parameter in the initial PMP-disabled configuration. | Provide eight configurable protection regions when PMP is enabled. | Superseded by D-251: fixed sixteen-entry capacity and no count parameter |
| D-147 | Fix PMP granularity at `G = 0` (four bytes) for all configured entries. | Retain fine-grained memory protection without another hardware configuration parameter. | Agreed |
| D-148 | Support OFF, TOR, NA4, and NAPOT in every configured PMP entry, using the standard address-mode encodings and range rules. | Provide all standard PMP address modes without additional hardware configuration parameters. | Agreed |
| D-149 | Reset every implemented PMP configuration byte to zero, clearing mode, lock, and permission bits. | Establish a defined startup state with all entries OFF and unlocked. | Agreed; address-register behavior defined by D-150 |
| D-150 | Leave enabled PMP address storage unreset with no guaranteed reset value; require firmware to initialize all bounds used before enabling an entry, including a TOR entry's preceding lower-bound register. | Follow the minimal-reset policy while establishing valid bounds before protection is activated. | Agreed |
| D-151 | Use a fixed single-cycle EX multiplier for `MUL`, `MULH`, `MULHU`, and `MULHSU` when `ISA_M = 1`, without a multiplier implementation selector for now. | Define multiplication latency while keeping the initial implementation choice fixed. | Superseded by D-152 |
| D-152 | Select single-cycle or internally registered multi-cycle multiplication through `MUA_MUL`, using YAML labels `single_cycle` and `multi_cycle`; retain the blocking EX policy for multi-cycle multiplication. | Allow multiplier timing experiments without changing the ISA or the five-stage pipeline contract. | Selector choices superseded by D-158; blocking EX policy retained |
| D-153 | Select the divider implementation through `MUA_DIV`, applying to signed/unsigned division and remainder; ignore `MUA_MUL` and `MUA_DIV` when `ISA_M = 0` while requiring explicit values in hardware configurations. | Configure multiply/divide microarchitecture independently of enabling the software-visible M extension. | Agreed; current parameter forms/defaults defined by D-158 and D-162; divider timing by D-155 and D-157; selector encodings and initial implementation defined in Sections 3 and 3.5 |
| D-154 | Use one iterative divider family: `MUA_DIV = iterative` means unroll factor one, and `iterative+unroll+<factor>` selects 2, 4, 8, 16, or 32 successive division steps per iteration; factor 32 fully unrolls the division steps. | Explore division latency and combinational depth through one implementation family; allow generate-based RTL without fixing its structure yet. | Unroll configuration syntax superseded by D-162; iteration semantics retained |
| D-155 | Integrate divider operand preparation into the first iteration and result sign correction/selection into the last combinationally, with no extra setup or completion cycles; provide execution latency of `32 / factor` EX cycles, including special-case results within that budget. | Make full unrolling a single-cycle execution option and avoid separate sign-handling cycles. | Superseded by D-261; fixed operand-independent timing retained |
| D-156 | Default `MUA_MUL` to `single_cycle` and `MUA_DIV` to `iterative+unroll+8`, including explicit inactive settings when `ISA_M = 0`. | Use single-cycle multiplication and exercise divider parametrization with a four-cycle baseline when the M extension is enabled. | Multiplier default superseded by D-158; divider/unroll parameter forms superseded by D-162; divider timing superseded by D-261 |
| D-157 | Require fixed, operand-independent native multiplication and division execution latency for each selected implementation; division/remainder always takes exactly `32 / factor` EX cycles, with no early completion or early result availability, including special cases. | Keep multiply/divide execution timing predictable while preserving separate pipeline stall and backpressure contracts. | Operand-independent timing and no early completion retained; divider cycle count superseded by D-261; multiplier timing defined by D-158 and D-159 |
| D-158 | Replace the multiplier outcome selectors with `parallel[+stages+<N>]` and `iterative[+unroll+<factor>]`, defaulting to `parallel`; initially infer parallel multiplication using `*`, partition registered parallel arithmetic across `N` EX cycles, and perform `32 / factor` arithmetic iterations for radix-2 iterative multiplication with factors 1, 2, 4, 8, 16, or 32. | Select multiplier architecture and its configuration while deriving execution timing and retaining constant-time, blocking EX behavior. | Iterative unroll selector syntax superseded by D-162; multiplier default superseded by D-262 and stage count limited by D-164; iterative timing defined by D-159; initial RTL structure and encodings defined in Sections 3 and 3.5 |
| D-159 | Integrate iterative-multiplier preparation/sign handling into the first iteration and final accumulation/correction/result selection into the last, with no extra setup or completion cycles; execute all four multiply instructions in exactly `32 / factor` EX cycles. | Give iterative multiplication the same fixed iteration-to-cycle mapping as division, including single-cycle execution at factor 32. | Agreed; initial iterative algorithm described in Section 3 |
| D-160 | Execute multiply instructions independently, without high/low instruction fusion or reuse of a previous instruction's product. | Retain independent execution, fixed latency, and retirement for every multiply instruction. | Agreed |
| D-161 | Reuse the EX ALU for all iterative MUL/DIV data arithmetic at factor one, including preparation and arithmetic sign correction, with no dedicated data add/sub/multiply/negation units; for unrolling, reuse the first arithmetic step and generate the additional steps as needed. | Eliminate duplicate compute arithmetic when unrolling is disabled while preserving configurable unrolling and fixed execution latency. | Agreed; sharing of additional stages defined by D-163; initial algorithms and arithmetic interface defined in Sections 3 and 3.5 |
| D-162 | Move iterative unrolling into integer parameter `MUA_MULDIV_ITERUNROLL`, accepting 1, 2, 4, 8, 16, or 32 and defaulting to 8; use `MUA_MUL = parallel`, `parallel+stages+<N>`, or `iterative`, and `MUA_DIV = iterative` (default), with no embedded unroll suffixes. | Give iterative multiplication and division one common unroll count, preserving the factor-eight divider default and requiring all hardware configurations to set the factor explicitly even when inactive. | Historical multiplier choices superseded by D-317; shared unroll parameter retained |
| D-163 | Share one iterative chain between MUL and DIV, comprising the EX ALU's first arithmetic step and `F - 1` additional configurable slices, where `F = MUA_MULDIV_ITERUNROLL`; when MUL is parallel, only DIV uses the iterative chain and MUL has its own parallel datapath. | Use the full configured unroll capacity for either iterative operation without separate arithmetic chains or independent factors. | Agreed; initial implementation described in Sections 3.4 and 3.5 |
| D-164 | Limit initial parallel multiplication to `parallel` (one EX cycle, default) and `parallel+stages+2` (two EX cycles with an internal register boundary); reject other explicit stage counts. | Provide one registered parallel option while keeping the implementation scope limited. | Historical; inferred parallel implementations removed by D-317 |
| D-165 | Execute division and remainder instructions independently, without instruction fusion or reuse of a previous instruction's quotient/remainder. | Retain independent computation, fixed latency, and retirement for every division or remainder instruction. | Agreed |
| D-166 | Use common request/result `valid`/`ready`/`fire` handshakes for native arithmetic execution units, with stable blocked payloads, one start and one result per live instruction, and same-edge request/result transfer for single-cycle units. | Integrate arithmetic implementations consistently while preserving fixed execution latency, blocking EX behavior, and correct backpressure handling. | Implemented ALU/MUL/DIV interfaces and EX ownership; FPU adapter implemented under D-304; D-167 cancellation retained |
| D-167 | Immediately cancel an affected native ALU/MUL/DIV operation on its instruction's flush, clearing active/busy, pending-result validity, and request tracking at the active clock edge with priority over stalls, progress, and transfers; suppress stale results and release the unit without waiting for completion. | Discard flushed arithmetic work promptly while preserving instruction ownership, precise side effects, and the separate memory, CV-X-IF, and interrupt contracts. | Agreed; extended to FPU operations by D-239 |
| D-168 | Use one central arbiter/controller for global events, redirects, affected-instruction flushes, and trap/interrupt draining; retain local stage/unit handshake and progress control and a separate hazard/forwarding block, preserving combinational DE branch redirection. | Make global priorities explicit while keeping execution, memory, and dependency control modular. | Implemented controller interfaces/event sequencing and core binding; Section 3.2.1 and D-289; initial XIF under D-301; core debug open |
| D-169 | Contain a live synchronous exception as soon as it is recognized, block or discard younger instructions, let older instructions finish, and carry the faulting instruction's metadata to WB for one architectural trap-entry event without normal retirement. | Keep trap-state updates at one point while preventing younger effects before the exception reaches WB. | Implemented native early containment and WB trap path; Sections 3.2.1, 3.13 and 9.2 |
| D-170 | Gate younger data-memory requests until every older instruction has completed successfully or is proven unable to fault; cover reads, writes, shared-LSU custom accesses, and equivalent irreversible-effect ordering on separate custom paths. | Prevent stores and device reads from escaping before an older fault is resolved, without blocking older work or requiring a custom request's own WB commit permission. | Implemented native MEM effect permission; future custom-memory mechanisms remain deferred under D-234 |
| D-171 | Serialize `MRET` from DE, let older instructions finish, and perform return-state reads/updates and the redirect to `mepc` at WB; preserve DE resolution for ordinary `ret`/`JALR` and accept the later `MRET` redirect. | Favor explicit privilege-state updates and simple ordering over trap-return performance. | Implemented serialized MRET control, CSR updates and WB redirect; Sections 3.13 and 18.1 |
| D-172 | Support every four-byte-aligned 32-bit `mtvec.BASE` in Direct and Vectored modes, with all BASE bits writable and no additional Vectored-mode alignment restriction. | Preserve software placement flexibility and compute the full vectored interrupt target without imposing stronger hardware alignment requirements. | Agreed |
| D-174 | Pin the 20260120 Unprivileged and Privileged Architecture manuals for the selected ISA and privilege features; require explicit decisions for additional extensions or baseline changes. | Give implementation and verification a fixed normative ISA reference while retaining separately agreed interface and debug versions. | Agreed |
| D-175 | With `ISA_E = 1`, trap instructions that use unavailable integer registers `x16`–`x31` as illegal, without execution, low-register aliasing, or CV-X-IF offload; check actual operands rather than unused or immediate fields. | Make RV32E register restrictions explicit and consistent across native and custom instructions. | Agreed |
| D-176 | Reset `mtvec` to `32'h00000000` (Direct mode, BASE zero), independently of the reset entry address input; firmware installs its desired vector before enabling interrupts. | Establish a deterministic trap entry at address zero until firmware initializes the trap vector. | Agreed |
| D-177 | Map unsupported `mtvec.MODE` writes (`2` or `3`) to Direct (`0`) while accepting the written BASE, independently of previous MODE; retain supported modes and preserve normal CSR access checks. | Define deterministic WARL behavior and legal readback without trapping solely for an unsupported mode value. | Agreed |
| D-178 | Execute WFI as a NOP in M-mode and in U-mode with `TW = 0`; immediately trap U-mode WFI as illegal with `TW = 1`. Reset TW to zero, make it M-mode writable in M+U configurations, and hardwire it to zero in M-only configurations. | Allow firmware to intercept user-mode WFI with simple privilege checks and no timeout counter. | Agreed |
| D-179 | Reset `mcycle` and `minstret` to zero and implement independently writable `mcountinhibit.CY` and `.IR`, both resetting to zero so counting is enabled after reset. | Provide deterministic counter startup and allow firmware to freeze either counter independently of user-mode read permissions. | Agreed |
| D-180 | In M+U configurations, reset M-mode-writable `mcounteren.CY` and `.IR` to zero so U-mode counter reads initially trap until firmware grants access. | Make lower-privilege counter access an explicit firmware choice while leaving counting controlled independently by `mcountinhibit`. | Agreed |
| D-181 | Retain read-only `cycle`/`cycleh` and `instret`/`instreth` aliases of the existing machine counters in both M-only and M+U configurations, with M-mode reads independent of user-mode access controls. | Keep software counter access consistent across privilege configurations without additional counter storage. | Agreed |
| D-182 | Limit performance monitoring in the first specification draft to cycle and retired-instruction counts; defer additional event counters to a later revision. | Keep the initial monitoring implementation small while retaining the existing cycle/retirement counters and controls. | Agreed; unused machine HPM CSR behavior defined by D-184 |
| D-183 | Reset `mscratch`, `mepc`, `mcause`, and `mtval` to `32'h00000000`, independently of the reset entry address input. | Give software and verification deterministic trap and scratch CSR startup values. | Agreed |
| D-184 | Make unused machine HPM counters 3 through 31, including RV32 high halves, and their event selectors return zero and ignore otherwise permitted writes, while preserving normal CSR privilege/access checks. | Provide the standard constant-zero HPM implementation without additional counter or selector storage. | Agreed |
| D-185 | Reset `mstatus.MIE`, `.MPIE`, `.MPRV`, and `.TW` to zero and `.MPP` to M-mode; reset `.FS` to Initial (`1`) with `ISA_F = 1`, otherwise hardwire FS to Off (`0`). | Establish deterministic privilege and interrupt startup state while allowing implemented floating-point instructions without a firmware FS-enable step. | Non-F reset values retained; full-F FS policy deferred by D-235 |
| D-186 | With `ISA_F = 1`, reset `fcsr` and its `frm`/`fflags` views to zero, selecting round to nearest, ties to even, with no accrued exceptions, while retaining reset FS = Initial. | Give floating-point control and status a deterministic startup state. | Full-F policy deferred; zero-reset FP CSRs retained for Zfinx by D-235 |
| D-187 | With `ISA_F = 1`, provide `32'h00000000` (`+0.0`) as the post-reset value of every floating-point register `f0` through `f31`, without firmware initialization; leave the hardware initialization mechanism open. | Give the enabled floating-point unit a defined initial register state consistent with reset FS = Initial. | Deferred with full F by D-235; no separate FP register file for Zfinx |
| D-191 | Implement Zicsr 2.0 in every configuration without an optional parameter; include it in software ISA descriptions, using `rv32i_zicsr` for the default instruction set. | Explicitly identify the mandatory CSR instructions used by the privileged core and keep software and verification ISA settings consistent. | Agreed |
| D-195 | Keep future atomic-extension and OBI atomic-operation support configurable through planned `ISA_A`, defaulting to zero; reject enabled settings until implemented and defer the detailed atomic ISA/memory profile. | Preserve a configuration path for native atomic instructions and the required memory-system support. | Agreed; implementation deferred |
| D-196 | Add planned `MUA_HARDENED`, defaulting to zero, with future OBI parity/checksum generation and checking on both ports; keep it independent of atomic-extension selection and reject enabled settings until implemented. | Make protocol-integrity support an explicit future microarchitecture feature while leaving its detailed scope and fault handling open. | Agreed; implementation deferred |
| D-199 | Give native load/store address-misaligned exceptions priority over PMP access denial for the same instruction, without requiring a PMP check or issuing a bus request; preserve the original effective address for trap reporting. | Reject unsupported misaligned data accesses early while preserving precise exception ordering. | Agreed |
| D-200 | In M+U configurations, retain written MPP values U (`0`) and M (`3`) and map unsupported values `1` or `2` to M; in M-only configurations hardwire MPP to M. Preserve architectural trap/MRET updates and normal CSR access checks. | Define deterministic privilege-field WARL behavior without storing unsupported return modes. | Agreed |
| D-201 | Hardwire `mepc[1:0]` to zero with C disabled; with C enabled, hardwire bit 0 to zero and allow bit 1 to be written. Retain upper address bits and use the same aligned value for CSR reads and MRET. | Match the configured instruction alignment and preserve halfword-aligned return addresses in compressed-instruction configurations. | Agreed |
| D-202 | Use a dedicated CSR module that checks accesses and reports exceptions; trap accesses outside the documented map as illegal, preserve mapped constant-zero/WARL behavior, and suppress ordinary CSR/GPR updates on faults through the core's precise WB trap path. | Centralize CSR legality and register semantics while retaining one architectural trap-entry mechanism. | Implemented CSR interface, legality and precise WB trap path; Sections 18.2 and 3.13; access timing under D-203 |
| D-203 | Process native CSR instructions in one eligible WB cycle with combinational reads/checks/write calculation and successful updates on the active clock edge; add no CSR-unit wait states and prevent repeated updates while held. | Keep uniformly serialized CSR execution simple while preserving atomic commitment, fault handling, and normal counter progression. | Agreed |
| D-204 | Make the CSR module own architectural CSR storage and updates, including counters and enabled PMP/floating-point CSR state; provide explicit state outputs and event inputs, with the PMP permission checker separate. | Give architectural CSR state one ownership boundary while keeping event detection, global arbitration, and permission checking modular. | Implemented CSR state/events and shared-PMP connections; Sections 18.2 and 3.13; FPU backend integrated under D-304; core debug sequencing open |
| D-205 | Reuse DE serialization and WB completion for FENCE: block younger execution, let older work finish, and retire only after the required native/custom/external memory-ordering conditions are satisfied. | Reuse existing serialization control for the conservative full barrier while preserving the external ordering contract. | Agreed; interface defined by D-208; system-specific ordering details TBD |
| D-206 | Reuse DE serialization and WB completion for optional FENCE.I; hold new fetches through required synchronization, invalidate stale instruction state at completion, and restart at the fence's successor while draining and discarding stale bus responses. | Reuse serialization control and define the instruction-fetch restart point without assuming internal caches or bypassing external visibility requirements. | Agreed; interface defined by D-207; system-specific synchronization requirements TBD |
| D-209 | Hardwire `mstatush` and read-only `mconfigptr` to zero in every configuration; provide constant-zero `menvcfg` and `menvcfgh` only with U-mode enabled. Ignore otherwise permitted writes to the writable CSR addresses and preserve normal privilege, read-only-address, and unmapped-address checks. | Complete the baseline status/environment/configuration-discovery CSR choices without additional writable state. | Agreed |
| D-210 | Omit `mcounteren` with `ISA_UMODE = 0` and trap accesses to its address as illegal instructions; retain machine counters, `mcountinhibit`, and M-mode access to the read-only counter aliases. | Remove a lower-privilege access-control CSR when no lower privilege mode is implemented, without changing machine-mode counter functionality. | Agreed |
| D-211 | Make CY and IR the only writable bits in `mcountinhibit` and, when present, `mcounteren`; hardwire every other bit to zero and ignore otherwise permitted writes. | Match the cycle/retirement-only counter profile without storing unused inhibit or permission controls. | Agreed |
| D-212 | Map read-only `hpmcounter3` through `hpmcounter31` and their RV32 high halves in every configuration; return zero for M-mode reads, trap U-mode reads through hardwired-zero HPM permissions, and trap accesses requesting writes. | Provide counter aliases consistent with the constant-zero machine HPM counters and the agreed lower-privilege access controls. | Agreed |
| D-217 | Support any integer `MUA_IF_BUFFER_WORDS` capacity of at least two, including non-power-of-two values, in all configurations; retain the default of two word slots and two outstanding fetch requests, and reject invalid capacities during configuration validation. | Keep fetch storage configurable while guaranteeing space for instruction assembly across two fetch words. | Agreed |
| D-219 | Add independent boolean `MUA_FORWARD_EX_TO_DE` and `MUA_FORWARD_MEM_TO_DE` controls under the `MUA_FORWARDING` master switch; when an operand is needed in DE, use an enabled available result from its youngest older writer or stall until that writer reaches a later enabled source, retaining WB-to-DE forwarding. | Make the EX-to-DE timing path optional while supporting MEM-to-DE bypass and correct stall-based fallback without using stale older values. | Agreed; defaults defined by D-226; baseline load-result rule D-223 extended by D-318 |
| D-220 | Add independent boolean `MUA_FORWARD_MEM_TO_EX`, defaulting to one and subordinate to `MUA_FORWARDING`; forward available MEM results to EX consumers or use another valid operand route or dependency stalls when the path is disabled. | Support adjacent dependent native ALU operations without requiring the combinational EX-to-DE path, while allowing experiments with MEM-to-EX bypass disabled. | Agreed; baseline load-result rule D-223 extended by D-318; stall retention defined by D-224 |
| D-221 | Add independent boolean `MUA_FORWARD_WB_TO_EX`, defaulting to one and subordinate to `MUA_FORWARDING`; forward available WB results to EX consumers with the existing youngest-writer and validity checks, or use another valid route or dependency stalls when disabled. | Supply operands whose producers have advanced beyond MEM without requiring earlier DE forwarding, while retaining independent path configuration. | Agreed; stall retention defined by D-224 |
| D-222 | Resolve native integer store data through the configured operand forwarding/hazard logic in EX and retain it with the effective address before transfer to MEM; require no late store-data forwarding or register-dependency wait in MEM. | Keep register dependency resolution out of the MEM-stage LSU while preserving ordinary byte-lane and bus handling. | Agreed |
| D-223 | Require successful native load responses to be captured in core registers before their data becomes forwardable; forward the correct selected/extended value through enabled paths, with no direct external-response bypass and no fixed load-use stall count. | Separate external response timing from dependent computation while preserving variable-latency memory and precise faults. | Historical registered-only policy superseded for ordinary WB-to-DE/EX by D-319; dedicated late-C retains this qualification |
| D-224 | Retain correctly resolved operands needed by a stalled consumer, or its completed result, while older producers drain; allow necessary local capture without advancing or reissuing the held instruction, and invalidate retained validity on owning flush/reset. | Prevent a stalled consumer from losing a forwarded value when its producer leaves the forwarding stage. | DE source-retention requirement superseded by selectable policy D-275; executing-consumer/result retention and protocol stability remain required |
| D-225 | Finalize nonfaulting branch/JAL/JALR resolution and any DE redirect only with the instruction's accepted DE-to-EX transfer, required operands ready, and central arbitration permitting it; wait while held and perform the action once. | Keep DE control flow simple without bookkeeping for an early redirect from a stalled branch. | Agreed; existing prediction, precise-fault, and XIF issue contracts preserved |
| D-226 | Default both `MUA_FORWARD_EX_TO_DE` and `MUA_FORWARD_MEM_TO_DE` to one, retaining their independent disable controls and the `MUA_FORWARDING` master switch. | Enable all currently selectable operand-forwarding paths in the default configuration while preserving timing and stall experiments. | Agreed |
| D-227 | Hold a native consumer in DE until every required EX operand is captured or guaranteed available through an enabled bypass on entry to EX; preserve back-to-back ALU forwarding and reject unknown pending-load/offload availability as a guarantee. | Keep unresolved operand waits out of EX without waiting unnecessarily for register writeback. | Baseline retained; D-318 adds explicit optional load-deferred admission without a next-cycle guarantee; DE-consumed operands and precise faults retain their own rules |
| D-235 | Make ratified Zfinx 1.0 the floating-point implementation goal through optional `ISA_ZFINX = 0` by default; support RV32I and RV32E, retain zero-reset FP CSRs with FS hardwired Off, and defer full F and its separate register file with `ISA_F = 0` required until implemented. | Provide hardware floating-point computation without another 32-by-32-bit register file while preserving the default RV32I milestone and minimal integer-register reset. | Agreed; blocking-EX integration defined by D-237; implemented under D-304; mapped timing remains open |
| D-236 | Implement a third combinational integer read port whenever Zfinx or three-source XIF is enabled, sharing the port with instruction-specific selection of independent Zfinx `rs3` or custom old `rd`; cover all used sources with the common dependency and forwarding logic. | Read three operands together in DE and reuse the logic across native floating-point and custom instructions. | Agreed; no extra operand-collection cycle or new port-count parameter |
| D-237 | Execute native Zfinx operations through an FPU attached to EX independently of XIF; hold EX until result/status are ready and MEM can accept them, allow older stages to drain, and commit destination and accrued exception flags at WB with no updates from discarded instructions. | Preserve the five-stage in-order model and reuse native arithmetic backpressure while leaving FPU implementation selection open. | Agreed; imported-IP language exception and FPU cancellation defined by D-238 and D-239; FPU latency policy defined by D-241; CVFPU / FPnew integrated under D-304; physical flow qualification remains open |
| D-239 | Apply the native immediate owning-instruction flush cancellation rule to the FPU: clear affected busy/result validity at the active edge, suppress result and flag updates, and release EX without waiting for completion; pending interrupts retain completion-before-entry behavior. | Keep FPU flush behavior consistent with native MUL/DIV and prevent stale results or flags from reaching another instruction. | Agreed; imported-unit cancellation wiring and validation remain implementation work |
| D-240 | Focus the current floating-point implementation on scalar Zfinx with FP32 and required integer conversions; defer packed SIMD and additional FP formats, including FP8 and FP16. | Bound the initial FPU integration to the selected ISA rather than adopting every capability offered by an imported unit. | Agreed; latency policy defined by D-241; CVFPU selected under D-302 and integrated under D-304 |
| D-241 | Allow backend-defined and potentially operand-dependent FPU latency without fixed-cycle padding; use request/result handshakes and backpressure to start once, retain completed data/status, and advance EX only when the result is available and MEM can accept it. | Keep FPU integration independent of an unselected implementation and configuration while preserving correct blocking pipeline behavior. | Agreed; exact backend latencies remain TBD; native integer MUL/DIV fixed-latency requirements retained |
| D-260 | Name the shared extended add/sub component `uqu_arith`; keep ALU logic/variable shifts and MUL/DIV-specific steering/fixed shifts in their enclosing blocks. | Reuse a small arithmetic primitive while preserving physical ALU sharing for the first iterative step. | Agreed; initial 33-bit implementation and carry convention described in Section 3.4 |
| D-261 | Give DIV/DIVU/REM/REMU exactly `ceil(2/F) + 32/F + 1` EX cycles: two sequential magnitude preparations at F=1 or two parallel preparations in one cycle at F>=2, followed by the iterations and one completion cycle; use existing arithmetic slices and reserve all phases for unsigned and special cases too. | Reuse available unrolled arithmetic for operand preparation while keeping latency operand-independent. | Agreed; supersedes the divider timing in D-155 and D-157; default F=8 gives six cycles; iterative MUL timing remains D-159 |
| D-251 | Fix enabled PMP capacity at sixteen configurable entries, numbered zero through fifteen, and remove the external ISA_PMP_REGIONS parameter; retain optional ISA_PMP with default zero and fixed four-byte granularity. | Provide one standard PMP capacity without region-count configuration or alternative-count implementation work. | Agreed; supersedes D-145 and D-146 |
| D-262 | Default `MUA_MUL` to `iterative` alongside `MUA_DIV = iterative`, retaining `MUA_MULDIV_ITERUNROLL = 8`; preserve parallel multiplication as an explicit configuration option. | Share the iterative arithmetic chain between MUL and DIV in the default M-enabled implementation. | Historical default; superseded by D-317 below |
| D-263 | Place the first shared `uqu_arith` instance and its input mux in parent EX, with ALU and MUL/DIV as siblings exposing combinational arithmetic ports; retain MUL/DIV's additional `F - 1` slices and existing execution timings. | Make resource ownership explicit in the stage that already owns the executing instruction and keep the unit boundaries independent. | Agreed; supersedes the earlier ALU-owned arrangement; interfaces described in Sections 3.5 and 3.6 |
| D-264 | Keep DE/EX and EX/MEM registers in the EX stage parent; EX owns only local execution control/tracking, its functional units, and the first shared arithmetic instance. | Separate pipeline storage and instruction identity from stage execution while preserving one-time unit issue, backpressure, and age-qualified cancellation. | Agreed; EX component and parent-register fixture described in Section 3.7 |
| D-265 | Instantiate the same stateless PMP checker separately in IF and MEM, consuming PMP configuration/address state owned solely by the CSR unit through core-parent connections. | Check instruction and data accesses independently while sharing implementation and keeping architectural protection state in one place. | Superseded by D-266: core-owned two-port block with shared region decoding |
| D-266 | Place one stateless two-port PMP block in the pipeline-stage parent at core scope; share region decoding from CSR-owned state and perform concurrent independent IF/MEM address, priority, and permission checks. | Share configuration decoding explicitly while preserving simultaneous instruction/data checks and single ownership of architectural protection state. | Implemented dual-port block, CSR state and concurrent IF/MEM core wiring; Sections 8.1, 18.2 and 3.13 |
| D-267 | Implement CSRs as explicitly decoded state fields, allocating storage only for architecturally mutable fields in the selected configuration; assemble read values from state/constants/inputs/aliases and inspect representative synthesized storage. | Avoid a general writable CSR array and storage for hardwired, reserved, aliased, or disabled-feature payloads while preserving all architectural access and update semantics. | Implemented; standalone bindings and measured state budget in Section 18.2 |
| D-268 | Implement the initial decoded CSR register file with one-shot WB commitment, explicit accepted architectural events, compact M/U/mtvec/mcause fields, optional Zfinx/PMP state, reserved PMP W-only writes legalized by clearing W, and explicit rejection of deferred debug/full-F/atomic configurations. | Provide the baseline CSR component with measured configuration-dependent storage while preserving architectural access semantics and leaving global pipeline arbitration in the parent. | Debug restriction superseded by D-271; implemented under D-267; exact bindings and local priorities in Section 18.2 |
| D-269 | Keep EX/MEM and MEM/WB registers in the MEM stage's parent; MEM owns one LSU and local one-shot issue tracking, exposes the parent PMP query, and blocks replacement completion/issue while killed bus work drains without stalling older WB. | Preserve precise transaction/identity association and shared PMP ownership with minimal stage-local control. | Implemented; stage and parent-register fixture in Section 3.9 |
| D-270 | Make WB own the CSR unit and native result/commit logic while MEM/WB, GPR storage, current privilege, arbitration and redirects remain in the core parent; qualify architectural token effects with one acceptance and defer XIF/debug explicitly. | Keep native WB precise and stateless around existing CSR storage, with independent fault reporting and no repeated held-token effects. | XIF/debug deferral superseded by D-271; stage/parent fixture and event contract in Section 3.10 |
| D-271 | Complete WB standard CV-X-IF commit/result and conditional paired-write support, plus debug-only CSR state, EBREAK/DRET and debug exception routing; retain parent-owned pipeline registers, issue tracking, privilege/Debug Mode and global control. | Complete optional WB functionality with one XIF permission bit, no result queue or proprietary coprocessor channels, and compact debug state. | Implemented; extends D-268 and D-270; exact bindings and tests in the WB component guide |
| D-272 | Implement a stateless native decoder under DE, alongside DE-owned operand and branch/target logic; retain core-owned GPR storage, boundary registers and shared control. Separate static native recognition/register legality from XIF recognition and runtime permission checks. | Begin DE with a reusable combinational component and preserve existing stage/parent responsibilities and precise-exception handling. | Decoder, branch, DE and full-core integration implemented; Sections 3.11–3.13 and D-273/D-280/D-289/D-301 |
| D-273 | Implement uqu_branch as a stateless DE component for comparisons, targets, links and alignment diagnostics; retain prediction/BTB in IF and transfer-qualified redirects and precise trap sequencing in DE/core. | Reuse native decoder controls while separating execution truth from frontend prediction and keeping branch arithmetic independent of EX. | Implemented; C-disabled/enabled component and decoder-fed tests, Section 6.1 |
| D-274 | Supply DE with three resolved source values, a per-source current-readiness mask and a separate per-source EX-bypass guarantee mask; require current readiness for DE consumption and current readiness or a proven EX guarantee for native EX consumption. | Preserve adjacent dependent execution without requiring EX-to-DE forwarding, while distinguishing usable values from stale inputs and keeping hazard matching in the core parent. | Baseline contract retained; D-318 adds a distinct load-deferred permission mask; Section 4.1; optional DE retention under D-275 |
| D-275 | Centralize dependency/forwarding resolution in core-owned uqu_hazard, with boolean MUA_DE_OPERAND_RETENTION selecting continuous DE resolution (0, default) or local per-instruction source retention (1) behind the same DE interface. | Enable area/performance exploration without duplicating stage hazard logic, while preserving youngest-writer checks, EX guarantees and protocol-required holding state. | Implemented component and core/stage integration; Sections 4.2 and 3.13; supersedes unconditional DE retention in D-224 |
| D-276 | Make the core-owned hazard unit serve DE and EX with consumer-relative producer priority, common result qualification and register-source forwarding; preserve local stage handshakes and central global control. | Centralize dependency policy across both consumer stages without introducing late MEM operand waits or mixing bus/execution control into hazard tracking. | Implemented standalone under D-279; Section 4.2.1; MUA_DE_OPERAND_RETENTION affects only optional DE source storage |
| D-277 | Feed the hazard unit normalized EX/MEM/WB producer descriptors containing slot occupancy, up to two pending destinations, primary-result availability/forwardability/data and actual stage advance; assemble these in the core from pipeline metadata and stage outputs. | Keep pending dependencies visible before completion, prevent forwarding intermediate values and separate instruction-specific completion semantics from dependency matching. | Implemented normalized producer interface and core descriptor assembly; Sections 4.2.3 and 3.13 |
| D-278 | Use three explicitly named DE/EX source slots with address/value/use information, a DE need-now mask, EX captured-valid bits and per-source resolved values/readiness; invalidate optional DE retention through de_valid_i/de_clear_i with clear priority at the edge and no combinational output suppression. | Keep operand availability separate from stage stall control and instruction lifetime explicit without introducing a second EX operand bank. | Standalone interface implemented under D-279; consumer/lifecycle bindings in Section 4.2.4 |
| D-279 | Implement the standalone hazard unit with normalized producer inputs, DE/EX source resolution, movement-qualified guarantees and optional DE operand retention; add explicit boolean configuration support and a retained-RV32I preset. | Make the agreed dependency policies executable and testable before assembling DE or the full core. | Implemented component and core/stage integration; Section 4.2.5 and hazard guide; component regression, lint and storage checks retained |
| D-280 | Implement DE around decoder/branch/runtime checks and hazard-resolved sources, with parent-owned boundary registers and central permission; implement optional standard coupled XIF issue, stable operands, acceptance tracking and core-internal rejected/bad-transaction kill cleanup. | Assemble the agreed stage contract with precise early containment, guaranteed EX bypass metadata and one-time branch/offload actions while keeping core/retirement ownership explicit. | Implemented DE and native parent-fixture/core integration; Sections 3.12–3.13; initial XIF ID/cleanup connected under D-301 |
| D-282 | Implement stateless integer RV32C expansion with explicit original bits, compressed/illegal/HINT flags, C-disabled bypass and unchanged native words; preserve HINT register fields for downstream RV32E checks. | Reuse the decoder and DE, retain precise fault/link identity and eliminate expansion logic when C is disabled. | Implemented expansion, fetch assembly and core integration; Sections 15.1–15.5 and 3.13; standard XIF compressed channel deferred |
| D-283 | Select compressed decoding through MUA_C_IMPL = decompress or decode_compressed, with MUA_C_DECOMPRESS_STAGE = if or de for expansion placement; default to decompress/if and ignore the selectors when C is disabled. | Compare expansion placement against parallel direct decoding while preserving ISA, original instruction identity, shared DE execution control and standard XIF ownership. | All three paths implemented in IF/DE and core; Sections 15.1, 15.5 and 3.13; PPA evaluation open |
| D-284 | Implement uqu_ifetch as an ordered two-outstanding word OBI engine with externally supplied core-PMP denial, latched aligned address, registered retained result/error and persistent killed-request drain; keep one shared core-owned PMP for IF and MEM/LSU. | Build IF transaction handling independently of buffering, assembly, decoding and global control while preserving protection ownership and bus obligations. | Implemented standalone/shared-PMP fixtures, production IF and core integration; Sections 15.2–15.5 and 3.13 |
| D-285 | Implement stateless uqu_if_aligner over two ordered words with original instruction/length, next-PC and qualified-consumption suggestions; contain fetch faults with the correct first/second portion address and leave storage, PMP, decode and transfer control outside. | Separate word selection/assembly from transaction handling and configurable compressed decoding while preserving precise fault identity and word reuse. | Implemented standalone, prefetch, IF and core integration; Sections 15.3–15.5 and 3.13; component error/availability and stream checks retained |
| D-286 | Implement uqu_if_buffer as a fetched-word FIFO with two read windows, simultaneous pop/push, non-power-of-two capacity and minimal reset; keep prefetch addresses, response reservation and redirect control in IF, verified by a real fetch/buffer/aligner fixture. | Separate storage from instruction selection and bus handling, originally reserve capacity implicitly for the single-slot engine; the pipelined engine now reserves its own completion capacity under Section 15.4, and preserve killed-response obligations. | Implemented standalone, prefetch, IF and core integration; Sections 15.4–15.5 and 3.13; non-power-of-two/depth regressions retained |
| D-287 | Assemble uqu_stage_if around fetch, word storage, alignment and selected IF expansion; own frontend pointers/containment while leaving IF/DE, PMP and global arbitration in the core; implement none/static_not_taken control with canonical encodings 0/1. | Make native frontend behavior concrete with reserved capacity, independent request/delivery holds, precise original instruction identity and persistent stale-transaction draining. | Implemented IF, parent fixtures and full-core connection; Sections 15.5 and 3.13; standard XIF compressed channel deferred |
| D-288 | Implement core-owned uqu_pipeline_ctrl with separate occupancy/completion, parent-owned slot enables/validity, age-qualified fault flushes, live IRQ drain/dispatch, serial metadata, older-WB memory safety proof and two-bit fence request/ack tracking; keep WB readiness independent of result completion and preserve WB's own accepted event. | Make native global sequencing executable without duplicating pipeline/CSR/unit state or creating protocol feedback paths; provide normalized drain/admission hooks for later optional adapters. | Implemented standalone, parent/MEM/WB fixtures and full-core binding; Sections 3.2.1 and 3.13; XIF ID adapter under D-301; core debug open |
| D-289 | Integrate native uqu_core with actual five stages, parent-owned boundaries/GPR/hazards/shared PMP/control, precise WB recovery, live privilege and MPRV-aware data checks; reject unfinished optional backends/adapters at elaboration. | Make the agreed first native implementation executable while keeping unsupported features explicit and preserving the existing component contracts. | Implemented; Section 3.13; RVFI/CSR, ELF/riscv-tests, scoped Spike and initial XIF available under D-290 through D-301; FPU integrated under D-304; core debug, formal and full physical flow unfinished; mapped synthesis under build D-306 |
| D-302 | Select CVFPU/FPnew for scalar Zfinx integration and propagate four per-group pipeline-register counts, one placement selector and one divide/square-root selector through complete hardware YAML, core, EX and FPU. | Explore internal timing/area choices without changing ISA coverage, five-stage boundaries or the blocking EX handshake contract. | Implemented; Section 3.3.2; dependency pin under D-303; execution and simulation qualification under D-304 |
| D-304 | Instantiate the pinned CVFPU in a blocking plain-Verilog Zfinx adapter, translate normalized operations, sample imported reset, cancel on flush and carry results/status to retirement. Default to qualified TH32, retain THMULTI and reject PULP while its known flag failures remain. | Complete actual scalar floating-point execution with explicit backend limits, no extra architectural stages or FP register file, and independent arithmetic/lifecycle checks. | Implemented adapter, EX/core, component exact-arithmetic oracle and RVFI FP CSR observations; Section 3.3 and verification Section 2.9; incorrect exponent-based UF filtering removed under D-305; physical qualification and PULP remain open |
| D-305 | Add independent Spike Zfinx ELF execution and observe actual third operands/effective rounding in a simulation companion. Preserve IEEE boundary-underflow status and correct the exact-arithmetic oracle using unbounded-exponent tininess. | Check the ISA through an external model and expose common assumptions shared by native RTL/oracles. | Implemented; verification Section 2.10; architectural certification and formal FP models remain open |
| D-315 | Issue native data requests combinationally in MEM, transfer ownership to WB on grant, and complete loads/stores or raise precise bus faults in WB; allow successful response/request overlap while preserving registered-only DE/EX load forwarding. | Remove mandatory request and completion bubbles without speculative memory effects, extra pipeline boundaries or a store buffer. | Implemented LSU/MEM/WB/core; generic WB forwarding supersedes the original registered-only rule under D-319; Sections 3.8–3.10 |
| D-316 | Bypass an empty IF request holding slot so permitted fetches can be granted in their first eligible cycle; capture stalled requests, preserve registered responses and remove idle address masking. | Align imem/dmem request presentation and reduce cold/redirect refill by one cycle without changing sustained bandwidth or outstanding limits. | Implemented engine, production IF/core regressions and BTB halfword characterization; Sections 15.2 and 15.4 |
| D-317 | Make MEM/EX2 canonical; default to two-row PP/Dadda/BK with late-C compressor fusion (`dadda_mac`), retaining EX1 product-only `dadda` and shared `iterative` MUL. Remove superseded compressor/adder/cut settings and implementations. | Preserve independent throughput and accumulator recurrence, retain latency/area comparison baselines, and reduce active implementation and verification complexity. | Implemented; current contract in Section 3 and measurement rationale in [multiplier selection](uqu_guide.impl.md#evaluate-arithmetic-and-storage-changes). |
| D-318 | Add independent default-off live WB-load forwarding to DE/EX and optional LSU response-register removal; explicit EX load-deferred admission may wait for a variable-latency result without claiming next-cycle availability. Preserve the registered late-C route and precise fault/ownership checks. | Explore load-dependency latency and response-storage area while keeping baseline behavior and independently selectable timing paths. | Historical load-specific controls/defaults superseded by D-319; response-buffer removal and explicit deferred admission remain under Sections 3.8–3.10 and 4. |
| D-319 | Replace load-specific WB route switches with generic `MUA_FORWARD_WB_TO_DE` and `MUA_FORWARD_WB_TO_EX`, both default one and subordinate to `MUA_FORWARDING`; all qualified WB producers use the same result interface. Keep response storage independent (name/default subsequently revised by D-320). | Separate forwarding destination selection from WB result selection and optional fallback storage; default loads now use the same live-result paths as other WB producers. | Implemented; supersedes D-318's load-specific switches/defaults and ordinary D-223 load restriction; dedicated registered late-MAC-C qualification and explicit load-deferred admission remain; storage naming/default superseded by D-320. |
| D-320 | Use positive `MUA_LSU_RESPONSE_BUFFER`, default zero: zero omits fallback response data/error/valid registers, one retains them. Keep generic WB forwarding independent. | Match the current integrated core's always-accept response contract and make storage an explicit opt-in for parents that may backpressure completion. | Agreed and implemented; supersedes the inverted storage option/default in D-318/D-319. Current XIF ownership/result-ready preserves the unbuffered contract; other integrations must provide response capacity. |
