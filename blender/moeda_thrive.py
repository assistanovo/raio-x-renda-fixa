import bpy, bmesh, math, sys, json
logo_json, out = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(name, color, metal, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough
    return m
def srgb(h):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in c)
verde = mat("OuroPolido", srgb("f2c04f"), 1.0, 0.22)   # borda e símbolo em ouro polido
campo = mat("OuroFosco", srgb("c8952e"), 1.0, 0.5)   # campo em ouro fosco, para o símbolo destacar
R, H, SEG = 1.0, 0.16, 128
bpy.ops.mesh.primitive_cylinder_add(vertices=SEG, radius=R, depth=H)
coin = bpy.context.object; coin.name = "MoedaThrive"
coin.data.materials.append(verde); coin.data.materials.append(campo)
bm = bmesh.new(); bm.from_mesh(coin.data)
for v in bm.verts:   # serrilhado na borda
    a = math.atan2(v.co.y, v.co.x); k = 0.988 if (round(a/(2*math.pi/SEG)) % 2) else 1.0
    v.co.x *= k; v.co.y *= k
bm.to_mesh(coin.data); bm.free()
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT')
bm = bmesh.from_edit_mesh(coin.data)
for f in bm.faces: f.select = abs(f.normal.z) > 0.9
bmesh.update_edit_mesh(coin.data)
bpy.ops.mesh.inset(thickness=0.09, depth=0)
bpy.ops.mesh.inset(thickness=0.025, depth=-0.022)   # campo rebaixado
bpy.ops.object.mode_set(mode='OBJECT')
for p in coin.data.polygons:
    c = p.center
    if abs(p.normal.z) > 0.9 and math.hypot(c.x, c.y) < 0.6: p.material_index = 1
fz = max(p.center.z for p in coin.data.polygons if p.normal.z > 0.9 and math.hypot(p.center.x, p.center.y) < 0.6)
md = coin.modifiers.new("bev", 'BEVEL'); md.width = 0.01; md.segments = 2; md.limit_method = 'ANGLE'
bpy.context.view_layer.objects.active = coin; bpy.ops.object.modifier_apply(modifier="bev")
bpy.ops.object.shade_auto_smooth(angle=math.radians(35)) if hasattr(bpy.ops.object,'shade_auto_smooth') else bpy.ops.object.shade_smooth()
# símbolo em relevo, vetorizado da imagem
shapes = json.load(open(logo_json)); S = 0.80
def relevo(z, flip):
    cu = bpy.data.curves.new("Simbolo", 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    cu.extrude = 0.014; cu.bevel_depth = 0.004; cu.bevel_resolution = 1
    for s in shapes:
        sp = cu.splines.new('POLY'); sp.points.add(len(s['pts']) - 1)
        for i, (x, y) in enumerate(s['pts']): sp.points[i].co = (x*S, y*S, 0, 1)
        sp.use_cyclic_u = True
    o = bpy.data.objects.new("Simbolo", cu); bpy.context.collection.objects.link(o)
    o.location = (0, 0, z); 
    if flip: o.rotation_euler = (math.pi, 0, 0)
    bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.ops.object.convert(target='MESH'); o.data.materials.clear(); o.data.materials.append(verde)
    return o
a = relevo(fz + 0.012, False); b = relevo(-fz - 0.012, True)
bpy.ops.object.select_all(action='DESELECT')
for o in (coin, a, b): o.select_set(True)
bpy.context.view_layer.objects.active = coin; bpy.ops.object.join()
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
print("tris", sum(len(p.vertices)-2 for p in coin.data.polygons), "fz", fz)
bpy.ops.export_scene.gltf(filepath=out + "/moeda.glb", use_selection=True, export_format='GLB', export_apply=True, export_yup=True)
# render de conferência
bpy.ops.object.camera_add(location=(0, -2.6, 2.2), rotation=(math.radians(50), 0, 0)); bpy.context.scene.camera = bpy.context.object
bpy.ops.object.light_add(type='AREA', location=(1.5, -1.5, 3)); bpy.context.object.data.energy = 300; bpy.context.object.data.size = 3
w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.render.resolution_x = sc.render.resolution_y = 500
sc.render.filepath = out + "/moeda_prev.png"; bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=out + "/moeda-thrive.blend")
