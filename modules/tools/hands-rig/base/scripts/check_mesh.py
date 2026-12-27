"""Готовая кожа против предмета, все вершины перчатки. python check_mesh.py ВЫХОД.npz  (папки с pose.json, см. check_mesh_export.py). Подвижная деталь (спуск, рычаг) считается отдельно: подушечка на ней сминается на 1-3 мм."""
import sys,os,json,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import hand_kit as h
Z=np.load(sys.argv[1])
for q in Z.files:
    J=json.load(open(q.replace('|','/')+'/pose.json')); m=J.get('moving',0); sh=J['shapes']; b=sh[:len(sh)-m]; g=h.sdf(Z[q],b)*1000; a=h.sdf(Z[q],sh)*1000
    print(q.split('|')[-1],'глубже 1 мм: %d, глубже всего %.1f мм; вместе с подвижной деталью: %d, %.1f мм'%((g<-1).sum(),min(g.min(),0),(a<-1).sum(),min(a.min(),0)))
