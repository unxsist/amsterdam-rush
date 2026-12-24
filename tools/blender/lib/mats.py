"""Material roles (see DESIGN.md "Materials = roles").

Material *names* are the contract: Godot swaps shading based on the part
before the first dot. Base colours matter: they are the preview colour and
the in-game colour for `plain.*` roles (and the default for tint roles).
"""
import bpy

ROLES = {"tint", "tint2", "skin", "hair", "brand", "window", "glass", "lamp", "leaf", "plain"}


def hex_to_linear(h):
    h = h.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# Default palette: warm, slightly muted pastels (GoGo-like); only house colour is a full-strength primary.
PALETTE = {
    "tint": "#F2A385",       # default per-instance colour (overridden per model)
    "tint2": "#3F7D8C",      # doors / trousers / bike frame
    "skin": "#F6C9A4",
    "hair": "#6B4330",
    "brand": "#7C4DDB",      # the house colour
    "window": "#6FA3C9",
    "glass": "#A8D8EA",
    "lamp": "#FFE9A8",
    "leaf": "#86C46A",
    "plain.white": "#F6F1E7",
    "plain.cream": "#F3E3C3",
    "plain.brick": "#B9584A",
    "plain.brickdark": "#8E4038",
    "plain.wood": "#C48A57",
    "plain.wooddark": "#7D5236",
    "plain.trunk": "#8A5D3D",
    "plain.rubber": "#33303A",
    "plain.metal": "#A9B3BE",
    "plain.dark": "#2E2D38",
    "plain.roof": "#6E7290",
    "plain.stone": "#CFC5B5",
    "plain.road": "#77737E",
    "plain.blush": "#F59A9A",
    "plain.eye": "#2A2530",
    "plain.seat": "#2F2B33",
    "plain.red": "#DE5A4C",
    "plain.bollard": "#7E2E25",
    "plain.green": "#2F5A47",
    "plain.blue": "#3D6DAE",
    "plain.navy": "#24385E",
    "plain.yellow": "#F9D461",
    "plain.gold": "#F0B941",
    "plain.pink": "#F7A6C1",
    "plain.teal": "#4FB3A9",
    "plain.water": "#5AAFC9",
    "plain.soil": "#6B4A35",
    "plain.canvas": "#EFE6D0",
    "plain.mark": "#FFFFFF",        # tulip mark (never recoloured by trim)
    "plain.chefwhite": "#FBF8F2",   # chef jacket + toque
    "plain.terracotta": "#D4693F",
    "plain.terracottadark": "#A9482A",
    "plain.iron": "#2E3440",        # street furniture black-green iron
    "plain.signblue": "#2D5AA6",
    "plain.chalk": "#2F3A35",
    "plain.purple": "#9C7AC9",
    # scenery / city kits (GoGo-bright)
    "leaf.fresh": "#93CF4E",        # sunny yellow-green foliage (hedges, bushes, clover)
    "leaf.deep": "#4E9A4C",         # deeper green (palm fronds, cone topiaries)
    "plain.roofterra": "#D9703F",   # terracotta tiles (name contains "roof": takes the roof tint)
    "plain.roofslate": "#6C7A99",   # Paris slate/zinc mansard (roof tint)
    "plain.zinc": "#B7C1CC",        # zinc flashing / ridge
    "plain.stucco": "#F4E6CF",      # light stone trim
    "plain.mint": "#7FD1B9",
    "plain.sky": "#7CC3EA",
    "plain.coral": "#F2766B",
    "plain.lilac": "#B89CE0",
    "plain.lacquer": "#E4473A",     # torii / lantern red
    "plain.black": "#2A2730",
    "plain.sand": "#EBCB94",
    "plain.orange": "#FF9B33",
    "plain.cloud": "#E6EBF3",       # soft white-grey cartoon rain cloud
    "lamp.red": "#F2553F",          # paper lanterns: glow red at night
    "lamp.white": "#F4FAFF",        # vending machine panel
    "window.shop": "#FFD58A",       # warm lit shop interior (role window: glows at night)
    "glass.visor": "#2A2F45",       # dark helmet visor
}


def get(name, color=None):
    """Return (creating if needed) the material with this exact name."""
    role = name.split(".")[0]
    assert role in ROLES, f"bad material role {name}"
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    hexcol = color or PALETTE.get(name) or PALETTE.get(role)
    assert hexcol, f"no colour for {name}"
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    lin = hex_to_linear(hexcol)
    bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.75
    bsdf.inputs["Metallic"].default_value = 0.0
    if role == "glass":
        bsdf.inputs["Roughness"].default_value = 0.15
    m.diffuse_color = (*lin, 1.0)
    return m


def set_color(name, hexcol):
    """Create or recolour a material (used to give tint roles a per-model default)."""
    m = get(name, hexcol)
    lin = hex_to_linear(hexcol)
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*lin, 1.0)
    m.diffuse_color = (*lin, 1.0)
    return m
