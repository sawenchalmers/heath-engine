"""
Tests for api.schemas
──────────────────────
Covers: defaults and window ratios handed to the simulations, room checks,
the shared_floors_by_edge field and clockwise footprints.
"""

import pytest
from pydantic import ValidationError

from api.schemas import ContextMeshInput, DaylightRequest, EnergyOptions, GrasshopperRequest, RoomInput

ROOM = {'footprint_coordinates': [[0, 0], [8, 0], [8, 6], [0, 6]], 'floors': 3, 'wwr': 0.4}


class TestSharedFloorsByEdge:
    def test_is_passed_to_the_simulation_when_sent(self):
        room = RoomInput(**ROOM, shared_floors_by_edge=[[], [1, 2], [], []])
        assert room.to_simulation_dict()['shared_floors_by_edge'] == [[], [1, 2], [], []]

    def test_is_left_out_when_not_sent(self):
        assert 'shared_floors_by_edge' not in RoomInput(**ROOM).to_simulation_dict()

    def test_rejects_floor_zero(self):
        with pytest.raises(ValidationError, match='floor 0'):
            RoomInput(**ROOM, shared_floors_by_edge=[[], [0], [], []])

    def test_rejects_a_floor_above_the_building(self):
        with pytest.raises(ValidationError, match='floor 4'):
            RoomInput(**ROOM, shared_floors_by_edge=[[], [4], [], []])

    def test_needs_one_entry_per_edge(self):
        with pytest.raises(ValidationError, match='exactly 4 entries'):
            RoomInput(**ROOM, shared_floors_by_edge=[[], [1], []])


class TestSimulationDict:
    def test_every_field_is_filled_in(self):
        room = RoomInput(footprint_coordinates=ROOM['footprint_coordinates']).to_simulation_dict()
        assert room['sensor_grid'] == {'x_dim': 0.5, 'y_dim': 0.5, 'offset': 0.75}
        assert room['floor_to_floor_height'] == 3.2
        assert room['wwr_by_cardinal'] == {'north': 0.4, 'east': 0.3, 'south': 0.25, 'west': 0.2}

    def test_single_wwr_fans_out_to_every_direction(self):
        room = RoomInput(**ROOM).to_simulation_dict()
        assert room['wwr_by_cardinal'] == dict.fromkeys(('north', 'east', 'south', 'west'), 0.4)
        assert 'wwr' not in room

    def test_wwr_by_cardinal_wins_over_wwr(self):
        ratios = {'north': 0.6, 'east': 0.3, 'south': 0.2, 'west': 0.1}
        assert RoomInput(**ROOM, wwr_by_cardinal=ratios).to_simulation_dict()['wwr_by_cardinal'] == ratios


BROKEN_ROOMS = {
    'zero width': ({'footprint_coordinates': [[0, 0], [8, 0], [8, 0], [0, 0]]}, 'enclose 0.00'),
    'points on one line': ({'footprint_coordinates': [[0, 0], [4, 0], [8, 0]]}, 'enclose 0.00'),
    'bow tie': ({'footprint_coordinates': [[0, 0], [4, 4], [4, 0], [0, 4]]}, 'cross'),
    'sensors above ceiling': ({'floor_to_floor_height': 0.5}, 'below the ceiling'),
    'zero sensor spacing': ({'sensor_grid': {'x_dim': 0}}, 'greater than 0'),
    'wwr_by_edge too short': ({'wwr_by_edge': [0.1, 0.2, 0.3]}, 'exactly 4 values'),
    'wwr_by_edge above 1': ({'wwr_by_edge': [0.1, 0.2, 0.3, 1.1]}, r'\[0, 1\]'),
}


@pytest.mark.parametrize('fields, message', BROKEN_ROOMS.values(), ids=BROKEN_ROOMS.keys())
def test_impossible_rooms_are_rejected_before_any_job_runs(fields, message):
    with pytest.raises(ValidationError, match=message):
        RoomInput(**{**ROOM, **fields})


def test_clockwise_footprint_is_reversed_with_its_edge_lists():
    from api.schemas import RoomInput

    from simulation.model import build_model

    ccw = [[0, 0], [14, 0], [14, 5], [6, 5], [6, 11], [0, 11]]
    edge_wwr = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6]  # edge i runs from point i to point i+1
    cw = RoomInput(footprint_coordinates=ccw[::-1], wwr_by_edge=edge_wwr[::-1][1:] + edge_wwr[-1:])
    assert cw.footprint_coordinates == ccw
    # Each wall keeps its ratio: in ccw[::-1], edge k is ccw edge 4-k (mod 6).
    assert cw.wwr_by_edge == edge_wwr
    model, grids = build_model(cw.to_simulation_dict())
    assert grids[0].count > 0 and len(model.rooms[0].apertures) > 0


# ── Context meshes ────────────────────────────────────────────────────────────

MESH = {'vertices': [[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]], 'faces': [[0, 1, 2, 3]]}
BROKEN_MESHES = {
    'a 2-D vertex': ({'vertices': [[0, 0], [1, 0, 0], [1, 0, 1]]}, '3-D point'),
    'a face with 5 corners': ({'faces': [[0, 1, 2, 3, 0]]}, '3 or 4'),
    'an index past the end': ({'faces': [[0, 1, 4]]}, 'does not exist'),
    'a negative index': ({'faces': [[0, 1, -1]]}, 'does not exist'),
    'a NaN coordinate': ({'vertices': [[float('nan'), 0, 0], [1, 0, 0], [1, 0, 1]]}, 'finite'),
    'an infinite coordinate': ({'vertices': [[float('inf'), 0, 0], [1, 0, 0], [1, 0, 1]]}, 'finite'),
}


@pytest.mark.parametrize('fields, message', BROKEN_MESHES.values(), ids=BROKEN_MESHES.keys())
def test_broken_context_meshes_are_rejected(fields, message):
    with pytest.raises(ValidationError, match=message):
        ContextMeshInput(**{**MESH, **fields})


def test_too_many_context_mesh_faces_are_rejected(monkeypatch):
    import api.schemas
    monkeypatch.setattr(api.schemas, 'MAX_CONTEXT_MESH_FACES', 2)

    DaylightRequest(room=ROOM, context_meshes=[MESH, MESH])
    with pytest.raises(ValidationError, match='at most 2'):
        DaylightRequest(room=ROOM, context_meshes=[MESH, MESH, MESH])


def test_too_many_context_mesh_vertices_are_rejected(monkeypatch):
    import api.schemas
    monkeypatch.setattr(api.schemas, 'MAX_CONTEXT_MESH_VERTICES', 8)

    DaylightRequest(room=ROOM, context_meshes=[MESH, MESH])
    with pytest.raises(ValidationError, match='11 vertices; at most 8'):
        DaylightRequest(room=ROOM, context_meshes=[MESH, MESH, {'vertices': MESH['vertices'][:3], 'faces': [[0, 1, 2]]}])


class TestConstructionsFromProperties:
    WALL = {'u_value_w_m2k': 0.2, 'heat_capacity_kj_m2k': 165}
    NAMES = {'wall': 'w', 'floor': 'f', 'roof': 'r', 'window': 'g'}

    def test_mix_with_epsm_names(self):
        constructions = {**self.NAMES, 'wall': self.WALL, 'window': {'u_value_w_m2k': 0.9, 'g_value': 0.5}}
        assert EnergyOptions(constructions=constructions).model_dump()['constructions'] == constructions

    @pytest.mark.parametrize('wall, field, message', [
        ('', 'EPSM name', 'at least 1 character'),
        ({**WALL, 'u_value_w_m2k': 0.01}, 'u_value_w_m2k', 'greater than or equal to 0.05'),
        ({'u_value_w_m2k': 0.2}, 'heat_capacity_kj_m2k', 'required'),
    ])
    def test_the_error_says_what_is_wrong_with_a_construction(self, wall, field, message):
        with pytest.raises(ValidationError) as caught:
            EnergyOptions(constructions={**self.NAMES, 'wall': wall})
        first = caught.value.errors()[0]  # the one the API shows
        assert first['loc'][-1] == field and message in first['msg']

    def test_are_rejected_for_the_grasshopper_file(self):
        with pytest.raises(ValidationError, match='only EPSM constructions'):
            GrasshopperRequest(room=ROOM, energy={'constructions': {**self.NAMES, 'wall': self.WALL}})
