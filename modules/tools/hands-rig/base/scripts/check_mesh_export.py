"""blender -b --python check_mesh_export.py -- ВЫХОД.npz папка_с_hand.glb ...   затем python check_mesh.py ВЫХОД.npz"""
import sys,bpy,numpy as np
o_={}
for p in sys.argv[sys.argv.index('--')+2:]:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=p+'/hand.glb')
    for o in bpy.data.objects:
        if o.type=='MESH' and 'Glove' in o.name:
            if o.data.shape_keys: o.data.shape_keys.key_blocks[-1].value=1
            e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m=e.to_mesh(); V=np.array([(e.matrix_world@v.co)[:] for v in m.vertices]); o_[p]=np.r_[o_[p],V] if p in o_ else V      # гладкая и гранёная вместе
np.savez(sys.argv[sys.argv.index('--')+1],**{k.replace('/','|'):v for k,v in o_.items()})
