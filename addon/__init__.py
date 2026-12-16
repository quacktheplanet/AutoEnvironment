# SPDX-License-Identifier: GPL-3.0-or-later
"""AutoEnvironment: pull geometry out of a mesh and get a landscape in a real-world geology.

The generator itself is one Geometry Nodes group ("AutoEnvironment") stored, with its materials and
stand-in plants and rocks, in ae_library.blend next to this file. This add-on appends it on demand, puts
it on a mesh, and shows the settings that matter most in the 3D Viewport sidebar (N > AutoEnv).
Every setting stays available on the modifier itself.
"""
import os

import bpy
from bpy.props import EnumProperty, FloatProperty

from . import ae_demo_mesh, ae_scene

GROUP = "AutoEnvironment"
LIBRARY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ae_library.blend")
MIN_VERSION = (5, 2, 0)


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


def set_input(mod, name, value):
    sid = input_ids(mod.node_group)[name]
    if hasattr(mod, "properties") and hasattr(mod.properties, "inputs"):
        getattr(mod.properties.inputs, sid).value = value
    else:
        mod[sid] = value
    mod.id_data.update_tag()        # Blender 5.2 does not always re-evaluate after a scripted change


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
        mod.show_in_editmode = True
        set_input(mod, "Viewport Voxel Size", 2.0)      # "Normal" viewport quality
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
    scene.cycles.volume_bounces = 1
    scene.cycles.transparent_max_bounces = 16


# ------------------------------------------------------------------ operators
class AUTOENV_OT_add(bpy.types.Operator):
    """Put the AutoEnvironment generator on the active mesh. Works best on an open sheet such as a grid: """ \
        """extrude faces up from it and they become land, cliffs and caves"""
    bl_idname = "autoenv.add"
    bl_label = "Add to Selected Mesh"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.object is not None and context.object.type == 'MESH'

    def execute(self, context):
        if not version_ok(self):
            return {'CANCELLED'}
        try:
            add_modifier(context.object)
        except RuntimeError as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
        return {'FINISHED'}


class AUTOENV_OT_blockout(bpy.types.Operator):
    """Create a flat seabed grid with the generator on it. Tab into Edit Mode and extrude faces to pull """ \
        """out land. One Blender unit is one metre"""
    bl_idname = "autoenv.blockout"
    bl_label = "New Blockout Grid"
    bl_options = {'REGISTER', 'UNDO'}

    size: FloatProperty(name="Size", default=256.0, min=32.0, max=4096.0, subtype='DISTANCE',
                        description="Width and depth of the grid")
    cell: FloatProperty(name="Cell", default=2.0, min=0.5, max=32.0, subtype='DISTANCE',
                        description="Size of one grid face. Smaller cells give finer control when extruding")
    depth: FloatProperty(name="Seabed Depth", default=6.0, min=0.0, max=200.0, subtype='DISTANCE',
                         description="How far below sea level (Z = 0) the grid starts")

    def execute(self, context):
        if not version_ok(self):
            return {'CANCELLED'}
        import bmesh
        n = max(2, min(1024, int(round(self.size / self.cell))))
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=n, y_segments=n, size=self.size * 0.5)
        for v in bm.verts:
            v.co.z = -self.depth
        me = bpy.data.meshes.new("AE_Terrain")
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new("AE_Terrain", me)
        context.collection.objects.link(ob)
        try:
            add_modifier(ob)
        except RuntimeError as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
        for o in context.selected_objects:
            o.select_set(False)
        ob.select_set(True)
        context.view_layer.objects.active = ob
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
            col.operator("autoenv.blockout", icon='MESH_GRID')
            col.operator("autoenv.add", icon='MODIFIER')
            col.operator("autoenv.demo", icon='WORLD')
            layout.label(text="1 unit = 1 metre. Sea level is Z = 0.")
            return
        layout.use_property_split = True
        layout.use_property_decorate = False
        draw_input(layout, mod, "Geology")
        draw_input(layout, mod, "View")
        layout.prop(mod, "show_in_editmode", text="Update While Editing")
        layout.label(text="Tab, then extrude faces to pull out land", icon='INFO')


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
    inputs = (("Show Water", None), ("Sea Level", None), ("Beach Height", None), ("Tree Line", None), ("Snow Line", None))


class AUTOENV_PT_plants(_Sub, bpy.types.Panel):
    bl_label = "Plants and Rocks"
    inputs = (("Show Scatter", None), ("Tree Density", "Trees"), ("Shrub Density", "Shrubs"), ("Grass Density", "Grass"),
              ("Rock Density", "Rocks"), ("Seed", None))


class AUTOENV_PT_quality(_Sub, bpy.types.Panel):
    bl_label = "Quality and Speed"
    inputs = (("Viewport Voxel Size", "Viewport Detail (m)"), ("Viewport Scatter", "Viewport Scatter"),
              ("Render Voxel Size", "Render Detail (m)"), ("Clean Re-mesh", None))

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
        layout.label(text="Every setting: Properties > Modifiers")


CLASSES = (AUTOENV_OT_add, AUTOENV_OT_blockout, AUTOENV_OT_demo, AUTOENV_OT_lighting, AUTOENV_OT_preview,
           AUTOENV_PT_main, AUTOENV_PT_landform, AUTOENV_PT_rock, AUTOENV_PT_sea, AUTOENV_PT_plants,
           AUTOENV_PT_quality, AUTOENV_PT_more)


def menu_add(self, context):
    self.layout.operator("autoenv.blockout", text="AutoEnvironment Blockout", icon='MESH_GRID')


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.VIEW3D_MT_mesh_add.append(menu_add)


def unregister():
    bpy.types.VIEW3D_MT_mesh_add.remove(menu_add)
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
