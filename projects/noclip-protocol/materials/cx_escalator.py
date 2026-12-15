"""Builder 'cx_escalator', scaffolded by `rk compile-recipe` from recipe.md (element cx_escalator).

Write the node code of every layer function below (shader nodes by type, never by name; periodic
noise so the maps tile; seed all variation). Then run `rk compile-recipe <element dir>` again:
it verifies that the registered parameters still equal the recipe's. Change ENTRY only by
editing the recipe and regenerating with --force (which discards the layer code written here).
"""

from realism_kit import materials

BUILDER = 'cx_escalator'
BASE = None
ENTRY = {'doc': 'Compiled from the recipe of cx_escalator; layers: alu_tread_base, alu_tread_streaks, '
        'groove_dust, yellow_paint, yellow_edge_wear, stainless_satin, glass_tint, '
        'rubber_handrail, black_abs_newel, bristle_brush, galvanised_spangle.',
 'palette': ['#808080', '#606060'],
 'tile_m': 1.0,
 'params': {'toneVariation': {'type': 'float',
                              'default': 0.1,
                              'min': 0.0,
                              'max': 0.3,
                              'doc': 'recipe layer alu_tread_base'},
            'streakScale': {'type': 'int',
                            'default': 700,
                            'min': 100,
                            'max': 1500,
                            'doc': 'recipe layer alu_tread_streaks'},
            'dirtAmount': {'type': 'float',
                           'default': 0.6,
                           'min': 0.0,
                           'max': 0.9,
                           'doc': 'recipe layer groove_dust'},
            'coatWeight': {'type': 'float',
                           'default': 0.25,
                           'min': 0.0,
                           'max': 0.5,
                           'doc': 'recipe layer yellow_paint'},
            'wearThreshold': {'type': 'float',
                              'default': 1.3,
                              'min': 1.0,
                              'max': 1.6,
                              'doc': 'recipe layer yellow_edge_wear'},
            'grainBump': {'type': 'float',
                          'default': 0.15,
                          'min': 0.0,
                          'max': 0.4,
                          'doc': 'recipe layer stainless_satin'},
            'absorptionDensity': {'type': 'float',
                                  'default': 18.0,
                                  'min': 5.0,
                                  'max': 40.0,
                                  'doc': 'recipe layer glass_tint'},
            'flankRoughness': {'type': 'float',
                               'default': 0.7,
                               'min': 0.5,
                               'max': 0.9,
                               'doc': 'recipe layer rubber_handrail'},
            'roughness': {'type': 'float',
                          'default': 0.3,
                          'min': 0.15,
                          'max': 0.5,
                          'doc': 'recipe layer black_abs_newel'},
            'sheen': {'type': 'float',
                      'default': 0.4,
                      'min': 0.0,
                      'max': 0.8,
                      'doc': 'recipe layer bristle_brush'},
            'spangleScale': {'type': 'float',
                             'default': 12.0,
                             'min': 4.0,
                             'max': 30.0,
                             'doc': 'recipe layer galvanised_spangle'}}}
BASE_PARAMS = []



def layer_alu_tread_base(mat, params):
    """base_albedo layer 'alu_tread_base': Die-cast aluminium tread: bright metal F0 from the spec albedo, tone varies a few percent between pours.

    nodes: ShaderNodeBsdfPrincipled, ShaderNodeMix
    honours spec /albedo = [[0.55, 0.56, 0.57], [0.91, 0.92, 0.92]]
    param toneVariation: min 0.0, default 0.1, max 0.3  
    """
    raise NotImplementedError("layer 'alu_tread_base' (base_albedo): write its nodes, see the docstring")


def layer_alu_tread_streaks(mat, params):
    """roughness_breakup layer 'alu_tread_streaks': Machining and brushing leave fine streaks along the travel direction; roughness follows the spec range.

    nodes: ShaderNodeTexNoise, ShaderNodeMapRange
    honours spec /appearance/aluminiumTreadRoughness = [0.35, 0.55]
    param streakScale: min 100, default 700, max 1500  
    """
    raise NotImplementedError("layer 'alu_tread_streaks' (roughness_breakup): write its nodes, see the docstring")


def layer_groove_dust(mat, params):
    """wear layer 'groove_dust': Dust and rubber collect in the grooves, so ambient occlusion darkens the base of every rib.

    nodes: ShaderNodeAmbientOcclusion, ShaderNodeMapRange
    cause: Dust, lint and rubber from shoes pack into the grooves between the ribs.
    param dirtAmount: min 0.0, default 0.6, max 0.9  
    """
    raise NotImplementedError("layer 'groove_dust' (wear): write its nodes, see the docstring")


def layer_yellow_paint(mat, params):
    """base_albedo layer 'yellow_paint': Yellow safety paint, albedo from the spec; clear coat adds the slight sheen of a painted metal.

    nodes: ShaderNodeBsdfPrincipled
    honours spec /appearance/yellowPaintAlbedo = [0.74, 0.52, 0.02]
    param coatWeight: min 0.0, default 0.25, max 0.5  
    """
    raise NotImplementedError("layer 'yellow_paint' (base_albedo): write its nodes, see the docstring")


def layer_yellow_edge_wear(mat, params):
    """wear layer 'yellow_edge_wear': Foot traffic and cleaning wear yellow paint to bare aluminium on convex edges and in patches.

    nodes: ShaderNodeNewGeometry, ShaderNodeTexNoise, ShaderNodeMapRange, ShaderNodeMixShader
    cause: Shoes and cleaning scuff the paint off convex edges first.
    param wearThreshold: min 1.0, default 1.3, max 1.6  
    """
    raise NotImplementedError("layer 'yellow_edge_wear' (wear): write its nodes, see the docstring")


def layer_stainless_satin(mat, params):
    """micro_detail layer 'stainless_satin': Satin stainless (skirt, deck, cladding, guide): metal F0, directional grain from the finishing belt.

    nodes: ShaderNodeBsdfPrincipled, ShaderNodeTexNoise, ShaderNodeBump
    honours spec /appearance/stainlessSatinRoughness = [0.28, 0.4]
    param grainBump: min 0.0, default 0.15, max 0.4  
    """
    raise NotImplementedError("layer 'stainless_satin' (micro_detail): write its nodes, see the docstring")


def layer_glass_tint(mat, params):
    """base_albedo layer 'glass_tint': Tempered glass is clear with a green iron tint that shows in the thickness and edge only.

    nodes: ShaderNodeBsdfPrincipled, ShaderNodeVolumeAbsorption
    honours spec /appearance/glassTintGreenAbsorption = [0.5, 0.92, 0.78]
    honours spec /ior = 1.52
    param absorptionDensity: min 5.0, default 18.0, max 40.0  
    """
    raise NotImplementedError("layer 'glass_tint' (base_albedo): write its nodes, see the docstring")


def layer_rubber_handrail(mat, params):
    """roughness_breakup layer 'rubber_handrail': Black handrail polymer: the back is smooth from the rollers, the flanks are matte and finely textured.

    nodes: ShaderNodeBsdfPrincipled, ShaderNodeTexCoord, ShaderNodeMapRange
    honours spec /appearance/rubberRoughness = [0.5, 0.75]
    param flankRoughness: min 0.5, default 0.7, max 0.9  
    """
    raise NotImplementedError("layer 'rubber_handrail' (roughness_breakup): write its nodes, see the docstring")


def layer_black_abs_newel(mat, params):
    """base_albedo layer 'black_abs_newel': Newel housing in black moulded ABS, semi-gloss, near-black albedo.

    nodes: ShaderNodeBsdfPrincipled
    honours spec /appearance/newelBlackAlbedo = 0.035
    param roughness: min 0.15, default 0.3, max 0.5  
    """
    raise NotImplementedError("layer 'black_abs_newel' (base_albedo): write its nodes, see the docstring")


def layer_bristle_brush(mat, params):
    """micro_detail layer 'bristle_brush': Skirt brush bristles: black nylon, very fine streaks along the bristle direction, sheen on the tips.

    nodes: ShaderNodeBsdfPrincipled, ShaderNodeTexNoise, ShaderNodeBump
    honours spec /appearance/brushBristleAlbedo = 0.03
    param sheen: min 0.0, default 0.4, max 0.8  
    """
    raise NotImplementedError("layer 'bristle_brush' (micro_detail): write its nodes, see the docstring")


def layer_galvanised_spangle(mat, params):
    """macro_variation layer 'galvanised_spangle': Hot-dip galvanised steel under the truss shows crystalline spangle as tone patches.

    nodes: ShaderNodeTexVoronoi, ShaderNodeMapRange
    param spangleScale: min 4.0, default 12.0, max 30.0  
    """
    raise NotImplementedError("layer 'galvanised_spangle' (macro_variation): write its nodes, see the docstring")


LAYERS = [layer_alu_tread_base, layer_alu_tread_streaks, layer_groove_dust, layer_yellow_paint, layer_yellow_edge_wear, layer_stainless_satin, layer_glass_tint, layer_rubber_handrail, layer_black_abs_newel, layer_bristle_brush, layer_galvanised_spangle]


def _blank(name, tile_size_m):
    import bpy

    from realism_kit import units

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat["tile_size_m"] = float(tile_size_m)
    mat["tile_size_units"] = units.m(float(tile_size_m))
    return mat


def build(name, params, palette, wear, tile_size_m):
    if BASE:
        base_params = {k: v for k, v in params.items() if k in BASE_PARAMS}
        mat = materials.build(BASE, name, base_params, palette, wear, tile_size_m)
    else:
        mat = _blank(name, tile_size_m)
    for layer in LAYERS:
        layer(mat, params)
    return mat


materials.register(BUILDER, ENTRY, build, kind="surface", source=__file__)
