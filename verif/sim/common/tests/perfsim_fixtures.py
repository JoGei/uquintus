"""Explicit supported MAP-DSE fixtures, independent of production WB defaults."""
from pathlib import Path
import tempfile

import yaml

from config_frontend import load_configurations

ROOT = Path(__file__).resolve().parents[4]


def load_map_configuration(test_case, preset, *, memory=None):
    """Keep the preset's ISA/EX/MEM features while excluding unmodeled WB modes."""
    config = yaml.safe_load((ROOT / 'config' / f'{preset}.yml').read_text())
    config.update(MUA_FORWARD_WB_TO_DE=0, MUA_FORWARD_WB_TO_EX=0,
                  MUA_LSU_RESPONSE_BUFFER=1)
    fixture = tempfile.TemporaryDirectory(prefix='uqu-map-test-')
    test_case.addCleanup(fixture.cleanup)
    path = Path(fixture.name) / f'{preset}.yml'
    path.write_text(yaml.safe_dump(config))
    return load_configurations([str(path)], contract='map_dse', memory=memory)[0]
