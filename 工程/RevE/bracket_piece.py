# All dimensional inputs are mm. A tapered deck neatly covers two spaced load stations.
def shear_web(bx,sign,dx):
    profile=[(440,686),(762,686),(762,665),(440,563)]
    wall=(cq.Workplane('YZ',origin=(bx+dx-3,0,0)).polyline(profile).close().extrude(6).val())
    return wall if sign>0 else wall.mirror('XZ')
def saddle_envelope():
    # Smooth transverse curve, with a pointed lead-in and run-out buried in the pontoon shoulder.
    sections=[(-780,783,787),(-686,705,737),(-572,540,664),(-465,425,707),
              (-325,425,761),(-115,425,807),(175,465,832),(410,492,826),
              (560,516,814),(666,615,802),(740,727,787),(778,793,781)]
    wires=[]
    for x,yi,zi in sections:
        yo=840;zo=825;span=yo-yi
        wp=cq.Workplane('YZ',origin=(x,0,0)).moveTo(yi,zi)
        wp=wp.bezier([(yi+span*.31,zi+4),(yo-span*.31,zo+2),(yo,zo)],includeCurrent=True)
        wires.append(wp.lineTo(yo,492).lineTo(yi,492).close().val())
    return cq.Solid.makeLoft(wires,False)
