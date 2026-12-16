import bpy, bmesh, math, sys
out = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
def srgb(h):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in c)
def mat(name, hexc, metal, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb(hexc), 1)
    b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough
    return m
ouro = mat("CoroaOuro", "e8b22e", 1.0, 0.35)
rubi = mat("Rubi", "e0283c", 0.0, 0.15)
esm = mat("Esmeralda", "2fd06a", 0.0, 0.15)
safira = mat("Safira", "2f7bf0", 0.0, 0.15)
veludo = mat("Veludo", "8a1230", 0.0, 0.8)
parts = []
def add(o, m):
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); parts.append(o); return o
# aro da coroa: cilindro aberto com 5 pontas em zigue-zague
N, P, R, Hb, Ht = 80, 5, 1.0, 0.55, 1.25
bm = bmesh.new()
bot = [bm.verts.new((R*math.cos(2*math.pi*i/N), R*math.sin(2*math.pi*i/N), 0)) for i in range(N)]
top = []
for i in range(N):
    f = (i / N * P) % 1.0
    h = Hb + (Ht - Hb) * (1 - abs(f - 0.5) * 2) ** 1.4
    a = 2*math.pi*i/N; top.append(bm.verts.new((R*math.cos(a), R*math.sin(a), h)))
for i in range(N):
    j = (i+1) % N; bm.faces.new((bot[i], bot[j], top[j], top[i]))
me = bpy.data.meshes.new("Aro"); bm.to_mesh(me); bm.free()
aro = bpy.data.objects.new("Aro", me); bpy.context.collection.objects.link(aro)
bpy.context.view_layer.objects.active = aro; aro.select_set(True)
s = aro.modifiers.new("esp", 'SOLIDIFY'); s.thickness = 0.12; s.offset = 0
b = aro.modifiers.new("bev", 'BEVEL'); b.width = 0.035; b.segments = 3
for md in list(aro.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
add(aro, ouro)
# faixa inferior gorda (estilo jogo)
bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.13, major_segments=72, minor_segments=16, location=(0,0,0.06)); add(bpy.context.object, ouro)
bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.08, major_segments=72, minor_segments=12, location=(0,0,0.5)); add(bpy.context.object, ouro)
# bolinhas nas pontas
for k in range(P):
    a = 2*math.pi*(k+0.5)/P
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.15, segments=20, ring_count=12, location=(R*math.cos(a), R*math.sin(a), Ht+0.1)); add(bpy.context.object, ouro)
# gemas na faixa, alternando cores
gems = [rubi, esm, safira, esm, rubi]
for k in range(P):
    a = 2*math.pi*(k+0.5)/P
    bpy.ops.mesh.primitive_ico_sphere_add(radius=0.15, subdivisions=1, location=(1.07*math.cos(a), 1.07*math.sin(a), 0.29))
    g = bpy.context.object; g.scale = (0.6, 1, 1.25) ; g.rotation_euler = (0, 0, a)
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    g.data.materials.append(gems[k]); parts.append(g)
# almofada interna e cruz/joia central no topo
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.92, segments=32, ring_count=16, location=(0,0,0.45)); v = bpy.context.object; v.scale = (1,1,0.55); add(v, veludo)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, segments=24, ring_count=12, location=(0,0,1.02)); add(bpy.context.object, ouro)
bpy.ops.mesh.primitive_ico_sphere_add(radius=0.16, subdivisions=1, location=(0,0,1.3)); g = bpy.context.object; g.scale = (1,1,1.4); g.data.materials.append(rubi); parts.append(g)
bpy.ops.object.select_all(action='DESELECT')
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join()
c = bpy.context.object; c.name = "Coroa"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.ops.export_scene.gltf(filepath=out + "/coroa.glb", use_selection=True, export_format='GLB', export_apply=True, export_yup=True)
bpy.ops.object.camera_add(location=(0, -4.6, 2.6), rotation=(math.radians(68), 0, 0)); bpy.context.scene.camera = bpy.context.object
bpy.ops.object.light_add(type='AREA', location=(2, -2, 4)); bpy.context.object.data.energy = 500; bpy.context.object.data.size = 3
w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.render.resolution_x = sc.render.resolution_y = 500
sc.render.filepath = out + "/coroa_prev.png"; bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=out + "/coroa.blend")
