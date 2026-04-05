# Ouroboros 衔尾蛇

![star](https://gitcode.com/TJCU/ouroboros.git/star/badge.svg)
![Python Version](https://img.shields.io/badge/python-3.9%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Version](https://img.shields.io/badge/version-0.1.0-orange)

<p align="center">
  <img src="logo.png" alt="Ouroboros Logo" width="200"/>
</p>

---

[简体中文](README_zh.md) | [English](README_en.md)

---

## Ouroboros: Swallow the Old, Breathe the New

**Ouroboros** (衔尾蛇) — An ancient symbol of the serpent eating its own tail, representing the eternal cycle of renewal. In the world of data, format conversion is exactly this: what ends becomes the beginning again.

A **minimal yet powerful** command-line tool that enables seamless data flow between arbitrary formats — CSV, JSON, Parquet, Excel, HDF5... Input is output, endlessly cycling, perpetually renewed.

---

## ✨ Features

| Category | Formats |
|----------|---------|
| **Computer Vision** | COCO, YOLO, VOC, CVAT, ImageFolder, XML |
| **NLP / LLM / SFT** | Alpaca, ShareGPT, Parquet, WebDataset, IOB/BIO |
| **Data Interchange** | CSV, Text, JSON, JSONL, NumPy, HDF5, TFRecord |
| **Database** | SQLite, MySQL, PostgreSQL |

- 🔄 **Bidirectional Conversion** — Convert between any supported formats
- 🚀 **Streaming Processing** — Handle large datasets without memory overflow
- ⚡ **Parallel Acceleration** — Multi-process/thread processing support
- 🛠️ **CLI + Python API** — Use via command line or Python code
- 🔌 **Extensible** — Add custom format adapters via plugins

---

## 📦 Installation

```bash
# From PyPI (coming soon)
pip install ouroboros-data

# From source
pip install -e .
```

---

## 🚀 Quick Start

### CLI Usage

```bash
# Convert YOLO to COCO
ouroboros convert ./yolo_dataset ./coco_output --dst coco

# Convert Alpaca to ShareGPT
ouroboros convert ./alpaca_data.json ./sharegpt_output --dst sharegpt

# Convert CSV to Parquet
ouroboros convert ./data.csv ./output.parquet --dst parquet

# Merge multiple datasets
ouroboros merge ./datasets.yaml ./merged_output --format coco

# Flatten multi-turn to single-turn
ouroboros flatten ./conversations.jsonl ./single_turn.json --dst alpaca

# Filter with parallel workers
ouroboros convert ./dataset ./output --dst coco --workers 4 --min-area 100

# Validate data format
ouroboros validate ./data.json --format alpaca
```

### Python API

```python
from ouroboros import formats

# Convert COCO to YOLO
formats.coco_to_yolo("./coco.json", "./yolo_output")

# Convert Alpaca to ShareGPT
formats.alpaca_to_sharegpt("./alpaca.json", "./sharegpt.jsonl")

# Use the engine directly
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

## 🗂️ Supported Formats

### Computer Vision

| Format | Reader | Writer | Description |
|--------|--------|--------|-------------|
| COCO | ✅ | ✅ | Common Objects in Context |
| YOLO | ✅ | ✅ | YOLO detection format |
| VOC | ✅ | ✅ | Pascal VOC XML |
| CVAT | ✅ | ✅ | CVAT XML annotation |
| ImageFolder | ✅ | ✅ | Folder structure as labels |
| XML | ✅ | ✅ | Generic XML format |

### NLP / LLM / SFT

| Format | Reader | Writer | Description |
|--------|--------|--------|-------------|
| Alpaca | ✅ | ✅ | Instruction tuning JSON |
| ShareGPT | ✅ | ✅ | Multi-turn conversation JSONL |
| Parquet | ✅ | ✅ | HuggingFace columnar format |
| WebDataset | ✅ | ✅ | TAR-based web dataset |
| IOB/BIO | ✅ | ✅ | NER sequence labeling |

### Data Interchange

| Format | Reader | Writer | Description |
|--------|--------|--------|-------------|
| CSV | ✅ | ✅ | Comma-separated values |
| Text | ✅ | ✅ | Plain text files |
| JSON | ✅ | ✅ | JSON format |
| JSONL | ✅ | ✅ | JSON Lines |
| NumPy | ✅ | ✅ | NumPy .npy/.npz |
| HDF5 | ✅ | ✅ | Hierarchical Data Format |
| TFRecord | ✅ | ✅ | TensorFlow TFRecord |

### Database

| Format | Reader | Writer | Description |
|--------|--------|--------|-------------|
| SQL | ✅ | ✅ | SQLite/MySQL/PostgreSQL |

---

## 🛠️ CLI Commands

```
ouroboros convert    # Convert between formats
ouroboros merge      # Merge multiple datasets
ouroboros filter    # Filter dataset records
ouroboros flatten   # Multi-turn ↔ Single-turn
ouroboros db        # SQL import/export
ouroboros validate  # Validate data format
ouroboros formats   # List supported formats
ouroboros info      # Show version info
```

---

## 📂 Project Structure

```
ouroboros/
├── src/ouroboros/
│   ├── core/           # Core modules
│   │   ├── adapter.py  # Reader/Writer base
│   │   ├── labels.py   # Data models
│   │   ├── pipeline.py # Stream processing
│   │   ├── parallel.py # Parallel processing
│   │   └── registry.py # Format registry
│   │
│   └── formats/        # Format adapters
│       ├── coco.py     # COCO format
│       ├── yolo.py     # YOLO format
│       ├── alpaca.py   # Alpaca format
│       ├── parquet.py  # Parquet format
│       └── ...         # 20+ more formats
│
├── docs/              # Documentation (MkDocs)
├── README.md          # This file
└── pyproject.toml    # Package configuration
```

---

## 🤝 Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for details.

---

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

---

## 🐍 Ouroboros 衔尾蛇

> 吞噬旧格式，吐纳新数据。
> Swallow the old formats, breathe the new data.

*An END is a BEGINNING — Format is just form.*
