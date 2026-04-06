# Ouroboros AI 开发者指南

> 本指南面向 AI 助手（如 Claude、Copilot 等），帮助生成符合 Ouroboros 架构规范的代码。

---

## 一、架构概述

Ouroboros 是一个数据集格式转换框架，核心思想是**通用中间表示**：

```
原始格式 → UniversalDataset → 目标格式
```

所有转换器都通过 `UniversalDataset` 进行中间转换，确保：
- 格式解耦
- 流式处理支持
- 类型安全

---

## 二、核心组件

### 2.1 BaseConverter

所有格式转换器必须继承 `BaseConverter`：

```python
from ouroboros.core.base import BaseConverter

class MyFormatConverter(BaseConverter):
    format_name = "my_format"  # 格式唯一标识

    def to_universal(self, source: Path) -> UniversalDataset:
        # 将原始格式转换为 UniversalDataset
        ...

    def from_universal(self, dataset: UniversalDataset, target: Path):
        # 将 UniversalDataset 转换为目标格式
        ...
```

### 2.2 UniversalDataset

标准化的数据集格式：

```python
from ouroboros.core.universal import UniversalDataset

dataset = UniversalDataset(schema=schema, data_path=path)

# 核心属性
dataset.num_images      # 图像数量
dataset.num_annotations  # 标注数量
dataset.num_categories  # 类别数量

# 核心方法
dataset.filter(category_ids=[1, 2])  # 过滤
dataset.transform(func)             # 转换
dataset.split([0.8, 0.2])          # 分割
```

### 2.3 Pydantic Schema

定义数据结构：

```python
from ouroboros.schema.annotation import BoundingBox, Annotation, Category, Image

# 边界框
bbox = BoundingBox(x=10, y=20, width=100, height=50)

# 标注
ann = Annotation(
    id=1,
    image_id=1,
    category_id=1,
    bbox=bbox,
    area=2000,
)
```

---

## 三、开发新格式转换器

### 3.1 步骤 1：创建转换器文件

在 `src/ouroboros/formats/` 创建 `{format}_converter.py`

### 3.2 步骤 2：实现转换器类

```python
"""My Format Converter - P1 新架构实现

基于 BaseConverter 的标准化接口实现。
"""

import json
from pathlib import Path
from typing import List, Dict, Any

from ouroboros.core.base import BaseConverter
from ouroboros.core.universal import UniversalDataset
from ouroboros.core.registry import ConverterRegistry
from ouroboros.core.exceptions import FormatError
from ouroboros.schema.annotation import BoundingBox, Annotation, Category, Image
from ouroboros.schema.dataset import UniversalDatasetSchema, DatasetMetadata


@ConverterRegistry.register("my_format")
class MyFormatConverter(BaseConverter):
    """My Format 转换器"""

    format_name = "my_format"
    file_extensions = [".json"]

    def to_universal(self, source: Path) -> UniversalDataset:
        # 1. 读取原始格式
        with open(source) as f:
            data = json.load(f)

        # 2. 转换为 Pydantic 模型
        categories = [Category(**cat) for cat in data.get("categories", [])]
        images = [Image(**img) for img in data.get("images", [])]
        annotations = [Annotation(**ann) for ann in data.get("annotations", [])]

        # 3. 构建 Schema
        schema = UniversalDatasetSchema(
            metadata=DatasetMetadata(name=source.stem),
            images=images,
            annotations=annotations,
            categories=categories,
        )

        # 4. 返回 UniversalDataset
        return UniversalDataset(schema=schema, data_path=source.parent)

    def from_universal(self, dataset: UniversalDataset, target: Path) -> None:
        # 1. 从 UniversalDataset 提取数据
        coco_data = {
            "categories": [cat.model_dump() for cat in dataset.schema.categories],
            "images": [img.model_dump() for img in dataset.schema.images],
            "annotations": [ann.model_dump() for ann in dataset.schema.annotations],
        }

        # 2. 写入目标格式
        with open(target, "w") as f:
            json.dump(coco_data, f, indent=2)
```

### 3.3 步骤 3：注册转换器

使用装饰器注册：
```python
@ConverterRegistry.register("my_format", aliases=["my"])
class MyFormatConverter(BaseConverter):
    ...
```

### 3.4 步骤 4：更新导出

在 `src/ouroboros/formats/__init__.py` 添加导出：
```python
from ouroboros.formats.my_format_converter import MyFormatConverter
```

---

## 四、数据模型规范

### 4.1 BoundingBox

```python
class BoundingBox(BaseModel):
    x: float       # 左上角 X 坐标
    y: float       # 左上角 Y 坐标
    width: float    # 宽度
    height: float   # 高度
```

### 4.2 Annotation

```python
class Annotation(BaseModel):
    id: int                    # 标注 ID
    image_id: int             # 图像 ID
    category_id: int          # 类别 ID
    bbox: Optional[BoundingBox]  # 边界框
    area: Optional[float]      # 面积
    is_crowd: bool = False    # 是否为人群
    segmentation: Optional[List[List[float]]] = None  # 分割多边形
    keypoints: Optional[List[Keypoint]] = None  # 关键点
```

### 4.3 Category

```python
class Category(BaseModel):
    id: int              # 类别 ID
    name: str           # 类别名称
    supercategory: Optional[str] = None  # 父类别
```

### 4.4 Image

```python
class Image(BaseModel):
    id: int           # 图像 ID
    file_name: str    # 文件名
    width: int        # 宽度
    height: int       # 高度
```

---

## 五、错误处理

### 5.1 异常类

| 异常类 | 用途 |
|--------|------|
| `DependencyError` | 可选依赖未安装 |
| `FormatError` | 格式错误 |
| `ValidationError` | 验证失败 |
| `PipelineError` | 管道执行错误 |

### 5.2 使用示例

```python
from ouroboros.core.exceptions import FormatError

def validate(self, source: Path) -> bool:
    if not source.exists():
        raise FormatError(f"文件不存在: {source}", self.format_name)

    if source.suffix.lower() not in self.file_extensions:
        raise FormatError(
            f"期望扩展名: {self.file_extensions}",
            self.format_name
        )

    return True
```

---

## 六、依赖管理

### 6.1 声明可选依赖

```python
@property
def dependencies(self) -> List[str]:
    """COCO 格式的可选依赖"""
    return ["pycocotools"]
```

### 6.2 安全导入

```python
from ouroboros.formats.utils import safe_import, require_dependency

# 安全导入，失败返回 None
cv2 = safe_import("cv2")

# 必须依赖，失败抛出友好异常
require_dependency("pydantic")
```

---

## 七、流式处理

### 7.1 StreamManager

```python
from ouroboros.core.stream import StreamManager

stream = StreamManager(batch_size=32, num_workers=4)

for batch in stream.batch_process(data_iterator):
    # 处理批量数据
    ...
```

### 7.2 批量迭代

```python
for batch in dataset.batch_iter(batch_size=32):
    # 处理批量记录
    ...
```

---

## 八、测试要求

### 8.1 Round-trip 测试

验证 A → UniversalDataset → A 的数据一致性：

```python
def test_my_format_roundtrip(self, tmp_path):
    # 创建测试数据
    source = tmp_path / "test.json"

    # 转换
    converter = MyFormatConverter()
    universal = converter.to_universal(source)

    # 还原
    target = tmp_path / "output.json"
    converter.from_universal(universal, target)

    # 验证
    result = converter.to_universal(target)
    assert result.num_annotations == universal.num_annotations
```

### 8.2 格式检测测试

```python
def test_detect_format(self, sample_file):
    converter = MyFormatConverter()
    assert converter.detect_format(sample_file) == True
```

---

## 九、CLI 集成

### 9.1 注册为可用格式

通过 `@ConverterRegistry.register` 注册后，CLI 自动识别：

```bash
ouroboros convert input.json output.yaml --dst my_format
```

### 9.2 管道配置

在 `pipeline.yaml` 中使用：

```yaml
steps:
  - name: load
    action: load
    params:
      format: my_format
      path: ./data/
  - name: save
    action: save
    params:
      format: coco
      path: ./output/
```

---

## 十、参考实现

- [CocoConverter](../../src/ouroboros/formats/coco_converter.py) - COCO 格式转换器
- [BaseConverter](../../src/ouroboros/core/base.py) - 转换器基类
- [UniversalDataset](../../src/ouroboros/core/universal.py) - 通用中间表示

---

## 十一、常见问题

### Q: 何时使用 UniversalDataset，何时直接使用 Pydantic 模型？

**A:**
- 使用 `UniversalDataset`：需要流式处理、批量操作、过滤分割时
- 直接使用 Pydantic 模型：简单数据转换，不需要框架功能时

### Q: 如何处理大文件？

**A:**
- 使用流式读取：实现 `read_stream()` 方法
- 使用 `StreamManager` 批处理
- 使用 `batch_iter()` 分批迭代

### Q: 多个格式之间的映射关系？

**A:**
- 所有转换都通过 `UniversalDataset` 作为中介
- 例如 YOLO → COCO：YOLO → UniversalDataset → COCO
