# SPDX-License-Identifier: GPL-3.0-or-later
"""AutoEnvironment: pull geometry out of a mesh and get a landscape in a real-world geology.

The generator itself is one Geometry Nodes group ("AutoEnvironment") stored, with its materials and
stand-in plants and rocks, in ae_library.blend next to this file. This add-on appends it on demand, puts
it on any mesh you select, and shows the settings that matter most in the 3D Viewport sidebar (N > AutoEnv).
Every setting stays available on the modifier itself.
"""
import os

import bpy
from bpy.props import EnumProperty, FloatProperty

from . import ae_demo_mesh, ae_scene

GROUP = "AutoEnvironment"
LIBRARY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ae_library.blend")
MIN_VERSION = (5, 1, 0)


# ------------------------------------------------------------------ helpers
def ensure_group():
    """The generator node group, appended from the bundled library the first time it is needed."""
    ng = bpy.data.node_groups.get(GROUP)
    if ng is not None:
        return ng
    if not os.path.exists(LIBRARY):
        raise RuntimeError("ae_library.blend is missing from the add-on folder")
    with bpy.data.libraries.load(LIBRARY, link=False) as (src, dst):
        if GROUP not in src.node_groups:
            raise RuntimeError("ae_library.blend does not contain the AutoEnvironment node group")
        dst.node_groups = [GROUP]
    return dst.node_groups[0]


def find_modifier(ob):
    if ob is None or ob.type != 'MESH':
        return None
    for m in ob.modifiers:
        if m.type == 'NODES' and m.node_group and m.node_group.name.split(".")[0] == GROUP:
            return m
    return None


def input_ids(ng):
    return {s.name: s.identifier for s in ng.interface.items_tree
            if s.item_type == 'SOCKET' and s.in_out == 'INPUT'}


def _menu_id(ng, value):
    """Blender 5.1 stores a dropdown choice as a number; find it from the item's name."""
    for n in ng.nodes:
        if n.bl_idname == "GeometryNodeMenuSwitch":
            for i, it in enumerate(n.enum_definition.enum_items):
                if it.name == value:
                    return i
    return value


def set_input(mod, name, value):
    sid = input_ids(mod.node_group)[name]
    if hasattr(mod, "properties") and hasattr(mod.properties, "inputs"):
        getattr(mod.properties.inputs, sid).value = value
    else:
        mod[sid] = _menu_id(mod.node_group, value) if isinstance(value, str) else value
    mod.id_data.update_tag()        # Blender 5.2 and older do not always re-evaluate after a scripted change


def get_input(mod, name):
    sid = input_ids(mod.node_group)[name]
    if hasattr(mod, "properties") and hasattr(mod.properties, "inputs"):
        return getattr(mod.properties.inputs, sid).value
    return mod[sid]


def draw_input(layout, mod, name, text=None):
    """One modifier input as a normal property row."""
    sid = input_ids(mod.node_group).get(name)
    if sid is None:
        return
    label = name if text is None else text
    if hasattr(mod, "properties") and hasattr(mod.properties, "inputs"):
        layout.prop(getattr(mod.properties.inputs, sid), "value", text=label)
    else:
        layout.prop(mod, '["%s"]' % sid, text=label)


def add_modifier(ob):
    mod = find_modifier(ob)
    if mod is None:
        mod = ob.modifiers.new(GROUP, 'NODES')
        mod.node_group = ensure_group()
        # In Edit Mode you see and select your own mesh; the landscape rebuilds when you leave it.
        mod.show_in_editmode = False
        set_input(mod, "Viewport Voxel Size", 3.0)      # "Draft" viewport quality
    return mod


def sync_scale(ob):
    """Tell the shaders how much smaller than life the landscape is shown (haze, water depth)."""
    g = bpy.data.node_groups.get("AE_Scale")
    if g is not None and "AE_ObjectScale" in g.nodes:
        sc = ob.matrix_world.to_scale()
        g.nodes["AE_ObjectScale"].outputs[0].default_value = max((abs(sc.x) + abs(sc.y) + abs(sc.z)) / 3.0, 1e-6)


def fit_to_real_size(ob, size):
    """AutoEnvironment works in real metres inside the object. A 2 m cube is rebuilt as a `size` metre
    landform and the object is scaled down by the same factor, so it stays where it is and looks the same
    size in the scene. Returns the object's extent in its own space: (min, max)."""
    from mathutils import Matrix, Vector
    me = ob.data
    if me.users > 1:
        ob.data = me = me.copy()
    if tuple(round(v, 6) for v in ob.scale) != (1.0, 1.0, 1.0):       # bake any existing scale into the mesh
        me.transform(Matrix.Diagonal((ob.scale.x, ob.scale.y, ob.scale.z, 1.0)))
        ob.scale = (1.0, 1.0, 1.0)
    if not me.vertices:
        raise RuntimeError("The mesh has no vertices")
    lo = Vector((min(v.co[i] for v in me.vertices) for i in range(3)))
    hi = Vector((max(v.co[i] for v in me.vertices) for i in range(3)))
    width = max(hi.x - lo.x, hi.y - lo.y)
    if width < 1e-6:
        raise RuntimeError("The mesh has no width in X or Y. The landscape's up direction is the object's Z axis")
    if not (0.4 * size <= width <= 2.5 * size):
        k = size / width
        me.transform(Matrix.Scale(k, 4))
        ob.scale = (1.0 / k, 1.0 / k, 1.0 / k)
        lo, hi = lo * k, hi * k
    me.update()
    return lo, hi


def make_landscape(ob, size, underwater):
    lo, hi = fit_to_real_size(ob, size)
    mod = add_modifier(ob)
    height = hi.z - lo.z
    sea = lo.z + max(6.0, underwater * height)       # a flat plane becomes a seabed 6 m under water
    set_input(mod, "Sea Level", sea)
    top = hi.z - sea
    if top > 90.0:                                    # tall shapes: move the tree and snow lines up with them
        set_input(mod, "Tree Line", 0.6 * top)
        set_input(mod, "Snow Line", 0.85 * top)
    cy = getattr(bpy.context.scene, "cycles", None)
    if cy and cy.transparent_max_bounces < 64:         # leaves are cut-out pictures: too few steps leave black specks
        cy.transparent_max_bounces = 64
    sync_scale(ob)
    return mod


def version_ok(op):
    if bpy.app.version < MIN_VERSION:
        op.report({'ERROR'}, "AutoEnvironment needs Blender %d.%d or newer" % MIN_VERSION[:2])
        return False
    return True


def setup_lighting(scene):
    """Low warm sun, physical sky and filmic colour, matched to the haze in the terrain shaders."""
    ae_scene.sun_and_sky()
    scene.render.engine = 'CYCLES'
    scene.view_settings.view_transform = 'AgX'
    for look in ('AgX - Medium High Contrast', 'AgX - Punchy', 'None'):
        try:
            scene.view_settings.look = look
            break
        except TypeError:
            continue
    scene.view_settings.exposure = -0.25
    scene.cycles.use_denoising = True
    scene.cycles.volume_bounces = 4
    scene.cycles.transparent_max_bounces = 64


# ------------------------------------------------------------------ operators
class AUTOENV_OT_make(bpy.types.Operator):
    """Turn the active mesh into a landscape. Any mesh works: a plane, a cube, something you modelled. """ \
        """It stays editable: Tab in, reshape it, Tab out and the landscape rebuilds"""
    bl_idname = "autoenv.make"
    bl_label = "Make Landscape"
    bl_options = {'REGISTER', 'UNDO'}

    size: FloatProperty(name="Real-World Width", default=250.0, min=20.0, max=20000.0, subtype='DISTANCE',
                        description="How wide this shape is as a real landform. The object keeps its size in "
                                    "your scene; only the landscape's sense of scale changes")
    underwater: FloatProperty(name="Underwater", default=0.08, min=0.0, max=0.9, subtype='FACTOR',
                              description="How much of the shape's height starts below sea level. "
                                          "Adjust afterwards with Sea Level")

    @classmethod
    def poll(cls, context):
        return context.object is not None and context.object.type == 'MESH'

    def execute(self, context):
        if not version_ok(self):
            return {'CANCELLED'}
        ob = context.object
        if find_modifier(ob) is not None:
            self.report({'INFO'}, "This object is already a landscape")
            return {'CANCELLED'}
        if ob.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
        try:
            make_landscape(ob, self.size, self.underwater)
        except RuntimeError as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
        return {'FINISHED'}


class AUTOENV_OT_plane(bpy.types.Operator):
    """Add one flat plane that is already a landscape: a seabed just under the water. Tab in, cut it up """ \
        """(inset, loop cut, knife), extrude and grab faces to raise land"""
    bl_idname = "autoenv.plane"
    bl_label = "New Flat Plane"
    bl_options = {'REGISTER', 'UNDO'}

    size: FloatProperty(name="Real-World Width", default=250.0, min=20.0, max=20000.0, subtype='DISTANCE')
    shown: FloatProperty(name="Size in Scene", default=10.0, min=0.1, max=20000.0, subtype='DISTANCE',
                         description="How wide the plane is in your scene")

    def execute(self, context):
        if not version_ok(self):
            return {'CANCELLED'}
        h = self.shown * 0.5
        me = bpy.data.meshes.new("AE_Landscape")
        me.from_pydata([(-h, -h, 0.0), (h, -h, 0.0), (h, h, 0.0), (-h, h, 0.0)], [], [(0, 1, 2, 3)])
        ob = bpy.data.objects.new("AE_Landscape", me)
        ob.location = context.scene.cursor.location
        context.collection.objects.link(ob)
        try:
            make_landscape(ob, self.size, 0.08)
        except RuntimeError as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
        for o in context.selected_objects:
            o.select_set(False)
        ob.select_set(True)
        context.view_layer.objects.active = ob
        return {'FINISHED'}


class AUTOENV_OT_remove(bpy.types.Operator):
    """Take the landscape off this object and leave your mesh as it is"""
    bl_idname = "autoenv.remove"
    bl_label = "Remove Landscape"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return find_modifier(context.object) is not None

    def execute(self, context):
        context.object.modifiers.remove(find_modifier(context.object))
        return {'FINISHED'}


class AUTOENV_OT_demo(bpy.types.Operator):
    """Create the 256 m demo island (mesa, sea cliff with an overhang and cave, three sea stacks) with """ \
        """the generator, a sun and sky, and a camera"""
    bl_idname = "autoenv.demo"
    bl_label = "Demo Island"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        if not version_ok(self):
            return {'CANCELLED'}
        me = bpy.data.meshes.new("AE_Terrain")
        bm = ae_demo_mesh.build_demo_bmesh()
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new("AE_Terrain", me)
        context.collection.objects.link(ob)
        try:
            add_modifier(ob)
        except RuntimeError as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
        sync_scale(ob)
        setup_lighting(context.scene)
        if context.scene.camera is None:
            cam = ae_scene.camera("AE_Camera", (75.0, -215.0, 6.0), (-22.7, 15.1, 24.5), lens=45.0)
            context.scene.camera = cam if isinstance(cam, bpy.types.Object) else bpy.data.objects.get("AE_Camera")
        for o in context.selected_objects:
            o.select_set(False)
        ob.select_set(True)
        context.view_layer.objects.active = ob
        return {'FINISHED'}


class AUTOENV_OT_lighting(bpy.types.Operator):
    """Add a low warm sun and a physical sky, switch to Cycles and AgX, and match the distance haze in """ \
        """the terrain shaders to that sky. Replaces the scene's world"""
    bl_idname = "autoenv.lighting"
    bl_label = "Sun, Sky and Colour Setup"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        setup_lighting(context.scene)
        if find_modifier(context.object) is not None:
            sync_scale(context.object)
        return {'FINISHED'}


class AUTOENV_OT_preview(bpy.types.Operator):
    """Set how detailed the landscape is while you work. Renders are not affected: they always use """ \
        """Render Detail"""
    bl_idname = "autoenv.preview"
    bl_label = "Viewport Quality"
    bl_options = {'REGISTER', 'UNDO'}

    level: EnumProperty(name="Level", items=(
        ('DRAFT', "Draft", "3 m detail: fastest updates, for blocking out big shapes"),
        ('NORMAL', "Normal", "2 m detail"),
        ('FINE', "Fine", "1.2 m detail: slow updates, closest to the render")), default='NORMAL')

    @classmethod
    def poll(cls, context):
        return find_modifier(context.object) is not None

    def execute(self, context):
        set_input(find_modifier(context.object), "Viewport Voxel Size", {'DRAFT': 3.0, 'NORMAL': 2.0, 'FINE': 1.2}[self.level])
        return {'FINISHED'}


# ------------------------------------------------------------------ sidebar
class _Base:
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "AutoEnv"


class AUTOENV_PT_main(_Base, bpy.types.Panel):
    bl_label = "AutoEnvironment"
    bl_idname = "AUTOENV_PT_main"

    def draw(self, context):
        layout = self.layout
        mod = find_modifier(context.object)
        if mod is None:
            col = layout.column(align=True)
            col.scale_y = 1.3
            col.operator("autoenv.make", icon='MODIFIER')
            col = layout.column(align=True)
            col.operator("autoenv.plane", icon='MESH_PLANE')
            col.operator("autoenv.demo", icon='WORLD')
            layout.label(text="Select any mesh, then Make Landscape")
            return
        layout.use_property_split = True
        layout.use_property_decorate = False
        draw_input(layout, mod, "Geology")
        draw_input(layout, mod, "View")
        layout.prop(mod, "show_viewport", text="Show Landscape")
        layout.prop(mod, "show_in_editmode", text="Live While Editing")
        layout.label(text="Tab: edit your shape. Tab again: rebuild", icon='INFO')


class _Sub(_Base):
    bl_parent_id = "AUTOENV_PT_main"
    inputs = ()

    @classmethod
    def poll(cls, context):
        return find_modifier(context.object) is not None

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        mod = find_modifier(context.object)
        col = layout.column()
        for name, text in self.inputs:
            draw_input(col, mod, name, text)


class AUTOENV_PT_landform(_Sub, bpy.types.Panel):
    bl_label = "Landform"
    inputs = (("Landform", "Natural Landform"), ("Landform Scale", "Landform Scale"), ("Cave Style", "Natural Caves"),
              ("Softness", "Softness"), ("Weathering", "Weathering"))


class AUTOENV_PT_rock(_Sub, bpy.types.Panel):
    bl_label = "Rock"
    bl_options = {'DEFAULT_CLOSED'}
    inputs = (("Rock Relief", None), ("Big Forms", None), ("Feature Size", None), ("Joint Direction", None))


class AUTOENV_PT_sea(_Sub, bpy.types.Panel):
    bl_label = "Sea and Zones"
    inputs = (("Show Water", "Show Sea"), ("Sea Level", None), ("Ocean Extent", "Sea Size"), ("Beach Height", None),
              ("Tree Line", None), ("Snow Line", None))


class AUTOENV_PT_plants(_Sub, bpy.types.Panel):
    bl_label = "Plants and Rocks"
    inputs = (("Show Scatter", "Show Plants and Rocks"), ("Tree Density", "Trees"), ("Shrub Density", "Shrubs"),
              ("Grass Density", "Grass"), ("Rock Density", "Rocks"), ("Seed", None),
              ("Real Plants", "Detailed Plants in Renders"), ("Real Plants in Viewport", "Detailed Plants in Viewport (slow)"))


class AUTOENV_PT_quality(_Sub, bpy.types.Panel):
    bl_label = "Quality and Speed"
    inputs = (("Viewport Voxel Size", "Viewport Detail (m)"), ("Viewport Scatter", "Viewport Trees and Rocks"),
              ("Viewport Ground Cover", "Viewport Grass and Pebbles"), ("Render Voxel Size", "Render Detail (m)"),
              ("Clean Re-mesh", None))

    def draw(self, context):
        row = self.layout.row(align=True)
        for level, text in (('DRAFT', "Draft"), ('NORMAL', "Normal"), ('FINE', "Fine")):
            row.operator("autoenv.preview", text=text).level = level
        super().draw(context)
        self.layout.label(text="Smaller detail size is sharper and slower")


class AUTOENV_PT_more(_Sub, bpy.types.Panel):
    bl_label = "Scene"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        layout.operator("autoenv.lighting", icon='LIGHT_SUN')
        layout.operator("autoenv.remove", icon='X')
        layout.label(text="Every setting: Properties > Modifiers")


CLASSES = (AUTOENV_OT_make, AUTOENV_OT_plane, AUTOENV_OT_remove, AUTOENV_OT_demo, AUTOENV_OT_lighting, AUTOENV_OT_preview,
           AUTOENV_PT_main, AUTOENV_PT_landform, AUTOENV_PT_rock, AUTOENV_PT_sea, AUTOENV_PT_plants,
           AUTOENV_PT_quality, AUTOENV_PT_more)


def menu_add(self, context):
    self.layout.operator("autoenv.plane", text="AutoEnvironment Plane", icon='MESH_PLANE')


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.VIEW3D_MT_mesh_add.append(menu_add)


def unregister():
    bpy.types.VIEW3D_MT_mesh_add.remove(menu_add)
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
