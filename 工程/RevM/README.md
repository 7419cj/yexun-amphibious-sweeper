# 叶巡｜Rev M

[查看 M.2 外观设计、摄影模型与新版 A3 展板](外观展板迭代/README.md)

**水陆两栖落叶清扫机与自主岸站。** 陆上由隐藏滚刷提升整叶、侧吸口补拾碎叶；入水后改为尾堰迎叶、鳃式筛排水；回站由固定机构抽箱翻转，箱体复位后再许可无线充电。本版增加分舱储备浮材、可制造接口、动力配电布局、岸站围护及独立联锁回放。

[打开双页 A3 PDF](展板/叶巡_RevM_A3.pdf)　·　[第一页大图](展板/A3_1.jpg)　·　[第二页大图](展板/A3_2.jpg)　·　[13 张终图](终图)　·　[低采样预览](预览)

![叶巡设计展板](展板/A3_1.jpg)

新增零件程序中的尺寸与布置均为【选型】试制名义值，单位 mm；外观色值为数字样板。载荷、密度、车辆响应等模拟输入为【假设】；输出为【计算】；采购冻结及实物性能属【待试验】。原始参数按 F/G/L 来源保留。

## 原文件与校核

|内容|入口|
|---|---|
|Blender 4.3.2 可编辑整机与岸站|[总装 .blend](Yexun_M_Master.blend) · [参数建模与视图程序](源程序)|
|分件 CAD、试制图|[50 个新增接口/浮材组件的 STEP 总成](制造接口/RevM_interfaces.step) · [零件清单、DXF、电气框图及剖面](制造接口)|
|两页可编辑展板|[产品与工况 SVG](展板/01_岸水之间.svg) · [机电与感知 SVG](展板/02_机电与感知.svg)|
|采购、接线、试制配合|[机电接口工作簿](RevM_机电接口与试制.xlsx) · [电气框图](制造接口/电气框图.svg)|
|机电和计算证据|[试制设计与验证范围](工程验证/试制设计与验证范围.md) · [整架梁格有限元](工程验证/整架梁格有限元.json) · [支臂与浮态](工程验证/计算.json) · [单格进水](工程验证/扩展工况.json) · [名义装配间隙](工程验证/名义装配间隙.csv)|
|软件和运动|[安全许可状态机](源程序/interlocks.py) · [水面任务](源程序/water_mission.py) · [陆用规划与防堵回放](源程序/replay.py) · [现有台架固件](../RevG/firmware)|
|版本与依据|[变更记录](变更记录.md) · [原审计表](审计表.md) · [优化清单](优化清单.md) · [素材与技术资料](素材/许可与来源.md)|

**打开模型。** 默认是陆用总装。Blender 脚本工作区选择内嵌文本 `RevM_views.py`，把开头的默认视图 `hero` 改为下表代号，再运行。切回 hero 可还原展开位移。原装配坐标以米展示，CAD 及检验表以毫米记录。岸站的驻车、抽取、翻转沿用帧 1、36、82；完整机构时间轴保留原复位动作。

|代号|视图|
|---|---|
|hero / water / side / flank|秋季岸线、水面作业、侧面和肩部细节|
|exploded / frame / wheel / pdu|分层总装、车架、麦轮单元、敞盖配电系统|
|dock / lock / withdraw / tip|完整岸站以及驻车、抽箱、翻转三步|
|fov|产品与名义光学视场。实际水面降级见验证文件。|

## 复现

在本仓库的 `工程/RevM` 目录运行。打开已交付的总装或展板不需要安装 Python 依赖。建模复现读取同仓的 Rev L 源文件和 Rev F 浮舱定义；检验及陆用回放分别读取原版 F/L/G 文件。普通 Python 需 CadQuery 2.7、NumPy、SciPy、python-fcl、openpyxl、ezdxf、OpenCV、Pillow 与 PyMuPDF；另用 Blender 4.3.2、Inkscape、Noto Sans/Serif CJK 字体。渲染后处理用 Intel Open Image Denoise 2.3.3，令 `OIDN_DENOISE` 指向本机可执行文件即可。所有生成路径均在 M 内。

```sh
python 源程序/interfaces.py
blender -b ../RevL/Yexun_L_Master.blend --python-exit-code 1 -P 源程序/build.py
blender -b Yexun_M_Master.blend --python-exit-code 1 -P 源程序/clearance.py
python 源程序/clearance.py
python 源程序/interface_checks.py
blender -b Yexun_M_Master.blend --python-exit-code 1 -P 源程序/inspect_master.py
```

其余计算与渲染按下列顺序运行。

```sh
python 源程序/calculations.py
python 源程序/scenarios.py
python 源程序/frame_grillage.py
python 源程序/interlocks.py
python 源程序/replay.py
python 源程序/water_mission.py
python 源程序/flat_patterns.py
python 源程序/sections.py
python 源程序/drawings.py
python 源程序/hardware_book.py
shots="hero water exploded pdu frame wheel dock lock withdraw tip fov side flank"
blender -b Yexun_M_Master.blend --python-exit-code 1 -P 源程序/render.py -- preview $shots
blender -b Yexun_M_Master.blend --python-exit-code 1 -P 源程序/render.py -- final $shots
python 源程序/finish_photos.py 预览 终图
python 源程序/boards.py
```

## 使用边界

本版交付用于原理验证、技术评审和样件准备。单格进水、吊耳工况及湿坡分别有单独的放行条件。当前未完成样机整机称重、动密封验证、湿坡制动、满箱失电保持或量产认证。电控仿真使用等效输入，不能直接给实车电机上电。Linux 端实际使用 Cycles CPU；脚本保留 macOS Metal 设备检测。旧版在 [rev-l](https://github.com/7419cj/yexun-amphibious-sweeper/tree/rev-l)。
