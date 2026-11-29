# Executed inside build.py with the same millimetre coordinate frame.
prefix='M.PDU.'
pad('aux_logic_board',(-143,406,679),X,Y,Z,45,30,2,1.6,pcb)
for xx in (-161,-125):
    for yy in (395,417):cylinder('pcb_standoff'+str((xx,yy)),(xx,yy,671),Z,2.5,14,al,.4)
for n,xx,yy,size in [('safety_MCU',-147,405,8),('external_watchdog',-134,406,4),('isolated_CAN',-155,411,5)]:
    block(n,(xx,yy,681),(size,size,2),blk,.4)
    for side in (-1,1):
        for i in (-1,0,1):block(n+'_pad'+str((side,i)),(xx+side*(size/2+.6),yy+i*1.4,680.4),(1.2,.65,.5),st,.1)
for xx in (-154,-146,-138):block('IO_plug'+str(xx),(xx,394,683),(7,7,7),gr,.5)
# Removable aft screen hoops and split wear rings fit the existing guarded thruster duct.
prefix='M.Prop.'
for k in (-1,1):
    yc=k*674
    for e in (-1,1):
        xx=-754+e*93
        ring('bolted_grid_bezel'+str((k,e)),(xx,yc,355),X,88,77,4,gr)
        for j in range(4):
            a=(j+.5)*pi/2
            bolt('grid_fix'+str((k,e,j)),(xx+e*2.7,yc+82*cos(a),355+82*sin(a)),(e,0,0),3,st)
    ring('shaft_weed_guard'+str(k),(-734,yc,355),X,30,26.6,4,gr)
    cable('sealed_pigtail'+str(k),[(-754,yc,380),(-758,yc+k*36,387),(-770,yc+k*51,374),(-778,yc+k*70,407)],3,blk)
# Engineering optical envelopes. Range drawn for legibility; these are not raycast detection guarantees.
prefix='M.FOV.'
fovmat=mat('range diagram teal','268E91',.0,.40)
def envelope(n,origin,axis,length,width,height):
    ori=v(origin);u,w,d=basis(axis);end=ori+d*length
    pts=[end+u*width*aa+w*height*bb for aa,bb in [(-1,-1),(-1,1),(1,1),(1,-1)]]
    for j in range(4):
        rod(n+'_ray'+str(j),ori,pts[j],2.4,fovmat)
        rod(n+'_rim'+str(j),pts[j],pts[(j+1)%4],3,fovmat)
for j in range(8):
    a=2*pi*j/8;ax=v((cos(a),sin(a),0))
    envelope('tof'+str(j),v((646,0,1324))+ax*78,ax,700,118,118)
envelope('zenith',(646,0,1352),Z,370,63,63)
envelope('nadir',(-1205,770,256),(0,0,-1),245,42,42)
# Forward camera in the inherited G installation; horizontal and vertical FOV of nominal stereo pair.
envelope('stereo',(338,0,1299),NX,1150,965,599)
