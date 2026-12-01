# 澳门威尼斯人课程模型出图练习

输入来自学生提供的 Zhou_Yixiao1.3dm。本练习按任务书的三维场景渲染路径，用 Codex 读取项目 Skill 并执行随附脚本。脚本直接投影模型几何，使用深度缓冲计算遮挡并依据光源计算投影。学生提供了模型并指出此前整块屋面和高处花园的错误。Skill 整理、脚本及本次执行由 Codex 协助完成。

## 如何读这组图

先看 examples/output/plan-day.png。图中外围体块各自补水平顶面，中央弯折长条两侧的空隙可见。再比较 axo-day.png 与 axo-late.png。两者使用同一机位、输入和屋面，光源改变后地面投影长度随之变化。elevation-day.png 是从模型负 Y 方向观察的立面。各图中两个人物用于表达空间关系，位置与尺度均为示意。

原模型有 37 个拉伸体，高度分为 4 和 24 个模型单位。35 个闭合轮廓按各自边界生成水平顶面。另外两条弯折线的两对端点间距分别约 0.057 和 0.012 毫米。本次将它们组成一条窄屋面。学生已确认中央弯折建筑应有沿轮廓转弯的窄屋顶。平面封口是课程体量模型的表现方式。原件存于 examples/input。模型中的高度、建筑用途以及真实现场屋面未经过测绘核验。图中以素色体量表达空间，不补绘现场景观。

## 复跑

实际环境为 Python 3.12，rhino3dm 8.35.0，mapbox-earcut 2.1.0，numpy 2.3.5，Pillow 13.0.0。可用 pip install -r requirements.txt 配置依赖。在 Codex 打开此文件夹，显式输入以下口令，运行时保存为新文件名。

> 请使用 $rhino-massing-views，读取 examples/input/Zhou_Yixiao1.3dm，生成日光轴测图并保存为 examples/output/my-axo-day.png，核对开敞区域，保留工具运行记录。

命令行复核可从项目根目录执行：

    python .agents/skills/rhino-massing-views/scripts/render.py --input examples/input/Zhou_Yixiao1.3dm --view axo --light day --out examples/output/my-axo-day.png

脚本支持 plan、axo、elevation 三种图种与 day、late 两种光照。缺模型时会报缺项。逐次调用参数、返回码、版本摘要和输出摘要见 tests/execution.jsonl。使用同一输入、不同文件名可复跑。此次是 Codex 按项目内技能说明执行，界面自动发现和自动触发未测。

## 课程提交进度

本文件夹覆盖模型出图与脚本测试。中央窄屋顶已由学生确认。汇报仍需说明这份模型与个人研究设计的关系。正式提交还需汇报 PPTX 和对应 PDF，以及本人 GitHub 仓库地址、Skill 名称和最终 Commit ID。课程图种组合、人物要求以任课教师最终通知为准。
