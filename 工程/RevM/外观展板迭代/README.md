# 叶巡 M.2｜前罩、侧舷与展板

**[论文校订版 A3 海报、十篇论文及五项标准](论文校订/README.md)**

[手机看产品展板](展板/A3_1.jpg)　·　[手机看工程展板](展板/A3_2.jpg)　·　[双页 A3 PDF](展板/Yexun_M2_A3.pdf)　·　[同条件改前 / 改后](图解/同条件外观对照.jpg)

![叶巡外观与工况](展板/A3_1.jpg)

本轮以 [Rev M](../README.md) 为底稿，交付独立 Blender 总装、产品摄影和两张可编辑的工业设计展板。原 Rev M 总装及已发布的展板仍可从其版本标签打开。

|设计位置|本次改动|可以核对的文件|
|---|---|---|
|前罩|沿原壳曲面采样建出左右护片，留出中缝。护片有边缘厚度、成形凸筋和内六角槽的紧固件头；着力区用石墨深色，边缘用铜橙识别。|[中性棚拍对照](图解/同条件外观对照.jpg) · [产品主视觉](渲染/studio.jpg)|
|侧舷与上罩|按高度与纵向位置控制暖瓷白、石墨护裙的分色线；两侧增加独立防擦条。顶部铜橙嵌件沿既有后检修罩肩部布置，避开光窗和通风口。|[前罩护片近景](渲染/nose_detail.jpg) · [检修罩嵌件](渲染/deck_detail.jpg) · [侧面细节](渲染/flank.jpg) · [外罩线稿](图解/外罩形态线稿.svg)|
|产品摄影|Blender 4.3.2 Cycles，石墨摄影台用一暖一冷两盏条形轮廓光。湖岸保留拼石排缝与聚集于进叶侧的散叶；水面图按 Rev M 正常工况水位布置，壳面采用随水线变化的粗糙度。|[低采样预览](预览) · [湖岸步道](渲染/lakeside.jpg) · [水面迎叶](渲染/water.jpg)|
|展板|产品页把调隙、留叶排水与卸料三项设计连同工况呈现；工程页用同一装配展开，并由三维零件位置投影出标注引线。岸站箭头取自动画中筛箱的运动轨迹。|[产品 SVG](展板/01_岸水与形态.svg) · [机电 SVG](展板/02_装配与岸站.svg)|
|视场与装配|用当前总装检查外观件到功能件的名义距离；重跑 M 的光轴与角点自遮挡检查，复核爆炸视图复位。|[检查记录](检查) · [光学俯视图](图解/感知俯视图.svg)|

## 总装与验证范围

**[可编辑 M.2 总装](Yexun_M2_Design.blend)** 可独立打开。将它与 [F12 摄影场景](Yexun_M2_Studio.blend) 放在同一目录，打开摄影场景按 F12 即可用已布置的相机、地台和条形灯出产品主图。摄影文件相对引用总装中的可见几何；F12 输出原始 Cycles 图，展板终图另经 OIDN 降噪。此文件已重新打开并渲染校验。新增外观件在集合 **M.2 / replaceable fascia** 中。模型内嵌的 `RevM_views.py` 支持英雄视角、侧面、水面、爆炸、车架、轮端、配电与基站各姿态；`lakeside` 为此次新增的低机位透视镜头。棚景、步道、水面、灯具及散叶由 [摄影脚本](源码/studio.py) 在出图时布置。用于对照的 before / after 图在同一机位分别读取已发布的 M 和当前 M.2，其余 M.2 终图全部来自这份新总装。

【计算】前护片组与前端光学/超声组件的最小名义表面距离为 35.008 mm，与刷口格栅/滚刷组为 38.299 mm；侧护条与两侧超声卡匣为 224.237 mm。该检查限于选定静态测对。当前总装的 11 条光轴、44 条角点射线与上版命中情况一致，前向下缘仍有自遮挡。表面材料、厚度、安装位置为外观样件【选型】，【选型】此版摄影用暖瓷白 #E6DBCA、石墨灰 #363B3C、铜橙 #BD683D 作数字色样，新旧材质均可在总装内核对。压紧、抗冲击、耐磨、涂层附着与可维修性【待试验】。新增件的质量要计入实物称重。额定吊重、受损浮稳和量产状态见[原工程验证](../工程验证/试制设计与验证范围.md)。

## 设计参照与素材

用户提供的清扫机、播种机展板用主体大图确立产品尺度，再用结构、细节和场景解释方案；黑底通勤系统展板用方向性切线组织画面。这一版用一道金属折边衔接主图与参数区，留出浅色工程区域放线稿。对照 iF 的 Light Pearl 清扫车与 SD22 城市服务机器人案例，分别梳理了传感/刷具与外罩的关系，以及机体和多工况如何在一组图中呈现。[用户参考展板](../../../任务书与参考/用户展板参考) · [Light Pearl](https://ifdesign.com/en/winner-ranking/project/light-pearl/622225) · [SD22](https://ifdesign.com/en/winner-ranking/project/sd22/620067)

产品、散叶、铺装、芦苇及线稿均由本项目生成；照明环境沿用 Sergej Majboroda 的 CC0《Autumn Park》。软件资料、厂家模型和历史来源沿用各自许可。[HDRI 来源和许可](../素材/许可与来源.md)

## 重建

在当前目录运行。需要 Blender 4.3.2、Inkscape、Open Image Denoise、Noto CJK 和 DejaVu 字体，以及 Python 的 NumPy、OpenCV、OpenEXR、Pillow、PyMuPDF 和 python-fcl。设置 `OIDN_DENOISE` 指向本机 `oidnDenoise` 可执行文件。此版实际使用 Linux Cycles CPU，macOS 设备检测继承 M 的 Metal 路径。

```sh
blender -b ../Yexun_M_Master.blend --python-exit-code 1 -P 源码/form.py
blender -b Yexun_M2_Design.blend --python-exit-code 1 -P 源码/native_studio.py
blender -b Yexun_M2_Design.blend --python-exit-code 1 -P 源码/check_form.py
python 源码/check_form.py
blender -b Yexun_M2_Design.blend --python-exit-code 1 -P 源码/projections.py
python 源码/linework.py
blender -b Yexun_M2_Design.blend --python-exit-code 1 -P 源码/layout_data.py
python 源码/optical_plan.py
blender -b Yexun_M2_Design.blend --python-exit-code 1 -P 源码/studio.py -- preview lakeside hero water flank exploded studio
blender -b Yexun_M2_Design.blend --python-exit-code 1 -P 源码/studio.py -- final lakeside hero water flank exploded lock withdraw tip frame pdu wheel fov dock side studio after nose_detail deck_detail
blender -b ../Yexun_M_Master.blend --python-exit-code 1 -P 源码/studio.py -- final before
python 源码/denoise.py
python 源码/compare.py
python 源码/poster.py
```
