# Fewer triangles for fountain_y.py's model, run in Blender: the model's glTF in, its shape collapsed to `ratio` of
# its triangles (seams and the edges of its bowls kept), out as glTF (mesh only; its pictures are kept from the model).
# Blender -b -P fountain_y_decimate.py -- <model folder with scene.gltf> <out folder> [ratio]
import os, shutil, sys
import bpy

args = sys.argv[sys.argv.index('--') + 1:]
src, out = args[0], args[1]
ratio = float(args[2]) if len(args) > 2 else 0.35
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(src, 'scene.gltf'))
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in bpy.context.scene.objects:
    o.select_set(o.type == 'MESH')
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in meshes:
    m = o.modifiers.new('fewer', 'DECIMATE')
    m.decimate_type = 'COLLAPSE'
    m.ratio = ratio
    m.use_collapse_triangulate = True
    m.delimit = {'SEAM', 'UV'}
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=m.name)
os.makedirs(out, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=os.path.join(out, 'scene.gltf'), export_format='GLTF_SEPARATE',
                          use_selection=True, export_image_format='NONE', export_materials='PLACEHOLDER',
                          export_tangents=False, export_yup=True)
shutil.copytree(os.path.join(src, 'textures'), os.path.join(out, 'textures'), dirs_exist_ok=True)
print('fewer:', sum(len(o.data.polygons) for o in meshes), 'triangles')
