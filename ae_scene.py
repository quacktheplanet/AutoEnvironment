# SPDX-License-Identifier: GPL-3.0-or-later
"""Sun + physical sky, Cycles settings and demo cameras."""
import math
import bpy
from mathutils import Vector

V = bpy.app.version
SKY = 'NISHITA' if V < (5, 0) else 'MULTIPLE_SCATTERING'


def sun_and_sky(az_deg=222.0, el_deg=11.5, sun_strength=5.5, sky_strength=0.15):
    for o in [o for o in bpy.data.objects if o.name == "AE_Sun"]:
        bpy.data.objects.remove(o, do_unlink=True)
    a, e = math.radians(az_deg), math.radians(el_deg)
    d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    ld = bpy.data.lights.new("AE_Sun", 'SUN')
    ld.energy = sun_strength
    ld.angle = math.radians(0.8)
    ld.color = (1.0, 0.70, 0.45)
    lo = bpy.data.objects.new("AE_Sun", ld)
    bpy.context.scene.collection.objects.link(lo)
    lo.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    w = bpy.data.worlds.get("AE_World") or bpy.data.worlds.new("AE_World")
    bpy.context.scene.world = w
    if V < (5, 0):
        w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = SKY
    sky.sun_elevation = e
    sky.sun_rotation = a
    sky.sun_disc = False
    for attr, val in (("aerosol_density", 1.1), ("dust_density", 1.1), ("air_density", 1.0)):
        if hasattr(sky, attr):
            setattr(sky, attr, val)
    bg = nt.nodes.new("ShaderNodeBackground")
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs[0])
    bg.inputs["Strength"].default_value = sky_strength
    hz = bpy.data.node_groups.get("AE_Haze")
    if hz:
        hs = hz.nodes.get("AE_HazeSky")
        for attr in ("sky_type", "sun_elevation", "sun_rotation", "aerosol_density", "dust_density", "air_density"):
            if hasattr(sky, attr):
                setattr(hs, attr, getattr(sky, attr))
        hs.sun_disc = False
        hz.nodes["AE_HazeSkyStrength"].outputs[0].default_value = sky_strength
    return lo


def render_settings(samples=96, res=(1920, 1080), pct=100):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.device = 'CPU'
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.025
    cy.use_denoising = True
    try:
        cy.denoiser = 'OPENIMAGEDENOISE'
    except TypeError:
        pass
    cy.max_bounces = 8
    cy.diffuse_bounces = 3
    cy.glossy_bounces = 3
    cy.transmission_bounces = 8
    cy.transparent_max_bounces = 16
    cy.volume_bounces = 1
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.blur_glossy = 1.0
    cy.volume_step_rate = 4.0
    cy.use_light_tree = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = pct
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'AgX'
    for look in ('AgX - Medium High Contrast', 'AgX - Punchy', 'None'):
        try:
            sc.view_settings.look = look
            break
        except TypeError:
            continue
    sc.view_settings.exposure = -0.25
    sc.render.film_transparent = False


def camera(name, pos, target, lens=35.0, dof=None):
    cam_d = bpy.data.cameras.get(name) or bpy.data.cameras.new(name)
    cam_d.sensor_fit = 'HORIZONTAL'
    cam_d.sensor_width = 36.0
    cam_d.lens = lens
    cam_d.clip_start = 0.1
    cam_d.clip_end = 20000.0
    if dof:
        cam_d.dof.use_dof = True
        cam_d.dof.focus_distance = dof[0]
        cam_d.dof.aperture_fstop = dof[1]
    ob = bpy.data.objects.get(name) or bpy.data.objects.new(name, cam_d)
    if ob.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(ob)
    ob.location = pos
    ob.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    return ob
