# Ouroboros 衔尾蛇

![star](https://gitcode.com/TJCU/ouroboros.git/star/badge.svg)
![Python Version](https://img.shields.io/badge/python-3.9%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Version](https://img.shields.io/badge/version-0.1.0-orange)

<p align="center">
  <img src="logo.png" alt="Ouroboros Logo" width="200"/>
</p>

---

[简体中文](README_zh.md) | [English](README.md)

---

## Ouroboros：吞噬旧格式，吐纳新数据

**Ouroboros**（衔尾蛇）—— 来自古埃及的永恒符号，象征着永无止境的循环与重生。在数据的世界里，格式转换正是如此：终结即是新的开始。

一个**小而强大**的命令行工具，实现任意格式之间的无缝数据流转——CSV、JSON、Parquet、Excel、HDF5……输入即输出，循环往复，生生不息。

---

## ✨ 功能特性

| 类别 | 格式 |
|----------|---------|
| **计算机视觉** | COCO、YOLO、VOC、CVAT、ImageFolder、XML |
| **NLP / LLM / SFT** | Alpaca、ShareGPT、Parquet、WebDataset、IOB/BIO |
| **数据交换** | CSV、Text、JSON、JSONL、NumPy、HDF5、TFRecord |
| **数据库** | SQLite、MySQL、PostgreSQL |

- 🔄 **双向转换** — 任意支持格式间互转
- 🚀 **流式处理** — 大数据集处理不爆内存
- ⚡ **并行加速** — 多进程/多线程处理支持
- 🛠️ **CLI + Python API** — 命令行或Python代码皆可使用
- 🔌 **可扩展** — 通过插件添加自定义格式适配器

---

## 📦 安装

```bash
# 从 PyPI 安装（即将上线）
pip install ouroboros-data

# 从源码安装
pip install -e .
```

---

## 🚀 快速开始

### CLI 使用

```bash
# YOLO 转 COCO
ouroboros convert ./yolo_dataset ./coco_output --dst coco

# Alpaca 转 ShareGPT
ouroboros convert ./alpaca_data.json ./sharegpt_output --dst sharegpt

# CSV 转 Parquet
ouroboros convert ./data.csv ./output.parquet --dst parquet

# 合并多个数据集
ouroboros merge ./datasets.yaml ./merged_output --format coco

# 多轮转单轮
ouroboros flatten ./conversations.jsonl ./single_turn.json --dst alpaca

# 带并行工作线程过滤
ouroboros convert ./dataset ./output --dst coco --workers 4 --min-area 100

# 验证数据格式
ouroboros validate ./data.json --format alpaca
```

### Python API

```python
from ouroboros import formats

# COCO 转 YOLO
formats.coco_to_yolo("./coco.json", "./yolo_output")

# Alpaca 转 ShareGPT
formats.alpaca_to_sharegpt("./alpaca.json", "./sharegpt.jsonl")

# 直接使用引擎
from ouroboros.engine import OuroborosEngine

engine = OuroborosEngine()
result = engine.convert(
    input_path="./dataset",
    output_path="./output",
    src_format="csv",
    dst_format="parquet",
    num_workers=4,
)
```

---

## 🗂️ 支持的格式

### 计算机视觉

| 格式 | 读取 | 写入 | 描述 |
|--------|--------|--------|-------------|
| COCO | ✅ | ✅ | Common Objects in Context |
| YOLO | ✅ | ✅ | YOLO 检测格式 |
| VOC | ✅ | ✅ | Pascal VOC XML |
| CVAT | ✅ | ✅ | CVAT XML 标注 |
| ImageFolder | ✅ | ✅ | 文件夹结构标注 |
| XML | ✅ | ✅ | 通用 XML 格式 |

### NLP / LLM / SFT

| 格式 | 读取 | 写入 | 描述 |
|--------|--------|--------|-------------|
| Alpaca | ✅ | ✅ | 指令微调 JSON |
| ShareGPT | ✅ | ✅ | 多轮对话 JSONL |
| Parquet | ✅ | ✅ | HuggingFace 列式格式 |
| WebDataset | ✅ | ✅ | TAR 格式网络数据集 |
| IOB/BIO | ✅ | ✅ | NER 序列标注 |

### 数据交换

| 格式 | 读取 | 写入 | 描述 |
|--------|--------|--------|-------------|
| CSV | ✅ | ✅ | 逗号分隔值 |
| Text | ✅ | ✅ | 纯文本文件 |
| JSON | ✅ | ✅ | JSON 格式 |
| JSONL | ✅ | ✅ | JSON Lines |
| NumPy | ✅ | ✅ | NumPy .npy/.npz |
| HDF5 | ✅ | ✅ | 层级数据格式 |
| TFRecord | ✅ | ✅ | TensorFlow TFRecord |

### 数据库

| 格式 | 读取 | 写入 | 描述 |
|--------|--------|--------|-------------|
| SQL | ✅ | ✅ | SQLite/MySQL/PostgreSQL |

---

## 🛠️ CLI 命令

```
ouroboros convert    # 格式转换
ouroboros merge      # 合并数据集
ouroboros filter    # 过滤数据集
ouroboros flatten   # 多轮 ↔ 单轮
ouroboros db        # SQL 导入导出
ouroboros validate  # 验证数据格式
ouroboros formats   # 列出支持的格式
ouroboros info      # 显示版本信息
```

---

## 📂 项目结构

```
ouroboros/
├── src/ouroboros/
│   ├── core/           # 核心模块
│   │   ├── adapter.py  # 读写器基类
│   │   ├── labels.py   # 数据模型
│   │   ├── pipeline.py # 流式处理
│   │   ├── parallel.py # 并行处理
│   │   └── registry.py # 格式注册表
│   │
│   └── formats/        # 格式适配器
│       ├── coco.py     # COCO 格式
│       ├── yolo.py     # YOLO 格式
│       ├── alpaca.py   # Alpaca 格式
│       ├── parquet.py  # Parquet 格式
│       └── ...         # 20+ 更多格式
│
├── docs/              # 文档 (MkDocs)
├── README.md          # 英文文档
├── README_zh.md       # 中文文档
└── pyproject.toml    # 包配置
```

---

## 🤝 贡献

欢迎贡献代码！请参阅 [CONTRIBUTING.md](CONTRIBUTING.md) 了解更多。

---

## 📄 许可证

MIT License - 详见 [LICENSE](LICENSE)。

---

## 🐍 Ouroboros 衔尾蛇

> 吞噬旧格式，吐纳新数据。
> Swallow the old formats, breathe the new data.

*终结即开始 —— 格式只是形式。*