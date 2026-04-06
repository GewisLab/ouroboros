"""CLI interface for Ouroboros."""

import sys
import json
import yaml
from pathlib import Path
from typing import Optional, List

import click

from ouroboros import __version__


@click.group()
@click.version_option(version=__version__, prog_name="ouroboros")
def main():
    """Ouroboros: A Swiss Army knife for dataset format conversion."""
    pass


@main.command()
@click.argument("input_path", type=click.Path(exists=True))
@click.argument("output_path", type=click.Path())
@click.option(
    "--src-format",
    "-s",
    help="Source format (auto-detected if not specified)",
)
@click.option(
    "--dst-format",
    "-d",
    help="Destination format",
    required=True,
)
@click.option(
    "--cat-map",
    "-m",
    type=click.Path(exists=True),
    help="Category mapping YAML file",
)
@click.option(
    "--min-area",
    type=float,
    default=0,
    help="Minimum annotation area to keep",
)
@click.option(
    "--labels",
    "-l",
    multiple=True,
    help="Filter by label(s)",
)
@click.option(
    "--workers",
    "-w",
    type=int,
    default=1,
    help="Number of parallel workers (default: 1, use 0 for auto)",
)
@click.option(
    "--threads",
    is_flag=True,
    default=False,
    help="Use threads instead of processes",
)
@click.option(
    "--progress",
    is_flag=True,
    default=False,
    help="Show progress bar during conversion",
)
@click.option(
    "--checkpoint-dir",
    type=click.Path(),
    default=None,
    help="Enable checkpointing with specified directory",
)
def convert(
    input_path: str,
    output_path: str,
    src_format: Optional[str],
    dst_format: str,
    cat_map: Optional[str],
    min_area: float,
    labels: tuple,
    workers: int,
    threads: bool,
    progress: bool,
    checkpoint_dir: str,
):
    """Convert annotation formats.

    Examples:

        ouroboros convert ./yolo_dataset ./coco_dataset --dst coco

        ouroboros convert ./dataset --dst yolo --src coco

        ouroboros convert ./sharegpt_data ./alpaca_data --dst alpaca

        ouroboros convert ./dataset ./output --dst coco --min-area 100

        ouroboros convert ./dataset ./output --dst yolo --labels cat dog
    """
    from ouroboros.engine import OuroborosEngine
    from ouroboros.core.scheduler import (
        AdaptiveScheduler,
        estimate_dataset_size,
        estimate_complexity,
        detect_io_bound,
        DatasetInfo,
    )

    input_p = Path(input_path)
    output_p = Path(output_path)

    try:
        engine = OuroborosEngine()

        filters = {}
        if min_area > 0:
            filters["min_area"] = min_area
        if labels:
            filters["labels"] = list(labels)

        if workers == 0:
            scheduler = AdaptiveScheduler()
            size_mb = estimate_dataset_size(input_p)
            complexity = estimate_complexity(input_p)
            is_io_bound = detect_io_bound(input_p)

            dataset_info = DatasetInfo(
                size_mb=size_mb,
                estimated_complexity=complexity,
                is_io_bound=is_io_bound,
            )
            workers = scheduler.calculate_optimal_workers(dataset_info)

        click.echo(f"Converting {input_path} -> {output_path}")
        click.echo(f"Format: {src_format or 'auto'} -> {dst_format}")
        if workers > 1:
            click.echo(f"Parallel workers: {workers} ({'threads' if threads else 'processes'})")
        if filters:
            click.echo(f"Filters: {filters}")

        if progress:
            click.echo(f"Progress: enabled")
            click.echo(f"Checkpoint: {'enabled (' + checkpoint_dir + ')' if checkpoint_dir else 'disabled'}")

        result = engine.convert(
            input_path=input_p,
            output_path=output_p,
            src_format=src_format,
            dst_format=dst_format,
            cat_map_path=Path(cat_map) if cat_map else None,
            filters=list(filters.values()) if filters else None,
            num_workers=workers,
            use_threads=threads,
            progress_callback=_ProgressCallback(progress) if progress else None,
            checkpoint_dir=checkpoint_dir,
        )

        click.echo(f"Converted {result.get('converted', 0)} samples")
        if result.get('errors', 0) > 0:
            click.echo(f"Errors: {result['errors']}")
        if result.get('skipped', 0) > 0:
            click.echo(f"Skipped: {result['skipped']}")
        if result.get('warnings', 0) > 0:
            click.echo(f"Warnings: {result['warnings']}")
        click.echo(f"Output saved to {output_p}")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


class _ProgressCallback:
    """Internal progress callback for CLI progress bar."""

    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self._pbar = None
        self._start_time = None

    def __call__(self, stats: dict) -> None:
        """Called by engine to report progress."""
        if not self.enabled:
            return

        total = stats.get('total', 0)
        processed = stats.get('processed', 0)
        errors = stats.get('errors', 0)
        rate = stats.get('rate', 0.0)

        if self._pbar is None:
            try:
                from tqdm import tqdm
                self._pbar = tqdm(total=total, desc="Converting", unit="rec")
                self._start_time = stats.get('start_time')
            except ImportError:
                self.enabled = False
                return

        self._pbar.n = processed
        self._pbar.set_postfix({
            'errors': errors,
            'rate': f'{rate:.1f} rec/s'
        })
        self._pbar.refresh()

        if processed >= total:
            self._pbar.close()
            self._pbar = None


@main.command()
@click.argument("datasets_file", type=click.Path(exists=True))
@click.argument("output_path", type=click.Path())
@click.option(
    "--format",
    "-f",
    "output_format",
    type=click.Choice(["coco", "yolo", "alpaca", "sharegpt"]),
    default="coco",
    help="Output format (default: coco)",
)
@click.option(
    "--cat-map",
    "-m",
    type=click.Path(exists=True),
    help="Global category ID mapping YAML file",
)
def merge(
    datasets_file: str,
    output_path: str,
    output_format: str,
    cat_map: Optional[str],
):
    """Merge multiple datasets into one.

    Datasets are specified in a YAML file:

        datasets:
          - path: ./dataset1
            format: coco
            categories: [1, 2, 3]
          - path: ./dataset2
            format: yolo

    Examples:

        ouroboros merge ./datasets.yaml ./merged_output

        ouroboros merge ./datasets.yaml ./output --format yolo
    """
    from ouroboros.engine import OuroborosEngine

    datasets_p = Path(datasets_file)
    output_p = Path(output_path)

    try:
        with open(datasets_p, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)

        datasets = config.get("datasets", [])
        if not datasets:
            click.echo("Error: No datasets found in configuration file", err=True)
            sys.exit(1)

        click.echo(f"Merging {len(datasets)} datasets...")
        click.echo(f"Output format: {output_format}")

        engine = OuroborosEngine()

        category_id_map = None
        if cat_map:
            with open(cat_map, "r", encoding="utf-8") as f:
                cat_data = yaml.safe_load(f)
                category_id_map = {
                    int(k): int(v) for k, v in cat_data.get("mapping", {}).items()
                }

        result = engine.merge(
            datasets=datasets,
            output_path=output_p,
            output_format=output_format,
            category_id_map=category_id_map,
        )

        click.echo(f"Merge complete!")
        click.echo(f"  Images: {result.get('images', 0)}")
        click.echo(f"  Annotations: {result.get('annotations', 0)}")
        click.echo(f"  Categories: {result.get('categories', 0)}")
        click.echo(f"Output saved to {output_p}")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@main.command()
@click.argument("input_path", type=click.Path(exists=True))
@click.argument("output_path", type=click.Path())
@click.option(
    "--src-format",
    "-s",
    help="Source format (auto-detected if not specified)",
)
@click.option(
    "--min-area",
    type=float,
    default=0,
    help="Minimum annotation area to keep",
)
@click.option(
    "--labels",
    "-l",
    multiple=True,
    help="Filter by label(s)",
)
def filter(
    input_path: str,
    output_path: str,
    src_format: Optional[str],
    min_area: float,
    labels: tuple,
):
    """Filter a dataset based on criteria.

    Examples:

        ouroboros filter ./dataset ./filtered --min-area 100

        ouroboros filter ./dataset ./filtered --labels cat dog

        ouroboros filter ./dataset ./output --min-area 50 --labels person car
    """
    from ouroboros.engine import OuroborosEngine

    input_p = Path(input_path)
    output_p = Path(output_path)

    try:
        engine = OuroborosEngine()

        filters = {}
        if min_area > 0:
            filters["min_area"] = min_area
        if labels:
            filters["labels"] = list(labels)

        if not filters:
            click.echo("Warning: No filters specified, data will be copied as-is")

        click.echo(f"Filtering {input_path} -> {output_path}")
        click.echo(f"Filters: {filters}")

        result = engine.filter_dataset(
            input_path=input_p,
            output_path=output_p,
            src_format=src_format,
            filters=filters if filters else None,
        )

        click.echo(f"Filter complete!")
        click.echo(f"  Processed: {result.get('processed', 0)}")
        click.echo(f"  Filtered: {result.get('filtered', 0)}")
        click.echo(f"  Errors: {result.get('errors', 0)}")
        click.echo(f"Output saved to {output_p}")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@main.command()
@click.argument("input_path", type=click.Path(exists=True))
@click.argument("output_path", type=click.Path())
@click.option(
    "--src-format",
    "-s",
    type=click.Choice(["sharegpt", "alpaca", "parquet"]),
    default="sharegpt",
    help="Source format (default: sharegpt)",
)
@click.option(
    "--dst-format",
    "-d",
    type=click.Choice(["alpaca", "sharegpt"]),
    default="alpaca",
    help="Destination format (default: alpaca)",
)
def flatten(
    input_path: str,
    output_path: str,
    src_format: str,
    dst_format: str,
):
    """Flatten or merge conversation data.

    Convert between multi-turn and single-turn formats:
    - sharegpt -> alpaca: Flatten multi-turn to single-turn
    - alpaca -> sharegpt: Merge single-turn to multi-turn

    Examples:

        ouroboros flatten ./conversations.jsonl ./data.json

        ouroboros flatten ./alpaca_data.json ./conversations.jsonl --dst sharegpt
    """
    from ouroboros.formats import (
        flatten_conversation,
        merge_conversations,
    )

    input_p = Path(input_path)
    output_p = Path(output_path)

    try:
        click.echo(f"Processing {input_path} -> {output_path}")
        click.echo(f"Transform: {src_format} -> {dst_format}")

        if src_format == "sharegpt" and dst_format == "alpaca":
            records = []
            with open(input_p, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        record = json.loads(line)
                        flattened = flatten_conversation(record)
                        if isinstance(flattened, list):
                            records.extend(flattened)
                        else:
                            records.append(flattened)

            with open(output_p, "w", encoding="utf-8") as f:
                json.dump(records, f, ensure_ascii=False, indent=2)

            click.echo(f"Flattened {len(records)} records")

        elif src_format == "alpaca" and dst_format == "sharegpt":
            with open(input_p, "r", encoding="utf-8") as f:
                records = json.load(f)

            conversations = []
            for record in records:
                conv = merge_conversations(record)
                conversations.append(conv)

            with open(output_p, "w", encoding="utf-8") as f:
                for conv in conversations:
                    f.write(json.dumps(conv, ensure_ascii=False) + "\n")

            click.echo(f"Merged {len(conversations)} records")

        else:
            raise ValueError(f"Unsupported transformation: {src_format} -> {dst_format}")

        click.echo(f"Output saved to {output_p}")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@main.command()
@click.argument("input_path", type=click.Path(exists=True))
@click.argument("output_path", type=click.Path())
@click.option(
    "--src-format",
    "-s",
    type=click.Choice(["coco", "yolo", "alpaca", "sharegpt", "sql", "csv", "text"]),
    help="Source format (auto-detected if not specified)",
)
@click.option(
    "--dst-format",
    "-d",
    type=click.Choice(["coco", "yolo", "alpaca", "sharegpt", "sql", "csv", "text"]),
    required=True,
    help="Destination format",
)
@click.option(
    "--db-uri",
    help="Database connection URI (for SQL format)",
)
@click.option(
    "--db-table",
    default="ouroboros_data",
    help="Database table name (for SQL format, default: ouroboros_data)",
)
def db(
    input_path: str,
    output_path: str,
    src_format: Optional[str],
    dst_format: str,
    db_uri: Optional[str],
    db_table: str,
):
    """Convert data to/from SQL databases.

    Examples:

        ouroboros db ./dataset ./output.db --dst sql --db-table my_data

        ouroboros db ./data.db ./dataset --src sql --dst coco
    """
    from ouroboros.engine import OuroborosEngine
    from ouroboros.formats import sql_to_coco, coco_to_sql, sql_to_alpaca, sql_to_sharegpt

    input_p = Path(input_path)
    output_p = Path(output_path)

    try:
        engine = OuroborosEngine()

        click.echo(f"Database operation: {input_path} -> {output_path}")
        click.echo(f"Format: {src_format or 'auto'} -> {dst_format}")

        if dst_format == "sql":
            if not db_uri:
                db_uri = str(output_p)
            if src_format is None or src_format == "coco":
                result = coco_to_sql(str(input_p), db_uri, db_table)
            else:
                engine.convert(
                    input_path=input_p,
                    output_path=output_p,
                    src_format=src_format,
                    dst_format="coco",
                )
                result = coco_to_sql(str(output_p / "_annotations.coco.json"), db_uri, db_table)

        elif src_format == "sql":
            if not db_uri:
                db_uri = str(input_p)
            if dst_format == "coco":
                result = sql_to_coco(db_uri, db_table, str(output_p / "_annotations.coco.json"))
            elif dst_format == "alpaca":
                result = sql_to_alpaca(db_uri, db_table, str(output_p))
            elif dst_format == "sharegpt":
                result = sql_to_sharegpt(db_uri, db_table, str(output_p))
            else:
                click.echo(f"Error: Unsupported SQL to {dst_format} conversion", err=True)
                sys.exit(1)
        else:
            engine.convert(
                input_path=input_p,
                output_path=output_p,
                src_format=src_format,
                dst_format=dst_format,
            )
            result = {"converted": "done"}

        click.echo(f"Operation complete: {result}")
        click.echo(f"Output saved to {output_p}")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@main.command()
@click.argument("input_path", type=click.Path(exists=True))
@click.option(
    "--format",
    "-f",
    "fmt",
    help="Format to validate (auto-detected if not specified)",
)
def validate(input_path: str, fmt: Optional[str]):
    """Validate data format and structure.

    Examples:

        ouroboros validate ./data.json --format alpaca

        ouroboros validate ./conversations.jsonl

        ouroboros validate ./dataset
    """
    from ouroboros.engine import OuroborosEngine

    input_p = Path(input_path)

    try:
        if fmt is None:
            engine = OuroborosEngine()
            fmt = engine._detect_format(input_p)

        click.echo(f"Validating {input_path}")
        click.echo(f"Format: {fmt}")

        if fmt == "alpaca":
            with open(input_p, "r", encoding="utf-8") as f:
                data = json.load(f)

            if not isinstance(data, list):
                click.echo("Error: Alpaca format should be a JSON array", err=True)
                sys.exit(1)

            required_fields = ["instruction", "output"]
            valid_count = 0
            for i, record in enumerate(data):
                if not isinstance(record, dict):
                    click.echo(f"Error: Record {i} is not a dictionary", err=True)
                    continue
                missing = [f for f in required_fields if f not in record]
                if missing:
                    click.echo(f"Warning: Record {i} missing fields: {missing}")
                else:
                    valid_count += 1

            click.echo(f"Valid records: {valid_count}/{len(data)}")

        elif fmt == "sharegpt":
            with open(input_p, "r", encoding="utf-8") as f:
                lines = f.readlines()

            valid_count = 0
            for i, line in enumerate(lines):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                    if "conversations" not in record:
                        click.echo(f"Warning: Record {i} missing 'conversations' field")
                    else:
                        valid_count += 1
                except json.JSONDecodeError:
                    click.echo(f"Error: Invalid JSON at line {i}", err=True)

            click.echo(f"Valid records: {valid_count}/{len(lines)}")

        elif fmt == "coco":
            import json as json_module
            if input_p.is_dir():
                coco_file = input_p / "_annotations.coco.json"
            else:
                coco_file = input_p

            with open(coco_file, "r", encoding="utf-8") as f:
                coco_data = json_module.load(f)

            required_keys = ["images", "annotations", "categories"]
            missing_keys = [k for k in required_keys if k not in coco_data]
            if missing_keys:
                click.echo(f"Error: Missing keys: {missing_keys}", err=True)
                sys.exit(1)

            click.echo(f"Images: {len(coco_data['images'])}")
            click.echo(f"Annotations: {len(coco_data['annotations'])}")
            click.echo(f"Categories: {len(coco_data['categories'])}")

        elif fmt == "parquet":
            try:
                import pyarrow.parquet as pq
                table = pq.read_table(input_p)
                click.echo(f"Rows: {table.num_rows}")
                click.echo(f"Columns: {list(table.schema.names)}")
            except ImportError:
                click.echo("Error: pyarrow is required for parquet validation", err=True)
                sys.exit(1)
            except Exception as e:
                click.echo(f"Error: {e}", err=True)
                sys.exit(1)

        elif fmt == "sql":
            try:
                import sqlite3
                conn = sqlite3.connect(str(input_p))
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = cursor.fetchall()
                click.echo(f"Tables: {[t[0] for t in tables]}")
                for table_name in tables:
                    t = table_name[0]
                    cursor.execute(f"SELECT COUNT(*) FROM {t}")
                    count = cursor.fetchone()[0]
                    click.echo(f"  - {t}: {count} rows")
                conn.close()
            except Exception as e:
                click.echo(f"Error: {e}", err=True)
                sys.exit(1)

        else:
            click.echo(f"Validation for {fmt} format is not yet implemented")

        click.echo("Validation complete")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@main.command()
def formats():
    """List supported annotation formats."""
    from ouroboros.engine import OuroborosEngine

    engine = OuroborosEngine()
    supported = engine.get_supported_formats()

    click.echo("Supported formats:")
    click.echo("")

    click.echo("  Computer Vision:")
    cv_formats = ["coco", "yolo", "cvat", "voc"]
    for fmt in cv_formats:
        if fmt in supported:
            caps = supported[fmt]
            reader_status = "read" if caps.get("reader") else "-"
            writer_status = "write" if caps.get("writer") else "-"
            click.echo(f"    - {fmt}: [{reader_status}/{writer_status}]")

    click.echo("")
    click.echo("  NLP / LLM / SFT:")
    nlp_formats = ["alpaca", "sharegpt", "parquet"]
    for fmt in nlp_formats:
        if fmt in supported:
            caps = supported[fmt]
            reader_status = "read" if caps.get("reader") else "-"
            writer_status = "write" if caps.get("writer") else "-"
            click.echo(f"    - {fmt}: [{reader_status}/{writer_status}]")

    click.echo("")
    click.echo("  Data Interchange:")
    data_formats = ["csv", "text"]
    for fmt in data_formats:
        if fmt in supported:
            caps = supported[fmt]
            reader_status = "read" if caps.get("reader") else "-"
            writer_status = "write" if caps.get("writer") else "-"
            click.echo(f"    - {fmt}: [{reader_status}/{writer_status}]")

    click.echo("")
    click.echo("  Database:")
    db_formats = ["sql"]
    for fmt in db_formats:
        if fmt in supported:
            caps = supported[fmt]
            reader_status = "read" if caps.get("reader") else "-"
            writer_status = "write" if caps.get("writer") else "-"
            click.echo(f"    - {fmt}: [{reader_status}/{writer_status}]")

    click.echo("")
    click.echo("  Folder Formats:")
    folder_formats = ["webdataset", "imagefolder", "audiofolder", "xml"]
    for fmt in folder_formats:
        if fmt in supported:
            caps = supported[fmt]
            reader_status = "read" if caps.get("reader") else "-"
            writer_status = "write" if caps.get("writer") else "-"
            click.echo(f"    - {fmt}: [{reader_status}/{writer_status}]")


@main.command()
def info():
    """Show Ouroboros version and configuration."""
    from ouroboros.engine import OuroborosEngine

    engine = OuroborosEngine()
    supported = engine.get_supported_formats()

    click.echo(f"Ouroboros version: {__version__}")
    click.echo(f"Total supported formats: {len(supported)}")

    cv_count = sum(1 for fmt in ["coco", "yolo", "cvat", "voc"] if fmt in supported)
    nlp_count = sum(1 for fmt in ["alpaca", "sharegpt", "parquet"] if fmt in supported)
    data_count = sum(1 for fmt in ["csv", "text"] if fmt in supported)
    db_count = sum(1 for fmt in ["sql"] if fmt in supported)

    click.echo(f"  - Computer Vision: {cv_count}")
    click.echo(f"  - NLP / LLM / SFT: {nlp_count}")
    click.echo(f"  - Data Interchange: {data_count}")
    click.echo(f"  - Database: {db_count}")
    click.echo(f"  - Folder Formats: 3 (webdataset, imagefolder, audiofolder)")


@main.command()
@click.argument("config_path", type=click.Path(exists=True))
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="只验证配置，不实际执行",
)
@click.option(
    "--workers",
    "-w",
    type=int,
    default=1,
    help="并行工作进程数 (default: 1)",
)
@click.option(
    "--threads",
    is_flag=True,
    default=False,
    help="使用线程而非进程",
)
def run(
    config_path: str,
    dry_run: bool,
    workers: int,
    threads: bool,
):
    """执行声明式管道配置。

    通过 YAML 配置文件定义数据处理流程。

    Examples:

        ouroboros run ./pipeline.yaml

        ouroboros run ./pipeline.yaml --dry-run

        ouroboros run ./pipeline.yaml --workers 4
    """
    from ouroboros.core.pipeline_config import load_pipeline_config
    from ouroboros.core.pipeline_executor import PipelineExecutor

    config_p = Path(config_path)

    try:
        click.echo(f"加载管道配置: {config_path}")
        config = load_pipeline_config(config_p)

        click.echo(f"管道名称: {config.name}")
        if config.description:
            click.echo(f"描述: {config.description}")
        click.echo(f"步骤数量: {len(config.steps)}")

        if dry_run:
            executor = PipelineExecutor(config)
            plan = executor.dry_run()
            click.echo("")
            click.echo("=== 执行计划 (Dry Run) ===")
            for i, step in enumerate(plan.get("steps", [])):
                click.echo(f"  {i + 1}. [{step['action']}] {step['name']}")
                for key, value in step.get("params", {}).items():
                    click.echo(f"       {key}: {value}")
            click.echo("")
            click.echo("Dry run 完成，未实际执行")
            return

        executor = PipelineExecutor(
            config=config,
            num_workers=workers,
            use_threads=threads,
        )

        click.echo("")
        result = executor.execute()

        click.echo("")
        click.echo("=== 执行结果 ===")
        click.echo(f"状态: {result['status']}")
        click.echo(f"管道: {result['name']}")
        click.echo(f"步骤数: {result['num_steps']}")
        for step_result in result.get("steps", []):
            status_icon = "✓" if step_result["status"] == "success" else "✗"
            click.echo(f"  {status_icon} [{step_result['action']}] {step_result['step']}: {step_result['status']}")

        click.echo("")
        click.echo("管道执行完成!")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


if __name__ == "__main__":
    main()


@main.command(name="convert-config")
@click.argument("config_path", type=click.Path(exists=True))
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="只验证配置，不实际执行",
)
def convert_config(
    config_path: str,
    dry_run: bool,
):
    """使用声明式配置文件执行转换。

    通过 YAML 配置文件定义转换参数，支持：
    - 配置组合与继承
    - 环境变量替换
    - 配置验证

    Examples:

        ouroboros convert-config ./configs/conversion.yaml

        ouroboros convert-config ./my_config.yaml --dry-run
    """
    from ouroboros.core.config import load_config, OuroborosConfig

    config_p = Path(config_path)

    try:
        click.echo(f"加载配置文件: {config_path}")
        config = load_config(config_p)

        click.echo(f"任务名称: {config.name}")
        if config.description:
            click.echo(f"描述: {config.description}")

        errors = config.validate()
        if errors:
            click.echo("配置验证失败:", err=True)
            for err in errors:
                click.echo(f"  - {err}", err=True)
            sys.exit(1)

        if dry_run:
            click.echo("")
            click.echo("=== 配置预览 (Dry Run) ===")
            click.echo(f"输入路径: {config.conversion.input_path}")
            click.echo(f"输出路径: {config.conversion.output_path}")
            click.echo(f"格式: {config.conversion.src_format} -> {config.conversion.dst_format}")
            click.echo(f"Workers: {config.processing.workers}")
            click.echo(f"Batch Size: {config.processing.batch_size}")
            click.echo(f"验证: {config.processing.validate}")
            if config.filters.labels:
                click.echo(f"Labels: {config.filters.labels}")
            if config.filters.min_area is not None:
                click.echo(f"Min Area: {config.filters.min_area}")
            click.echo("")
            click.echo("Dry run 完成，未实际执行")
            return

        from ouroboros.engine import OuroborosEngine

        engine = OuroborosEngine()

        click.echo("")
        click.echo(f"转换 {config.conversion.input_path} -> {config.conversion.output_path}")
        click.echo(f"格式: {config.conversion.src_format or 'auto'} -> {config.conversion.dst_format}")
        if config.processing.workers > 1:
            click.echo(f"Parallel workers: {config.processing.workers}")

        result = engine.convert(
            input_path=Path(config.conversion.input_path),
            output_path=Path(config.conversion.output_path),
            src_format=config.conversion.src_format if config.conversion.src_format != "auto" else None,
            dst_format=config.conversion.dst_format,
            num_workers=config.processing.workers,
            filters=[],
            progress_callback=None,
            checkpoint_dir=config.processing.checkpoint_dir,
        )

        click.echo("")
        click.echo(f"转换完成!")
        click.echo(f"  处理: {result.get('processed', 0)}")
        click.echo(f"  错误: {result.get('errors', 0)}")
        click.echo(f"  跳过: {result.get('skipped', 0)}")

    except FileNotFoundError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
