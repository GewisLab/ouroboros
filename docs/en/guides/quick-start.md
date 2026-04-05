# Quick Start

## CLI Usage

### Basic Conversion

```bash
ouroboros convert ./input.json ./output.yaml --dst yaml
```

### Format Detection

Ouroboros can auto-detect formats based on file extensions:

```bash
ouroboros convert ./data.csv ./data.parquet
```

### Parallel Processing

Use multiple workers for faster processing:

```bash
ouroboros convert ./large_dataset ./output --dst coco --workers 4
```

## Python API

### Simple Conversion

```python
from ouroboros import formats

formats.coco_to_yolo("./coco.json", "./yolo_output")
```

### Using the Engine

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