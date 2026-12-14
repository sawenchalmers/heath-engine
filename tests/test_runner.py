"""Foton daylight runner (reference CPU backend, preview quality for speed)."""

import numpy as np
import pytest

from tests import simulation_room
from simulation.model import build_model
from simulation.runner import run_daylight, sda_summary

EPW = 'weather/gothenburg_tmyx.epw'


@pytest.fixture(autouse=True)
def cpu_backend(monkeypatch):
    monkeypatch.setenv('FOTON_BACKEND', 'reference')


def _model(floors=2):
    cfg = simulation_room(
        footprint_coordinates=[[0, 0], [4, 0], [4, 4], [0, 4]],
        floors=floors,
        simulate_all_floors=True,
        floor_to_floor_height=3.0,
        sensor_grid={'x_dim': 2.0, 'y_dim': 2.0, 'offset': 0.75},
    )
    return build_model(cfg)


def test_df_is_flat_and_ordered_by_floor():
    model, grids = _model()
    result = run_daylight(model, sum(g.count for g in grids), EPW, quality='preview')

    assert result['df'].shape == (sum(g.count for g in grids),)
    assert result['points'].shape == (sum(g.count for g in grids), 3)
    assert result['da'] is None
    assert [g['floor_number'] for g in result['grids']] == [1, 2]
    assert [g['start_sensor_index'] for g in result['grids']] == [0, grids[0].count]
    assert sorted({round(float(z), 2) for z in result['points'][:, 2]}) == [0.75, 3.75]
    assert np.all(result['df'] >= 0)


def test_sda_is_index_aligned_with_df():
    model, grids = _model(floors=1)
    result = run_daylight(model, sum(g.count for g in grids), EPW, run_sda=True, quality='preview')
    assert result['da'].shape == result['df'].shape
    assert np.all((result['da'] >= 0) & (result['da'] <= 100))


def test_sensor_count_mismatch_fails():
    model, grids = _model(floors=1)
    with pytest.raises(RuntimeError, match='prepared'):
        run_daylight(model, sum(g.count for g in grids) + 1, EPW, quality='preview')


def test_sda_summary_counts_passing_sensors():
    summary = sda_summary(np.array([10.0, 50.0, 80.0, 49.9]), 300, 50)
    assert summary['passing_sensors'] == 2
    assert summary['sda'] == 50.0


def test_studies_share_one_engine_per_process(monkeypatch):
    import foton
    from simulation import runner

    real = foton.Engine
    made = []

    def counting(config):
        made.append(config)
        return real(config)

    monkeypatch.setattr(runner, 'Engine', counting)
    monkeypatch.setattr(runner, '_ENGINES', {})
    model, grids = _model(floors=1)
    first = run_daylight(model, sum(g.count for g in grids), EPW, quality='preview')
    second = run_daylight(model, sum(g.count for g in grids), EPW, quality='preview')

    assert made == [{'backend': 'reference'}]
    assert foton.Engine is real
    np.testing.assert_array_equal(first['df'], second['df'])


def test_a_context_mesh_in_front_of_the_windows_lowers_daylight():
    """A wall 40 m wide and 30 m tall, 2 m south of the room, sent as one quad."""
    cfg = simulation_room(
        footprint_coordinates=[[0, 0], [4, 0], [4, 4], [0, 4]],
        wwr_by_cardinal={'north': 0.0, 'east': 0.0, 'south': 0.6, 'west': 0.0},
        sensor_grid={'x_dim': 1.0, 'y_dim': 1.0, 'offset': 0.75},
    )
    wall = {'vertices': [[-18, -2, 0], [22, -2, 0], [22, -2, 30], [-18, -2, 30]], 'faces': [[0, 1, 2, 3]]}

    open_model, grids = build_model(cfg)
    shaded_model, _ = build_model(cfg, [], [wall])
    count = sum(g.count for g in grids)
    open_df = run_daylight(open_model, count, EPW, quality='preview')['df'].mean()
    shaded_df = run_daylight(shaded_model, count, EPW, quality='preview')['df'].mean()

    assert shaded_df < 0.5 * open_df
