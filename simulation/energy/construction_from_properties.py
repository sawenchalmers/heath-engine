"""A construction given by its properties instead of an EPSM name.

A work-around for heath.js 1.0: a U-value alone says nothing about thermal mass, so we make up layers that
have the given U-value and heat capacity. To be replaced by constructions with real layers (heath.js#182).

The result is a record like the ones EPSM gives (see epsm_client.py), so EnergyPlus, EPSM RC and the model
downloads can all use it.
"""

from __future__ import annotations

# Indoor and outdoor surface resistances (m2K/W, ISO 6946 walls), as in the U-values EPSM lists.
SURFACE_RESISTANCE = 0.13 + 0.04
# EnergyPlus needs real layers, so we make up two that together have the given U-value and heat capacity.
# The mass layer stores the heat. It must have some resistance (m2K/W), so it gets about that of 10 cm of concrete;
# the insulation gets the rest. At the highest U-value allowed (4), the two share 0.08, so there is always a rest.
MASS_RESISTANCE = 0.05
# Very light, so the insulation stores almost no heat itself.
INSULATION_DENSITY = 5.0  # kg/m3
# Placeholders: the conductivity and density are calculated from these, so other values give the same result.
# EPSM RC refuses conductivities under 0.01 W/mK, which thinner layers would get at the lowest U-values.
INSULATION_THICKNESS, MASS_THICKNESS = 0.2, 0.2  # m
SPECIFIC_HEAT = 1000.0  # J/kgK


def construction_from_properties(element: str, properties: dict) -> dict:
    """The record of a wall, floor, roof or window.

    A wall or roof gets two layers, outside first as in EPSM: insulation, then a layer that stores the heat.
    A floor is between two storeys, with no outside, so it's one even layer.
    """
    record = {'name': f'{element}_from_properties', 'u_value_w_m2k': properties['u_value_w_m2k'], 'layers': []}
    if element == 'window':
        return {**record, 'g_value': properties['g_value']}
    resistance = 1 / properties['u_value_w_m2k'] - SURFACE_RESISTANCE
    mass_density = properties['heat_capacity_kj_m2k'] * 1000 / (MASS_THICKNESS * SPECIFIC_HEAT)
    if element == 'floor':
        return {**record, 'layers': [_layer('floor_layer', MASS_THICKNESS, resistance, mass_density)]}
    return {**record, 'layers': [
        _layer(f'{element}_insulation', INSULATION_THICKNESS, resistance - MASS_RESISTANCE, INSULATION_DENSITY),
        _layer(f'{element}_mass', MASS_THICKNESS, MASS_RESISTANCE, mass_density),
    ]}


def _layer(name: str, thickness: float, resistance: float, density: float) -> dict:
    """A layer with the given resistance (m2K/W), in EPSM's fields."""
    return {
        'material_name': name,
        'thickness_m': thickness,
        'conductivity_w_mk': thickness / resistance,
        'density_kg_m3': density,
        'specific_heat_j_kgk': SPECIFIC_HEAT,
    }
