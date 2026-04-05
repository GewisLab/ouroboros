# CLI 命令

## convert

数据集格式转换。

```bash
ouroboros convert [输入] [输出] --dst [格式]
```

选项：
- `--dst 格式`：目标格式
- `--src 格式`：源格式（未指定时自动检测）
- `--workers N`：并行工作进程数
- `--threads`：使用线程而非进程

## merge

合并多个数据集。

```bash
ouroboros merge [输入文件列表] [输出] --format [格式]
```

## filter

过滤数据集记录。

```bash
ouroboros filter [输入] [输出] --filter [表达式]
```

## flatten

将多轮对话转换为单轮。

```bash
ouroboros flatten [输入] [输出] --dst [格式]
```

## db

SQL 数据库操作。

```bash
ouroboros db [操作] [参数]
```

## validate

验证数据格式。

```bash
ouroboros validate [输入] --format [格式]
```

## formats

列出所有支持的格式。

```bash
ouroboros formats
```

## info

显示版本信息。

```bash
ouroboros info
```