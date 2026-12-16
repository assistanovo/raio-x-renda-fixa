import bpy, sys, math
out=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=48; sc.cycles.device='CPU'
sc.render.resolution_x=900; sc.render.resolution_y=1500
sc.view_settings.view_transform='Standard'
# plane with real geometry relief (carved grooves)
bpy.ops.mesh.primitive_plane_add(size=1)
pl=bpy.context.object; pl.scale=(0.9,1.5,1)
bpy.ops.object.transform_apply(scale=True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.inset(thickness=0.035); bpy.ops.mesh.inset(thickness=0.012, depth=-0.012)
bpy.ops.mesh.inset(thickness=0.02); bpy.ops.mesh.inset(thickness=0.008, depth=0.006)
bpy.ops.object.mode_set(mode='OBJECT')
md=pl.modifiers.new('b','BEVEL'); md.width=0.003; md.segments=3; md.limit_method='ANGLE'
m=bpy.data.materials.new('MadeiraTerracota'); m.use_nodes=True
nt=m.node_tree; N=nt.nodes; L=nt.links
bsdf=N['Principled BSDF']
tc=N.new('ShaderNodeTexCoord')
# wood grain: stretched wave + noise distortion
mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1.0,6.0,1.0)
L.new(tc.outputs['Object'],mp.inputs['Vector'])
wv=N.new('ShaderNodeTexWave'); wv.wave_type='BANDS'; wv.bands_direction='X'
wv.inputs['Scale'].default_value=3.5; wv.inputs['Distortion'].default_value=4; wv.inputs['Detail'].default_value=4; wv.inputs['Detail Scale'].default_value=1.2
L.new(mp.outputs['Vector'],wv.inputs['Vector'])
nz=N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=140; nz.inputs['Detail'].default_value=8
L.new(mp.outputs['Vector'],nz.inputs['Vector'])
mix=N.new('ShaderNodeMix'); mix.data_type='FLOAT'; mix.inputs['Factor'].default_value=0.25
L.new(wv.outputs['Fac'],mix.inputs[2]); L.new(nz.outputs['Fac'],mix.inputs[3])
ramp=N.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color=(0.36,0.09,0.035,1)   # terracota escuro
ramp.color_ramp.elements[1].color=(0.72,0.25,0.11,1)   # terracota claro
ramp.color_ramp.elements.new(0.55).color=(0.55,0.17,0.07,1)
L.new(mix.outputs[0],ramp.inputs['Fac'])
# carved pattern: rotated grid of diamonds (entalhe geométrico)
mp2=N.new('ShaderNodeMapping'); mp2.inputs['Rotation'].default_value=(0,0,math.radians(45)); mp2.inputs['Scale'].default_value=(1.6,1.6,1.6)
L.new(tc.outputs['Object'],mp2.inputs['Vector'])
br=N.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value=1.0; br.inputs['Mortar Size'].default_value=0.012; br.inputs['Mortar Smooth'].default_value=0.6
br.offset=0.0
L.new(mp2.outputs['Vector'],br.inputs['Vector'])
inv=N.new('ShaderNodeMath'); inv.operation='SUBTRACT'; inv.inputs[0].default_value=1.0
L.new(br.outputs['Fac'],inv.inputs[1])  # Fac=1 in mortar -> groove
# darken grooves
dk=N.new('ShaderNodeMix'); dk.data_type='RGBA'; dk.blend_type='MULTIPLY'
L.new(br.outputs['Fac'],dk.inputs['Factor']); L.new(ramp.outputs['Color'],dk.inputs[6]); dk.inputs[7].default_value=(0.55,0.35,0.28,1)
L.new(dk.outputs[2],bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value=0.55
# bump from grooves + grain
bmp=N.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value=0.9; bmp.inputs['Distance'].default_value=0.02
add=N.new('ShaderNodeMath'); add.operation='MULTIPLY_ADD'; add.inputs[1].default_value=0.15
L.new(mix.outputs[0],add.inputs[0]); L.new(inv.outputs[0],add.inputs[2])
L.new(add.outputs[0],bmp.inputs['Height']); L.new(bmp.outputs['Normal'],bsdf.inputs['Normal'])
pl.data.materials.append(m)
# camera ortho top
bpy.ops.object.camera_add(location=(0,0,3)); cam=bpy.context.object; cam.data.type='ORTHO'; cam.data.ortho_scale=1.5; sc.camera=cam
# grazing light for relief
bpy.ops.object.light_add(type='SUN',location=(0,0,5)); s=bpy.context.object; s.data.energy=3.2; s.rotation_euler=(math.radians(62),0,math.radians(-35))
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=0.35
sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=80
sc.render.filepath=out; bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=out.rsplit('/',1)[0]+'/madeira-terracota.blend')
