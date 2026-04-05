# 快速开始

## CLI 使用

### 基本转换

```bash
ouroboros convert ./input.json ./output.yaml --dst yaml
```

### 格式自动检测

Ouroboros 可以根据文件扩展名自动检测格式：

```bash
ouroboros convert ./data.csv ./data.parquet
```

### 并行处理

使用多个工作进程加快处理速度：

```bash
ouroboros convert ./large_dataset ./output --dst coco --workers 4
```

## Python API

### 简单转换

```python
from ouroboros import formats

formats.coco_to_yolo("./coco.json", "./yolo_output")
```

### 使用引擎

```python
from ouroboros.engine import OuroborosEngine

engine = OuroborosEngine()
result = engine.convert(
    input_path="./dataset",
    output_path="./output",
    src_format="csv",
    dst_format="parquet",
)
```