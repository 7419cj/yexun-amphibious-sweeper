"""Run on an isolated EtherCAT NIC. Run with --check for read-only topology validation."""
import argparse
import time
from field import Sample,Supervisor

def bits(byte):
    return tuple(bool(byte & (1<<i)) for i in range(8))

def pack(flags):
    return bytes([sum(int(f)<<i for i,f in enumerate(flags))])

def analog_layout(terminal):
    """Read active TxPDO assignments; never assume status padding or compact mode."""
    def obj(index,sub):
        return int.from_bytes(terminal.sdo_read(index,sub),'little')
    offset=0
    layout={}
    for assignment in range(1,obj(0x1c13,0)+1):
        pdo=obj(0x1c13,assignment)
        for sub in range(1,obj(pdo,0)+1):
            value=obj(pdo,sub)
            index,entry,length=value>>16,value>>8&255,value&255
            if index:layout[index,entry]=(offset,length)
            offset+=length
    for channel in range(4):
        base=0x6000+16*channel
        if not all((base,s) in layout for s in (1,2,7,17)) or layout[base,17][1]!=16:
            raise RuntimeError('EL3154 status/value PDOs missing; verify terminal settings')
    return layout

def positions(raw,layout):
    data=int.from_bytes(raw,'little')
    values=[]
    for n in range(4):
        base=0x6000+16*n
        def read(sub):
            shift,width=layout[base,sub]
            return data>>shift & ((1<<width)-1)
        bad=any(read(s) for s in (1,2,7,15) if (base,s) in layout)
        value=read(17)
        values.append(float('nan') if bad or value>32767 else value*44/32767)
    return tuple(values)

def main():
    import pysoem
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('nic')
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    m=pysoem.Master()
    m.open(args.nic)
    try:
        m.config_init()
        expected=['EK1100','EL1008','EL1008','EL1008','EL3154','EL2008','EL2008']
        if [s.name for s in m.slaves]!=expected:
            raise RuntimeError('EtherCAT terminal order does not match wiring schedule')
        _,sa,sb,sc,ai,qa,qb=m.slaves
        m.config_map()
        layout=analog_layout(ai)
        if any(len(s.input)!=1 for s in (sa,sb,sc)) or any(len(s.output)!=1 for s in (qa,qb)):
            raise RuntimeError('Digital terminal mapping mismatch')
        if args.check:
            print('Topology and input mapping verified');return
        for q in (qa,qb):
            q.set_watchdog('processdata',100)
            q.output=bytes(1)
        m.send_processdata();m.receive_processdata(5000)
        m.state=pysoem.OP_STATE;m.write_state()
        if m.state_check(pysoem.OP_STATE,50000)!=pysoem.OP_STATE:raise RuntimeError('OP state unavailable')
        controller=Supervisor(time.monotonic)
        while True:
            start=time.monotonic()
            m.send_processdata()
            good=m.receive_processdata(5000)==m.expected_wkc
            a,b,c=[bits(s.input[0]) for s in (sa,sb,sc)]
            sample=Sample(positions(ai.input,layout),b[:4],b[4:],a[0] and c[1],a[1],a[2],
                          a[3],a[4],a[5],a[6],a[7],c[0],good)
            cmd=controller.scan(sample)
            qa.output=pack(tuple(bit for pair in zip(cmd.extend,cmd.retract) for bit in pair))
            qb.output=pack((cmd.creep,cmd.sweep_permit))
            if not good:raise RuntimeError('Incomplete EtherCAT working counter')
            time.sleep(max(0,.02-(time.monotonic()-start)))
    finally:
        try:
            for q in m.slaves[-2:]:
                if q.name=='EL2008':q.output=bytes(1)
            m.send_processdata();m.receive_processdata(5000)
            m.state=pysoem.INIT_STATE;m.write_state()
        finally:m.close()
if __name__=='__main__':main()
