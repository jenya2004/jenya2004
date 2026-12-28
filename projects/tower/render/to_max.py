"""Сцена кадра 1 или 3 для 3ds Max: python to_max.py <кадр> <куда.obj>. Метры, z вверх. Материалы по именам, их ставит cad/kun_corona.ms."""
import sys, os, time
from core import *; import tower as tw, city
n, out = sys.argv[1], sys.argv[2]; s = reset(); M = tw.mats(); J = tw.load()
a_ = -78.; cam = tw.W(a_, 62, 212.); to = tw.W(-114, 21, 208.)
if n == '3': camera(cam, to, 45, True, (1920, 1280)); tw.facade(M, lamp=1.1, night=.40, zr=(170, 260), detail=lambda P: np.abs(P[:, 0, 2] - 210) < 40); tw.bones(M, (170, 260))
if n == 'plate':                                                                            # один город без башни: задник для Corona, тот же кадр и солнце
    sys.argv = ['shots.py', '0', '1920', '110', 'final']; src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots.py')).read().split('\nif n == 1:')[0]; exec(src); SK = sky('evening'); camera(cam, to, 45, True, (1920, 1280)); city.build(cam, to, 60, 6000, 500, lit=.25, lamp=.8); finish('plate', SK); sys.exit()
bpy.context.view_layer.update()
for o in sorted(bpy.data.objects, key=lambda o: -(len(o.data.polygons) if o.type == 'MESH' else 0))[:40]: print(o.name, o.type, len(o.data.polygons) if o.type == 'MESH' else '-', [m.name for m in o.data.materials if m] if o.type == 'MESH' else [m.type for m in o.modifiers] if hasattr(o, 'modifiers') else '')
c = s.camera; print('cam', [round(v, 3) for v in c.location], 'to', [round(float(v), 3) for v in to], 'lens', c.data.lens, 'shift', c.data.shift_x, c.data.shift_y, 'rot', [round(v, 4) for v in c.rotation_euler])
if out != '-':                                                                              # цвет комнат и штор хранится в точках, у 3ds Max его нет: раскладываем по 14 краскам
    from scipy.cluster.vq import kmeans2
    for nm in ('rooms', 'blinds'):
        me = bpy.data.objects[nm].data; at = me.attributes['col']; k = len(at.data); C = np.zeros(k * (4 if 'COLOR' in at.data_type else 3), 'f'); at.data.foreach_get('color' if 'COLOR' in at.data_type else 'vector', C); C = C.reshape(k, -1)[:, :3]; F = len(me.polygons); st = np.zeros(F, 'i'); me.polygons.foreach_get('loop_start', st)
        if at.domain == 'POINT': lv = np.zeros(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', lv); C = C[lv[st]]
        elif at.domain == 'CORNER': C = C[st]
        cen, lab = kmeans2(C.astype(float), 14, seed=1, minit='++'); old = np.zeros(F, 'i'); me.polygons.foreach_get('material_index', old); me.materials.clear()
        for i, q in enumerate(cen): mt = bpy.data.materials.new(f'{nm}_{i:02d}'); mt.use_nodes = False; mt.diffuse_color = (*q, 1); me.materials.append(mt); print(mt.name, [round(float(v), 3) for v in q], int((lab == i).sum()))
        me.polygons.foreach_set('material_index', lab.astype('i')); me.update()
if out != '-': bpy.ops.wm.obj_export(filepath=out, forward_axis='Y', up_axis='Z', export_uv=True, export_normals=False, export_triangulated_mesh=True, export_materials=True, apply_modifiers=True)
