"""Nominal modular-prototype dimensions in millimetres, in the RevM vehicle datum."""

from dataclasses import dataclass, replace
from itertools import product
from math import pi


@dataclass(frozen=True)
class Design:
    label: str
    scale: float
    nominal: tuple
    waterline: float
    shell_gap: float
    seam_margin: float
    print_box: tuple
    battery: tuple
    air_box: tuple
    airbag: tuple
    charge_face: tuple
    charge_gap: float
    charge_travel: tuple
    station_throat: float

    def inherited(self, *dimensions):
        return tuple(round(self.scale * n, 3) for n in dimensions)


FULL = Design(
    "1:1", 1, (2226, 2286, 1351), 621.58, 2, 12, (590, 590, 590),
    ((-433, -224, 122), (63, 224, 264)),
    ((-460, 1147, 740), (620, 1267, 825)),
    ((-330, 1192, 480), (450, 1432, 720)),
    (983, -590, 757), 19.5, (3, 8, 8, 3), 1530,
)
MODEL = Design(
    "1:10", 0.1, (222.6, 228.6, 135.1), 62.158, 0.6, 1.2, (210, 210, 210),
    ((-44, -22.5, 12), (6, 22.5, 28)),
    ((-46, 114.7, 74), (62, 126.7, 82.5)),
    ((-33, 119.2, 48), (45, 143.2, 72)),
    (98.3, -59, 75.7), 3.0, (0.8, 2, 2, 4), 153,
)
DESIGNS = (FULL, MODEL)

# Vectors are nominal containment / wiring envelopes. Component attachment points use the same datum.
PRIMARY = {
    "mechanical": {
        "roll": (-700, 0, 138),
        "wheel_centres_x": (-282, 664),
        "wheel_track": 1090,
        "float_dividers": (-390, 310),
        "warehouse": ((258, -396, 305), (918, 396, 822)),
        "warehouse_travel": (1050, 1050),
    },
    "electrical": {
        "power_shell": ((-188, 387, 630), (136, 539, 756)),
        "battery_loom": [(-146, 216, 190), (-146, 270, 190),
                         (-146, 287, 210), (-146, 287, 408),
                         (-146, 432, 515), (-146, 470, 633)],
        "power_trunk": [(-146, 470, 655), (15, 475, 655),
                        (205, 472, 661), (536, 472, 678)],
        "control_trunk": [(-270, -554, 660), (240, -554, 660),
                          (610, -554, 680), (818, -554, 700)],
        "charge_rx": [(960, -590, 757), (920, -590, 810),
                      (780, -574, 827), (690, -535, 827)],
    },
}

MODULES = (
    ("M01", "分块打印外罩", "背衬条、偏置孔防反装", "向外拆；依面板编号更换"),
    ("M02", "承载车架与独立浮舱", "主梁定位面、浮舱独立支承", "支撑车架后分离舱体"),
    ("M03", "四轮驱动盒", "止口定位、轮驱和编码器插头", "轮组外侧抽换；驱动端独立"),
    ("M04", "刷组与低筋带", "侧刷、主刷、输送三子模块", "断能后按各子模块方向拆出"),
    ("M05", "裸土吹吸头", "快拆法兰、风路及锁止确认", "下托后竖向退出"),
    ("M06", "浮堰、筛仓与双推进", "筛片可拆；双推进带护网", "筛仓向车尾；推进盒分舷"),
    ("M07", "电池密封托盘", "框架承载、带键电源与 BMS", "下方接托盘，隔离后下降"),
    ("M08", "配电与控制", "端口分区、PDU 与安全控制独立", "开盖读回；断能后换内托盘"),
    ("M09", "双舷气囊盒", "承载座、独立电路和气路", "先放气并机械收折，再外拆单盒"),
    ("M10", "岸站感应充电", "车端固定盒、站端浮动盒", "在岸站断电后独立换盒"),
    ("M11", "岸站双工位换仓", "牵引销、车锁、等高导轨", "两轴分开；挡止和回读保留"),
    ("M12", "感知与线束段", "成组固定、插头带键和标号", "顶座、探头、线束段分别替换"),
)

GITHUB = (
    ("第一批", "AprilTag 3", "岸站目标位姿。RevG 已用 Tag ID 7 作停车请求，两种比例可沿用标签语义并分别标定。", "https://github.com/AprilRobotics/apriltag"),
    ("第一批", "ros2_controllers / mecanum", "用速度超时、四轮转速与里程计接口对照 RevL 四轮运动学，模型机可在 MCU 上实现相同接口。", "https://github.com/ros-controls/ros2_controllers/tree/master/mecanum_drive_controller"),
    ("第二批", "Fields2Cover", "对照 RevG 条带覆盖、凹区和障碍处理。两个比例分别以实际扫幅和边界余量生成轨迹。", "https://github.com/Fields2Cover/Fields2Cover"),
    ("第二批", "Nav2 Docking", "借用预对位、末端位姿修正、超时和重试；本机的夹持、换仓、送电许可走独立程序。", "https://github.com/ros-navigation/navigation2/tree/main/nav2_docking"),
    ("第二批", "Virtual RobotX", "给双推进、风浪扰动和尾向收叶航迹补仿真；使用叶巡自己测得的推力、阻力与水线。", "https://github.com/osrf/vrx"),
    ("工程参考", "OpenMower", "参考低成本室外机器人软硬件拆分、地图和回站方式。公开总入口的文档许可含非商业条件。", "https://github.com/ClemensElflein/OpenMower"),
    ("工程参考", "Cross-Domain-Aware", "参考把坡度与感知不确定度放入水陆切换判断；试制仍以已知坡道及实测信号为准。", "https://github.com/qingyunbanjiu/Cross-Domain-Aware-Amphibious-Navigation"),
)


@dataclass(frozen=True)
class Permits:
    isolated_dock: bool = True
    brake: bool = True
    push_zero: bool = True
    guarded: bool = True
    bay_home: bool = True
    car_lock: bool = True
    jaws_released: bool = True
    axes_idle: bool = True
    bags_stowed: bool = True
    aligned: bool = True
    dry: bool = True
    no_metal: bool = True
    temperature_ok: bool = True
    bms_ok: bool = True
    no_leak: bool = True
    link_ok: bool = True
    local_stop_ok: bool = True
    afloat: bool = False
    low_speed: bool = True
    paired_pressure_ok: bool = True
    regulated: bool = True


def charge_request(p):
    """Design review truth model. No actuator, electrical, or device I/O."""
    return all((p.isolated_dock, p.brake, p.push_zero, p.guarded, p.bay_home,
                p.car_lock, p.jaws_released, p.axes_idle, p.bags_stowed, p.aligned,
                p.dry, p.no_metal, p.temperature_ok, p.bms_ok, p.no_leak,
                p.link_ok, p.local_stop_ok)) and not p.afloat


def exchange_request(p, transmitter_dead):
    return all((p.isolated_dock, p.brake, p.push_zero, p.guarded, p.bags_stowed,
                p.aligned, p.link_ok, p.no_leak, p.local_stop_ok, transmitter_dead)) and not p.afloat


def inflate_request(p):
    return all((p.afloat, p.low_speed, p.paired_pressure_ok, p.regulated,
                p.link_ok, p.local_stop_ok)) and not p.isolated_dock


def audit(design):
    lo, hi = design.airbag
    box_lo, box_hi = design.air_box
    volumes = pi / 6
    for i in range(3):
        volumes *= hi[i] - lo[i]
    h = min(2, max(0, 2 * (design.waterline - lo[2]) / (hi[2] - lo[2])))
    stowed_gap = design.station_throat - box_hi[1]
    bag_gap = lo[1] - design.nominal[1] / 2
    # Axial hard-stop range. Pitch/yaw must pass the live coil-coupling and FOD tests.
    ax = design.charge_travel[0]
    assert stowed_gap > 0 and bag_gap > 0
    assert box_lo[2] > hi[2]
    assert 0 < design.charge_gap - ax
    assert round(design.inherited(1050)[0] - design.inherited(792)[0], 4) == design.inherited(258)[0]

    charge_fields = tuple(Permits.__dataclass_fields__)[:17]
    parked = Permits()
    assert charge_request(parked) and not charge_request(replace(parked, afloat=True))
    revoked = [name for name in charge_fields if not charge_request(replace(parked, **{name: False}))]
    assert revoked == list(charge_fields)
    assert exchange_request(parked, True) and not exchange_request(parked, False)
    assert not exchange_request(replace(parked, guarded=False), True)
    afloat = replace(parked, isolated_dock=False, afloat=True)
    assert inflate_request(afloat) and not inflate_request(parked)
    air_faults = ("paired_pressure_ok", "regulated", "link_ok", "local_stop_ok", "low_speed")
    assert all(not inflate_request(replace(afloat, **{name: False})) for name in air_faults)

    return {
        "比例": design.label,
        "车身基准外廓_名义_mm": design.nominal,
        "气囊盒收拢宽_mm": 2 * box_hi[1],
        "气囊展开静态最大宽_mm": 2 * hi[1],
        "收拢时对站口最窄对称名义单边余量_mm": round(stowed_gap, 3),
        "展开时气囊至原车身名义边界_mm": round(bag_gap, 3),
        "充电窗口轴向止挡距_不计偏角_mm": [round(design.charge_gap - ax, 3), round(design.charge_gap + ax, 3)],
        "气囊每舷椭球总容积估计_L": round(volumes / 1e6, 4),
        "基准水线下两舷固定姿态等效排水估计_L": round(2 * volumes * (3 * h ** 2 - h ** 3) / 4 / 1e6, 4),
        "换仓横移终位平面矩形余量_mm": design.inherited(258)[0],
        "数字联锁_撤销充电条件": revoked + ["afloat"],
        "数字联锁_撤销充气条件": list(air_faults),
        "数字联锁_带电换仓闭锁": True,
    }
