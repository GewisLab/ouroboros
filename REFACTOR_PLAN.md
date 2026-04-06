# Ouroboros 重构规划方案

> 版本：v0.1.0 → v0.2.0
> 更新日期：2026-04-06

---

## 一、背景与目标

### 1.1 为什么需要重构

当前 Ouroboros 是一个"写死的转换器"，AI 生成的代码难以复用，扩展新格式需要修改核心代码。为了让 AI 更高效、准确地利用 Ouroboros 生成代码，需要将其重构为"AI 友好的数据编排框架"。

### 1.2 重构目标

- **标准化接口**：定义 UniversalDataset 中间表示和 BaseConverter 抽象基类
- **组件化解耦**：插件化架构，按需加载依赖
- **类型安全**：全面使用 Pydantic 进行数据建模
- **声明式配置**：支持 YAML 配置文件

### 1.3 重构前后对比

| 维度 | 重构前 | 重构后 |
|------|--------|--------|
| **新格式开发** | 修改核心代码 | 只需实现 BaseConverter |
| **AI 生成代码** | 一次性脚本 | 可复用插件 |
| **依赖管理** | 全量安装 | 按需安装 |
| **类型安全** | Dict/Any | Pydantic + 类型提示 |
| **CLI 使用** | 复杂参数 | YAML 配置或管道 |
| **测试** | 手动编写 | Round-trip 自动验证 |

---

## 二、架构设计

### 2.1 核心思想：通用中间表示

引入"通用中间表示"，让 AI 只需要编写如何把特定格式映射到 UniversalDataset 的代码。

```
重构前：csv_reader -> json_writer
重构后：csv_reader -> UniversalDataset -> json_writer
```

### 2.2 目标目录结构

```
src/ouroboros/
├── core/
│   ├── __init__.py
│   ├── base.py              # P0 - ABC 抽象基类
│   ├── universal.py          # P0 - 通用中间表示
│   ├── schema.py            # P0 - Pydantic 数据模型
│   ├── stream.py            # P0 - 流式处理核心
│   ├── registry.py          # P1 - 插件注册表
│   ├── pipeline.py          # P2 - 管道编排
│   └── exceptions.py         # P0 - 统一异常
├── formats/                  # P1 - 插件化改造
│   ├── __init__.py
│   ├── base.py              # P1 - 格式基类（重构后）
│   └── plugins/             # P1 - 插件目录
├── schema/                   # P0 - 数据模型
│   ├── __init__.py
│   ├── annotation.py        # P0 - 标注数据结构
│   ├── dataset.py           # P0 - 数据集结构
│   └── types.py             # P0 - 类型定义
└── plugins/                 # P1 - 用户插件目录
```

---

## 三、重构任务详细规划

### 🎯 P0 - 核心基础设施（必须做）

**目标：建立 AI 理解的"通用语"**

#### 3.1.1 UniversalDataset 通用中间表示

```python
# src/ouroboros/core/universal.py
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Iterator
import pyarrow as pa

@dataclass
class UniversalDataset:
    """通用中间表示，类 PyArrow Table 的标准化数据结构"""

    schema: "DatasetSchema"
    batches: List[pa.RecordBatch] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __iter__(self) -> Iterator[Dict[str, Any]]:
        """流式迭代"""
        for batch in self.batches:
            for i in range(batch.num_rows):
                yield batch.to_pydict()

    def to_pandas(self) -> "pd.DataFrame":
        """转换为 Pandas DataFrame"""
        ...

    @classmethod
    def from_pandas(cls, df: "pd.DataFrame", schema: "DatasetSchema") -> "UniversalDataset":
        ...
```

#### 3.1.2 BaseConverter ABC 抽象基类

```python
# src/ouroboros/core/base.py
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Union

from ouroboros.core.universal import UniversalDataset

class BaseConverter(ABC):
    """所有格式转换器的基类"""

    @property
    @abstractmethod
    def format_name(self) -> str:
        """格式名称，如 'coco', 'yolo', 'alpaca'"""
        pass

    @property
    def file_extensions(self) -> List[str]:
        """支持的文件扩展名"""
        return []

    @property
    def dependencies(self) -> List[str]:
        """所需的可选依赖，如 ['cv2', 'numpy']"""
        return []

    @abstractmethod
    def to_universal(self, source: Union[str, Path]) -> UniversalDataset:
        """将任意格式转换为通用中间格式"""
        pass

    @abstractmethod
    def from_universal(self, dataset: UniversalDataset, target: Union[str, Path]) -> None:
        """将通用中间格式转换为任意格式"""
        pass

    def validate(self, source: Union[str, Path]) -> bool:
        """验证格式是否合法"""
        return True

    def detect_format(self, path: Union[str, Path]) -> bool:
        """自动检测是否为该格式"""
        ...
```

#### 3.1.3 Pydantic Schema 定义

```python
# src/ouroboros/schema/annotation.py
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class BoundingBox(BaseModel):
    """边界框"""
    x: float = Field(..., description="左上角 X 坐标")
    y: float = Field(..., description="左上角 Y 坐标")
    width: float = Field(..., description="宽度")
    height: float = Field(..., description="高度")

    class Config:
        frozen = True

class Annotation(BaseModel):
    """标注记录"""
    id: int
    image_id: int
    category_id: int
    bbox: BoundingBox
    area: Optional[float] = None
    is_crowd: bool = False
    segmentation: Optional[List[List[float]]] = None
    keypoints: Optional[List[float]] = None

    class Config:
        frozen = True

class Category(BaseModel):
    """类别定义"""
    id: int
    name: str
    supercategory: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

class Image(BaseModel):
    """图像元数据"""
    id: int
    file_name: str
    width: int
    height: int
    license: Optional[int] = None
    coco_url: Optional[str] = None
```

```python
# src/ouroboros/schema/dataset.py
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from ouroboros.schema.annotation import Image, Annotation, Category

class DatasetMetadata(BaseModel):
    """数据集元信息"""
    name: str = Field(..., description="数据集名称")
    version: str = Field(default="1.0", description="版本号")
    description: Optional[str] = None
    author: Optional[str] = None
    license: Optional[str] = None

class UniversalDatasetSchema(BaseModel):
    """通用数据集 schema"""
    metadata: DatasetMetadata
    images: List[Image] = Field(default_factory=list)
    annotations: List[Annotation] = Field(default_factory=list)
    categories: List[Category] = Field(default_factory=list)
    custom: Dict[str, Any] = Field(default_factory=dict)
```

#### 3.1.4 StreamManager 流式处理核心

```python
# src/ouroboros/core/stream.py
from typing import Iterator, List, Callable, Optional
from pathlib import Path
import multiprocessing as mp
from concurrent.futures import ThreadPoolExecutor

class StreamManager:
    """流式处理管理器"""

    def __init__(
        self,
        batch_size: int = 32,
        num_workers: int = 1,
        use_threads: bool = False
    ):
        self.batch_size = batch_size
        self.num_workers = num_workers
        self.use_threads = use_threads

    def process(
        self,
        data: Iterator,
        transform: Optional[Callable] = None
    ) -> Iterator:
        """流式处理数据"""
        if self.num_workers > 1:
            return self._parallel_process(data, transform)
        return self._sequential_process(data, transform)

    def _sequential_process(self, data: Iterator, transform: Callable) -> Iterator:
        batch = []
        for item in data:
            batch.append(item)
            if len(batch) >= self.batch_size:
                yield from transform(batch) if transform else batch
                batch = []
        if batch:
            yield from transform(batch) if transform else batch

    def _parallel_process(self, data: Iterator, transform: Callable) -> Iterator:
        """并行处理"""
        ...
```

#### 3.1.5 统一异常类

```python
# src/ouroboros/core/exceptions.py
class OuroborosError(Exception):
    """基础异常"""
    pass

class DependencyError(OuroborosError):
    """依赖缺失异常"""
    def __init__(self, package: str, extra: str = None):
        msg = f"请运行: pip install ouroboros[{extra}]" if extra else f"请安装: {package}"
        super().__init__(msg)

class FormatError(OuroborosError):
    """格式错误异常"""
    pass

class ValidationError(OuroborosError):
    """验证失败异常"""
    pass
```

---

### 🎯 P1 - 插件化系统

**目标：解耦依赖，自动发现**

#### 3.2.1 动态导入机制

```python
# src/ouroboros/formats/utils.py
def safe_import(module_name: str, package: str = None):
    """安全导入可选依赖"""
    try:
        return __import__(module_name, fromlist=[package])
    except ImportError:
        return None

def require_dependency(package: str, extra: str = None):
    """检查依赖，不存在则抛出友好异常"""
    if safe_import(package) is None:
        raise DependencyError(package, extra)
```

#### 3.2.2 插件注册表

```python
# src/ouroboros/core/registry.py
from typing import Dict, Type, List
from ouroboros.core.base import BaseConverter

class ConverterRegistry:
    """转换器注册表"""

    _converters: Dict[str, Type[BaseConverter]] = {}

    @classmethod
    def register(cls, format_name: str, converter_class: Type[BaseConverter]):
        """注册转换器"""
        cls._converters[format_name] = converter_class

    @classmethod
    def get(cls, format_name: str) -> Type[BaseConverter]:
        """获取转换器类"""
        return cls._converters.get(format_name.lower())

    @classmethod
    def list_formats(cls) -> List[str]:
        """列出所有已注册格式"""
        return list(cls._converters.keys())

    @classmethod
    def load_from_entry_points(cls):
        """从 entry points 加载插件"""
        from importlib.metadata import entry_points
        eps = entry_points(group="ouroboros.converters")
        for ep in eps:
            cls.register(ep.name, ep.load())
```

#### 3.2.3 入口点配置

```toml
# pyproject.toml
[project.entry-points."ouroboros.converters"]
coco = "ouroboros.formats.coco:CocoConverter"
yolo = "ouroboros.formats.yolo:YoloConverter"
voc = "ouroboros.formats.voc:VOCConverter"
alpaca = "ouroboros.formats.alpaca:AlpacaConverter"
sharegpt = "ouroboros.formats.sharegpt:ShareGPTConverter"
parquet = "ouroboros.formats.parquet:ParquetConverter"
csv = "ouroboros.formats.csv:CSVConverter"
json = "ouroboros.formats.json:JSONConverter"
```

#### 3.2.4 重构 COCO 作为参考实现

```python
# src/ouroboros/formats/coco.py
from pathlib import Path
from typing import Union, List
from ouroboros.core.base import BaseConverter
from ouroboros.core.universal import UniversalDataset
from ouroboros.core.schema import UniversalDatasetSchema
from ouroboros.schema.annotation import Image, Annotation, Category

class CocoConverter(BaseConverter):
    """COCO 格式转换器"""

    format_name = "coco"
    file_extensions = [".json"]
    dependencies = ["pycocotools"]  # 可选依赖

    def to_universal(self, source: Union[str, Path]) -> UniversalDataset:
        """COCO JSON -> UniversalDataset"""
        import json
        with open(source) as f:
            coco_data = json.load(f)

        # 转换为标准 schema
        schema = UniversalDatasetSchema(
            metadata={"name": "coco", "version": "1.0"},
            images=[Image(**img) for img in coco_data.get("images", [])],
            annotations=[Annotation(**ann) for ann in coco_data.get("annotations", [])],
            categories=[Category(**cat) for cat in coco_data.get("categories", [])]
        )

        return UniversalDataset(schema=schema)

    def from_universal(self, dataset: UniversalDataset, target: Union[str, Path]) -> None:
        """UniversalDataset -> COCO JSON"""
        import json
        coco_data = {
            "images": [img.model_dump() for img in dataset.schema.images],
            "annotations": [ann.model_dump() for ann in dataset.schema.annotations],
            "categories": [cat.model_dump() for cat in dataset.schema.categories]
        }
        with open(target, "w") as f:
            json.dump(coco_data, f, indent=2)
```

---

### 🎯 P2 - 声明式 CLI

**目标：YAML 配置，管道化**

#### 3.3.1 YAML 管道配置

```yaml
# pipeline.yaml
version: "1.0"
name: "coco-to-yolo-pipeline"

steps:
  - name: "load_coco"
    action: "load"
    params:
      format: coco
      path: "./data/train.json"

  - name: "filter_categories"
    action: "transform"
    params:
      type: "filter"
      expression: "category in ['cat', 'dog']"

  - name: "convert_to_yolo"
    action: "transform"
    params:
      type: "map_category"
      mapping:
        cat: 0
        dog: 1

  - name: "save_yolo"
    action: "save"
    params:
      format: yolo
      path: "./data/yolo_labels/"
```

#### 3.3.2 Pipeline 执行器

```python
# src/ouroboros/core/pipeline.py
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class PipelineStep(BaseModel):
    """管道步骤"""
    name: str
    action: str  # load, transform, save
    params: Dict[str, Any]

class PipelineConfig(BaseModel):
    """管道配置"""
    version: str = "1.0"
    name: str = "pipeline"
    steps: List[PipelineStep]

class PipelineExecutor:
    """管道执行器"""

    def __init__(self, config: PipelineConfig):
        self.config = config
        self.registry = ConverterRegistry()

    def execute(self) -> None:
        """执行管道"""
        data = None
        for step in self.config.steps:
            if step.action == "load":
                data = self._load(step.params)
            elif step.action == "transform":
                data = self._transform(data, step.params)
            elif step.action == "save":
                self._save(data, step.params)
```

#### 3.3.3 CLI 管道支持

```bash
# Unix 风格管道
ouro load coco.json | ouro transform --filter "cat" | ouro save yolo/

# 或使用 YAML 配置
ouro run pipeline.yaml
```

---

### 🎯 P3 - 生态建设（可选）

| 任务 | 说明 |
|------|------|
| **Prompt 模板** | .cursorrules / AI开发者指南 |
| **Round-trip 测试** | 转换后能还原验证一致性 |
| **性能基准测试** | benchmark 工具 |
| **插件模板生成器** | AI 生成插件的脚手架 |

---

## 四、实施顺序

```
Week 1-2: P0 核心框架
  ├── universal.py - 通用中间表示
  ├── schema.py - Pydantic 数据模型
  ├── base.py - ABC 抽象基类
  ├── exceptions.py - 统一异常
  └── stream.py - 流式处理核心

Week 3-4: P1 插件化
  ├── utils.py - 动态导入
  ├── registry.py - 插件注册表
  ├── pyproject.toml entry-points
  └── 重构 COCO 作为参考

Week 5-6: P2 声明式 CLI
  ├── pipeline.yaml 配置支持
  ├── pipeline.py 执行器
  ├── 类型提示完善
  └── CLI 管道化

Week 7-8: P3 生态（可选）
  ├── Prompt 模板
  ├── 测试工具
  └── 文档优化
```

---

## 五、AI 开发指南模板

### .cursorrules

```
# Ouroboros 插件开发指南

## 核心原则
1. 必须继承 BaseConverter
2. 必须定义 format_name 属性
3. 必须实现 to_universal() 和 from_universal()
4. 使用 Pydantic 定义数据结构
5. 所有字段必须有类型标注

## 接口规范

### BaseConverter 必须实现
```python
class MyConverter(BaseConverter):
    format_name = "my_format"  # 必须：格式名称

    def to_universal(self, source: Path) -> UniversalDataset:
        # 必须：将自定义格式转为 UniversalDataset
        pass

    def from_universal(self, dataset: UniversalDataset, target: Path):
        # 必须：将 UniversalDataset 转为自定义格式
        pass
```

## 数据模型
- 使用 Pydantic BaseModel
- 使用 Field(..., description="...") 描述字段
- 参考 src/ouroboros/schema/

## 错误处理
- 依赖缺失时抛出 DependencyError("package", "extra")
- 使用 StreamManager 进行流式处理

## 参考实现
- src/ouroboros/formats/coco.py - COCO 格式
```

---

## 六、风险与注意事项

| 风险 | 缓解措施 |
|------|----------|
| 破坏兼容性 | 保持旧 API 作为别名，逐步迁移 |
| 工作量大 | 按 P0→P1→P2→P3 分阶段实施 |
| 性能下降 | StreamManager 使用懒加载和批量处理 |
| AI 生成代码质量 | 提供详细 Prompt 模板和参考实现 |

---

## 七、后续规划

1. **v0.2.0**: 完成 P0+P1 重构，插件化架构
2. **v0.3.0**: P2 声明式 CLI，YAML 配置
3. **v1.0.0**: 完善文档，生态建设
