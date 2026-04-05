# NLP / LLM / SFT 格式

## Alpaca

指令微调格式。

**文件扩展名：** `.json`

**结构：**
```json
{
  "instruction": "...",
  "input": "...",
  "output": "..."
}
```

## ShareGPT

多轮对话格式。

**文件扩展名：** `.jsonl`

**结构：**
```jsonl
{"conversations": [{"from": "human", "value": "..."}, {"from": "gpt", "value": "..."}]}
```

## Parquet

HuggingFace 列式格式。

**文件扩展名：** `.parquet`

## WebDataset

基于 TAR 的网络数据集格式。

**文件扩展名：** `.tar`

## IOB/BIO

NER 序列标注格式。

**文件扩展名：** `.iob`、`.bio`