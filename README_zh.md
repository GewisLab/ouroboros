# Ouroboros 衔尾蛇

<p align="center">
  <img src="logo.png" alt="Ouroboros Logo" width="600"/>
</p>

[简体中文](README_zh.md) | [English](README.md)

## 它现在是什么

Ouroboros 不再是一个以 CLI 为中心的代码仓库。
它现在是一个以 Skill 为中心的参考仓库，用来帮助 agent 更快地完成数据理解、数据预处理、数据质量判断、结构归一化和格式转换。

这个仓库服务的核心场景是：

1. 在评估 idea 之前先看数据
2. 判断数据量是否足够
3. 判断是否存在稀疏性、失衡、噪声和隐藏风险
4. 判断是否需要清洗或结构规整
5. 只有在目标约束清楚时才做格式转换

目标很明确：
不要在没有看清数据的情况下先对 idea 产生错误乐观。

## 为什么这样重构

在自动科研系统里，如果先看 idea 再看数据，经常会出现一种错觉：
思路很好，但数据太少、太稀疏、太脏、太失衡，或者结构根本不支撑目标任务，最终效果并不会好。

Ouroboros 的意义，就是把“先判断数据，再谈 idea”固化为 agent 的默认工作方式。

## 仓库关注的数据类型

本仓库主要覆盖通用机器学习数据准备场景，包括：

- 纯图像检测与分割数据集
- VQA 与多模态数据集
- 文本数据集
- 纯数字和表格型数据集
- 其他通用训练数据结构

本仓库**不面向**生物、医学或生命科学领域。

## 核心原则

- 证据优先
- 先建 schema，再执行动作
- 先看数据，再评估 idea
- 异常不自动等于错误
- 有损清洗必须显式说明
- 格式转换必须先检查目标契约

## 仓库结构

```text
ouroboros/
├── skills/
│   ├── ouroboros-system-overview.md
│   ├── ouroboros-orchestrator.md
│   ├── ouroboros-data-profiler.md
│   ├── ouroboros-quality-auditor.md
│   ├── ouroboros-cleaning-planner.md
│   ├── ouroboros-format-normalizer.md
│   ├── ouroboros-conversion-architect.md
│   └── ouroboros-boundary-guard.md
├── docs/
│   ├── skill-suite-design.md
│   ├── routing-guide.md
│   ├── dataset-first-principle.md
│   └── examples.md
├── contracts/
│   ├── cv-detection-segmentation.md
│   ├── vqa-multimodal.md
│   ├── text-datasets.md
│   └── numeric-tabular.md
├── logo.png
├── README.md
└── README_zh.md
```

## Skill 组成

- `ouroboros-system-overview`：全局总览，帮助 agent 快速记起整个体系
- `ouroboros-orchestrator`：宽任务路由，不让 agent 一上来就乱做
- `ouroboros-data-profiler`：看规模、字段、稀疏性、分布和长尾
- `ouroboros-quality-auditor`：看脏数据、无效记录、漂移和质量风险
- `ouroboros-cleaning-planner`：先出清洗策略，再决定是否真正修改
- `ouroboros-format-normalizer`：把半标准或混乱结构规整为规范结构
- `ouroboros-conversion-architect`：规划并验证目标格式转换
- `ouroboros-boundary-guard`：防止过度推断、隐藏损失和错误自信

## 使用方式

这个仓库是给其他 agent 或自动科研系统加载的参考 Skill 仓库。
它不依赖 Trae，也不再以 CLI 或 Python 包形式作为主产品呈现。

推荐使用顺序：

1. 把整个仓库或选定的 Skill 文档喂给 agent
2. 让 agent 先识别当前任务类型
3. 让 agent 先做数据预判断，再评估 idea
4. 根据任务路由到画像、审计、清洗、规整或转换 Skill

## 许可证

MIT License，见 [LICENSE](LICENSE)。
