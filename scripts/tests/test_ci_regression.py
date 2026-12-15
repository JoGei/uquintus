"""Keep the CI plan complete and retain failures across independent cases."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import signal
import sys
import tempfile
import textwrap
import time
import unittest
from unittest.mock import patch

import yaml


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    'ci_regression', ROOT / 'scripts/ci/regression.py')
regression = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(regression)


class RegressionPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = regression.build_plan(ROOT)
        cls.cases = cls.plan['cases']
        cls.pairs = {(case['component'], case['config']) for case in cls.cases}

    def test_every_supported_root_preset_runs_the_complete_core_suite(self):
        presets = {path.stem: yaml.safe_load(path.read_text())
                   for path in (ROOT / 'config').glob('*.yml')}
        supported = {name for name, config in presets.items() if not config['DEBUG']}
        core_cases = [case for case in self.cases if case['component'] == 'core']
        self.assertEqual({case['config'] for case in core_cases}, supported)
        self.assertEqual(len(core_cases), len(supported))
        self.assertTrue(all(case['test'] == 'all' for case in core_cases))
        self.assertEqual(self.plan['counts']['core_presets'], len(supported))
        self.assertEqual(self.plan['counts']['hardware_presets'], len(presets))

    def test_debug_exclusion_is_explicit_and_limited_to_core(self):
        excluded = self.plan['excluded']
        self.assertEqual({(item['component'], item['config']) for item in excluded},
                         {('core', 'rv32i_xif_debug')})
        self.assertTrue(all(item['reason'].strip() for item in excluded))
        self.assertNotIn(('core', 'rv32i_xif_debug'), self.pairs)
        self.assertIn(('de', 'rv32i_xif_debug'), self.pairs)

    def test_every_component_manifest_has_a_complete_suite(self):
        components = {path.stem for path in (ROOT / 'config/sim').glob('*.yml')}
        self.assertEqual({case['component'] for case in self.cases}, components)
        self.assertEqual(self.plan['counts']['components'], len(components))
        self.assertTrue(all(case['test'] == 'all' for case in self.cases))

    def test_workflow_matrices_execute_every_generated_shard(self):
        # A runner-only partition check cannot detect forgotten workflow shards.
        for action in ('lint', 'sim'):
            path = ROOT / '.github/workflows' / f'{action}.yml'
            workflow = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
            shards = workflow['jobs'][action]['strategy']['matrix']['shard']
            self.assertEqual([int(shard) for shard in shards],
                             list(range(regression.SHARD_COUNT)))

    def test_feature_suites_use_presets_that_enable_the_feature(self):
        required = {
            'rv32i_zicond': ('alu', 'de', 'core'),
            'rv32e_zicond': ('decode', 'core'),
            'rv32im_zicond': ('ex', 'ex_pipeline', 'core'),
            'rv32i_zfinx': ('fpu', 'ex', 'ex_pipeline', 'core'),
            'rv32i_pmp': ('pmp', 'ifetch_pmp', 'mem_pipeline', 'core'),
            'rv32im_dadda_mac': ('mac_pipeline', 'ex', 'ex_pipeline', 'core'),
        }
        for config, components in required.items():
            for component in components:
                with self.subTest(config=config, component=component):
                    self.assertIn((component, config), self.pairs)

    def test_all_compressed_implementations_cover_stage_and_core_integration(self):
        expected = {('decompress', 'if'), ('decompress', 'de'),
                    ('decode_compressed', 'if')}
        for component in ('de', 'de_pipeline', 'if_pipeline', 'core'):
            modes = set()
            for selected_component, config in self.pairs:
                if selected_component == component:
                    params = yaml.safe_load((ROOT / 'config' / f'{config}.yml').read_text())
                    if params['ISA_C']:
                        modes.add((params['MUA_C_IMPL'], params['MUA_C_DECOMPRESS_STAGE']))
            with self.subTest(component=component):
                self.assertEqual(modes, expected)

    def test_if_selection_exercises_instruction_data_replay_latency(self):
        active = []
        for component, config in self.pairs:
            if component != 'if':
                continue
            params = yaml.safe_load((ROOT / 'config' / f'{config}.yml').read_text())
            # The latency suite returns early for compressed instructions or
            # a disabled replay bank; it needs at least one full word of replay.
            if (params['ISA_C'] == 0 and params['MUA_BRANCH_PREDICTOR'] == 'bimodal'
                    and params['MUA_BTB'] == 'direct_mapped'
                    and params['MUA_BTB_IDATA_HWORDS'] // 2 > 0):
                active.append(config)
        self.assertTrue(active, 'all selected IF presets bypass idata_latency checks')

    def test_new_hardware_presets_are_discovered_without_editing_the_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / 'config', root / 'config')
            shutil.copyfile(root / 'config/rv32i.yml', root / 'config/ci_added.yml')
            plan = regression.build_plan(root)
            added = [case for case in plan['cases'] if case['config'] == 'ci_added']
            self.assertEqual(len(added), 1)
            self.assertEqual(added[0]['component'], 'core')
            self.assertEqual(added[0]['test'], 'all')

    def test_new_components_cannot_be_silently_omitted_from_ci(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / 'config', root / 'config')
            shutil.copyfile(root / 'config/sim/alu.yml', root / 'config/sim/ci_added.yml')
            with self.assertRaisesRegex(ValueError, 'ci_added'):
                regression.build_plan(root)

    def test_shards_form_a_repeatable_partition_without_duplicate_cases(self):
        self.assertEqual(regression.SHARD_COUNT, 8)
        self.assertEqual(regression.build_plan(ROOT), self.plan)
        identities = [case['id'] for case in self.cases]
        self.assertEqual(len(identities), len(set(identities)))
        self.assertEqual(len(self.pairs), len(self.cases))
        shards = [[case['id'] for case in self.cases if case['shard'] == shard]
                  for shard in range(regression.SHARD_COUNT)]
        self.assertTrue(all(shards))
        self.assertCountEqual([identity for shard in shards for identity in shard],
                              identities)

    def test_elf_simulation_builds_software_before_running_the_image(self):
        case = next(case for case in self.cases if case['component'] == 'core_elf')
        commands = regression.make_commands(case, 'sim')
        self.assertEqual(len(commands), 2)
        self.assertEqual(commands[0][:2], ['make', 'sw'])
        self.assertEqual(commands[1][:2], ['make', 'test'])
        self.assertIn('CONFIG=rv32i', commands[0])
        self.assertIn('COMPONENT=core_elf', commands[1])
        self.assertIn('ELF=build/uquintus-rv32i/sw/smoke/program.elf', commands[1])
        self.assertIn('TEST=all', commands[1])

    def test_elf_lint_does_not_require_a_software_build(self):
        case = next(case for case in self.cases if case['component'] == 'core_elf')
        commands = regression.make_commands(case, 'lint')
        self.assertEqual(len(commands), 1)
        self.assertEqual(commands[0][:2], ['make', 'lint'])
        self.assertIn('COMPONENT=core_elf', commands[0])
        self.assertFalse(any(arg.startswith('ELF=') for arg in commands[0]))


class RegressionRunnerTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.output = self.root / 'results'
        self.calls_path = self.root / 'make_calls.jsonl'
        self.child_path = self.root / 'child.pid'
        binary_dir = self.root / 'bin'
        binary_dir.mkdir()
        make = binary_dir / 'make'
        make.write_text(f'#!{sys.executable}\n' + textwrap.dedent('''\
            import json
            import os
            from pathlib import Path
            import subprocess
            import sys
            import time

            args = sys.argv[1:]
            values = dict(arg.split('=', 1) for arg in args if '=' in arg)
            component = values.get('COMPONENT', 'software')
            with open(os.environ['UQU_CI_TEST_CALLS'], 'a') as log:
                log.write(json.dumps(args) + '\\n')
            print(f'{component}: stdout diagnostic', flush=True)
            print(f'{component}: stderr diagnostic', file=sys.stderr, flush=True)
            mode = os.environ.get('UQU_CI_TEST_MODE', '')
            if mode == 'software_fail' and args[0] == 'sw':
                sys.exit(9)
            if mode == 'timeout' and component == 'alu':
                child = subprocess.Popen([sys.executable, '-c',
                                          'import time; time.sleep(60)'])
                Path(os.environ['UQU_CI_TEST_CHILD']).write_text(str(child.pid))
                time.sleep(60)
            if component == 'branch':
                sys.exit(7)
            sys.exit(0)
            '''))
        make.chmod(0o755)
        environment = patch.dict(os.environ, {
            'PATH': str(binary_dir) + os.pathsep + os.environ.get('PATH', ''),
            'UQU_CI_TEST_CALLS': str(self.calls_path),
            'UQU_CI_TEST_CHILD': str(self.child_path),
            'UQU_CI_TEST_MODE': '',
        })
        environment.start()
        self.addCleanup(environment.stop)

    @staticmethod
    def case(component):
        return {'id': f'{component}--rv32i', 'component': component,
                'config': 'rv32i', 'test': 'all', 'shard': 0}

    def run_cases(self, components, timeout=5):
        cases = [self.case(component) for component in components]
        with contextlib.redirect_stdout(io.StringIO()) as console:
            status = regression.run_cases(cases, 'sim', root=self.root,
                                          timeout=timeout, output_dir=self.output)
        summary = json.loads((self.output / 'summary.json').read_text())
        calls = [json.loads(line) for line in self.calls_path.read_text().splitlines()]
        return status, summary, calls, console.getvalue()

    def test_a_failure_is_retained_and_later_independent_cases_still_run(self):
        status, summary, calls, console = self.run_cases(('alu', 'branch', 'decode'))
        self.assertEqual(status, 1)
        self.assertEqual(summary['failed'], 1)
        self.assertEqual(summary['action'], 'sim')
        self.assertEqual([row['component'] for row in summary['results']],
                         ['alu', 'branch', 'decode'])
        self.assertEqual([row['status'] for row in summary['results']],
                         ['passed', 'failed', 'passed'])
        self.assertEqual([row['returncode'] for row in summary['results']], [0, 7, 0])
        self.assertEqual(len(calls), 3)
        for row, called in zip(summary['results'], calls):
            self.assertEqual(row['commands'], [['make', *called]])
            log = Path(row['log']).read_text()
            self.assertIn(f"{row['component']}: stdout diagnostic", log)
            self.assertIn(f"{row['component']}: stderr diagnostic", log)
        self.assertIn('branch: stderr diagnostic', console)

    def test_successful_cases_return_zero_and_keep_their_evidence(self):
        status, summary, calls, _ = self.run_cases(('alu', 'decode'))
        self.assertEqual(status, 0)
        self.assertEqual(summary['failed'], 0)
        self.assertEqual(len(summary['results']), 2)
        self.assertEqual(len(calls), 2)
        self.assertTrue(all(row['status'] == 'passed' for row in summary['results']))

    def test_failed_software_build_does_not_run_an_old_elf_or_skip_other_cases(self):
        with patch.dict(os.environ, {'UQU_CI_TEST_MODE': 'software_fail'}):
            status, summary, calls, _ = self.run_cases(('core_elf', 'alu'))
        self.assertEqual(status, 1)
        self.assertEqual([row['status'] for row in summary['results']], ['failed', 'passed'])
        self.assertEqual(summary['results'][0]['returncode'], 9)
        self.assertEqual([call[0] for call in calls], ['sw', 'test'])
        self.assertIn('COMPONENT=alu', calls[1])
        self.assertEqual(len(summary['results'][0]['commands']), 1)

    @unittest.skipUnless(Path('/proc/self/stat').exists(), 'requires Linux process inspection')
    def test_timeout_stops_descendants_and_keeps_running_independent_cases(self):
        child_pid = None
        try:
            with patch.dict(os.environ, {'UQU_CI_TEST_MODE': 'timeout'}):
                status, summary, calls, _ = self.run_cases(('alu', 'decode'), timeout=1)
            self.assertEqual(status, 1)
            self.assertEqual(summary['failed'], 1)
            self.assertEqual([row['status'] for row in summary['results']],
                             ['timeout', 'passed'])
            self.assertEqual(summary['results'][0]['returncode'], 124)
            self.assertEqual(len(calls), 2)
            child_pid = int(self.child_path.read_text())
            process_status = Path(f'/proc/{child_pid}/stat')
            deadline = time.monotonic() + 1
            while process_status.exists():
                try:
                    state = process_status.read_text().rsplit(')', 1)[1].split()[0]
                except FileNotFoundError:
                    break
                # An adopted zombie has exited and cannot keep a simulator running.
                if state == 'Z':
                    break
                self.assertLess(time.monotonic(), deadline, 'timed-out descendant is still running')
                time.sleep(0.02)
        finally:
            if child_pid is None and self.child_path.exists():
                child_pid = int(self.child_path.read_text())
            if child_pid is not None:
                try:
                    os.kill(child_pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass


if __name__ == '__main__':
    unittest.main()
