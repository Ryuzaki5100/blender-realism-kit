"""Builder 'l0_carpet', scaffolded by `rk compile-recipe` from recipe.md (element l0_carpet).

Write the node code of every layer function below (shader nodes by type, never by name; periodic
noise so the maps tile; seed all variation). Then run `rk compile-recipe <element dir>` again:
it verifies that the registered parameters still equal the recipe's. Change ENTRY only by
editing the recipe and regenerating with --force (which discards the layer code written here).
"""

from realism_kit import materials

BUILDER = 'l0_carpet'
BASE = None
ENTRY = {'doc': 'Compiled from the recipe of l0_carpet; layers: base_fibre_colour, yarn_flecks, '
        'pile_loops, cornrow_lean, tonal_mottle, fibre_roughness, relief_normal, sheen_lobe, '
        'damp_variant.',
 'palette': ['#808080', '#606060'],
 'tile_m': 0.65024,
 'params': {'albedoMix': {'type': 'float',
                          'default': 0.5,
                          'min': 0,
                          'max': 1,
                          'doc': '0 = dark end, 1 = light end of the spec dry albedo range (linear '
                                 'RGB)'},
            'fleck': {'type': 'float',
                      'default': 1.0,
                      'min': 0,
                      'max': 2,
                      'doc': 'multiplier on the spec fleck contrast (relative luminance '
                             'amplitude)'},
            'cavity': {'type': 'float',
                       'default': 0.5,
                       'min': 0,
                       'max': 1,
                       'doc': 'darkening in the gaps between loops (cavity occlusion in the colour '
                              'map; the normal map cannot hold it at mip level)'},
            'loopJitter': {'type': 'float',
                           'default': 0.35,
                           'min': 0,
                           'max': 1,
                           'doc': 'per-loop height variation (fraction of the loop height)'},
            'seed': {'type': 'int',
                     'default': 1,
                     'min': 0,
                     'max': 1000,
                     'doc': 'integer seed of all hashed variation'},
            'cornrow': {'type': 'float',
                        'default': 0.5,
                        'min': 0,
                        'max': 1,
                        'doc': '0 = spec amplitude minimum, 1 = maximum'},
            'mottle': {'type': 'float',
                       'default': 0.5,
                       'min': 0,
                       'max': 1,
                       'doc': 'mottle amplitude, fraction of the spec fleck contrast maximum'},
            'roughMix': {'type': 'float',
                         'default': 1.0,
                         'min': 0,
                         'max': 1,
                         'doc': 'how much loop crest height lowers roughness inside the spec '
                                'range'},
            'loopBump': {'type': 'float',
                         'default': 1.0,
                         'min': 0,
                         'max': 2,
                         'doc': 'multiplier on the relief distance (0.25 x the lower pile height '
                                'bound)'},
            'sheen': {'type': 'float',
                      'default': 0.5,
                      'min': 0,
                      'max': 1,
                      'doc': '0 = lower, 1 = upper end of the spec sheen weight interval'},
            'sheenRoughness': {'type': 'float',
                               'default': 0.5,
                               'min': 0.2,
                               'max': 1.0,
                               'doc': 'Principled sheen roughness (assumed; settle by looking at a '
                                      'grazing render)'},
            'damp': {'type': 'int',
                     'default': 0,
                     'min': 0,
                     'max': 1,
                     'doc': '0 = dry, 1 = the darker end of the spec damp luminance factor'}}}
BASE_PARAMS = []



def layer_base_fibre_colour(mat, params):
    """base_albedo layer 'base_fibre_colour': Solution-dyed synthetic fibre has one dye colour; the brownish-beige dry albedo of the spec, no photo cast, no yellow (the yellow comes from the light).

    nodes: ShaderNodeMix, ShaderNodeBsdfPrincipled
    must read at: 0.675, 2.25, 6.75 m
    honours spec /albedo = [[0.271, 0.204, 0.132], [0.386, 0.298, 0.204]]
    param albedoMix: min 0, default 0.5, max 1  0 = dark end, 1 = light end of the spec dry albedo range (linear RGB)
    """
    raise NotImplementedError("layer 'base_fibre_colour' (base_albedo): write its nodes, see the docstring")


def layer_yarn_flecks(mat, params):
    """micro_detail layer 'yarn_flecks': Berber yarn is flecked: each loop takes a slightly different light or dark tone from the twisted multi-colour yarn.

    nodes: ShaderNodeTexWhiteNoise, ShaderNodeMath, ShaderNodeMix
    period: 0.003 m
    must read at: 0.675, 2.25 m
    honours spec /dimensions/ext_fleckSize = [0.001, 0.003]
    honours spec /dimensions/ext_fleckContrast = [0.05, 0.15]
    honours spec /dimensions/stitchPitch = [0.00196, 0.00343]
    honours spec /dimensions/rowPitch = 0.00254
    param fleck: min 0, default 1.0, max 2  multiplier on the spec fleck contrast (relative luminance amplitude)
    param cavity: min 0, default 0.5, max 1  darkening in the gaps between loops (cavity occlusion in the colour map; the normal map cannot hold it at mip level)
    """
    raise NotImplementedError("layer 'yarn_flecks' (micro_detail): write its nodes, see the docstring")


def layer_pile_loops(mat, params):
    """micro_detail layer 'pile_loops': Level-loop pile is straight rows of small rounded loops; the loop crests and the gaps between them carry the construction at 0.7 m.

    nodes: ShaderNodeMath, ShaderNodeMapRange, ShaderNodeTexWhiteNoise
    period: 0.00254 m
    must read at: 0.675 m
    honours spec /dimensions/rowPitch = 0.00254
    honours spec /dimensions/stitchPitch = [0.00196, 0.00343]
    honours spec /dimensions/loopWidth = 0.00203
    honours spec /dimensions/pileHeight = [0.0021, 0.0028]
    honours spec /dimensions/ext_rowDirectionDeg = 0
    param loopJitter: min 0, default 0.35, max 1  per-loop height variation (fraction of the loop height)
    param seed: min 0, default 1, max 1000  integer seed of all hashed variation
    """
    raise NotImplementedError("layer 'pile_loops' (micro_detail): write its nodes, see the docstring")


def layer_cornrow_lean(mat, params):
    """micro_detail layer 'cornrow_lean': Neighbouring rows lean together into faint parallel lines (corn-rowing), visible only at close range in raking light.

    nodes: ShaderNodeMath
    period: 0.05 m
    must read at: 0.675 m
    honours spec /dimensions/ext_cornrowGroupSpacing = [0.02, 0.08]
    honours spec /dimensions/ext_cornrowAmplitude = [0.0, 0.1]
    param cornrow: min 0, default 0.5, max 1  0 = spec amplitude minimum, 1 = maximum
    """
    raise NotImplementedError("layer 'cornrow_lean' (micro_detail): write its nodes, see the docstring")


def layer_tonal_mottle(mat, params):
    """macro_variation layer 'tonal_mottle': Pile lean and dye uptake vary softly across the field. Small and low-amplitude so the tile never shows a landmark when repeated; large-scale variation is an engine layer, not this.

    nodes: ShaderNodeTexNoise, ShaderNodeMix
    period: 0.325 m
    must read at: 2.25, 6.75 m
    honours spec /dimensions/ext_mottleScale = [0.2, 0.5]
    honours spec /dimensions/ext_fleckContrast = [0.05, 0.15]
    param mottle: min 0, default 0.5, max 1  mottle amplitude, fraction of the spec fleck contrast maximum
    """
    raise NotImplementedError("layer 'tonal_mottle' (macro_variation): write its nodes, see the docstring")


def layer_fibre_roughness(mat, params):
    """roughness_breakup layer 'fibre_roughness': Fibre scatters light in every direction: roughness stays in the spec range, a little lower on loop crests than in the gaps.

    nodes: ShaderNodeMapRange
    must read at: 0.675, 2.25 m
    honours spec /roughness = [0.85, 1.0]
    honours spec /metalness = 0.0
    param roughMix: min 0, default 1.0, max 1  how much loop crest height lowers roughness inside the spec range
    """
    raise NotImplementedError("layer 'fibre_roughness' (roughness_breakup): write its nodes, see the docstring")


def layer_relief_normal(mat, params):
    """normal_bump layer 'relief_normal': Loop relief for the normal map: bump distance is a fraction of the level-loop pile height; it fades by mip level, which is correct (no loops are seen beyond about 1 m).

    nodes: ShaderNodeBump
    must read at: 0.675 m
    honours spec /dimensions/pileHeight = [0.0021, 0.0028]
    param loopBump: min 0, default 1.0, max 2  multiplier on the relief distance (0.25 x the lower pile height bound)
    """
    raise NotImplementedError("layer 'relief_normal' (normal_bump): write its nodes, see the docstring")


def layer_sheen_lobe(mat, params):
    """roughness_breakup layer 'sheen_lobe': Nylon loops give a soft grazing sheen (the far floor brightens toward the lights, mz157) without any specular highlight.

    nodes: ShaderNodeBsdfPrincipled
    must read at: 6.75 m
    honours spec /dimensions/ext_sheenWeight = [0.0, 0.3]
    honours spec /ior = [1.49, 1.565]
    param sheen: min 0, default 0.5, max 1  0 = lower, 1 = upper end of the spec sheen weight interval
    param sheenRoughness: min 0.2, default 0.5, max 1.0  Principled sheen roughness (assumed; settle by looking at a grazing render)
    """
    raise NotImplementedError("layer 'sheen_lobe' (roughness_breakup): write its nodes, see the docstring")


def layer_damp_variant(mat, params):
    """wear layer 'damp_variant': Wet fibre is darker and stays matt: the luminance factor of the spec, roughness unchanged.

    nodes: ShaderNodeMix
    must read at: 2.25, 6.75 m
    cause: Persistent dampness of the whole carpet (lore): a uniform wetter variant for arch rooms. Individual blotches are NOT baked, they are engine layers.
    honours spec /dimensions/ext_dampDarkeningFactor = [0.5, 0.7]
    param damp: min 0, default 0, max 1  0 = dry, 1 = the darker end of the spec damp luminance factor
    """
    raise NotImplementedError("layer 'damp_variant' (wear): write its nodes, see the docstring")


LAYERS = [layer_base_fibre_colour, layer_yarn_flecks, layer_pile_loops, layer_cornrow_lean, layer_tonal_mottle, layer_fibre_roughness, layer_relief_normal, layer_sheen_lobe, layer_damp_variant]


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
