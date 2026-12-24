"""Model registry: @model("name", "category", parts=[...], dims={...}, budget=N)."""
MODELS = {}
ICONS = {}


def model(name, category, parts=None, dims=None, budget=None, note="", ao=None):
    """parts: required top-level object names (multi-part). dims: expected
    {axis: (min, max)} for the overall bbox extents (Blender axes).
    ao: optional overrides for the vertex-AO bake (see lib/ao.py and
    build_all.ao_settings), e.g. {"planes": (("y", 0.0),), "dist": 0.3}."""
    def deco(fn):
        MODELS[name] = dict(fn=fn, category=category, parts=parts or [name],
                            dims=dims or {}, budget=budget, note=note, ao=ao or {})
        return fn
    return deco


def icon(name):
    def deco(fn):
        ICONS[name] = fn
        return fn
    return deco
