"""Run the A0 electrical and thermal engineering screens. Python 3, standard library."""
import csv
import itertools
import json
from math import cos, exp, log, pi, radians, sin, sqrt
from pathlib import Path

OUT = Path(__file__).resolve().parent


# The wheel reference is a historical full-scale sizing target. Full-load curves are pending.
# All small-model values other than the explicitly cited motor data are budget assumptions.
CONFIG = {
    "F_1to1": dict(
        capacity=60, nominal=48.1, ocv_empty=42, ocv_full=54.6, uv=42,
        batt_r=.045, harness_r=.020, plate_cap=1100, plate_r=.857, improved_r=.17,
        batt_cap=19000, batt_thermal_r=.45, board_resistance=.007,
        drive_cont=4 * 50 * 44 * 2 * pi / 60 / .75, drive_factor=1.8,
        aux=65, aux_eta=.92, main_brush=180, side_brush=60, belt=75,
        fan=.060 * 1150 / .40, thrusters=2 * 390, pump=60, wet_eta=.90,
        wet_controller_eta=.98, pneumatic_eta=.90, charging=54.6 * 15,
        charge_eta=.85, dc_limit=40, controls_rating=480, controls_candidate=120,
        duration=(900, 600, 1200, 180), weak_ocv=44.0, cooling_sensitivity=(.17,.24,.43,.857),
    ),
    "M_1to10": dict(
        capacity=.65, nominal=7.4, ocv_empty=6.4, ocv_full=8.4, uv=6.4,
        batt_r=.115, harness_r=.055, plate_cap=35, plate_r=13, improved_r=13,
        batt_cap=45, batt_thermal_r=6.0, board_resistance=.040,
        drive_cont=4 * 6 * .17 / .90, drive_factor=.67/.17,
        aux=2.5, aux_eta=.90, main_brush=2.4, side_brush=1.0, belt=1.5,
        fan=4.0, thrusters=2*4.0, pump=1.2, wet_eta=.90, wet_controller_eta=.96,
        pneumatic_eta=.90, charging=5*.85,
        charge_eta=.70, dc_limit=3.5, controls_rating=5.0, controls_candidate=5.0,
        duration=(150, 120, 240, 60), weak_ocv=6.9, cooling_sensitivity=(6,9,13),
    ),
}
MODES = ("硬地刷带", "裸土吹吸", "水面回收", "坡道返站")


def branch_powers(c, mode, t, stagger):
    """At entry into each mode, motors request bounded start envelopes for 0.6 s.

    Position and velocity are not integrated. Dirt/water task modes are exclusive.
    """
    idle_heat = c["aux"] * (1/c["aux_eta"]-1)
    branches = {"控制": (c["aux"] + idle_heat, idle_heat)}
    def add_start(name, continuous, factor, delay, loss_fraction):
        start = delay if stagger else 0.
        if t < start:
            request = 0.
        elif t < start + .6:
            request = continuous * factor
        else:
            request = continuous
        branches[name] = (request, request * loss_fraction)

    if mode in ("硬地刷带", "裸土吹吸", "坡道返站"):
        use = .58 if mode == "硬地刷带" else .45 if mode == "裸土吹吸" else 1.0
        add_start("四轮牵引", c["drive_cont"] * use, c["drive_factor"], 0., .015)
    if mode == "硬地刷带":
        add_start("主刷", c["main_brush"], 2.7, .75, .025)
        add_start("双边刷", c["side_brush"], 2.4, 1.5, .025)
        add_start("输送带", c["belt"], 2.5, 2.25, .025)
    elif mode == "裸土吹吸":
        add_start("吸风机", c["fan"], 2.7, .75, .025)
    elif mode == "水面回收":
        # Both thrusters stay synchronized for heading. Duty is defined in electrical power.
        power = c["thrusters"] * .52 / (c["wet_eta"] * c["wet_controller_eta"])
        loss_fraction = 1 - c["wet_eta"]*c["wet_controller_eta"]
        add_start("双推进", power, 1.45, 0., loss_fraction)
        if t < 15:
            add_start("双舷充气", c["pump"]/c["pneumatic_eta"], 2.2, .75, 1-c["pneumatic_eta"])
    return branches


def electrical(ocv, power, c):
    r = c["batt_r"] + c["harness_r"]
    discriminant = ocv**2 - 4 * r * power
    if discriminant <= 0:
        raise ValueError("恒功率模型无高压稳定解")
    current = 2 * power / (ocv + sqrt(discriminant))
    return current, ocv - current*r


def rc(temp, ambient, watts, r, heat_capacity, dt):
    equilibrium = ambient + watts*r
    return equilibrium + (temp-equilibrium)*exp(-dt/(r*heat_capacity))


def available_power(c, ocv):
    # Static headroom for the proposed supervisor. Braking/regeneration is a separate test.
    path_r = c["batt_r"] + c["harness_r"]
    reserve_v = .20 if c["nominal"] > 20 else .10
    limit = max(0.0, min(c["dc_limit"], (ocv-c["uv"]-reserve_v)/path_r))
    return limit * (ocv-limit*path_r)


def supervise(c, mode, ocv, powers):
    available = available_power(c, ocv)
    continuous = sum(p for p,_ in branch_powers(c, mode, 5, True).values())
    if continuous > available:
        # The real vehicle must stay parked with brake/holding confirmed.
        return {"控制": powers["控制"]}, "禁止起步"
    auxiliary = powers["控制"][0]
    requested = sum(p for name,(p,_) in powers.items() if name != "控制")
    fraction = min(1.0, max(0.,available-auxiliary)/requested) if requested else 1.
    limited = {name:(p*fraction,q*fraction) for name,(p,q) in powers.items() if name != "控制"}
    limited["控制"] = powers["控制"]
    return limited, "启动削峰" if fraction < 1.0 else "请求正常"


def run_mission(c, stagger, cooling_r, dt=.05, governed=False):
    temp = batt_temp = ambient = 40
    soc = .85
    metrics = []
    detail = []
    elapsed = 0
    for mode, seconds in zip(MODES, c["duration"]):
        load_wh = src_wh = ohmic_wh = amp_hours = 0.
        peak_amps = 0.
        lowest = float("inf")
        max_temp = temp
        max_batt = batt_temp
        for step in range(round(seconds/dt)):
            t = step*dt
            powers = branch_powers(c, mode, t, stagger)
            ocv = c["ocv_empty"] + soc*(c["ocv_full"]-c["ocv_empty"])
            if governed:
                powers,_ = supervise(c,mode,ocv,powers)
            demand = sum(v[0] for v in powers.values())
            current, volts = electrical(ocv, demand, c)
            heat = sum(v[1] for v in powers.values()) + current**2*c["board_resistance"]
            temp = rc(temp, ambient, heat, cooling_r, c["plate_cap"], dt)
            batt_temp = rc(batt_temp, ambient, current**2*c["batt_r"], c["batt_thermal_r"], c["batt_cap"], dt)
            soc -= current*dt / (3600*c["capacity"])
            amp_hours += current*dt/3600
            load_wh += demand*dt/3600
            src_wh += current*ocv*dt/3600
            ohmic_wh += current**2*(c["batt_r"]+c["harness_r"])*dt/3600
            peak_amps = max(current,peak_amps)
            lowest = min(volts,lowest)
            max_temp = max(temp,max_temp)
            max_batt = max(batt_temp,max_batt)
            if step % round(10/dt) == 0 or step == round(seconds/dt)-1:
                detail.append((round(elapsed+t+dt,3),mode,round(demand,3),round(current,4), round(volts,4),round(soc,5),round(temp,2),round(batt_temp,2)))
        assert abs(src_wh-load_wh-ohmic_wh) < 1e-7
        elapsed += seconds
        metrics.append(dict(mode=mode, seconds=seconds, amp_hours=amp_hours, load_Wh=load_wh, source_Wh=src_wh,
                            peak_A=peak_amps,min_bus_V=lowest,peak_plate_C=max_temp,peak_pack_C=max_batt,end_SOC=soc))
    return metrics,detail


def lower_soc_start(c, stagger, governed=False):
    result = {}
    for mode in MODES:
        requests = []
        decisions = set()
        for k in range(65):
            branches = branch_powers(c, mode, k*.05, stagger)
            if governed:
                branches,state = supervise(c,mode,c["weak_ocv"],branches)
                decisions.add(state)
            requests.append(sum(p for p,_ in branches.values()))
        peak = max(requests)
        current, bus = electrical(c["weak_ocv"], peak, c)
        result[mode] = dict(watts=peak,amps=current,volts=bus,above_design_uv=bus>=c["uv"],
                            below_assumed_current_limit=current<=c["dc_limit"]+1e-9, decisions=sorted(decisions))
    return result


def steady_water(c):
    watts = c["thrusters"]/(c["wet_eta"]*c["wet_controller_eta"])
    aux_in = c["aux"]/c["aux_eta"]
    current,_ = electrical(c["nominal"],watts+aux_in,c)
    # Board resistance is a subset of total path resistance (included in harness_r).
    loss = watts-c["thrusters"] + aux_in-c["aux"] + current**2*c["board_resistance"]
    return dict(bus_W=watts + aux_in,plate_loss_W=loss,required_plate_R_K_W=(70-40)/loss,
                selected_R_steady_C=[(r,40+r*loss) for r in c["cooling_sensitivity"]])


def precharge():
    v, r, cap = 54.6, 100, .0047
    return dict(t90_nominal_s=-log(.1)*r*cap,initial_current_A=v/r,initial_power_W=v*v/r,
                resistor_pulse_J=.5*cap*v*v,t90_corner_s=[min(-log(.1)*r*a*cap*b for a,b in itertools.product((.95,1.05),(.8,1.2))),
                max(-log(.1)*r*a*cap*b for a,b in itertools.product((.95,1.05),(.8,1.2)))])


def full_and_model():
    reports = {"预充_1to1":precharge()}
    for name,c in CONFIG.items():
        baseline, _ = run_mission(c,False,c["plate_r"])
        staged,_ = run_mission(c,True,c["plate_r"])
        revised, trace = run_mission(c,True,c["improved_r"],governed=True)
        fine,_ = run_mission(c,True,c["improved_r"],.025,governed=True)
        result = dict(参数=c,基准任务=baseline,仅分时任务=staged,候选任务=revised,低荷电预算控制=lower_soc_start(c,True,True),低荷电同时起动=lower_soc_start(c,False),
                      低荷电分时起动=lower_soc_start(c,True),双推进全功率热稳态=steady_water(c),
                      两步长任务能耗差百分比=100*abs(sum(r['source_Wh'] for r in fine)/sum(r['source_Wh'] for r in revised)-1))
        result["充电"] = dict(pack_charge_upper_W=c["charging"],
            replenishing_20_to_80_min_lower_bound=144 if name == "F_1to1" else .6*c["capacity"]*c["nominal"]/c["charging"]*60,
            upstream_W=c["charging"]/c["charge_eta"],combined_charge_losses_W=c["charging"]*(1/c["charge_eta"]-1))
        full = name == "F_1to1"
        radius = .155 if full else .0155
        gross_mass = 575.0 if full else .520
        grade = radians(6)
        rolling_coefficient = .045
        tractive_force = gross_mass * 9.81 * (sin(grade) + rolling_coefficient*cos(grade))
        wheel_torque = tractive_force * radius / 4
        geometric_traction = dict(整车质量_kg=gross_mass, 轮半径_m=radius, 坡度_deg=6,
                                  滚阻系数=rolling_coefficient, 四轮合计牵引力_N=tractive_force,
                                  均载单轮稳态转矩_Nm=wheel_torque,
                                  半数轮有效或额外传力效率仅一半时单轮转矩_Nm=2*wheel_torque)
        if not full:
            torque_at_peak_efficiency = .19*.0980665
            geometric_traction.update(参考最高效率点单轮转矩_Nm=torque_at_peak_efficiency,
                参考最高效率点几何线速度_m_s=170*2*pi*radius/60,
                额外传力效率百分之五十时转矩比=torque_at_peak_efficiency/(2*wheel_torque))
        result["硬地轮驱静力筛查"] = geometric_traction
        vol_each_l = 23.5242 if full else .0235242
        flow_each_lpm = 60*vol_each_l/15
        pressure_pa = 2000
        ideal_air_W = 2*pressure_pa*flow_each_lpm/60000
        force, speed, efficiency = (600,.05,.50) if full else (2,.015,.35)
        result["辅助执行件工况"] = dict(单舷15s充满需平均供气_L_min=flow_each_lpm,
            试算压差_Pa=pressure_pa, 双舷理想气功率_W=ideal_air_W,
            泵支路功率对应的最低气动效率=ideal_air_W/c["pump"],
            岸站单轴推力假设_N=force, 岸站移动速度假设_m_s=speed, 岸站传动效率假设=efficiency,
            岸站单轴负载输入估计_W=force*speed/efficiency,
            满行程时间_s=(1.05 if full else .105)/speed)
        corner_rows = []
        for r_mult, eta in itertools.product((.75,1,1.5),(.85,.90,.94)):
            variant = dict(c,batt_r=c["batt_r"]*r_mult,harness_r=c["harness_r"]*r_mult,wet_eta=eta)
            corner_rows.append(dict(电池与线束电阻倍率=r_mult,推进降压效率=eta,
                硬地冷起母线_V=lower_soc_start(variant,False)["硬地刷带"]["volts"],
                满推进热阻上限_K_W=steady_water(variant)["required_plate_R_K_W"]))
        result["未配置保护的参数角点"] = corner_rows
        reports[name] = result
        with (OUT/(name+"_任务轨迹.csv")).open("w", encoding="utf-8-sig",newline="") as f:
            w=csv.writer(f)
            w.writerow(("时刻_s","模式","母线负载_W","电池电流_A","母线电压_V","估算SOC","配电板_C","电池_C"))
            w.writerows(trace)
    (OUT/"电气工况结果.json").write_text(json.dumps(reports,indent=2,ensure_ascii=False)+"\n")


if __name__ == "__main__":
    full_and_model()
