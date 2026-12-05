# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Plot exported Hawa fields. This script does not run a flow solver."""
from pathlib import Path
from collections import Counter
import json, hashlib
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.path import Path as PolygonPath
from matplotlib.collections import PolyCollection
ROOT=Path(__file__).resolve().parents[3]
STUDY=ROOT/'studies/love-park/wind-study'

def obj(path):
    vertices=[]; faces=[]
    for line in path.read_text().splitlines():
        s=line.split()
        if not s: continue
        if s[0]=='v': vertices.append([float(v) for v in s[1:4]])
        elif s[0]=='f': faces.append([int(v.split('/')[0])-1 for v in s[1:]])
    return np.array(vertices),faces

pv,pf=obj(ROOT/'studies/love-park/exports/pond_target.obj')
# The planar pond has a connected triangle boundary.
edges=Counter(tuple(sorted((f[i],f[(i+1)%len(f)]))) for f in pf for i in range(len(f)))
adj={}
for (a,b),count in edges.items():
    if count==1:
        adj.setdefault(a,[]).append(b);adj.setdefault(b,[]).append(a)
start=next(iter(adj));loop=[start];prev=None;cur=start
while True:
    nxt=next((n for n in adj[cur] if n!=prev),None)
    if nxt is None or nxt==start: break
    loop.append(nxt);prev,cur=cur,nxt
    if len(loop)>len(adj): raise RuntimeError('Pond boundary loop failed')
pond=pv[loop,:2];pond_path=PolygonPath(pond)
bv,bf=obj(ROOT/'studies/love-park/exports/wind_buildings.obj')
roofs=[bv[f,:2] for f in bf if min(bv[f,2])>0 and np.ptp(bv[f,2])<.001]

def load(folder):
    prep=json.loads((folder/'preparation.json').read_text());c=prep['case'];dx=c['cell_m']
    with np.load(folder/'fields.npz',allow_pickle=False) as f:
        arrays={k:f[k] for k in f.files}
    u=arrays['velocity'];solid=arrays['solid'].astype(bool)
    assert u.shape[0]==3 and np.isfinite(u).all()
    assert np.isfinite(arrays['density']).all() and np.all(arrays['density']>0)
    basis=np.array(prep['flow_basis_world']);origin=np.array(prep['domain_origin_world_m']);n=u.shape[1:]
    ix,iy=np.meshgrid(np.arange(n[0]),np.arange(n[1]),indexing='ij')
    xyz=origin[:,None,None]+dx*(basis[0,:,None,None]*ix+basis[1,:,None,None]*iy+basis[2,:,None,None])
    x,y=xyz[:2];k=1;valid=~solid[:,:,k];speed=np.sqrt((u[:,:,:,k]**2).sum(0));ratio=np.where(valid,speed/5,np.nan)
    world_u=np.einsum('ia,ijk->ajk',basis,u[:,:,:,k])
    pond_mask=pond_path.contains_points(np.c_[x.ravel(),y.ravel()]).reshape(x.shape)&valid
    near=(x*x+y*y<=150**2)&valid
    stats={'case':c,'shape':list(n),'included_buildings':len(prep['included']),'excluded_subgrid_buildings':len(prep['excluded_subgrid']),
           'field_sha256':hashlib.sha256((folder/'fields.npz').read_bytes()).hexdigest(),
           'snapshot_kind':'instantaneous','sample_height_m':dx,'pond_fluid_sites':int(pond_mask.sum()),'near_pond_fluid_sites':int(near.sum()),
           'near_pond_speed_ratio_quantiles':np.quantile(ratio[near],[.1,.5,.9]).tolist(),
           'near_pond_reverse_flow_fraction':float((u[0,:,:,k][near]<0).mean()),
           'finite_fields':True,'positive_density':True,
           'maximum_local_lattice_mach':float(np.sqrt((u*u).sum(0))[~solid].max()/5*.08),
           'accepted_for_boundary_transfer':False,
           'disposition':'Rejected pilot. Pond and building gaps are unresolved. The domain and inflow are unverified. Inspect local Mach before reuse.'}
    if pond_mask.sum()>=10:stats['pond_speed_ratio_quantiles_exploratory']=np.quantile(ratio[pond_mask],[.1,.5,.9]).tolist()
    # Vertical vorticity in the flow-aligned plane. Mask stencils that touch a solid.
    vort=np.gradient(u[1,:,:,k],dx,axis=0)-np.gradient(u[0,:,:,k],dx,axis=1)
    stencil=valid.copy()
    for axis in (0,1):
        stencil &= np.roll(valid,1,axis)&np.roll(valid,-1,axis)
    stencil[[0,-1],:]=False;stencil[:,[0,-1]]=False
    vort=np.where(stencil,vort,np.nan)
    (folder/'analysis.json').write_text(json.dumps(stats,indent=2)+'\n')
    return dict(folder=folder,prep=prep,stats=stats,x=x,y=y,ratio=ratio,u=world_u,vort=vort)

def decorate(ax,title):
    ax.add_collection(PolyCollection(roofs,facecolor='#343b42',edgecolor='none',zorder=3,alpha=.8))
    pp=np.vstack([pond,pond[0]]);ax.plot(pp[:,0],pp[:,1],color='#00c7cf',lw=1.6,zorder=5)
    ax.set(xlim=(-450,450),ylim=(-450,450),aspect='equal',xlabel='East (m)',ylabel='North (m)',title=title)
    ax.grid(alpha=.12)

def main():
    results=[load(p.parent) for p in sorted((STUDY/'runs').glob('*/fields.npz'))]
    if not results:raise RuntimeError('No exported fields')
    out=STUDY/'figures';out.mkdir(exist_ok=True)
    for r in results:
        fig,axs=plt.subplots(1,2,figsize=(14,6),layout='constrained')
        im=axs[0].pcolormesh(r['x'],r['y'],r['ratio'],cmap='viridis',vmin=0,vmax=1.5,shading='nearest')
        axs[0].quiver(r['x'][::2,::2],r['y'][::2,::2],r['u'][0,::2,::2],r['u'][1,::2,::2],color='white',scale=160,width=.002,zorder=2)
        fig.colorbar(im,ax=axs[0],label='Speed / 5 m/s inlet')
        im2=axs[1].pcolormesh(r['x'],r['y'],r['vort'],cmap='RdBu_r',vmin=-.15,vmax=.15,shading='nearest')
        fig.colorbar(im2,ax=axs[1],label='Vertical vorticity (1/s), masked near solids')
        for ax,title in zip(axs,['Speed and horizontal velocity','Vertical vorticity']):decorate(ax,title)
        c=r['stats']['case'];fig.suptitle(f"{c['name']} | z={c['cell_m']} m | REJECTED setup pilot\nEffective viscosity {c['effective_viscosity_m2_s']} m²/s. Pond outlined in cyan. Sail height is unresolved.",fontsize=12)
        fig.savefig(out/(c['name']+'.png'),dpi=160);plt.close(fig)
    directions=[r for r in results if r['stats']['case']['cell_m']==24 and r['stats']['case']['effective_viscosity_m2_s']==.01]
    if len(directions)>=2:
        fig,axs=plt.subplots(2,2,figsize=(12,11),layout='constrained')
        for ax,r in zip(axs.flat,directions):
            im=ax.pcolormesh(r['x'],r['y'],r['ratio'],cmap='viridis',vmin=0,vmax=1.5,shading='nearest')
            decorate(ax,r['stats']['case']['name'].split('-')[0].capitalize()+' wind')
        for ax in list(axs.flat)[len(directions):]:ax.set_visible(False)
        fig.colorbar(im,ax=list(axs.flat),label='Speed / 5 m/s inlet',shrink=.7)
        fig.suptitle('Love Park: exploratory wind direction comparison at 24 m height\nUniform inlet, artificial effective viscosity, flat ground. Sail height is unresolved.',fontsize=13)
        fig.savefig(out/'direction-comparison.png',dpi=170);plt.close(fig)
    (STUDY/'summary.json').write_text(json.dumps([r['stats'] for r in results],indent=2)+'\n')
    print(f'Analysed {len(results)} exported cases.')
if __name__=='__main__':main()
