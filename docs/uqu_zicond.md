# Optional Zicond integer conditional operations

Set `ISA_ZICOND: 1` in a complete hardware configuration to enable Zicond 1.0. The RTL parameter defaults to zero, and existing presets explicitly disable it. The `rv32i_zicond`, `rv32e_zicond` and `rv32im_zicond` presets enable it. Configuration labels and software ISA flags include `zicond` only when enabled; the assembler/compiler must support that ISA string.

| Instruction | Architectural result |
| --- | --- |
| `czero.eqz rd, rs1, rs2` | `rd = rs2 != 0 ? rs1 : 0` |
| `czero.nez rd, rs1, rs2` | `rd = rs2 == 0 ? rs1 : 0` |

Both use opcode `0110011` and funct7 `0000111`. Their funct3 values are `101` and `111`, respectively. The condition tests the complete 32-bit value, including bit 31. Both source dependencies remain present even when the result is zero. Reads of x0 return zero; writes to x0 are discarded; source/destination aliases use the sources' original values. RV32E rejects any used register above x15. These semantics follow the [pinned RISC-V Zicond specification](https://docs.riscv.org/reference/isa/v20260120/unpriv/zicond.html).

## Datapath and configuration

The decoder identifies the two operations and selects rs1 and rs2. It does not evaluate the condition. EX waits for the ordinary resolved operands, including deferred forwarding, and the ALU conditionally masks rs1 based on rs2. Both instructions use the existing result handshake, holding register, flush behavior and result-forwarding path. They do not request the shared adder and do not require a third source port. A zero result is still an ordinary completed instruction.

The ALU operation codes are 9 (`czero.eqz`) and 10 (`czero.nez`); these internal codes are unrelated to the architectural funct3 values. The conditional-mask datapath is guarded by the elaboration parameter. When disabled, the decoder does not recognize either instruction, EX rejects their internal controls, and the ALU omits the zero detector and mask logic. The disabled ALU's deterministic zero fallback does not authorize an instruction. With XIF disabled, the architectural encoding traps as illegal; with XIF enabled, the existing unknown-instruction offload policy applies.

Zicond has no corresponding `misa` letter. Enabling it does not change mandatory Zicsr, existing extension settings, the number of register-file ports or the instruction pipeline. The conditional operation has no operand-dependent execution latency; ordinary dependency stalls and downstream backpressure still apply. Physical timing and area require a matched synthesis experiment.

## Verification

The focused `zicond` tests cover decode recognition, disabled behavior, full-width conditions, result values and control-flow through the processor pipeline. Run enabled and disabled configurations, for example:

```sh
make test COMPONENT=decode CONFIG=rv32i_zicond TEST=zicond
make test COMPONENT=decode CONFIG=rv32e_zicond TEST=zicond
make test COMPONENT=decode CONFIG=rv32i TEST=zicond
make test COMPONENT=alu CONFIG=rv32i_zicond TEST=zicond
make test COMPONENT=alu CONFIG=rv32i TEST=zicond
make test COMPONENT=de CONFIG=rv32i_zicond TEST=zicond
make test COMPONENT=de CONFIG=rv32i_xif TEST=zicond
make test COMPONENT=ex CONFIG=rv32i_zicond TEST=zicond
make test COMPONENT=ex CONFIG=rv32i TEST=zicond
make test COMPONENT=core CONFIG=rv32i_zicond TEST=zicond
make test COMPONENT=core CONFIG=rv32e_zicond TEST=zicond
make test COMPONENT=core CONFIG=rv32i TEST=zicond
make test-runner
```

The native regressions use independent instruction-level reference expectations. DE tests retain both source dependencies, exercise deferred operand availability and distinguish native execution from disabled-extension XIF acceptance/rejection. The pinned Spike comparison profile and performance-simulation model have not been qualified for Zicond; their frontends reject enabled configurations explicitly. This feature does not claim external differential, full-core formal or physical-design qualification.

Default-off equivalence against upstream `350c54ab04fde1af0b4d26c98272cc4ab29f954f` was checked with Yosys using `equiv_simple`, `equiv_induct` and `equiv_status -assert`: all 337 ALU and 346 decoder equivalence cells were proven. Their optimized generic cell counts were unchanged (47 ALU and 165 decoder cells). These are component equivalence and elaboration checks, not mapped area or clock-frequency measurements. The local proof scripts and logs are retained under `build/zicond-qualification/`.

Local validation on 15 December 2026 passed the enabled/disabled ALU, decoder, DE and EX regressions; focused RV32I and RV32E core runs; disabled-extension traps; and the full 21-test RV32IM/Zicond core suite. The common Python suite ran 197 tests with seven environment-dependent skips, and all 16 CI-selection tests passed. Clang 18.1.3 accepted the three presets' ISA/ABI strings. These results cover native simulation; the external-model and physical-design limits above still apply.
