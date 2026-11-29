# 叶巡｜展板的研究依据与验证范围

[图 1 · 水陆作业与外观](A3_1.jpg)　[图 2 · 机电与岸站](A3_2.jpg)　[双页 A3 打印版](Yexun_A3_Research.pdf)　[研究依据 · 三页 PDF](研究依据.pdf)

本次校订沿用 M.2 总装、渲染和既有数值。海报上的【选型】是项目采用的设计值，【计算】对应几何或数值模型，【待试验】指尚缺实测。论文用于解释机理或选择试验方法。标准按下列版次查阅公开范围说明，本次工作未做全文逐条符合性审查。

## 从海报数字追到项目记录

|图中位置|数值及来源|解释边界|
|---|---|---|
|图 1 · 陆地进料|【选型】导流板喉口 18–42 mm；18、30、42 mm 三个位置对应销距 108、96、84 mm。推杆名义行程 30 mm，其中使用 24 mm。[机构记录](../../工程验证/试制设计与验证范围.md)|量的是进料通道净间隙。P01、P02 研究道路盘刷接地参数，可以借鉴分组试验；本机的防堵效果仍须台架验证。|
|图 1 · 水面收集|【选型】尾堰进料、侧底筛缝净宽 5 mm。[机构记录](../../工程验证/试制设计与验证范围.md)|P03、P04 提供鱼鳃分流的生物学依据。柔软叶片可折叠穿缝或糊堵筛面；通过率、排水量、堵塞时间都需本机数据。|
|图 1 · 静水浮态|【计算】完整舱、淡水、正常湿载总质量 520 kg，重心高假设 680 mm、零纵倾；浮舱吃水 409.58 mm，低侧舱顶干舷 188.4 mm。[静水计算](../../工程验证/计算.json) · [耦合与受损工况](../../工程验证/扩展工况.json)|干舷测至模型的舱顶参考位置。575 kg 为上限对照，右后格破损时采样舱顶余量为 −33.3 mm。实船最低非水密开口、风浪及湿载偏移须单独测量。参照 S01。|
|图 2 · 轮端与电气|【选型】310 mm 为麦克纳姆轮总成外径；每轮独立驱动，滚子被动转动。48 V 为母线等级。[机电接口表](../../../RevL/叶巡L_机电接口与硬件表.xlsx) · [供电回路](../../制造接口/电气框图.svg)|光学及电气图示为名义布置。外壳防护按装配状态评估；冷板热稳态、轮端浸没密封、硬线撤能需分别试验。参照 S02–S04。|
|图 2 · 感知与航迹|【计算】前视相机和十向测头共 11 条中心线、44 条角点线。4 条前下角点线击中车体。[M.2 射线记录](../检查/视场与复位.json) · [水面回放](../../工程验证/水面航迹.json)|射线计数不能换算为真实视场遮挡比例或识别准确率。水面模式停用陆用路面掩膜及下视落差许可；独立近障信号失效，停止收集并受控撤销推力。P05–P08。|
|图 2 · 岸站|【计算】驻车端位线圈面隙 19.50 mm。【选型】抽箱行程 1 050 mm、翻转角 120°。[几何测对](../../工程验证/名义装配间隙.csv) · [联锁回放](../../工程验证/联锁回放.json)|面隙是两线圈参考面间的几何距离。额定功率、允许横向偏心、满箱保持力矩及开门断能时间待测。P09、P10 和 S05 用于制定分阶段试验。|

## 样机应如何取数

以下为【待试验】方案。所有比例同时给出原始分子、分母、独立重复次数和离散程度；保留失败、人工干预及无法回收的样本。

|任务|控制变量与比较组|应报告的指标|
|---|---|---|
|陆地集叶与清堵|同批叶料按干叶、湿叶、湿叶团分组，记录含水率、投料量、地面、车速与刷速。在既有三档喉口下，对照固定喉口和自动调隙。|收净率取箱内回收叶片干质量除以投放叶片干质量；同时称量地面残留及机构挂料，核对质量平衡。报告堵转次数、每次恢复时间、人工解堵次数及电流峰值。|
|筛箱留叶与通水|分别投放完整叶、折叠叶和碎叶。在相同来流和投料下比较洁净筛与逐步糊堵筛，记录堰前水位和筛内外水位。|以进入筛箱的叶料为分母，分别称量截留、穿筛和挂料的干质量；排水流量取出水体积除以采样时长。给出流量随投料累积量的曲线与叶料质量平衡。|
|浮稳与载荷|称量空机、湿料和余水；在系留静水工况测四角吃水、最低开口至水面距离及横纵倾。记录实测水密度与重心估计。|把各测点实测与模型同一基准对齐，给出偏差。完整舱、湿载偏移及单格进水分别记录；受损工况仅在受控回收条件下开展。|
|识别与覆盖|陆地按黄橙红叶、同色杂物、阴影分组；水面按镜面倒影、逆光、低纹理、湿窗分组。按场地与采集时段划开训练和测试数据。|报告逐类查准率和召回率、危险区漏检、错误停车、最小停车距离。覆盖率取作业带并集与可达目标区交集面积除以可达目标区面积，另记回收叶料；二者分开统计。|
|靠站、卸料与充电|分别覆盖初始位置偏差、湿滑导轨、箱载偏置、门开、锁钩反馈丢失、断电以及线圈偏心。记录驻车、锁紧、抽出、翻转、回平、充电的时间序列。|按阶段报告成功次数与尝试次数；测线圈面隙与偏心、负载功率和温升、断能时间及失电保持位移。同步核对实体围护与机架受力。|

## 来源与适用范围

论文 P01–P10 按海报所述功能归类。标准 S01–S05 按发布机构页面核对版次与范围。各条附有原始文献或标准目录入口。

**[P01]** Libardo V. Vanegas Useche, Magd M. Abdel Wahab, Graham A. Parker. Effectiveness of gutter brushes in removing street sweeping waste. *Waste Management*, 2010, 30, 174-184. 在台架上改变盘刷工况，比较湿薄杂物等不同物料的清除表现。可借用物料分组与受控比较方法；本机滚刷与导流板几何不同。 [原文 DOI](https://doi.org/10.1016/j.wasman.2009.09.036)

**[P02]** Magd M. Abdel-Wahab, Chong Wang, Libardo V. Vanegas-Useche et al.. Experimental determination of optimum gutter brush parameters and road sweeping criteria for different types of waste. *Waste Management*, 2011, 31, 1109-1120. 比较刷速、刷毛压入量、路面和物料对清扫的影响。叶巡应分别记录刷毛接地状态与进料喉口，避免把两个长度混成同一变量。 [原文 DOI](https://doi.org/10.1016/j.wasman.2010.12.014)

**[P03]** S. Laurie Sanderson, Angela Y. Cheer, Jennifer S. Goodrich et al.. Crossflow filtration in suspension-feeding fishes. *Nature*, 2001, 412, 439-441. 以流场计算和活体内窥观察研究鱼类鳃耙的横流分离。叶巡尾堰加筛箱借鉴其固液分流思路，实际沿筛流速和穿筛流量仍需测量。 [原文 DOI](https://doi.org/10.1038/35086574)

**[P04]** S. Laurie Sanderson, Erin Roberts, Jillian Lineburg et al.. Fish mouths as engineering structures for vortical cross-step filtration. *Nature Communications*, 2016, 7, 11092. 台阶、横流与多孔表面组合可形成持续涡流。叶巡尚无对应流场证据；用该研究界定“仿鳃”一词可以支持到哪一步。 [原文 DOI](https://doi.org/10.1038/ncomms11092)

**[P05]** Jiannan Zhu, Yixin Yang, Yuwei Cheng. SMURF: A Fully Autonomous Water Surface Cleaning Robot with A Novel Coverage Path Planning Method. *Journal of Marine Science and Engineering*, 2022, 10, 1620. 将浮面垃圾收集与覆盖航线规划合并研究。可比较作业路线和漏扫区域，需分别报告航迹覆盖及实际捕获的物料。 [原文 DOI](https://doi.org/10.3390/jmse10111620)

**[P06]** Howie Choset. Coverage of Known Spaces: The Boustrophedon Cellular Decomposition. *Autonomous Robots*, 2000, 9, 247–253. 在已知自由空间中，通过分解单元并往返扫掠完成几何覆盖。叶巡可借用覆盖率定义；自己的控制器与转弯半径应独立评估。 [原文 DOI](https://doi.org/10.1023/A:1008958800904)

**[P07]** Borja Bovcon, Rok Mandeljc, Janez Perš et al.. Stereo obstacle detection for unmanned surface vehicles by IMU-assisted semantic segmentation. *Robotics and Autonomous Systems*, 2018, 104, 1–13. 用双目验证、语义分割和惯性姿态处理水上障碍。反光、波动和低纹理会限制双目；其研究为水面降级设计提供依据。 [原文 DOI](https://doi.org/10.1016/j.robot.2018.02.017)

**[P08]** Borja Bovcon, Jon Muhovic, Dusko Vranac et al.. MODS—A USV-Oriented Object Detection and Obstacle Segmentation Benchmark. *IEEE Transactions on Intelligent Transportation Systems*, 2022, 23, 13403-13418. 给出面向无人水面船的障碍检测与分割基准。叶巡可分别标注水线、危险区障碍与误报；落叶识别需另建真值集。 [原文 DOI](https://doi.org/10.1109/TITS.2021.3124192)

**[P09]** Dian Kong, Shaolong Yang, Lichun Yang et al.. Design of unmanned surface vehicle docking system based on multi-source observation. *Chinese Journal of Ship Research*, 2024, 19, 214–222. 研究多源观测下无人艇的进站导引并作试验。可借用对进站与末端对位分段评价的方法；两项目站体和锁紧方式不同。 [原文 DOI](https://doi.org/10.19693/j.issn.1673-3185.03407)

**[P10]** Nailong Wu, Tianming Gao, Meng Wang et al.. Experimental study on autonomous docking and hook-locking control for unmanned surface vehicle platforms. *Proceedings of the Institution of Mechanical Engineers, Part I: Journal of Systems and Control Engineering*, 2024, 238, 448-464. 研究自主靠泊与挂钩锁紧，强调连接状态反馈。叶巡应分别记录驻车到位、箱钩确认和动作许可，独立验证失电保持。 [原文 DOI](https://doi.org/10.1177/09596518231198186)

**[S01] ISO 12217-3:2022**. Small craft — Stability and buoyancy assessment and categorization — Part 3: Boats of hull length less than 6 m. 参考完整短艇静稳性、浮力的评估范围。叶巡为两栖作业装备，适用性须单独判定，受损舱、偏载作业及岸站卸料另核。 [发布机构](https://www.iso.org/standard/79074.html)

**[S02] IEC 60529:1989+AMD1:1999+AMD2:2013**. Degrees of protection provided by enclosures (IP Code). IP 分级对应规定状态的电气外壳。须记录格兰、线束、呼吸阀、浸没条件与检验结果。整车浮稳和轮端动密封另测。 [发布机构](https://webstore.iec.ch/en/publication/2452)

**[S03] IEC 60204-1:2016+AMD1:2021**. Safety of machinery — Electrical equipment of machines — Part 1: General requirements. 用来组织供电保护、控制回路和电气核查。48 V 是项目母线等级；岸站和车载各接口的适用范围及故障行为须逐项评审。 [发布机构](https://webstore.iec.ch/en/publication/71256)

**[S04] ISO 13850:2015**. Safety of machinery — Emergency stop function — Principles for design. 用作硬线急停设计参照。台架要记录按下、撤销危险运动、人工复位与再次起动的独立过程；仿真日志只覆盖状态转换。 [发布机构](https://www.iso.org/standard/59970.html)

**[S05] ISO 14119:2024**. Safety of machinery — Interlocking devices associated with guards — Principles for design and selection. 岸站活动围护和联锁装置的选型参照。需验证开门、锁位反馈失效及防绕过操作；机械防坠与承载能力另有验证。 [发布机构](https://www.iso.org/standard/75942.html)

用本目录的 build.py 可从上一版内嵌渲染的 SVG 生成本次两张可编辑展板、PDF 和手机预览。运行环境为 Python、lxml、PyMuPDF 与 Inkscape。
