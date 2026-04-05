# API Reference

## Core Classes

### OuroborosEngine

Main engine for format conversion.

```python
from ouroboros.engine import OuroborosEngine

engine = OuroborosEngine()
```

#### Methods

##### convert()

```python
engine.convert(
    input_path: str,
    output_path: str,
    src_format: str = None,
    dst_format: str = None,
    num_workers: int = 1,
    use_threads: bool = False,
) -> ConversionResult
```

### Pipeline

Data processing pipeline.

```python
from ouroboros.core.pipeline import Pipeline

pipeline = Pipeline(reader, writer)
pipeline.execute()
```

## Format Adapters

### Reader

Base class for reading data.

```python
from ouroboros.core.adapter import Reader

class MyReader(Reader):
    def read(self, path: str) -> Iterable[dict]:
        ...
```

### Writer

Base class for writing data.

```python
from ouroboros.core.adapter import Writer

class MyWriter(Writer):
    def write(self, path: str, data: Iterable[dict]) -> None:
        ...
```

## See Also

- [formats](../formats/overview.md)