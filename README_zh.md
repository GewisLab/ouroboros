# Ouroboros 衔尾蛇

<p align="center">
  <img src="logo.png" alt="Ouroboros Logo" width="600"/>
</p>

[简体中文](README_zh.md) | [English](README.md)

## 它现在是什么

Ouroboros 是一个面向 AI agent 的数据智能仓库。
它帮助 agent 在 idea 之前完成数据分析、理解数据特性、判断质量与风险、规划清洗和规整，并设计数据格式转换。

核心目标很明确：
先理解数据，再判断方向。

## 我们能做什么

- 分析数据规模、schema、模态和样本单位
- 分析稀疏性、失衡、长尾结构、缺失和信号密度
- 检查数据质量风险、不一致、重复样本和可疑缺陷
- 区分“数据本身的特性”和“真正的数据问题”
- 自动组织 idea 前分析工作区 `data_analysis/`
- 产出英文 Markdown 分析报告，供下游系统继续使用
- 规划数据清洗，并显式说明是否有信息损失
- 规整半标准或混乱数据结构
- 设计转成 YOLO、COCO、多模态结构、文本格式或数值训练表等目标格式的方案

## 为什么重要

在真实科研或自动化研究流程里，很多 idea 看起来很好，但一旦深入看数据，就会发现：

- 数据量不够
- 数据过于稀疏
- 类别严重失衡
- 噪声和缺陷太多
- 数据结构与目标任务并不匹配

Ouroboros 的作用，就是把“先看数据，再谈 idea”变成 agent 的稳定行为。

## 核心原则

- 证据优先
- 先建 schema，再执行动作
- 先看数据，再评估 idea
- 异常不自动等于错误
- 有损清洗必须显式说明
- 格式转换必须先检查目标契约
- idea 前分析不能越权替代 ideation

## 典型工作流

1. 识别当前分析的是什么数据
2. 在需要时创建或维护 `data_analysis/` 工作区
3. 分析数据结构、规模和模态覆盖情况
4. 深入分析稀疏性、失衡、缺失、长尾和信号密度
5. 审计质量风险和结构问题
6. 总结这份数据对某个方向可能提供的支持或限制
7. 只有在证据充分时才进入清洗、规整或格式转换

## 支持的数据方向

Ouroboros 在设计上就是领域无关的。它不维护一份"支持的领域"固定清单，而是通过元属性（结构性、连续性、时空属性、密度/稀疏性、信息论定界、分布同伦性）来分析任意数据，定义见 `contracts/meta-attribute-contract.md`。因此它可以处理几乎任何领域的数据——遥感、自动驾驶、无线电、物理、计算机视觉（CV）、大语言模型（LLMs）、Agent、大气污染、光电、电磁等等——无需硬编码领域模板。上述列表仅为示例，并非穷举。

它通过**元属性认知框架（Meta-Attribute Cognitive Framework）**来动态抓取数据深层特征，而不是死板地套用"这是 CV 还是 NLP"的预设模板。

*（注：由于生物、医学和生命科学领域具有极强的专业语义壁垒，我们明确将这些领域排除在外，防止 Agent 做出错误的语义推断）。*

## 仓库结构

```text
ouroboros/
├── skills/
│   ├── ouroboros-system-overview.md
│   ├── ouroboros-pre-idea-analysis.md
│   ├── ouroboros-orchestrator.md
│   ├── ouroboros-data-profiler.md
│   ├── ouroboros-quality-auditor.md
│   ├── ouroboros-cleaning-planner.md
│   ├── ouroboros-format-normalizer.md
│   ├── ouroboros-conversion-architect.md
│   └── ouroboros-boundary-guard.md
├── docs/
│   ├── skill-suite-design.md
│   ├── analysis-workspace-contract.md
│   ├── idea-interference-boundary.md
│   ├── routing-guide.md
│   ├── dataset-first-principle.md
│   └── examples.md
├── contracts/
│   └── meta-attribute-contract.md
├── logo.png
├── README.md
└── README_zh.md
```

## 核心能力

- `Idea 前数据分析`：在评估方向前先建立数据证据层
- `数据画像`：解释规模、字段、schema、分布和覆盖情况
- `质量审计`：识别缺陷、风险、不一致和可疑问题
- `清洗规划`：设计安全的清洗动作并标注可逆性
- `格式规整`：让混乱结构先稳定下来
- `格式转换规划`：设计目标格式映射与验证方案
- `边界守卫`：防止过度推断，让结论保持参考性质

## 输出结果

当任务属于 idea 前数据分析时，默认输出一个英文 Markdown 工作区：

`data_analysis/`

标准输出包括：

- task context
- data overview
- data characteristics
- quality audit
- idea-fit reference
- boundaries and uncertainty
- final reference report

## 使用方式

把这个仓库作为你的 agent 或自动科研系统中的参考层加载即可。

推荐使用方式：

1. 把整个仓库或部分文档加载进 agent 上下文
2. 先识别任务是画像、审计、清洗、规整、转换还是 idea 前分析
3. 如果任务和 idea 前数据判断相关，就创建 `data_analysis/`
4. 让 agent 产出英文 Markdown 报告作为稳定输出层
5. 再把这些报告用于后续研究判断或方案设计

仓库中的 `skills/`、`docs/` 和 `contracts/` 共同定义了：

- agent 应该如何思考
- agent 应该遵守哪些边界
- 分析结果应该如何组织

## 许可证

MIT License，见 [LICENSE](LICENSE)。
