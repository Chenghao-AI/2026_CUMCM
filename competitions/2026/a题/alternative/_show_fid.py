# -*- coding: utf-8 -*-
import json
for m in ['henderson','mod_halsey','mod_oswin']:
    r=json.load(open(f'fidelity/fid_{m}.json',encoding='utf-8'))
    q=r['q2_3h']
    th={k:round(v,5) for k,v in r['grids']['1601']['theta'].items()}
    print('===',m,'Ce=',r['Ce'],'n=',r['n'],'theta=',th)
    print('  xi  ',q['xi'])
    print('  T3h ',[round(x,3) for x in q['T']])
    print('  C3h ',[round(x,4) for x in q['C']])
print()
r=json.load(open('fidelity/fid_mod_halsey.json',encoding='utf-8'))
print('mod_halsey history:  t_h maxC centerC surfC centerT surfT J(e-5) RHinf aw_s')
for h in r['history']:
    print(f"  {h['t_h']:5.2f} {h['maxC']:.4f} {h['centerC']:.4f} {h['surfC']:.4f} "
          f"{h['centerT']:.3f} {h['surfT']:.3f} {h['J']*1e5:6.3f} {h['RHinf']:.3f} {h['aw_s']:.3f}")
