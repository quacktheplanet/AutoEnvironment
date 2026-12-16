# SPDX-License-Identifier: GPL-3.0-or-later
"""Tiny node-building helpers shared by the shader and geometry-node builders (Blender 4.2+ / 5.x)."""
import bpy


class NT:
    """Wrapper around a node tree: create nodes, set props first, then wire inputs by name/index."""

    def __init__(self, tree):
        self.t = tree
        self.N = tree.nodes
        self.L = tree.links

    # ---- socket lookup -------------------------------------------------------------------
    @staticmethod
    def _find(coll, key):
        if isinstance(key, int):
            return coll[key]
        cands = [s for s in coll if s.name == key or s.identifier == key]
        live = [s for s in cands if getattr(s, "enabled", True)]
        if live:
            return live[0]
        if cands:
            return cands[0]
        raise KeyError(f"socket '{key}' not in {[s.name for s in coll]}")

    def out(self, node, key=None):
        if isinstance(node, bpy.types.NodeSocket):
            return node
        if key is None:
            return next(s for s in node.outputs if getattr(s, "enabled", True))
        return self._find(node.outputs, key)

    def inp(self, node, key, val):
        s = self._find(node.inputs, key)
        if val is None:
            return
        if isinstance(val, bpy.types.NodeSocket):
            self.L.new(val, s)
        elif isinstance(val, bpy.types.Node):
            self.L.new(self.out(val), s)
        else:
            try:
                s.default_value = val
            except (TypeError, ValueError):
                n = len(s.default_value)
                s.default_value = tuple(val) if hasattr(val, "__len__") else (val,) * n

    def new(self, typ, ins=None, label=None, **props):
        n = self.N.new(typ)
        for k, v in props.items():
            setattr(n, k, v)
        if ins:
            for k, v in ins.items():
                self.inp(n, k, v)
        if label:
            n.label = label
        return n

    # ---- math ----------------------------------------------------------------------------
    def m(self, op, a, b=0.0, c=0.0, clamp=False):
        n = self.new("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.inp(n, 0, a)
        self.inp(n, 1, b)
        self.inp(n, 2, c)
        return n.outputs[0]

    def add(self, a, b, clamp=False): return self.m('ADD', a, b, clamp=clamp)
    def sub(self, a, b, clamp=False): return self.m('SUBTRACT', a, b, clamp=clamp)
    def mul(self, a, b, clamp=False): return self.m('MULTIPLY', a, b, clamp=clamp)
    def inv(self, a): return self.m('SUBTRACT', 1.0, a, clamp=True)
    def clamp01(self, a): return self.m('ADD', a, 0.0, clamp=True)
    def mx(self, a, b): return self.m('MAXIMUM', a, b)
    def mn(self, a, b): return self.m('MINIMUM', a, b)

    def madd(self, a, b, c):
        return self.m('MULTIPLY_ADD', a, b, c)

    def v(self, op, a, b=None, scale=None):
        n = self.new("ShaderNodeVectorMath", operation=op)
        self.inp(n, 0, a)
        if b is not None:
            self.inp(n, 1, b)
        if scale is not None:
            self.inp(n, "Scale", scale)
        if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE'):
            return n.outputs["Value"]
        return n.outputs["Vector"]

    def mr(self, val, fmin, fmax, tmin=0.0, tmax=1.0, interp='LINEAR', clamp=True):
        n = self.new("ShaderNodeMapRange", data_type='FLOAT', interpolation_type=interp, clamp=clamp)
        for i, x in enumerate((val, fmin, fmax, tmin, tmax)):
            self.inp(n, i, x)
        return n.outputs[0]

    def ss(self, val, lo, hi):
        """smoothstep(lo, hi, val), clamped 0..1 (lo/hi may be sockets)."""
        return self.mr(val, lo, hi, 0.0, 1.0, 'SMOOTHSTEP', True)

    def ss_band(self, val, center, half):
        return self.ss(val, self.sub(center, half), self.add(center, half))

    def xyz(self, x=0.0, y=0.0, z=0.0):
        return self.out(self.new("ShaderNodeCombineXYZ", {0: x, 1: y, 2: z}))

    def sep(self, vec):
        n = self.new("ShaderNodeSeparateXYZ", {0: vec})
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def mixf(self, fac, a, b):
        n = self.new("ShaderNodeMix", data_type='FLOAT', clamp_factor=True)
        self.inp(n, "Factor", fac)
        self.inp(n, "A", a)
        self.inp(n, "B", b)
        return self.out(n, "Result")

    def mixc(self, fac, a, b, blend='MIX'):
        n = self.new("ShaderNodeMix", data_type='RGBA', blend_type=blend, clamp_factor=True)
        self.inp(n, "Factor", fac)
        self.inp(n, "A", a)
        self.inp(n, "B", b)
        return self.out(n, "Result")

    def noise(self, vec, scale, detail=2.0, rough=0.5, lac=2.0, distortion=0.0, out="Fac"):
        n = self.new("ShaderNodeTexNoise", noise_dimensions='3D')
        self.inp(n, "Vector", vec)
        self.inp(n, "Scale", scale)
        self.inp(n, "Detail", detail)
        self.inp(n, "Roughness", rough)
        self.inp(n, "Lacunarity", lac)
        self.inp(n, "Distortion", distortion)
        return n.outputs[0] if out == "Fac" else n.outputs[1]

    def snoise(self, vec, scale, detail=2.0, rough=0.5):
        """Signed noise in roughly [-1, 1]."""
        return self.m('MULTIPLY_ADD', self.noise(vec, scale, detail, rough), 2.0, -1.0)

    def voronoi(self, vec, scale, feature='F1', metric='EUCLIDEAN', out="Distance", rand=1.0):
        n = self.new("ShaderNodeTexVoronoi", voronoi_dimensions='3D', feature=feature, distance=metric)
        self.inp(n, "Vector", vec)
        self.inp(n, "Scale", scale)
        self.inp(n, "Randomness", rand)
        return self.out(n, out)
