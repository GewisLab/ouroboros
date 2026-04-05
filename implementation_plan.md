# Ouroboros 开源项目开发方案与架构设计

## 1. 现状剖析与改版背景

通过对当前 `src/ouroboros` 代码库的分析，目前的 Ouroboros 已经具备了一个轻量级的 MVP基础：
- **架构模式**：采用基于 Adapter 的星型转换模式，通过共享的 Intermediate Representation (IR, 即 `models.py` 中的 Pydantic 对象) 来避免 $M \times N$ 次转换的指数爆炸，变成了 $M+N$ 种 Adapter 插件的开发。
- **CLI 设计**：使用了 `click` 构建了一套简单的命令行界面（`ouroboros`）。
- **当前瓶颈**：目前的 IR（`ImageInfo`, `BBox`, `Category`, `Annotation`）深度绑定了**计算机视觉领域的 2D 目标检测任务**，且目前 `engine.py` 内部直接将全部数据读入内存进行转换处理。
  
为了满足未来全面支持：
- **NLP领域**（JSON、TXT处理、实体抽取、序列标注等）
- **大模型/SFT格式**（Parquet, WebDataset, QA格式）
- **通用存储及历史格式**（NPY, H5, SQL DB）

我们需要在现在的架构基础上进行**系统级的重构升级**，将内存模型转换为**流式(streaming)按步加载模型**，将 CV 专用的 IR 升级为**多模态的统一数据表示 schema**，将简单的格式互相转换功能升级为带数据清洗和生命周期管理的完整处理引擎。

---

## 2. 用户审核项 (User Review Required)

> [!CAUTION]
> **开发团队确认：技术栈依赖选型**
> 为了支持流式读取和海量数据：
> 1. 我们是否需要将底层数据结构**强依赖**于 `Apache Arrow` (以获得极致的零拷贝性能并天然对接 Parquet 格式)？ 还是继续使用原生的 **Python Dicts/Generators** 搭配 Pydantic 以保持项目依赖足够极简？
> 2. 当用户涉及如 `.npy` 矩阵、`.h5` 或者音频和图像原始张量数据结构时，未来的组件是否需要顺带处理图像 Resize / 声道变换等内容提取？还是说我们的工具仅仅用于转换 Meta 信息/Label标签格式？

---

## 3. 拟引入的新核心架构 (Proposed Changes)

为了实现“万物皆可转”的强大兼容性，系统需要全面划分为以下核心模块层级：

### 3.1 统一中间表示层 (Unified Intermediate Representation - UIR)
参考 Arrow Data / HuggingFace Dataset 的底层逻辑构建通用 Schema 模型：
- **Record 通用模型**：每条数据抽象为一个个 `Record` 实例，包含 `Metadata` 和多态特征字段的 `Payload`。
- **Modality Mixin (模态拓展抽象类)**：
  - **CV Record**：包含 Image (File Path 或 base64 Bytes), Annotations (BBox, Polygon, Segmentation, Keypoints)。
  - **NLP Record**：包含 Text, Tokens, Spans, Intent/NER Entities。
  - **SFT/LLM Record**：基于微调任务特化，如 System_prompt, Instruction, Input, Response, ConversationHistory。
- **延迟加载与序列化**：内部通过 `Iterable[Record]` 或 Arrow Batch 构建数据池，防止遇到动辄数百 GB 级别数据集时触发 OOM 崩溃。

### 3.2 插件化的协议适配层 (Adapter Engine)
对于现存的 Adapter 层（目前的 `ouroboros/adapters`），进行职责分离设计：
- **Reader (读取协议)**：必须提供 `read_stream(path) -> Iterable[Record]` 接口，负责将不同来源解码并映射为通用 Ouroboros Record 流。
  - *例如 DB Reader:* 连接 SQL，游标流式 `fetchall()` 产生 Record。
  - *例如 WebDataset/Parquet Reader:* 将存储分块读取映射为内部 `Iterator`。
- **Writer (写入协议)**：必须提供 `write_stream(stream: Iterable[Record], path)` 接口，迭代不断消耗 Record 并落盘为目标形态。
- **Plugin Registry 插件注册网络**：允许终端开发者利用 `@ouroboros.register_adapter(name="format", group="nlp")` 通过 Python entry_points 将私有数据格式转接进来，真正做到业务线免去重写 infra 的痛苦。

### 3.3 中间验证处理管道 (Data Processing Pipeline)
目前的 `Converter.__init__` 非常薄弱。因为数据经常伴随“清洗需求”，新引擎应该基于链式调用思想：
```mermaid
graph LR
    A[Source Reader] -->|Yields Records| B(Transform / Mapper Middleware)
    B -->|Filtered/Mapped Records| C(Check & Validate)
    C -->|Valid Records| D[Target Writer]
```
可以在 Pipeline 加入过滤器，例如丢弃异常 `area=0` 的 BBox, 清理 `length=0` 的异常文本文档，以及跨越 Enum Category 的映射关系。

---

## 4. 各大生态对接落地方案

### 计算机视觉 (CV)
- **支持标的**：COCO, YOLO, VOC, TFRecord, CVAT(XML), FiftyOne。
- **特性开发**：复用项目中现有的代码基础，加强对于纯图片目录、视频分解帧目录读取的自动侦测。核心挑战在于绝对坐标、相对归一化坐标的高效互转矩阵计算。

### 自然语言处理与微调数据集 (NLP & SFT)
- **支持标的**：JSONL, ShareGPT, Alpaca, IOB/BIO, Parquet。
- **特性开发**：需要强大的文本模板解码器引擎。支持将如 `[]` 对象形式的 Conversation Tree，平铺拆解为多轮单条的 QA 对；反向也可以根据 context-id 合并。

### 大文件结构与关系型存储 (Storage & Database)
- **支持标的**：NumPy (`npy`), HDF5 (`.h5`), SQLite, WebDataset 离线包。
- **特性开发**：基于指针偏移记录张量位置，绝不全部 Load 到内存，在转换为下游如 TFRecord 时走异步流式打包。

---

## 5. 项目代码重构路线与里程碑分解

建议按如下 4 个 Phase 进行渐进式重构，避免一次推翻所有代码导致跑不通。

### Phase 1: 基础设施改造与流式重构
- 提取并重构 `models.py`，建立能容纳 CV、NLP 的多态 `Record` 核心元组设计。
- 将 `engine.py` 内部的 `src_adapter.read()` 和 `dst_adapter.write()` 重写为基于 python `yield` 的迭代器方法（解决内存炸裂的源头问题）。
- 确保 `yolo` 和 `coco` 的互转逻辑迁移到新底层上并通过所有原有测试。

### Phase 2: NLP 及大模型范式加入
- 在 `adapters` 下创建 `chat_history/` 和 `nlp/` 模态相关的 Reader & Writer 开发。
- 加入对流行的 `alpaca` (json) 和 `sharegpt` (jsonl) 的读写适配代码。
- 开发对 HuggingFace 规范的 `Parquet` 文件结构（借助 `pyarrow`）的直接对接读取/保存支持。

### Phase 3: CLI 增强与 ETL 清洗中间件
- 为 `Converter` 主干搭建并入 `Middleware` 流清洗管道（Pipeline）。
- CLI （`ouroboros` 命令）支持更多操作，比如并不仅仅 `convert` 也可以支持通过 filter param 截断和过滤数据集，也可以实现多个 Json 的 Merge（如当前已存在的 `merge_json_datasets` 脚本并入主 CLI）。
- 加入 SQL Database 流式拉取数据的 Adapter 组件。

### Phase 4: 文档引擎铺陈与开源规范构建
- 基于 `MkDocs` 建立漂亮的文档体系，介绍自定义数据源接入的 Plugin 教程。
- 完成对 Python Pypi 发布的 CI/CD 集成。

---

## 6. 代码组织重构预览 (Directory Architecture)

```diff
- src/ouroboros/models.py
- src/ouroboros/engine.py
- src/ouroboros/adapters/coco.py
- src/ouroboros/adapters/yolo.py

+ src/ouroboros/core/record.py          # 多模态 Record (IR) 基础类库
+ src/ouroboros/core/registry.py        # Adapter 注册中心
+ src/ouroboros/engine/pipeline.py      # 流式迭代清洗与转换执行引擎

+ src/ouroboros/adapters/cv/
+   ├── __init__.py
+   ├── coco.py
+   └── yolo.py
+ src/ouroboros/adapters/llm/
+   ├── __init__.py
+   ├── alpaca.py
+   ├── sharegpt.py
+   └── parquet_reader.py
+ src/ouroboros/adapters/science/
+   ├── np_h5.py
+ src/ouroboros/transforms/             # 用于数据过滤、类别 ID 映射的组建类
```

## 7. 验证计划 (Verification Plan)

- **Automated Tests**: 针对改写后的 UIR (中间格式层)，分别写 mock 数据使用 `pytest` 跑 OOM 与内存吃紧压力测试。
- **Manual Verification**: 新版引擎发布后，尝试将真实的包含 100,000 张图及标注的 COCO json 在低配计算平台上进行流式 convert 为 yolo 并对比峰值内存占用。
