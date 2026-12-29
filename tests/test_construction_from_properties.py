"""An opaque construction from properties reaches the U-value and heat capacity it was given."""

import pytest

from simulation.energy import epsm_client
from simulation.energy.construction_from_properties import construction_from_properties
from simulation.energy.idf_builder import _construction_set_from_epsm


@pytest.mark.parametrize('u_value', [0.05, 0.2, 4])
def test_wall_has_the_given_u_value_and_its_mass_on_the_inside(u_value):
    wall = construction_from_properties('wall', {'u_value_w_m2k': u_value, 'heat_capacity_kj_m2k': 165})
    construction = _construction_set_from_epsm({'wall': wall}).wall_set.exterior_construction
    insulation, mass = construction.materials
    assert 1 / (construction.r_value + 0.17) == pytest.approx(u_value)
    assert mass.density * mass.specific_heat * mass.thickness / 1000 == pytest.approx(165)
    assert insulation.r_value > 0


def test_floor_is_one_layer():
    floor = construction_from_properties('floor', {'u_value_w_m2k': 0.4, 'heat_capacity_kj_m2k': 285})
    (layer,) = _construction_set_from_epsm({'floor': floor}).floor_set.interior_construction.materials
    assert 1 / (layer.r_value + 0.17) == pytest.approx(0.4)
    assert layer.density * layer.specific_heat * layer.thickness / 1000 == pytest.approx(285)


def test_epsm_is_not_contacted_when_no_construction_is_given_by_name(monkeypatch):
    monkeypatch.setattr(epsm_client, '_catalogue', lambda: pytest.fail('EPSM was contacted'))
    assert epsm_client.fetch_constructions({}) == {}
