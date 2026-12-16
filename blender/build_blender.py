import bpy, bmesh, math, sys
out = sys.argv[-1]
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(name, color, metal, rough, emit=None, alpha=1.0, trans=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = 1.0
    if trans:
        b.inputs["Transmission Weight"].default_value = trans
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        m.surface_render_method = 'BLENDED'
    return m
def apply_all(o):
    bpy.context.view_layer.objects.active = o
    for md in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=md.name)
def export(path, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_apply=True, export_yup=True)

# ---------- COIN ----------
reset()
gold = mat("Ouro", (0.95, 0.72, 0.30), 1.0, 0.28)
face = mat("OuroFosco", (0.80, 0.58, 0.22), 1.0, 0.45)
R, H = 1.0, 0.16
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=R, depth=H)
coin = bpy.context.object; coin.name = "Moeda"
# reeded edge: displace every other edge vertex ring inward
bm = bmesh.new(); bm.from_mesh(coin.data)
for v in bm.verts:
    a = math.atan2(v.co.y, v.co.x)
    k = 0.985 if (round(a/(2*math.pi/96)) % 2) else 1.0
    v.co.x *= k; v.co.y *= k
bm.to_mesh(coin.data); bm.free()
# inset faces to create raised rim
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT')
bm = bmesh.from_edit_mesh(coin.data)
caps = [f for f in bm.faces if abs(f.normal.z) > 0.9]
for f in caps: f.select = True
bmesh.update_edit_mesh(coin.data)
bpy.ops.mesh.inset(thickness=0.13, depth=0)
bpy.ops.mesh.inset(thickness=0.03, depth=0)
bpy.ops.transform.shrink_fatten(value=0.025)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.shade_smooth()
coin.data.materials.append(gold)
md = coin.modifiers.new("bev", 'BEVEL'); md.width = 0.012; md.segments = 2; md.limit_method='ANGLE'
apply_all(coin)
# emboss monogram: upward arrow + "R$" style ring made from curves
def emboss_text(txt, z, flip=False):
    bpy.ops.object.text_add(location=(0, 0, z))
    t = bpy.context.object; t.data.body = txt
    t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'
    t.data.size = 0.95; t.data.extrude = 0.018; t.data.bevel_depth = 0.006
    if flip: t.rotation_euler = (math.pi, 0, 0)
    bpy.ops.object.convert(target='MESH')
    t.data.materials.append(face)
    return t
t1 = emboss_text("T", H/2 - 0.005)
t2 = emboss_text("T", -H/2 + 0.005, flip=True)
bpy.ops.object.select_all(action='DESELECT')
for o in (coin, t1, t2): o.select_set(True)
bpy.context.view_layer.objects.active = coin
bpy.ops.object.join()
coin.rotation_euler = (0, 0, 0)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
export(out + "/moeda.glb", [coin])

# ---------- STAGE: pedestal + scanner ring + growth sprout ----------
reset()
stone = mat("Pedra", (0.03, 0.16, 0.10), 0.2, 0.35)
edge = mat("Filete", (0.52, 0.80, 0.45), 0.9, 0.2, emit=(0.30, 0.85, 0.45))
glass = mat("Vidro", (0.70, 1.0, 0.80), 0.0, 0.05, alpha=0.25, trans=1.0)
leaf = mat("Folha", (0.20, 0.62, 0.32), 0.1, 0.4)
objs = []
# stepped octagonal pedestal
for i, (r, h, z) in enumerate([(4.2, 0.35, 0.175), (3.7, 0.30, 0.5), (3.2, 0.22, 0.76)]):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=r, depth=h, location=(0, 0, z))
    p = bpy.context.object; p.name = f"Degrau{i}"
    p.rotation_euler.z = math.pi/8
    md = p.modifiers.new("bev", 'BEVEL'); md.width = 0.05; md.segments = 3
    apply_all(p)
    p.data.materials.append(stone); objs.append(p)
    bpy.ops.mesh.primitive_torus_add(major_radius=r*0.93, minor_radius=0.025, major_segments=8, minor_segments=6, location=(0, 0, z + h/2 + 0.005))
    f = bpy.context.object; f.rotation_euler.z = math.pi/8; f.name = f"Filete{i}"
    f.scale.z = 0.4
    f.data.materials.append(edge); objs.append(f)
# glass scanner ring (separate object so the site can animate it)
bpy.ops.mesh.primitive_torus_add(major_radius=3.9, minor_radius=0.07, major_segments=128, minor_segments=16, location=(0, 0, 1.2))
ring = bpy.context.object; ring.name = "Scanner"
ring.data.materials.append(edge); bpy.ops.object.shade_smooth(); objs.append(ring)
bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=3.9, depth=0.02, location=(0, 0, 1.2))
disc = bpy.context.object; disc.name = "ScannerVidro"
disc.data.materials.append(glass); objs.append(disc)
bpy.ops.object.select_all(action='DESELECT'); ring.select_set(True); disc.select_set(True)
bpy.context.view_layer.objects.active = ring; bpy.ops.object.join()
# sprout: curved stem + two leaves (growth metaphor)
bpy.ops.curve.primitive_bezier_curve_add()
c = bpy.context.object; sp = c.data.splines[0]
sp.bezier_points[0].co = (0, 0, 0); sp.bezier_points[0].handle_left = (0, 0, -0.3); sp.bezier_points[0].handle_right = (0, 0, 0.6)
sp.bezier_points[1].co = (0.15, 0, 1.6); sp.bezier_points[1].handle_left = (-0.15, 0, 1.1); sp.bezier_points[1].handle_right = (0.3, 0, 1.9)
c.data.bevel_depth = 0.045; c.data.bevel_resolution = 4
bpy.ops.object.convert(target='MESH'); stem = bpy.context.object; stem.name = "Broto"
stem.data.materials.append(leaf)
leaves = []
for sx, rz in ((1, 0.5), (-1, -0.6)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.5, location=(0.15 + sx*0.42, 0, 1.45 + (0.12 if sx>0 else 0)))
    l = bpy.context.object; l.scale = (1.0, 0.12, 0.42); l.rotation_euler = (0, -rz, 0)
    bpy.ops.object.shade_smooth(); l.data.materials.append(leaf); leaves.append(l)
bpy.ops.object.select_all(action='DESELECT')
for o in [stem] + leaves: o.select_set(True)
bpy.context.view_layer.objects.active = stem; bpy.ops.object.join()
stem.location = (0, 0, 0.87); stem.scale = (0.9, 0.9, 0.9)
objs.append(stem)
export(out + "/palco.glb", list(bpy.data.objects))
bpy.ops.wm.save_as_mainfile(filepath=out + "/raio-x-base.blend")
print("OK")
