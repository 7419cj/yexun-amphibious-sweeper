# 500元单车的 USB 烧录与首机调试

适用板为经典 ESP32-WROOM-32、4 MB Flash、CP2102 USB 串口。电脑需 Python 3.9 或以上，一个 USB 数据线。程序绑定同级目录上方的 `sweep_policy.py`；请保留交付目录结构。整机电源先关，取下 2S 电池，拨钮放中位。程序跑在矩形标记试验区，起点和目标由操作者量取。1∶1 使用自己的控制系统。

## 第一次接线和烧录

1. 按[电气图册](../../成本/电气图册_供电与信号.pdf)接线。防水舱盖先留开供干台调试，轮、刷和两水推动力端先断开。传感器和逻辑的上拉只接 3.3 V，三块 ToF 的 XSHUT 各接一根线。若只有 USB 供电，确认传感器逻辑电源实际有电。
2. Windows 双击同目录的 **一键烧录.cmd**。macOS 或 Linux 在该目录运行 `sh 一键烧录.sh`。脚本首次从官方地址下载 MicroPython，在用户目录安装固定版 esptool 和 mpremote，自动选择唯一的 CP2102。遇多个端口时运行 `python install.py install --port COM4`，Linux 端口形如 `/dev/ttyUSB0`。若串口拒绝访问，关闭其他串口监视器并检查操作系统的串口设备权限；若卡在连接，按住开发板 BOOT、点按 EN、开始写入后松 BOOT。驱动可从[Silicon Labs](https://www.silabs.com/developers/usb-to-uart-bridge-vcp-drivers)获取。
3. 成功时先看到 `Device file hashes OK; BENCH_LOCK`，随后是设备和四帧读数。将三块白色靶板分别放在前、左、右，离光窗约 0.2–0.5 m，依次移动，确认对应读数随动。总线十进制地址应包括 **13、48、49、50、64**。外设缺失会结束自检并保持停机，按接线图修复后运行 `python install.py selftest`。所用固件固定为 [ESP32_GENERIC v1.25.0 官方发布页](https://micropython.org/download/ESP32_GENERIC/)。
4. 已装同版 MicroPython 的车只需 `python install.py update`，会重新锁止并上传本项目六个文件。需要离线指定已取得的官方镜像时可用 `python install.py install --firmware ESP32_GENERIC-20250415-v1.25.0.bin`，脚本核对镜像 SHA-256。首次创建主机 Python 环境仍需相应安装包或本地 pip 缓存。已有其他工程的板应先备份，烧录会写启动固件并覆盖同名车端文件。工具无全片擦除步骤。

## 首机记录和点动

运行 `python install.py selftest --samples 120`，约输出十秒原始值。把 `commissioning.template.json` 复制成 `my-site.json`，按[实物工作簿](../../验证/500元模型_多地表与水面实测记录.xlsx)给当次车、介质和场地一个记录号，填入 `record`。每项启用值需要在这台车上测得。

|标定项|实物动作及填写方式|
|---|---|
|三位开关与漏水|按陆、中、水顺序记录 GPIO34 多次 `mode_adc`，填互不重叠的三组原码窗口。GPIO39 上拉 10 kΩ、末端 15 kΩ，干舱理论 1.98 V。分别取得短接、拟作业的水、干燥、断线原码。把短接与试水两者中较高的湿态值、典型干值、断线低界填 `leak_adc`。两端离干值各至少 120 个原码。停机界位由两邻值的中点计算。低导电水若无法分辨，须恢复可分辨的探头再填。|
|触边、刷轴与电流|左右触边依次按下或拔线应分别从 0 变 1。手转刷轴一圈验证 `pulses` 加一。确认 R100 并测分流阻值填 `shunt_ohm`；正向刷支路电流 A = `shunt_raw × 0.00001 / shunt_ohm`。对照串联表。按独立限流台架的刷负载记录填 `jam_limit_a` 与 `brush_pwm`。INA219 位于刷支路，测总车与轮、水推动力需外接表。|
|罗盘|按最终安装方向水平转车一圈，分别取 X、Y 极值，中点填 `compass_offset`。用平均半幅除以各轴半幅填 `compass_scale`。记录校正后 XY 模长的正常区间填 `field_norm`，在试验区 +X 对齐为 0、向 +Y 左转为正，用实测填 `yaw_sign` 与 `yaw_zero_deg`。给电机加负载复查；姿态倾斜、强磁干扰会破坏这项平面标定。|
|驱动与场地|量两驱动力作用线间距填 `track_m`，逐侧确认正转方向填 `polarity`（+1 或 −1）。量启动占空、选定上限处的实际直行速度，填 `pwm_start`、`pwm_cap`、`speed_at_cap_m_s`。以同一介质、同一供电和负载测量；水面还须检查正反推对称性和转向响应。米制矩形边长、发车位置、目标坐标分别填 `size_m`、`launch_m`、`goals_m`，照现场标志核实车身轴向。|

**每种介质分别测转心和三束方向。** 从上方向下拍摄缓慢左转与右转，用车体上两个已知标记的圆弧拟合转心，陆面和实际水载荷分别做。以实测转心为原点，X 向前、Y 向左，把三光心的米制二维坐标按前、左、右填 `beam_xy_m`；用不同距离的平面靶标确定三束方位角，按同一顺序填 `beam_yaw_deg`。当前策略的名义值为 (0.055, 0)、(0, 0.045)、(0, −0.045) m 和 0°、90°、−90°。任一坐标偏离超过 3 mm 或方位偏离超过 0.5°，该介质的自主运行会在 `arm` 时被阻止。这是以最大 1.45 m 距离下几何误差约 17 mm 为依据的初设门槛，仍须用真实靶墙验证定位误差；浮态漂移使转心不稳定时，保持台架状态。光心离地约 118 mm，长距离的斜向地面回波、低矮目标及水面反射需分别测。可用 `python install.py check --config my-site.json` 先在电脑检查字段。

需要标定电机时，使用已隔离电脑 USB 5 V 回灌的台架供电与实体断电开关，先限流，轮轴架空，滚刷加罩；水推应浸入有防护的试水台，选对机械拨钮。这一步单独请求一次短脉冲，之后自动停。已填写开关窗口、漏水原码、刷分流、刷电流切断值、介质及台架记录号后，可运行 `python install.py jog --config my-site.json --channel left --power 0.15 --duration-ms 200`。通道还可选 `right`、`brush`。点动限定 50–700 ms、绝对占空比 0.03–0.65，刷只允许陆用正转。连续堵转电流与温升需独立限流试验。供电开关可切断动力，刷支路 INA 无法测水推或轮驱堵转。

## 换头需不需要接电脑

|情形|操作|
|---|---|
|同一头在原场地拆下再装|原参数仍在板内。断电、复装、检查快接和方向、回到标记起点，上电中位一秒再选对应档，无需 USB。|
|已分别标定的陆头和水头互换|首次分别用 USB 执行 `python install.py arm --config land.json` 与 `python install.py arm --config water.json`。两套各自携带头、介质、地图和路线数据，共用本车拨钮原码标定。看到 `Verified medium slots ['land', 'water']`（顺序可互换）即可。以后断电换头，置于相应介质与起点，上电中位一秒后选择陆或水，无需 USB 或重新烧录。|
|更换不同规格的头、改变驱动参数或试验区|更新该介质 JSON，在中位用 USB 执行一次 `arm` 并通过实板预检。每种介质保存一套，新数据更新相应槽位。首次模拟参数未做实测时保持台架锁止。|
|主动锁车、重新安装程序|USB `disarm` 或 `update` 会清除已用槽位，之后从电脑保存的标定 JSON 重新 `arm`。点动进入台架模式，完成后重新 `arm`。|

## 启用和停止

将已测数据与图纸、现场位置核对，填 `commissioned=true`。拨钮置中、在三向可见靶板处运行 `python install.py arm --config my-site.json`。它会测实际传感器、在板上复算各段路线并检查内存和耗时。失败时仍保持台架锁止。预检成功后断电，移除 USB，放回标记起点和已选介质，复核靶墙与坐标一致。上电拨钮居中至少一秒，再拨至文件登记的陆或水。硬件第一刀只选通对应动力桥，第二刀给软件读取。切换介质前切断动力，按上表在对应的试验区起点重新上电。

碰撞、断线、漏水、模式变化及程序异常会停机。排除原因后，在起点断电重启并重新经过中位。长时间失联由 ESP32 内部 2 s 看门狗复位，复位期间驱动靠硬件下拉；短时暂停仍有实际制动距离，需上车量取。重新接 USB 后 `python install.py disarm` 会持久恢复台架模式。电池取出后使用对应的 2S 充电器，车端无充电器、浸水检测器或急停触点反馈。

## 已核对的边界

六个板端文件均经 v1.25.0 的 mpy-cross 编译。另从 v1.25.0 发布包构建 Unix MicroPython，实跑母策略得到 DRIVE，再注入漏水，连续两拍均为 INTERLOCK。可在本目录以 `MICROPYPATH=.:.. micropython check_hardware.py` 复算这段解释器兼容性检查。运行 `python check_hardware.py` 可用内存引脚和 I²C 寄存器重放启动、左右驱动、罗盘、测距状态、霍尔、漏水、停机和切换。测试机检测到 0 个 USB 串口；首机刷写、端到端外设电气、制动距离、电流和防水仍须在自己的车上填写工作簿。板端 USB 自检打印原始数据，方便把问题定位到具体引脚和器件。

VL53L0X 驱动原样保存在 vendor，沿用上游 MIT 许可证，初始化按三根 XSHUT 逐片改址。QMC 与 INA219 的寄存器读写和本机诊断由本项目实现。[VL53L0X 固定源码](https://github.com/kapetan/MicroPython_VL53L0X/tree/1cb1518e44f92c4b4b7942239018b1a8f304063c) · [ST 测距状态映射](https://github.com/adafruit/Adafruit_VL53L0X/blob/99a130ca7c7ee930fa428244dbe16d84703e4756/src/core/src/vl53l0x_api_core.cpp) · [QMC 寄存器用法](https://github.com/dthain/QMC5883L/blob/a014ab62bb591759af0c6047cff32137872f4469/QMC5883L.cpp) · [TI INA219 数据手册](https://www.ti.com/lit/ds/symlink/ina219.pdf) · [ESP32 写入偏移定义](https://github.com/micropython/micropython/blob/v1.25.0/ports/esp32/boards/ESP32_GENERIC/board.json)

固定镜像为 1,702,240 字节，SHA-256 为 `1eb1a88473e32aa6a4d45dc1b5b6ad40bc1f06128e7aa8548e438cfa4633da1b`。本次从官方发布页核对了文件名，当前环境下载官方二进制受限。两份独立存档的完整指纹相同，解析镜像确认为 4 MB ESP32 并含 v1.25.0 与 Generic ESP32 字样。安装器只从前述官方 HTTPS 地址获取文件，离线文件也须匹配指纹。[独立存档之一](https://github.com/SumetSae-yi/Sign_Language_Detection/blob/c6a206a57d2e662b498026bf92e16c63e097b1ea/ESP32_GENERIC-20250415-v1.25.0.bin) · [另一存档](https://github.com/hazellenuts/Waste_Management_using_CNN_IVIES_SIC6/blob/f5f89a44bde5d739f5f1c12b7ee7ae1dc2a0403c/waste_management_using_cnn/scripts/ESP32_GENERIC-20250415-v1.25.0.bin)

装车坐标以车头朝 −X 为准。人站在车后朝车头看，左侧光窗在 −Y，右侧在 +Y。自检时用白卡依次遮住前、物理左、物理右，串口三个数应按这个顺序分别变短；反了就更正 XSHUT 与支路标签。前桥与轮轴最近已同时向前调整，以感知支架终版图为准。
