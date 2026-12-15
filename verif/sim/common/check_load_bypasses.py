#!/usr/bin/env python3
"""Check generic WB routes and LSU buffer elaboration with Yosys; this is not physical timing signoff."""

import argparse
import collections
import json
from pathlib import Path
import shutil
import subprocess

from hw_config import write_header

ROOT = Path(__file__).resolve().parents[3]


def synthesize(yosys, directory, top, parameters, stem):
    assignments = ' '.join(f'-set {key} {value}' for key, value in parameters.items())
    netlist = directory / (stem + '.json')
    commands = [
        f'read_verilog -I{directory / "include"} {ROOT / "src/uquintus" / (top + ".v")}',
    ]
    if parameters:
        commands.append(f'chparam {assignments} {top}')
    commands += [
        f'hierarchy -check -top {top}', 'proc', 'opt',
        f'write_json {netlist}', 'stat',
    ]
    script = directory / (stem + '.ys')
    script.write_text(';\n'.join(commands) + '\n')
    subprocess.run([yosys, '-Q', '-T', '-l', str(directory / (stem + '.log')),
                    '-s', str(script)], check=True, stdout=subprocess.DEVNULL)
    return json.loads(netlist.read_text())['modules'][top]


def lsu_storage(module):
    state = {name: cell for name, cell in module['cells'].items()
             if 'dff' in cell['type'].lower()}
    bits = sum(len(cell['connections']['Q']) for cell in state.values())
    buffer_bits = set()
    for name, wire in module['netnames'].items():
        if 'gen_response_buffer.' in name and name.endswith('_q'):
            buffer_bits.update(wire['bits'])
    return {'state_bits': bits, 'response_buffer_bits': len(buffer_bits),
            'cells': len(module['cells'])}


def combinational_reach(module, source):
    edges = collections.defaultdict(set)
    for cell in module['cells'].values():
        if any(kind in cell['type'].lower() for kind in ('dff', 'latch', 'mem')):
            continue
        inputs, outputs = set(), set()
        for port, direction in cell['port_directions'].items():
            (inputs if direction == 'input' else outputs).update(
                bit for bit in cell['connections'][port] if isinstance(bit, int))
        for bit in inputs:
            edges[bit].update(outputs)
    reached = set(module['ports'][source]['bits'])
    pending = list(reached)
    while pending:
        for bit in edges[pending.pop()] - reached:
            reached.add(bit)
            pending.append(bit)
    return reached


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--yosys', default='yosys')
    parser.add_argument('--output', type=Path, default=ROOT / 'build/load-bypass-structure')
    args = parser.parse_args()
    yosys = shutil.which(args.yosys)
    if not yosys:
        parser.error('Yosys is required; provide --yosys or install it externally')
    directory = args.output.resolve()
    if any(c.isspace() or c in ';"' for c in str(directory)):
        parser.error('output path must not contain whitespace, quotes or semicolons')
    directory.mkdir(parents=True, exist_ok=True)
    write_header(json.loads((ROOT / 'config/selectors.json').read_text()), directory / 'include')
    report = {'tool': subprocess.check_output([yosys, '-V'], text=True).strip(),
              'scope': 'optimized RTL cells, no technology mapping or physical timing',
              'lsu': [], 'hazard': []}
    for response_buffer in (0, 1):
        module = synthesize(yosys, directory, 'uqu_lsu',
                            {'MUA_LSU_RESPONSE_BUFFER': response_buffer},
                            f'lsu-buffer-{response_buffer}')
        storage = lsu_storage(module)
        assert storage['response_buffer_bits'] == (34 if response_buffer else 0), storage
        report['lsu'].append({'response_buffer': response_buffer, **storage})
    assert report['lsu'][1]['state_bits'] - report['lsu'][0]['state_bits'] == 34
    # Exercise the declaration default too: omitting the parameter must remove
    # fallback state, rather than silently retaining the former buffered default.
    default_module = synthesize(yosys, directory, 'uqu_lsu', {}, 'lsu-default')
    assert int(default_module['parameter_default_values']['MUA_LSU_RESPONSE_BUFFER'], 2) == 0
    report['lsu_default'] = {'response_buffer': 0, **lsu_storage(default_module)}
    assert report['lsu_default'] == report['lsu'][0], report['lsu_default']
    # Include the third/late-C source while checking each destination route and
    # the global master gate. Connections are traversed through logic, not flops.
    for master, de, ex in ((1,0,0), (1,1,0), (1,0,1), (1,1,1), (0,1,1)):
        parameters = dict(ISA_M=1, MUA_FORWARDING=master,
                          MUA_FORWARD_WB_TO_DE=de, MUA_FORWARD_WB_TO_EX=ex)
        module = synthesize(yosys, directory, 'uqu_hazard', parameters,
                            f'hazard-{master}{de}{ex}')
        reached = combinational_reach(module, 'wb_result_i')
        paths = {name: bool(reached.intersection(module['ports'][name]['bits']))
                 for name in ('de_rs0_o', 'ex_rs0_o', 'mem_c_o')}
        assert paths == {'de_rs0_o':bool(master and de),
                         'ex_rs0_o':bool(master and ex), 'mem_c_o':False}, paths
        report['hazard'].append({'parameters':parameters, 'generic_result_paths':paths})
    (directory / 'summary.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
