---
name: rhino-massing-views
description: 根据用户提供的 Rhino 竖向折线拉伸模型生成平面、轴测和立面体量图，可用同一机位比较光照。适用于有原模型的体量表现与检查。
---

1. 从仓库根目录工作。确认输入是用户指定的 .3dm 文件，记录原件摘要。记录图种 plan、axo 或 elevation，光照 day 或 late。
2. 使用随附的 Python 脚本 scripts/render.py 读取真实几何。仅支持以平面折线竖向拉伸的建筑体量。发现其他三维对象时停止并报告。闭合轮廓可以分别补水平顶面。两条同高度的开放轮廓仅在两端分别相距不超过模型绝对公差的 60 倍时允许组成候选顶面；这是制图假设。不能确定归属时保留开口。禁止跨整块场地封顶。
3. 各视图使用同一份平面位置、拉伸高度与补面规则。人物是表现用示意，需立于地面。不根据地名补画花园、立面窗格或现实建筑设施。
4. 从项目根目录运行 python .agents/skills/rhino-massing-views/scripts/render.py --input examples/input/Zhou_Yixiao1.3dm --view axo --light day --out examples/output/axo-day.png 。按要求替换参数；输出不得覆盖已有文件。
5. 对照输入核查轮廓位置、高低关系与留空区域。检查实际 PNG 可打开、图种与光照是否正确。测试合理变化时控制相机与几何不变。缺少输入时停止出图并报告。运行回执和人工观察分别记录。
