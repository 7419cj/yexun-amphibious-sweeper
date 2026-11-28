from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent;H=W/'RevH';I=W/'RevI';V=I/'views'
# Use the original vector text and CAD plate primitives, recolouring the ink at source.
src=(H/'fieldbook.py').read_text().split("start('stock');topo()")[0].replace("P/'research/brush.ttf'","H/'research/brush.ttf'").replace("pic(P/(stk+'.jpg')","pic(H/(stk+'.jpg')")
for old,new in {'#223d37':'#302335','#173a34':'#25192b','#537269':'#665964','#77877a':'#776e74','#aa4d2b':'#ad391f','#1e5149':'#392138','#9aa89b':'#b5a799','#f4f0e4':'#faf4e9'}.items():src=src.replace(old,new)
exec(src)
import csv
cream='#faf4e9';plum='#312033';night='#211b2c';yellow='#ffca43';orange='#ff782a';red='#c63438';wine='#8e2440';sep='#c9baac';faint='#eaddcf';pale='#f3cb9c'
views=json.loads((V/'views.json').read_text())
def text(x,y,s,z=18,col=ink,weight=400):txt(x,y,s,z,col,weight,sans)
def head(x,y,s,z=30,col=ink):txt(x,y,s,z,col,680,serif)
def lab(x,y,s,z=13,col=sage):txt(x,y,s,z,col,500,mono)
def rule(x,y,x2):line(x,y,x2,y,sep,1)
def vp(n,x,y,w,h,tr=False):
 src=P/'clean_views'/(n+'.png')
 if not src.exists():src=V/(n+'.png')
 pic(src,x,y,w,h,tr)
def newpage():
 start('stock')
 # A light ivory tint keeps the physical paper grain through the open diagrams.
 b.append('<rect width="1200" height="1697" fill="#fff9ef" opacity=".56"/>')
 b.append('<defs><linearGradient id="field" x1="0" x2="1" y1=".3" y2=".6"><stop stop-color="#211a29"/><stop offset=".52" stop-color="#402237"/><stop offset="1" stop-color="#6a2941"/></linearGradient><linearGradient id="gingko" x1="0" x2="1" y1="0" y2="1"><stop stop-color="#ffe371"/><stop offset=".54" stop-color="#ffb62d"/><stop offset="1" stop-color="#ef6b26"/></linearGradient><linearGradient id="maple"><stop stop-color="#9e263b"/><stop offset=".56" stop-color="#db4732"/><stop offset="1" stop-color="#ff7533"/></linearGradient></defs>')
def folio(k,name):
 rule(54,1633,1146)
 text(54,1664,'叶巡   /   水陆两栖落叶清扫机',15);txt(603,1664,name,15,sage,400,serif,'middle');lab(1077,1664,k,15)
def tag(x,y,en,accent=rust):
 rect(x,y-10,19,3,accent);lab(x+27,y,en,13,accent)
def arrowhead(x,y,a,col,r=7):
 u,v=math.cos(a),math.sin(a);d(f'M{x-r*u-r*.45*v} {y-r*v+r*.45*u}L{x} {y}L{x-r*u+r*.45*v} {y-r*v-r*.45*u}','none',col,1.8)
def marker(x,y,n,c=rust):
 circ(x,y,11,c);txt(x,y+4.6,n,12,'#ffffff',650,mono,'middle')
def stamp(x,y,key,n,tx,ty,elbow,co=rust):
 u,v=key;d(f'M{u} {v}L{elbow} {ty}H{tx}','none',co,1.35);circ(u,v,2.7,co);marker(tx,ty,n,co)
def anchor(n,k,x,y,scale):
 a,b=views[n]['anchors'][k];return x+scale*a,y+scale*b
def vp_ink(n,x,y,k):
 w,h=Image.open(V/(n+'_tone.png')).size;vp(n+'_tone',x,y,w*k,h*k)
 svg=(V/(n+'_lines.svg')).read_text();seg=svg[svg.index('<g '):svg.rindex('</svg>')].replace('#29453a','#342d39')
 gp(f'transform="translate({x} {y}) scale({k})"');b.append(seg);eg()
def fan(x,y,scale,ang):
 # Bilobed ginkgo silhouette and dichotomous venation, scaled as an editorial leaf print.
 gp(f'transform="translate({x} {y}) rotate({ang}) scale({scale})"')
 sil='M0 0 C-15 -30 -59 -38 -86 -70 Q-99 -83 -94 -96 Q-91 -105 -88 -103 Q-84 -113 -76 -110 Q-72 -122 -64 -118 Q-61 -128 -51 -124 Q-44 -133 -36 -129 Q-28 -138 -17 -133 Q-12 -138 -4 -131 Q-1 -117 2 -100 Q7 -117 11 -129 Q17 -137 24 -131 Q34 -140 42 -131 Q52 -135 59 -126 Q69 -131 74 -121 Q82 -123 86 -114 Q98 -113 96 -103 Q107 -100 102 -88 C88 -56 30 -39 0 0Z'
 d(sil,'url(#gingko)');d('M0 0Q8 18 4 33','none','#eaaa42',1.7)
 b.append(f'<defs><clipPath id="veins"><path d="{sil}"/></clipPath></defs>');gp('clip-path="url(#veins)"')
 for i in range(27):
  # Constrain the long branching veins to the edge of the printed leaf.
  t=-.84+i*.064;rad=math.radians(t*67);rx=math.sin(rad)*119;ry=-math.cos(rad)*125
  d(f'M0 0Q{rx*.21:.1f} {ry*.42:.1f} {rx:.1f} {ry:.1f}','none','#b26c2e',.52,'opacity=".74"')
  d(f'M{rx*.45:.1f} {ry*.58:.1f} Q{rx*.73+3:.1f} {ry*.8:.1f} {rx+3:.1f} {ry-1:.1f}','none','#be7132',.38,'opacity=".65"')
 eg();eg()
def maple(x,y,s,ang):
 gp(f'transform="translate({x} {y}) rotate({ang}) scale({s})"')
 d('M0 0L-18 3L-15 -6L-42 -17L-34 -22L-49 -40L-31 -37L-29 -46L-16 -33L-20 -64L-12 -58L-7 -83L2 -67L6 -72L11 -41L23 -56L24 -47L39 -55L31 -31L43 -33L37 -23L49 -22L23 -7L27 0L6 -2Z','url(#maple)')
 for xx,yy in [(-42,-35),(-29,-20),(-7,-78),(33,-49),(42,-22)]:d(f'M1 1Q2 -13 {xx} {yy}','none','#ffe3a9',.85,'opacity=".75"')
 d('M1 1Q2 12 -3 22','none','#d15d30',1.6);eg()
def tiplabel(x,y,x2,s,co):
 line(x,y,x2,y,co,.9);circ(x,y,2.4,co);text(x2+6,y+5,s,13,co)
