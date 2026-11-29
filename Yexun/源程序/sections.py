"""Mesh-plane sections of the evaluated assembly. Model coordinates in millimetres."""
from pathlib import Path
import json,numpy as np
from xml.sax.saxutils import escape
M=Path(__file__).resolve().parents[1];C=M/'_cache';out=M/'制造接口'
names=json.loads((C/'mesh_names.json').read_text());db=np.load(C/'evaluated.npz')
def section(name,plane):
    i=names.index(name);v=db['v'+str(i)];tri=v[db['f'+str(i)]]
    d=tri[:,:,1]-plane;tri=tri[(d.min(1)<0)&(d.max(1)>0)]
    paths=[]
    for row in tri:
        pts=[]
        for p,q in zip(row,np.roll(row,-1,axis=0)):
            if (p[1]<=plane<q[1]) or (q[1]<=plane<p[1]):
                k=(plane-p[1])/(q[1]-p[1]);pts.append(p+k*(q-p))
        if len(pts)==2:paths.append('M%.2f %.2fL%.2f %.2f'%(pts[0][0],-pts[0][2],pts[1][0],-pts[1][2]))
    return ''.join(paths)
def graphic(prefixes,plane,color):
    return ''.join('<path d="'+section(n,plane)+'" fill="none" stroke="'+color+'" stroke-width="3"/>' for n in names if n.startswith(prefixes))
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="250mm" height="105mm" viewBox="-1300 -1000 2450 1040">']
svg.append(graphic(('M.Skin.nose','M.Skin.service','M.Skin.aft'),-934,'#51484b'))
svg.append(graphic(('internal_tank_-1','cell_bulkhead_-1','cell_probe_-1','cell_cap_-1'),-934,'#245f62'))
svg.append(graphic(('M.CAD.reserve_block_-1_',),-1021,'#bb713e'))
svg.append('<path d="M-1220 -621.58H1005" stroke="#468084" stroke-dasharray="22,14" stroke-width="3"/>')
svg.append('<g font-family="Noto Sans CJK SC" font-size="40" fill="#245f62"><text x="-1145" y="-645">WL　621.58</text><text x="-300" y="-450">密封浮舱　/　分舱隔板</text></g></svg>')
(out/'浮舱实际纵剖.svg').write_text(''.join(svg))
