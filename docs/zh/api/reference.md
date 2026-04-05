# API 参考

## 核心类

### OuroborosEngine

格式转换的主引擎。

```python
from ouroboros.engine import OuroborosEngine

engine = OuroborosEngine()
```

#### 方法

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

数据处理管道。

```python
from ouroboros.core.pipeline import Pipeline

pipeline = Pipeline(reader, writer)
pipeline.execute()
```

## 格式适配器

### Reader

读取数据的基础类。

```python
from ouroboros.core.adapter import Reader

class MyReader(Reader):
    def read(self, path: str) -> Iterable[dict]:
        ...
```

### Writer

写入数据的基础类。

```python
from ouroboros.core.adapter import Writer

class MyWriter(Writer):
    def write(self, path: str, data: Iterable[dict]) -> None:
        ...
```

## 参见

- [格式](../formats/overview.md)