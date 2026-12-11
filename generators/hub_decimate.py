# Fewer triangles for hub_halls.py's growth, run in Blender: each OBJ in,
# its shape collapsed to `ratio` of its triangles (its outline and picture seams kept), smoothed by angle, out as OBJ
# with its normals.
# Blender -b -P hub_decimate.py -- <ratio> <in.obj> <out.obj> [<in.obj> <out.obj> ...]
import sys
import bpy

args = sys.argv[sys.argv.index('--') + 1:]
ratio = float(args[0])
for src, out in zip(args[1::2], args[2::2]):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.obj_import(filepath=src, forward_axis='Y', up_axis='Z')
    obj = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=1e-6)
    bpy.ops.object.mode_set(mode='OBJECT')
    mod = obj.modifiers.new('decimate', 'DECIMATE')
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    mod.delimit = {'UV', 'SEAM', 'MATERIAL'}
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.shade_smooth_by_angle(angle=0.7)
    bpy.ops.wm.obj_export(filepath=out, forward_axis='Y', up_axis='Z', export_selected_objects=True, export_uv=True,
                          export_normals=True, export_materials=True, export_triangulated_mesh=True, apply_modifiers=True)
