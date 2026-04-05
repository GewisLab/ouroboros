# CLI Commands

## convert

Convert between dataset formats.

```bash
ouroboros convert [INPUT] [OUTPUT] --dst [FORMAT]
```

Options:
- `--dst FORMAT`: Target format
- `--src FORMAT`: Source format (auto-detected if not specified)
- `--workers N`: Number of parallel workers
- `--threads`: Use threads instead of processes

## merge

Merge multiple datasets.

```bash
ouroboros merge [INPUTS] [OUTPUT] --format [FORMAT]
```

## filter

Filter dataset records.

```bash
ouroboros filter [INPUT] [OUTPUT] --filter [EXPRESSION]
```

## flatten

Convert multi-turn conversations to single-turn.

```bash
ouroboros flatten [INPUT] [OUTPUT] --dst [FORMAT]
```

## db

SQL database operations.

```bash
ouroboros db [OPERATION] [ARGS]
```

## validate

Validate data format.

```bash
ouroboros validate [INPUT] --format [FORMAT]
```

## formats

List all supported formats.

```bash
ouroboros formats
```

## info

Show version information.

```bash
ouroboros info
```