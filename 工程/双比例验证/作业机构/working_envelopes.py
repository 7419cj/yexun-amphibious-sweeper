"""Static loads for actuator bench planning. All geometry SI, outputs are mechanical."""
from math import cos, radians, sin, sqrt, tau
from pathlib import Path
import csv

root = Path(__file__).resolve().parent
rows = []


def record(scale, function, case, input_parameters, name, value, unit):
    rows.append((scale, function, case, input_parameters, name, round(value, 7), unit))


for scale, k, brush_forces, loads, empty_drag, belt_speed in (
    ("F", 1., (5., 15., 30.), (.25, 1., 3.), 8., .26),
    ("M", .1, (.02, .06, .12), (.00025, .001, .003), .08, .08),
):
    for force in brush_forces:
        torque = .137132 * k * force
        p = f"接触切向力={force}N；刷尖半径={.137132*k:g}m；试验转速120rpm"
        record(scale, "主刷", "试验点", p, "轴扭矩", torque, "N·m")
        record(scale, "主刷", "试验点", p, "纯接触机械功率", torque*tau*2., "W")
    for mass in loads:
        # The belt carries the load; backing resistance is represented by an effective coefficient.
        force = mass * 9.81 * (sin(radians(38)) + .15 * cos(radians(38))) + empty_drag
        p = (f"载物={mass}kg；空转等效阻力={empty_drag}N；带速={belt_speed}m/s；"
             f"倾角38°；有效阻力系数0.15；鼓半径={.034*k:g}m")
        record(scale, "输送带", "试验点", p, "鼓轴扭矩", force*.034*k, "N·m")
        record(scale, "输送带", "试验点", p, "鼓轴机械功率", force*belt_speed, "W")
    for speed in (.32, .47):
        for cd_area in (.20, .60):
            # Use geometrically-scaled CdA and Froude-scaled speed for a sensitivity test only.
            relative = speed * sqrt(k)
            effective_area = cd_area * k**2
            drag = .5 * 1000 * effective_area * relative**2
            p = f"相对水速={relative:.5f}m/s；假设CdA={effective_area:g}m²；水密度1000kg/m³"
            record(scale, "推进", "稳态", p, "估计拖阻", drag, "N")
            record(scale, "推进", "双机均分", p + "；所需裕量1.30；护罩推力保留率0.70",
                   "单机裸桨等效需求", 1.30 * drag / (2*.70), "N")
    for nozzle, area in (("原喷缝按几何缩放", 66.90e-6 * k*k),):
        p = f"喷口面积={area*1e6:g}mm²；假设截面均速15m/s"
        record(scale, "吹吸", nozzle, p, "喷出口体积流量", area * 15 * 1000, "L/s")

with (root/"作业功率与推进预算.csv").open("w", newline="", encoding="utf-8-sig") as file:
    writer = csv.writer(file)
    writer.writerow(("比例", "机构", "工况性质", "输入（均待台架验证）", "量", "值", "单位"))
    writer.writerows(rows)
