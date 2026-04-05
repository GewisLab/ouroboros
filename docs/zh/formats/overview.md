# 格式概述

Ouroboros 支持 20+ 数据集格式，涵盖多个类别。

## 支持的格式

| 类别 | 格式 |
|----------|---------|
| 计算机视觉 | COCO、YOLO、VOC、CVAT、ImageFolder、XML |
| NLP / LLM / SFT | Alpaca、ShareGPT、Parquet、WebDataset、IOB/BIO |
| 数据交换 | CSV、Text、JSON、JSONL、NumPy、HDF5、TFRecord |
| 数据库 | SQL (SQLite、MySQL、PostgreSQL) |

## 格式检测

Ouroboros 自动检测格式依据：
- 文件扩展名（`.json`、`.csv`、`.parquet` 等）
- 目录结构（YOLO、ImageFolder）
- 文件内容（二进制格式的魔数）

## 参见

- [计算机视觉格式](cv-formats.md)
- [NLP/LLM 格式](nlp-formats.md)
- [数据库格式](db-formats.md)