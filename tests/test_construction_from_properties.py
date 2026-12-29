"""A wall from properties reaches the U-value and heat capacity it was given."""

import pytest

from simulation.energy.idf_builder import _construction_set_from_epsm
from simulation.energy.construction_from_properties import construction_from_properties


def test_layer_has_the_given_u_value_and_heat_capacity():
    wall = construction_from_properties('wall', {'u_value_w_m2k': 0.2, 'heat_capacity_kj_m2k': 165})
    construction = _construction_set_from_epsm({'wall': wall}).wall_set.exterior_construction
    material = construction.materials[0]
    assert 1 / (construction.r_value + 0.17) == pytest.approx(0.2)
    assert material.density * material.specific_heat * material.thickness / 1000 == pytest.approx(165)
