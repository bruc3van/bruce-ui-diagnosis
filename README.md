[English](README_EN.md) | 中文

# UI 品质与艺术指导诊断技能（bruce-ui-diagnosis v2.0）

面向 AI 编程与设计 Agent 的体系化 UI/UX 品质诊断、艺术指导校准与前端工艺审查技能，适用于 Antigravity、Claude Code、Codex、Cursor、zcode、workbuddy、OpenClaw 等主流 Agent 运行时。

v2.0 采用 **「功能画像（P1–P4）× 审美原型（A1–A4）」双维前置校准**、正交 **4 层 × 12 轴评估模型** 与 **二维严重度定级矩阵**，配套两个零第三方依赖的实测引擎：**WCAG 2.x + APCA ($L_c$) 双轨对比度与微色温灰阶计算器**（`contrast.py`）和 **CSS Color 4 / 几何碰撞 / 媒体畸变 / 宏观网格轴线浏览器审计脚本**（`dom_audit.js`）。

## 安装

向你的 AI 编程 Agent 发送以下提示词：

```text
帮我安装这个skill：https://github.com/bruc3van/bruce-ui-diagnosis
```

手动克隆到对应 Agent 的 `skills` 目录同样开箱即用（无构建步骤、零 `pip/npm` 依赖）：

| Agent 客户端 | Skills 目录路径 |
| --- | --- |
| Claude Code | `~/.claude/skills/` |
| Antigravity / Codex / zcode / workbuddy / OpenClaw | `~/.agents/skills/` |

```bash
# Claude Code
git clone https://github.com/bruc3van/bruce-ui-diagnosis ~/.claude/skills/bruce-ui-diagnosis

# Antigravity / Codex / 其他通用 Agent
git clone https://github.com/bruc3van/bruce-ui-diagnosis ~/.agents/skills/bruce-ui-diagnosis
```

Windows PowerShell 下将 `~` 替换为 `$HOME`，CMD 下替换为 `%USERPROFILE%`。

## v2.0 核心架构

### 1. 双维前置校准：4 类功能画像 × 4 大审美原型

先按**功能画像**锁定信息密度与人机工程基线，再按**审美原型**保护品牌视觉个性（避免把编辑杂志站、情感消费应用或先锋品牌站一律改成单调极简工具风）：

| 维度 | 分类与适用形态 | 校准作用 |
| --- | --- | --- |
| **功能画像**<br>*(密度与物理约束)* | **P1** 营销与品牌表达 · **P2** 高密度生产力与后台（允许 `11–16px` `1px` 细字号梯队）· **P3** 长文阅读与文档（`40ic`/`65ch`）· **P4** 移动端触屏原生与 H5（下 1/3 拇指区、`44pt`、安全区、`≥16px` 输入框） | 消除跨品类教条误报 |
| **审美原型**<br>*(性格与艺术指导)* | **A1** 理性极简秩序 · **A2** 编辑出版张力（衬线反差、左挂栏非对称网格）· **A3** 表现力与情感消费（`60-30-10` 双色、亲和圆角与定制资产）· **A4** 先锋工业与技术硬核（显式模数网格、等宽元数据碰撞） | 尊重多元审美上限，同时严守 L1 无障碍底线 |

### 2. 四层十二轴正交模型

| 层级 | 理论基础 | 12 个正交评估轴 | 计分与否决规则 |
| --- | --- | --- | --- |
| **L1 可用性与无障碍底线** | 视觉生理阈值、Fitts 定律、辅助技术语义树 | **L1.1** 双轨感知对比（WCAG + APCA、渐变最差端、控件边界 `≥3:1`）<br>**L1.2** 触控热区、零悬浮遮挡碰撞与操作防错<br>**L1.3** 键盘焦点环与语义大纲底线 | **底线否决层**：无品牌豁免；核心路径严重阻断判 P0，总分封顶 `2.5` |
| **L2 信息架构与交互成本** | 交互成本最小化、格式塔亲密性、Hick 定律 | **L2.1** 唯一主操作（CTA）与**流程/字段减法（渐进披露）**<br>**L2.2** 微观亲密性（内紧外松、标题上松下紧）与**宏观垂直贯穿对齐轴线**<br>**L2.3** 叙事结构、跨页承诺一致与微文案信噪比 | **核心结构层**：Top 1 结构与转化根因识别区 |
| **L3 视觉工艺与系统秩序** | 排印物理规律、人眼非线性光学感知、色彩调和 | **L3.1** 模数音阶排版、断行孤字、x 字高与中英混排<br>**L3.2** **品牌微色温灰阶**、`60-30-10` 配比、深色海拔与同心圆角 $r=R-p$<br>**L3.3** 光学居中补偿、**位图零拉伸畸变**与 `4px` 网格一致性 | **专业质感层**：拉开合格实现与高阶设计品质差距 |
| **L4 动态状态与工程表现** | 状态机完备性、响应延迟心理学、渲染管线约束 | **L4.1** 10 态交互闭环与三分空状态<br>**L4.2** 物理缓动、CWV 与字体 `size-adjust` 防 CLS<br>**L4.3** 跨断点结构重排与多语言/RTL 伸缩 | **体验韧性层**：保障真实运行时与边界稳健度 |

### 3. 二维严重度定级矩阵（消除边缘轻微越界断崖封顶）

按「**元素业务关键度（核心任务路径 / 边缘辅助区域）× 阈值偏离幅度（严重失格 / 临界轻微偏离）**」二维定级：首屏正文、表单或主按钮严重失格判 **P0**（总分封顶 `2.5`）；页脚低频版权说明轻微临界偏离（如 `3.8:1`）判 **P2** 工艺瑕疵，保持评分客观连续。

### 4. 生成式 UI 模板感（AI Slop）四大结构性退化机制

1. **M1 视觉权重均质化**：三栏等高机械平铺、多重强调叠加、双主按钮竞争、一卡一色。
2. **M2 容器与分隔线依赖症**：卡片套卡片、高频水平分隔线替代亲密性留白。
3. **M3 无语义装饰堆砌**：无品牌依据的高饱和紫蓝渐变、发光模糊球、左侧装饰彩条、空洞大写胶囊眉标、标题前置 Emoji、全区块统一上浮动画。
4. **M4 幻觉背书与自解释文案**：无出处整数统计背书、复读界面控件的冗余副标题。

## 独立实测引擎用法（零外部依赖）

### 1. WCAG 2.x + APCA 双轨对比度与微色温灰阶引擎（`scripts/contrast.py`）

原生支持 `#hex`、`rgb()/rgba()`、`hsl()/hsla()`、`oklab()` 与 `oklch()`，同时输出 WCAG 比值与 APCA 极性感知对比度 $L_c$，支持在 OKLCH 空间保色相求解达标色及一键生成 11 阶品牌微色温高级灰：

```bash
# 双轨验算（WCAG >= 4.5 且 APCA |Lc| >= 60）并在 OKLCH 保色相推荐达标色（输出 Hex 与 oklch()）
python scripts/contrast.py "oklch(0.72 0.04 255)" "#FFFFFF" --suggest --target 4.5 --apca-target 60

# 计算半透明前景叠加元素 opacity 后的实测对比度
python scripts/contrast.py "rgba(15, 23, 42, 0.55)" "#F8FAFC" --opacity 0.9 --suggest

# 从品牌主色一键生成 11 阶（50-950）OKLCH 微色温中性灰阶 Token 表（附白底/暗底双轨对比度）
python scripts/contrast.py --tinted-neutrals "oklch(0.55 0.18 255)"

# 批量校验多组配色（使用 | 分隔前景与背景）
python scripts/contrast.py --batch "#9CA3AF|#FFFFFF" "#6B7280|#FFFFFF" "hsl(220 15% 38%)|#121212" --suggest

# 输出结构化 JSON
python scripts/contrast.py "#8E95A2" "#FFFFFF" --target 3.0 --suggest --json
```

### 2. 浏览器 DOM、视觉碰撞与宏观网格审计脚本（`scripts/dom_audit.js`）

通过 Playwright `page.evaluate`、Chrome DevTools MCP `evaluate_script` 或浏览器控制台直接执行：

- **现代色彩与渐变极值**：离屏 `1×1 <canvas>` 原生解析任意 CSS Color 4（`oklch`、`color-mix`、`display-p3`）；对 CSS 渐变提取全部色标计算**最差端对比度**，同时输出 WCAG 比值与 APCA $L_c$。
- **真实视觉事故检测**：
  - `occlusionIssues`：基于 `document.elementFromPoint` 实测固定栏、悬浮球或错位层对按钮/输入框的遮挡碰撞；
  - `mediaIssues`：实测 `<img>` 原始宽高比与渲染宽高比偏离导致的拉伸变形，以及低清位图在高 DPR 屏上的放大模糊；
  - `nearMissAlignments`：聚类页面宏观主垂直对齐轴线，自动抓出相差 `3–14px` 的近似未对齐错边；
  - 完整涵盖控件边界 `< 3.0:1`（WCAG 1.4.11）、`.sr-only` 无噪过滤、深色根画布推断、触控热区、标题间距反置、西文降部裁切、行内代码缩号与嵌套圆角同心度。

### 3. 运行零 Mock 集成测试与构建发行包

```bash
# 运行零 Mock 端到端测试（CLI 双轨色彩/微色温灰阶 + 文档命令全执行 + 本地 HTTP 服务 + 无头浏览器审计）
python tests/run_integration_tests.py

# 校验断链/元数据并构建 .skill 与 .zip 发行包
python scripts/package_skill.py
```

## 项目结构

```text
bruce-ui-diagnosis/
├── SKILL.md                              # v2.0 技能主入口（双维画像路由、二维定级矩阵、4×12 速查与交付规范）
├── skill.json                            # 技能元数据（v2.0.0）
├── LICENSE                               # MIT 开源许可证
├── README.md                             # 中文说明文档
├── README_EN.md                          # 英文说明文档
├── references/
│   ├── core-framework-4x12.md            # 双维基线、二维定级矩阵、4 层 12 轴细则（含流程/字段减法）与品牌意图协议
│   ├── art-direction-and-grids.md        # A1-A4 审美原型、宏观对齐轴线、模数字号音阶、微色温灰阶与 60-30-10 配比
│   ├── typography-craft.md               # 排印物理规律、中英混排、断行孤字与字体加载防 CLS
│   ├── anti-patterns.md                  # 四大生成式退化机制与常见工程反模式重构处方
│   ├── patterns-forms-data.md            # 表单字段减法、复杂数据表、KPI 与 Okabe-Ito 色觉安全可视化规范
│   ├── calibration-benchmarks.md         # 非问题豁免清单与 9 个多场景/临界值基准校准案例
│   ├── workflows-and-templates.md        # 代码仓库双路径闭环、多页任务流连贯性、多轮迭代与完整报告模板
│   └── award-evaluation.md               # 营销/品牌页创意获奖级评估标准（Awwwards / Webby / FWA）
├── scripts/
│   ├── contrast.py                       # WCAG 2.x + APCA 双轨对比度、OKLCH 保色相推荐与微色温灰阶生成 CLI
│   ├── dom_audit.js                      # 浏览器 DOM、渐变极值、悬浮遮挡、媒体畸变与宏观网格自动采集脚本
│   └── package_skill.py                  # 完整性校验与发行包构建工具
├── evals/
│   └── evals.json                        # 12 个覆盖全画像与 v2.0 新特性的标准化评测用例
└── tests/
    ├── fixtures/                         # 真实浏览器集成测试 HTML 夹具（含视觉事故页与深色精致对照页）
    └── run_integration_tests.py          # 零 Mock 端到端集成测试套件
```

## 参考标准与致谢

- **Web 与无障碍标准**：W3C WCAG 2.2、APCA（Accessible Perceptual Contrast Algorithm 0.0.98G-4g）、W3C Requirements for Chinese Text Layout（`clreq`）、W3C CSS Color 4 / Text 4 / Fonts 4。
- **平台设计系统与可用性研究**：Apple Human Interface Guidelines（HIG）、Google Material Design 3、Jakob Nielsen 10 Usability Heuristics、NN/g Response Time Limits、Core Web Vitals。
- **色彩科学、可视化与排印文献**：Björn Ottosson *OKLab/OKLCH Perceptual Color Space*、Masataka Okabe & Kei Ito *Color Universal Design*、Matthew Butterick *Practical Typography*、Oliver Reichenstein *Web Design is 95% Typography*、Cuvii *Notes on UI Typography（界面笔记：字体排版）*。

## 许可证

[MIT License](LICENSE) © 2026 bruc3van
