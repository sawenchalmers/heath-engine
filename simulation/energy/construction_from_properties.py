"""A construction given by its properties instead of an EPSM name.

It becomes a record like the ones EPSM gives (see epsm_client.py), so EnergyPlus, EPSM RC and
the model downloads use it like any other construction.
"""

from __future__ import annotations

# Indoor and outdoor surface resistances (m2K/W, ISO 6946 walls), as in the U-values EPSM lists.
SURFACE_RESISTANCE = 0.13 + 0.04
# A uniform layer's result depends only on its U-value and heat capacity, so these two are free to choose.
THICKNESS = 0.2  # m
SPECIFIC_HEAT = 1000.0  # J/kgK


def construction_from_properties(element: str, properties: dict) -> dict:
    """The record of a wall, floor, roof or window.

    An opaque one is a single uniform layer with the given U-value and heat capacity.
    """
    record = {'name': f'{element}_from_properties', 'u_value_w_m2k': properties['u_value_w_m2k'], 'layers': []}
    if element == 'window':
        return {**record, 'g_value': properties['g_value']}
    layer = {
        'material_name': f'{element}_from_properties_layer',
        'thickness_m': THICKNESS,
        'conductivity_w_mk': THICKNESS / (1 / properties['u_value_w_m2k'] - SURFACE_RESISTANCE),
        'density_kg_m3': properties['heat_capacity_kj_m2k'] * 1000 / (THICKNESS * SPECIFIC_HEAT),
        'specific_heat_j_kgk': SPECIFIC_HEAT,
    }
    return {**record, 'layers': [layer]}
