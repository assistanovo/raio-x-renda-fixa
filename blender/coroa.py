import bpy, bmesh, math, sys, json
logo_json, out = sys.argv[-2], sys.argv[-1]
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
ouro = mat("CoroaOuro", "c9a24a", 1.0, 0.36)      # ouro escovado
escuro = mat("CoroaOuroVelho", "6e5424", 1.0, 0.55) # fundo das faixas, ouro envelhecido
parts = []
N = 96
def tri(f): return 1 - abs(2*(f % 1.0) - 1)           # onda triangular: pontas retas e afiadas
def faixa(name, R, base, topf, th, m, bev=0.012):
    bm = bmesh.new(); bot=[]; top=[]
    for i in range(N):
        a = 2*math.pi*i/N
        bot.append(bm.verts.new((R*math.cos(a), R*math.sin(a), base(a))))
        top.append(bm.verts.new((R*math.cos(a), R*math.sin(a), topf(a))))
    for i in range(N):
        j=(i+1)%N; bm.faces.new((bot[i],bot[j],top[j],top[i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    s=o.modifiers.new("s",'SOLIDIFY'); s.thickness=th; s.offset=0
    b=o.modifiers.new("b",'BEVEL'); b.width=bev; b.segments=2; b.limit_method='ANGLE'
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
    o.data.materials.append(m); parts.append(o); return o
P = 6
# camada de trás: pontas altas alternando alturas
faixa("Interna", 1.0, lambda a:0.0, lambda a: 0.62 + 0.6*tri(a/(2*math.pi/P)+0.5), 0.035, ouro)
# camada da frente: pontas mais baixas, defasadas, com filetes
FT = lambda a: 0.5 + 0.3*tri(a/(2*math.pi/P))
faixa("Frente", 1.07, lambda a:0.02, FT, 0.05, escuro)
faixa("FileteTopo", 1.105, lambda a: FT(a)-0.075, lambda a: FT(a)+0.005, 0.03, ouro, 0.008)
faixa("FileteTopo2", 1.105, lambda a: FT(a)-0.13, lambda a: FT(a)-0.105, 0.025, ouro, 0.006)
faixa("FileteBase", 1.105, lambda a:0.0, lambda a:0.07, 0.03, ouro, 0.008)
# medalhões com o símbolo da Thrive
shapes = json.load(open(logo_json))
def logo(scale, depth):
    cu = bpy.data.curves.new("Simbolo",'CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'; cu.extrude=depth; cu.bevel_depth=0
    for s in shapes:
        sp=cu.splines.new('POLY'); sp.points.add(len(s['pts'])-1)
        for i,(x,y) in enumerate(s['pts']): sp.points[i].co=(x*scale,y*scale,0,1)
        sp.use_cyclic_u=True
    o=bpy.data.objects.new("Simbolo",cu); bpy.context.collection.objects.link(o); return o
for k in range(P):
    a = 2*math.pi*(k+0.5)/P; R0 = 1.11; zc = 0.32
    objs=[]
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.19, depth=0.03, location=(0,0,0)); objs.append(bpy.context.object); objs[-1].data.materials.append(escuro)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.19, minor_radius=0.02, major_segments=40, minor_segments=6, location=(0,0,0.012)); objs.append(bpy.context.object); objs[-1].data.materials.append(ouro)
    lg = logo(0.15, 0.008); lg.location=(0,0,0.017); objs.append(lg)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = lg; lg.select_set(True); bpy.ops.object.convert(target='MESH'); lg.data.materials.clear(); lg.data.materials.append(ouro)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); md = bpy.context.object
    md.rotation_euler = (math.pi/2, 0, a + math.pi/2); md.location = (R0*math.cos(a), R0*math.sin(a), zc)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); parts.append(md)
bpy.ops.object.select_all(action='DESELECT')
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join()
c = bpy.context.object; c.name = "Coroa"; bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
print("tris", sum(len(p.vertices)-2 for p in c.data.polygons))
bpy.ops.export_scene.gltf(filepath=out + "/coroa.glb", use_selection=True, export_format="GLB", export_apply=True, export_yup=True, export_texcoords=False)
bpy.ops.object.camera_add(location=(0, -5.2, 2.2), rotation=(math.radians(74), 0, 0)); bpy.context.scene.camera = bpy.context.object
bpy.context.scene.camera.data.lens = 45
bpy.ops.object.light_add(type='AREA', location=(2, -3, 3)); bpy.context.object.data.energy = 600; bpy.context.object.data.size = 3
bpy.ops.object.light_add(type='AREA', location=(-3, 1, 2)); bpy.context.object.data.energy = 250; bpy.context.object.data.size = 2
w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.02,0.03,0.025,1); w.node_tree.nodes["Background"].inputs[1].default_value = 1
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.render.resolution_x = 700; sc.render.resolution_y = 500
sc.render.filepath = out + "/coroa_prev.png"; bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=out + "/coroa.blend")
