# Format Overview

Ouroboros supports 20+ dataset formats across multiple categories.

## Supported Formats

| Category | Formats |
|----------|---------|
| Computer Vision | COCO, YOLO, VOC, CVAT, ImageFolder, XML |
| NLP / LLM / SFT | Alpaca, ShareGPT, Parquet, WebDataset, IOB/BIO |
| Data Interchange | CSV, Text, JSON, JSONL, NumPy, HDF5, TFRecord |
| Database | SQL (SQLite, MySQL, PostgreSQL) |

## Format Detection

Ouroboros automatically detects formats based on:
- File extensions (`.json`, `.csv`, `.parquet`, etc.)
- Directory structure (YOLO, ImageFolder)
- File content (magic bytes for binary formats)

## See Also

- [Computer Vision Formats](cv-formats.md)
- [NLP/LLM Formats](nlp-formats.md)
- [Database Formats](db-formats.md)