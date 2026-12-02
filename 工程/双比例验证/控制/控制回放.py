"""叶巡双比例控制许可的离散事件试验。仅产生逻辑请求，不连接执行器。"""
import argparse
import csv
import json
import math
import sys
from dataclasses import dataclass, replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--repo", type=Path, default=HERE.parents[2])
parser.add_argument("--out", type=Path, default=HERE)
args = parser.parse_args()
sys.path[:0] = [str(args.repo / "工程/双比例试制/源程序"), str(args.repo / "工程/RevM/源程序")]
import design
import interlocks
import water_mission

TICK = 20
FRESH = 100
PHASES = ("CLAMP", "UNLOCK", "EXTRACT", "SHIFT", "INSERT", "LOCK", "RELEASE")
CHARGE_INPUTS = ("isolated_dock", "brake", "push_zero", "guarded", "bay_home", "car_lock",
                 "jaws_released", "axes_idle", "bags_stowed", "aligned", "dry", "no_metal",
                 "temperature_ok", "bms_ok", "no_leak", "link_ok", "local_stop_ok", "afloat")
COMMON = ("isolated_dock", "brake", "push_zero", "guarded", "bags_stowed", "aligned",
          "link_ok", "no_leak", "local_stop_ok", "afloat")


@dataclass(frozen=True)
class Variant:
    label: str
    stroke: float
    velocity: float
    clamp_time: int
    timeout_factor: float = 1.6

    def duration(self, phase):
        if phase in ("EXTRACT", "SHIFT", "INSERT"):
            return math.ceil(self.stroke / self.velocity * 1000 / TICK) * TICK
        return self.clamp_time


VARIANTS = (Variant("1:1", 1050, 100, 600), Variant("1:10", 105, 30, 240))


@dataclass(frozen=True)
class Frame:
    # Values explicitly set by the simulation fixtures below.
    permit: design.Permits
    transmitter_dead: bool
    jaw_closed: bool
    car_unlocked: bool
    extended: bool
    home: bool
    shift_start: bool
    shift_end: bool
    supported: bool
    stamp: int
    axial_stopped: bool = True
    lateral_stopped: bool = True
    two_bins_tracked: bool = True


def initial(now):
    return Frame(design.Permits(), True, False, False, False, True, True, False, True, now)


def intent(phase, sig):
    """Requirements held during a phase; end limits may in turn terminate that phase."""
    p = sig.permit
    ready = design.exchange_request(p, sig.transmitter_dead) and sig.supported and p.bms_ok and sig.two_bins_tracked
    if not ready or (sig.extended and sig.home) or (sig.shift_start and sig.shift_end):
        return False
    if (p.jaws_released and sig.jaw_closed) or (p.car_lock and sig.car_unlocked):
        return False
    if phase not in ("EXTRACT", "INSERT") and not sig.axial_stopped:
        return False
    if phase != "SHIFT" and not sig.lateral_stopped:
        return False
    if phase == "CLAMP":
        return sig.home and p.car_lock and sig.shift_start
    if phase == "UNLOCK":
        return sig.jaw_closed and sig.home and sig.shift_start
    if phase == "EXTRACT":
        return sig.jaw_closed and sig.car_unlocked and sig.shift_start
    if phase == "SHIFT":
        return sig.jaw_closed and sig.car_unlocked and sig.extended
    if phase == "INSERT":
        return sig.jaw_closed and sig.car_unlocked and sig.shift_end
    if phase == "LOCK":
        return sig.jaw_closed and sig.home and sig.shift_end
    if phase == "RELEASE":
        return p.car_lock and sig.home and sig.shift_end
    return False


def phase_done(phase, sig):
    return {"CLAMP": sig.jaw_closed, "UNLOCK": sig.car_unlocked, "EXTRACT": sig.extended,
            "SHIFT": sig.shift_end, "INSERT": sig.home, "LOCK": sig.permit.car_lock,
            "RELEASE": sig.permit.jaws_released}[phase]


def reached(phase, sig):
    p = sig.permit
    if phase == "CLAMP":
        return replace(sig, jaw_closed=True, permit=replace(p, jaws_released=False))
    if phase == "UNLOCK":
        return replace(sig, car_unlocked=True, permit=replace(p, car_lock=False))
    if phase == "EXTRACT":
        return replace(sig, home=False, extended=True, permit=replace(p, bay_home=False))
    if phase == "SHIFT":
        return replace(sig, shift_start=False, shift_end=True)
    if phase == "INSERT":
        return replace(sig, extended=False, home=True, permit=replace(p, bay_home=True))
    if phase == "LOCK":
        return replace(sig, car_unlocked=False, permit=replace(p, car_lock=True))
    if phase == "RELEASE":
        return replace(sig, jaw_closed=False, permit=replace(p, jaws_released=True))
    raise ValueError(phase)


class Station:
    def __init__(self, variant):
        self.variant = variant
        self.phase = "PARK"
        self.since = 0
        self.reason = ""

    def trip(self, reason):
        self.phase = "FAULT"
        self.reason = reason
        return "OFF"

    def sample(self, now, sig, request):
        # Manual maintenance returns a completed, secured plant to PARK; never drives an axis.
        if self.phase == "FAULT":
            if (request == "manual_reset" and 0 <= now - sig.stamp <= FRESH and
                    design.exchange_request(sig.permit, sig.transmitter_dead) and sig.home and
                    sig.permit.car_lock and sig.permit.jaws_released and sig.permit.axes_idle and
                    not sig.extended and not sig.car_unlocked and not sig.jaw_closed and
                    (sig.shift_end != sig.shift_start) and sig.supported and
                    sig.axial_stopped and sig.lateral_stopped):
                self.phase = "PARK"
            return "OFF"
        if not 0 <= now - sig.stamp <= FRESH:
            return self.trip("反馈时间戳无效")
        if self.phase == "PARK":
            if request == "exchange":
                if not (intent("CLAMP", sig) and sig.permit.jaws_released and sig.permit.axes_idle and
                        not sig.jaw_closed and not sig.car_unlocked):
                    return self.trip("交换起点未确认")
                self.phase = "CLAMP"
                self.since = now
            elif request == "charge":
                if not (design.charge_request(sig.permit) and sig.transmitter_dead and sig.home and
                        not sig.extended and not sig.car_unlocked and not sig.jaw_closed and
                        sig.supported and sig.axial_stopped and sig.lateral_stopped and (sig.shift_start != sig.shift_end)):
                    return self.trip("送电前条件失效")
                self.phase = "CHARGE"
            else:
                return "OFF"
        if self.phase == "CHARGE":
            if (request != "charge" or not design.charge_request(sig.permit) or
                    not sig.home or sig.extended or sig.car_unlocked or sig.jaw_closed or
                    not sig.supported or not sig.axial_stopped or not sig.lateral_stopped or sig.shift_start == sig.shift_end):
                return self.trip("充电许可撤销")
            return "TX"
        if request != "exchange" or not intent(self.phase, sig):
            return self.trip("动作期间许可撤销")
        limit = self.variant.duration(self.phase) * self.variant.timeout_factor + 200
        if now - self.since > limit:
            return self.trip("动作超时")
        if phase_done(self.phase, sig):
            if not sig.axial_stopped or not sig.lateral_stopped:
                return "OFF"
            following = PHASES.index(self.phase) + 1
            self.phase = PHASES[following] if following < len(PHASES) else "PARK"
            self.since = now
            return "OFF"
        return self.phase


def run_cycle(v, fault_phase="", fault=None, freeze=False):
    state = Station(v)
    sig = initial(0)
    trace = []
    active_phases = []
    for now in range(0, 120001, TICK):
        sig = replace(sig, stamp=now)
        phase = state.phase
        elapsed = now - state.since
        if phase in ("EXTRACT", "SHIFT", "INSERT") and elapsed > 0 and elapsed < v.duration(phase):
            sig = replace(sig, axial_stopped=phase == "SHIFT", lateral_stopped=phase != "SHIFT")
        if phase in PHASES and elapsed >= v.duration(phase) and not (phase == fault_phase and freeze):
            sig = reached(phase, replace(sig, axial_stopped=True, lateral_stopped=True))
        if phase == fault_phase and fault is not None and elapsed >= TICK:
            sig = fault(sig, now)
        result = state.sample(now, sig, "exchange")
        if not trace or trace[-1][1:] != (state.phase, result):
            trace.append((now, state.phase, result))
        if result in PHASES and (not active_phases or active_phases[-1] != result):
            active_phases.append(result)
        if state.phase == "FAULT":
            if state.sample(now + TICK, replace(sig, stamp=now+TICK), "exchange") != "OFF" or state.phase != "FAULT":
                raise AssertionError("故障后自动启动")
            return trace, state.reason, active_phases
        if state.phase == "PARK" and now > 0:
            return trace, "", active_phases
    raise AssertionError("回放未完成")


def set_permit(sig, field):
    return replace(sig, permit=replace(sig.permit, **{field: field == "afloat"}))


def waterland(request, dry, afloat, zero, health, data_age, command_age, fixed_motion):
    if not all(math.isfinite(t) and 0 <= t <= FRESH for t in (data_age, command_age)):
        return "HOLD"
    if dry == afloat or not health or not zero and fixed_motion != request:
        return "HOLD"
    if request == "LAND" and dry or request == "WATER" and afloat:
        return request
    return "HOLD"


def air_request(sig, request, paired_in_range, supported, dry_land, age):
    if (not math.isfinite(age) or not 0 <= age <= FRESH or not sig.bms_ok or
            not sig.regulated or not sig.link_ok or not sig.local_stop_ok):
        return "HOLD"
    if request == "inflate" and design.inflate_request(sig) and paired_in_range and not dry_land:
        return "INFLATE"
    if (request == "vent" and dry_land and not sig.afloat and supported and sig.push_zero and
            not sig.isolated_dock):
        return "VENT"
    return "HOLD"


def check(v):
    cases = []
    def verify(label, family, got, expected, evidence):
        if got != expected:
            raise AssertionError((v.label, label, got, expected))
        cases.append((v.label, family, label, str(got), str(expected), evidence))

    trace, reason, phases = run_cycle(v)
    verify("额定动作链", "换仓", tuple(phases), PHASES, f"完成于 {trace[-1][0]} ms，轴速为场景假设")
    conditions = {f: (lambda sig, now, key=f: set_permit(sig, key)) for f in COMMON}
    conditions.update({
        "充电回路仍有能量": lambda sig, now: replace(sig, transmitter_dead=False),
        "托辊支承丢失": lambda sig, now: replace(sig, supported=False),
        "两仓占用反馈异常": lambda sig, now: replace(sig, two_bins_tracked=False),
        "BMS禁止": lambda sig, now: set_permit(sig, "bms_ok"),
        "未来数据": lambda sig, now: replace(sig, stamp=now + TICK),
        "过期数据": lambda sig, now: replace(sig, stamp=now - FRESH - 1),
        "抽送两端限位同时有效": lambda sig, now: replace(sig, home=True, extended=True),
        "横移两端限位同时有效": lambda sig, now: replace(sig, shift_start=True, shift_end=True),
    })
    for phase in PHASES:
        for label, inject in conditions.items():
            faults, why, _ = run_cycle(v, phase, inject)
            verify(phase + "/" + label, "换仓", faults[-1][1:], ("FAULT", "OFF"), why)
        faults, why, _ = run_cycle(v, phase, freeze=True)
        verify(phase + "/反馈卡滞", "换仓", why, "动作超时", f"{faults[-1][0]} ms 时关闭全部动作请求")
    for phase, label, inject in (
        ("SHIFT", "抽仓端限位提前消失", lambda sig, now: replace(sig, extended=False)),
        ("INSERT", "夹爪松脱", lambda sig, now: replace(sig, jaw_closed=False)),
        ("EXTRACT", "车锁未保持退出", lambda sig, now: replace(sig, car_unlocked=False)),
        ("RELEASE", "车锁反馈掉线", lambda sig, now: replace(sig, permit=replace(sig.permit, car_lock=False))),
    ):
        faults, why, _ = run_cycle(v, phase, inject)
        verify(phase + "/" + label, "换仓", faults[-1][1:], ("FAULT", "OFF"), why)

    for phase, field in (("EXTRACT", "axial_stopped"), ("SHIFT", "lateral_stopped"), ("INSERT", "axial_stopped")):
        faults, why, _ = run_cycle(v, phase, lambda sig, now: replace(sig, **{field:False}))
        verify(phase + "/到位后无停稳反馈", "换仓", (why, faults[-1][2]), ("动作超时", "OFF"), "撤销轴驱动，等待停稳直至超时锁存")
    for field in CHARGE_INPUTS:
        s = Station(v)
        sig = initial(0)
        assert s.sample(0, sig, "charge") == "TX"
        assert s.sample(TICK, set_permit(replace(sig, stamp=TICK, transmitter_dead=False), field), "charge") == "OFF"
        result = s.sample(2*TICK, replace(sig, stamp=2*TICK), "charge")
        verify(field, "撤充", (s.phase, result), ("FAULT", "OFF"), "恢复单个输入不会自动重新送电")
    s = Station(v)
    assert s.sample(0, initial(0), "charge") == "TX"
    verify("送电期间切为换仓", "互斥", s.sample(TICK, initial(TICK), "exchange"), "OFF", "先撤充并锁存")
    s = Station(v)
    assert s.sample(0, initial(0), "charge") == "TX"
    verify("接收数据冻结超过窗口", "撤充", s.sample(FRESH+TICK, initial(0), "charge"), "OFF", "超出候选反馈寿命")
    assert s.sample(FRESH + 2*TICK, initial(FRESH + 2*TICK), "manual_reset") == "OFF" and s.phase == "PARK"
    verify("复位后再次明确申请", "复位", s.sample(FRESH+3*TICK, initial(FRESH+3*TICK), "charge"), "TX", "安全停驻初态")
    afloat = replace(design.Permits(), afloat=True, isolated_dock=False)
    for field in ("regulated", "low_speed", "paired_pressure_ok", "link_ok", "local_stop_ok", "bms_ok"):
        verify(field, "气囊", air_request(replace(afloat, **{field: False}), "inflate", True, False, False, 0),
               "HOLD", "两舷充气撤销，泄气阀关闭")
    verify("两侧压力差异常", "气囊", air_request(afloat, "inflate", False, False, False, 0), "HOLD", "保持气量")
    verify("压力样本陈旧", "气囊", air_request(afloat, "inflate", True, False, False, 101), "HOLD", "保持气量")
    verify("正常水面双侧充气", "气囊", air_request(afloat, "inflate", True, False, False, 0), "INFLATE", "允许限压泵")
    verify("水中请求泄气", "气囊", air_request(afloat, "vent", True, False, False, 0), "HOLD", "需停止、岸上支承")
    verify("岸上服务放气", "气囊", air_request(replace(afloat, afloat=False), "vent", True, True, True, 0),
           "VENT", "服务支承已落实")
    for mode in ("LAND", "WATER"):
        dry = mode == "LAND"
        scenarios = [
            ("模式可信且执行器归零", dry, not dry, True, True, 0, 0, mode),
            ("半浮状态不明确", False, False, True, True, 0, 0, "HOLD"),
            ("陆地和浮态同时有效", True, True, True, True, 0, 0, "HOLD"),
            ("切换前原驱动未归零", dry, not dry, False, True, 0, 0, "HOLD"),
            ("近障输入无效", dry, not dry, True, False, 0, 0, "HOLD"),
            ("数据在未来", dry, not dry, True, True, -1, 0, "HOLD"),
            ("指令无更新", dry, not dry, True, True, 0, FRESH + 1, "HOLD"),
            ("传感器数据为非数", dry, not dry, True, True, math.nan, 0, "HOLD"),
        ]
        for title, land, water, zero, good, age, cmd_age, expect in scenarios:
            got = waterland(mode, land, water, zero, good, age, cmd_age, "WATER" if dry else "LAND")
            verify(mode + "/" + title, "水陆感知", got, expect, "未知或陈旧输入撤销速度请求")
    return cases, trace


def baseline():
    parked = design.Permits()
    state = interlocks.State
    raw = interlocks.Inputs(**{name:True for name in interlocks.Inputs.__dataclass_fields__})
    sig = replace(raw, cycle_timeout=False, tip_limit=False, at_extension=True, bin_home=False)
    assert interlocks.advance(state.EXTRACT, sig) == state.TIP
    assert design.charge_request(parked) and design.exchange_request(parked, True)
    assert not design.charge_request(replace(parked, dry=False)) and design.charge_request(parked)
    assert design.inflate_request(replace(parked, afloat=True, isolated_dock=False, bms_ok=False))
    fix = water_mission.Fix(1, 1, 0, .9)
    assert water_mission.guide(fix, water_mission.Health(), (2, 1)) == (0.,0.,'HOLD')
    return [
        ["RevM 抽仓结束", "触发 TIP 翻转", "水平站进入 SHIFT 横移"],
        ["A0 既有独立许可", "同一输入下换仓和充电的准备条件都成立", "单一状态只接受一个意图"],
        ["A0 充电窗变湿后恢复", "干燥后立即返回静态许可", "撤充后保持锁存，现场复位后再请求"],
        ["A0 BMS 禁止时请求充气", "静态充气许可仍为真", "停止泵，维持常闭泄气阀"],
        ["RevM 0.9 s 陈旧定位", "原有软件已回 HOLD", "保留原有失效撤推逻辑"],
    ]


def main():
    args.out.mkdir(parents=True, exist_ok=True)
    summary = {"原版复算": baseline(), "周期_ms": TICK, "反馈寿命假设_ms": FRESH, "结果": {}}
    for variant in VARIANTS:
        cases, trace = check(variant)
        identifier = variant.label.replace(":", "-")
        for filename, headers, rows in (
            (f"{identifier}_注入逐项.csv", ["比例","功能","试验工况","实际逻辑值","预期逻辑值","回放说明"], cases),
            (f"{identifier}_水平换仓时序.csv", ["时刻_ms","状态","动作请求"], trace),
        ):
            with (args.out / filename).open("w", encoding="utf-8-sig", newline="") as fp:
                writer = csv.writer(fp)
                writer.writerow(headers)
                writer.writerows(rows)
        summary["结果"][variant.label] = {
            "逐项检查数":len(cases),
            "分类计数":{family:sum(row[1] == family for row in cases) for family in sorted({row[1] for row in cases})},
            "理想化单次交换_ms": trace[-1][0], "直线行程_mm": variant.stroke,
            "场景轴速_mm每秒": variant.velocity, "场景夹持时间_ms": variant.clamp_time,
            "卡滞超时判定": "对应步名义时长×1.6+200 ms，超出时于下一采样锁存",
        }
    (args.out / "联锁复核.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2)+"\n")
    print(json.dumps(summary, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
