"""Draw solved OpenSees nodal deformations and member stresses."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import cm, colors, font_manager
from mpl_toolkits.mplot3d.art3d import Line3DCollection
from pathlib import Path
import numpy as np
import openseespy.opensees as ops
from support_fea import Section, configurations, model, loads, ROOT
from frame_fea import analysis, members

font=Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
if font.is_file():
    font_manager.fontManager.addfont(str(font))
    plt.rcParams["font.family"]=font_manager.FontProperties(fname=str(font)).get_name()
plt.rcParams["axes.unicode_minus"]=False
plt.rcParams["pdf.fonttype"]=42


def render(ax, fig, stress, exaggerate):
    original=[]; deformed=[]
    for e in ops.getEleTags():
        nodes=ops.eleNodes(e)
        original.append([ops.nodeCoord(n) for n in nodes])
        deformed.append([np.array(ops.nodeCoord(n)) + exaggerate*np.array(ops.nodeDisp(n)[:3]) for n in nodes])
    original=np.array(original); deformed=np.array(deformed)
    ax.add_collection3d(Line3DCollection(original,colors="#a5acae",linestyles="--",linewidths=1.3))
    vmax=max(stress)
    norm=colors.Normalize(vmin=0,vmax=vmax)
    ax.add_collection3d(Line3DCollection(deformed,colors=cm.viridis(norm(stress)),linewidths=3))
    vertices=np.concatenate([original.reshape(-1,3),deformed.reshape(-1,3)])
    low=vertices.min(axis=0); hi=vertices.max(axis=0); span=hi-low
    for setter,a,b,l in zip((ax.set_xlim,ax.set_ylim,ax.set_zlim),low,hi,span):
        pad=max(l*.08,max(span)*.04)
        setter(a-pad,b+pad)
    ax.set_box_aspect(np.maximum(span,span.max()*.14))
    ax.view_init(23, -37)
    ax.set_xlabel("X / mm"); ax.set_ylabel("Y / mm"); ax.set_zlabel("Z / mm")
    bar=fig.colorbar(cm.ScalarMappable(norm=norm,cmap="viridis"),ax=ax,fraction=.033,pad=.08)
    bar.set_label("名义应力 / MPa")


def main():
    fig=plt.figure(figsize=(13.2,9.4),layout="constrained")
    for i,s in enumerate((1,.1)):
        bracket=configurations(s)["A2_增高截面"]
        case="全浸浮力与横流" if s==1 else "维护侧推单支架"
        ecc=(0,57,-225) if s==1 else (0,0,0)
        model(s,bracket,loads(s)[case],16,ecc)
        values=[]
        for j,e in enumerate(ops.getEleTags()):
            section=(bracket.upright,bracket.beam,bracket.drop)[j//16]
            local=ops.eleResponse(e,"localForce")
            values.append(max(section.nominal_stress(local[:6]),section.nominal_stress(local[6:])))
        scale_label="1:1" if s==1 else "1:10"
        ax=fig.add_subplot(2,2,i+1,projection="3d")
        ax.set_title(f"{scale_label} 支架 A2　{case}　变形 ×8",loc="left")
        render(ax,fig,values,8)
        cross={-780:Section(58,45,4),40:Section(58,64,3),770:Section(58,40,4)} if s==1 else Section(5.8,4,.4)
        analysis(s,cross,"四吊点垂直",4)
        values=[]
        for j,e in enumerate(ops.getEleTags()):
            a,_,w,h,t,name=members()[j//4]
            part=(cross[a[0]] if isinstance(cross,dict) else cross) if name=="中横梁" else Section(w*s,h*s,t*s)
            local=np.array(ops.eleResponse(e,"localForce")).reshape(2,6)
            _,iy,_,_,_,_=part.properties()
            sigma=max(abs(local[:,4]))*part.depth/(2*iy)
            tau=max(abs(local[:,3]))/(2*(part.width-part.wall)*(part.depth-part.wall)*part.wall)
            values.append(np.hypot(sigma,np.sqrt(3)*tau))
        ax=fig.add_subplot(2,2,i+3,projection="3d")
        exaggerate=18 if s==1 else 120
        ax.set_title(f"{scale_label} 梁格　{'A5 横梁' if s==1 else '原等效框架'}　四吊点　变形 ×{exaggerate}",loc="left")
        render(ax,fig,values,exaggerate)
    fig.suptitle("OpenSees 梁有限元　灰色虚线为原几何，彩色为放大后的弹性位移",fontsize=16)
    fig.savefig(ROOT/"双比例_有限元结果图.pdf")
    plt.close(fig)


if __name__=="__main__":
    main()
