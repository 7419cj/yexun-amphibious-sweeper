"""Pure-Python specification of the RevM permissives; no actuator I/O.
The independent hardware safety chain is external to this reference model.
"""
from dataclasses import dataclass, replace
from enum import Enum, auto
class State(Enum):
    OFF=auto(); PRECHARGE=auto(); READY=auto(); LAND=auto(); WATER=auto()
    PARKED=auto(); EXTRACT=auto(); TIP=auto(); LEVEL=auto(); INSERT=auto(); CHARGE=auto(); FAULT=auto()
@dataclass(frozen=True)
class Inputs:
    estop_ok:bool=False
    insulation_ok:bool=False
    dry_cells:bool=False
    bms_ok:bool=False
    heartbeat_ok:bool=False
    service_closed:bool=False
    bus_delta_ok:bool=False
    main_closed:bool=False
    dc_zero:bool=False
    dry_land:bool=False
    land_sensing_valid:bool=False
    afloat:bool=False
    depth_valid:bool=False
    nav_water_valid:bool=False
    water_obstacles_valid:bool=False
    intake_closed:bool=False
    station_aligned:bool=False
    brake_engaged:bool=False
    propulsion_stopped:bool=False
    gate_closed:bool=False
    receiver_ready:bool=False
    clamp_locked:bool=False
    cradle_level:bool=False
    bin_home:bool=False
    at_extension:bool=False
    tip_limit:bool=False
    tilt_hold_ok:bool=False
    charge_dry:bool=False
    foreign_object_clear:bool=False
    coil_temp_ok:bool=False
    charger_handshake:bool=False
    charge_disconnected:bool=False
    cycle_timeout:bool=False

def station_safe(i):
    return all((i.station_aligned,i.brake_engaged,i.propulsion_stopped,i.gate_closed,
                i.receiver_ready,i.clamp_locked,i.charge_disconnected,i.tilt_hold_ok))

def charge_safe(i):
    return all((i.station_aligned,i.brake_engaged,i.propulsion_stopped,i.gate_closed,
                i.bin_home,i.clamp_locked,i.cradle_level,i.charge_dry,i.foreign_object_clear,i.coil_temp_ok,i.charger_handshake))

def advance(s,i,request='hold'):
    safe=all((i.estop_ok,i.insulation_ok,i.dry_cells,i.bms_ok,i.heartbeat_ok,i.service_closed))
    if s==State.FAULT:
        return State.OFF if safe and request=='manual_reset' and i.dc_zero and not i.main_closed else s
    if not safe or i.cycle_timeout:return State.FAULT
    if s in (State.PARKED,State.EXTRACT,State.TIP,State.LEVEL,State.INSERT,State.CHARGE):
        if (i.at_extension and i.bin_home) or (i.cradle_level and i.tip_limit):return State.FAULT
    if s==State.OFF:
        if i.main_closed:return State.FAULT
        return State.PRECHARGE if request=='start' and i.dc_zero else s
    if s==State.PRECHARGE:
        if i.main_closed and not i.bus_delta_ok:return State.FAULT
        return State.READY if i.bus_delta_ok and i.main_closed else s
    if not i.main_closed:return State.FAULT
    if s in (State.READY,State.LAND,State.WATER):
        if request=='park' and i.brake_engaged and i.propulsion_stopped and i.station_aligned:return State.PARKED
        if request=='land' and i.dry_land and not i.afloat and i.land_sensing_valid:return State.LAND
        if request=='water' and i.afloat and not i.dry_land and i.depth_valid and i.nav_water_valid and i.water_obstacles_valid and i.intake_closed:return State.WATER
        return State.READY
    if s==State.PARKED:
        if request=='undock' and i.bin_home and i.cradle_level and i.charge_disconnected and not i.clamp_locked and i.propulsion_stopped:return State.READY
        if request=='discharge' and station_safe(i) and i.bin_home and i.cradle_level:return State.EXTRACT
        if request=='charge' and charge_safe(i):return State.CHARGE
        return s
    if s==State.CHARGE:
        return s if request=='charge' and charge_safe(i) else State.PARKED
    if not station_safe(i):return State.FAULT
    if s==State.EXTRACT and not i.cradle_level:return State.FAULT
    if s in (State.TIP,State.LEVEL) and not i.at_extension:return State.FAULT
    if s==State.INSERT and not i.cradle_level:return State.FAULT
    if s==State.EXTRACT and i.at_extension:return State.TIP
    if s==State.TIP and i.tip_limit:return State.LEVEL
    if s==State.LEVEL and i.cradle_level:return State.INSERT
    if s==State.INSERT and i.bin_home:return State.PARKED
    return s

def outputs(s,i):
    return dict(precharge=s==State.PRECHARGE,main_cmd=(s==State.PRECHARGE and i.bus_delta_ok) or s not in (State.OFF,State.FAULT,State.PRECHARGE),
                wheels=s==State.LAND,brush=s==State.LAND,thrusters=s==State.WATER,
                extract=s==State.EXTRACT,tip=s==State.TIP,level=s==State.LEVEL,insert=s==State.INSERT,
                charge=s==State.CHARGE,alarm=s==State.FAULT)
if __name__=='__main__':
    import json
    from pathlib import Path
    good=Inputs(**{k:True for k in Inputs.__dataclass_fields__})
    good=replace(good,cycle_timeout=False,afloat=False,at_extension=False,tip_limit=False)
    away=replace(good,bin_home=False,at_extension=True)
    tipped=replace(away,tip_limit=True,cradle_level=False)
    bad=[]
    for st in State:
        for fault in ('estop_ok','insulation_ok','dry_cells','bms_ok','heartbeat_ok','service_closed'):
            inp=replace(good,**{fault:False});dest=advance(st,inp)
            assert dest==State.FAULT and outputs(dest,inp)['alarm']
            bad.append([st.name,fault,dest.name])
    assert advance(State.PRECHARGE,replace(good,bus_delta_ok=False))==State.FAULT
    assert advance(State.WATER,replace(good,dry_land=False,afloat=True,water_obstacles_valid=False),'water')==State.READY
    assert advance(State.READY,replace(good,dry_land=False,afloat=True),'water')==State.WATER
    assert advance(State.READY,good,'land')==State.LAND
    assert advance(State.PARKED,replace(good,foreign_object_clear=False),'charge')==State.PARKED
    assert advance(State.CHARGE,replace(good,charge_dry=False),'charge')==State.PARKED
    assert advance(State.EXTRACT,replace(good,gate_closed=False))==State.FAULT
    assert advance(State.PARKED,replace(good,at_extension=True))==State.FAULT
    assert advance(State.FAULT,replace(good,main_closed=False),'manual_reset')==State.OFF
    seq=[State.PARKED]
    for req,i in [('discharge',good),('hold',away),('hold',tipped),('hold',away),('hold',good),('charge',good)]:
        seq.append(advance(seq[-1],i,req))
    assert seq==[State.PARKED,State.EXTRACT,State.TIP,State.LEVEL,State.INSERT,State.PARKED,State.CHARGE]
    assert advance(State.PARKED,replace(good,clamp_locked=False),'undock')==State.READY
    out=Path(__file__).resolve().parents[1]/'工程验证';out.mkdir(exist_ok=True)
    (out/'联锁回放.json').write_text(json.dumps({'hard_fault_cases':bad,'dock_sequence':[s.name for s in seq],'scope':'logic replay only'},indent=2))
