# NLP / LLM / SFT Formats

## Alpaca

Instruction tuning format.

**File extension:** `.json`

**Structure:**
```json
{
  "instruction": "...",
  "input": "...",
  "output": "..."
}
```

## ShareGPT

Multi-turn conversation format.

**File extension:** `.jsonl`

**Structure:**
```jsonl
{"conversations": [{"from": "human", "value": "..."}, {"from": "gpt", "value": "..."}]}
```

## Parquet

HuggingFace columnar format.

**File extension:** `.parquet`

## WebDataset

TAR-based web dataset format.

**File extension:** `.tar`

## IOB/BIO

NER sequence labeling format.

**File extension:** `.iob`, `.bio`