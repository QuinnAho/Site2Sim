"""one build's tuning values from S2S_TUNING, with no unreal."""
import sys
import types
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[3] / "ue" / "Plugins" / "Site2SimBuild" / "Content" / "Python"
sys.path.insert(0, str(PLUGIN))
from site2sim_build import tuning_override as O  # noqa: E402


def fake():
    return types.SimpleNamespace(SCATTER_GRASS=False, GRASS_GROUPS=("lawn", "rough_grass"), CULL_CM=2000,
                                 SCALE=1.0)


def test_switch_on_and_a_list_for_a_tuple():
    m = fake()
    done = O.apply(m, O.parse('{"SCATTER_GRASS": true, "GRASS_GROUPS": ["lawn"], "SCALE": 2}'))
    print(done)
    assert m.SCATTER_GRASS is True and m.GRASS_GROUPS == ("lawn",) and m.SCALE == 2
    assert done["SCATTER_GRASS"] == [False, True]


def test_no_text_changes_nothing():
    m = fake()
    assert O.apply(m, O.parse("")) == {} and m.SCATTER_GRASS is False


@pytest.mark.parametrize("text", ['{"SCATTER_GRAS": true}', '{"SCATTER_GRASS": 1}', '{"CULL_CM": true}',
                                  '{"CULL_CM": 2.5}', '{"scatter_grass": true}', '[1]'])
def test_a_typo_or_another_type_fails(text):
    with pytest.raises(ValueError):
        O.apply(fake(), O.parse(text))
