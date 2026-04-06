"""
High-performance data processing using Polars.

Provides vectorized operations for dataset transformations:
- LazyFrame for memory-efficient processing
- Vectorized filtering and mapping
- Batch conversion with arrow IPC
"""

from typing import Dict, Any, List, Optional, Callable, Iterator, Union
from pathlib import Path
from dataclasses import dataclass


def _check_polars():
    """Check if polars is available."""
    try:
        import polars as pl
        return pl
    except ImportError:
        raise ImportError(
            "Polars is required for high-performance processing. "
            "Install with: pip install polars"
        )


@dataclass
class PolarsDataset:
    """Wrapper for Polars LazyFrame with Ouroboros schema."""
    lazy_frame: 'pl.LazyFrame'
    schema: Dict[str, str]
    source_path: Optional[Path] = None


class PolarsConverter:
    """High-performance converter using Polars for vectorized operations.

    Usage:
        converter = PolarsConverter()
        df = converter.read_json("data.json")
        transformed = converter.normalize_bboxes(df, width=1920, height=1080)
        converter.write_parquet(transformed, "data.parquet")
    """

    def __init__(self):
        self._pl = _check_polars()

    def read_json(
        self,
        path: Union[str, Path],
        lazy: bool = True
    ) -> Union['pl.LazyFrame', 'pl.DataFrame']:
        """Read JSON file into Polars DataFrame.

        Args:
            path: Path to JSON file
            lazy: Use LazyFrame for memory efficiency

        Returns:
            Polars LazyFrame or DataFrame
        """
        path = Path(path)

        if path.suffix == ".jsonl":
            if lazy:
                return self._pl.scan_ndjson(str(path))
            return self._pl.read_ndjson(str(path))
        else:
            if lazy:
                return self._pl.scan_json(str(path))
            return self._pl.read_json(str(path))

    def read_parquet(
        self,
        path: Union[str, Path],
        lazy: bool = True
    ) -> Union['pl.LazyFrame', 'pl.DataFrame']:
        """Read Parquet file into Polars DataFrame.

        Args:
            path: Path to Parquet file
            lazy: Use LazyFrame for memory efficiency

        Returns:
            Polars LazyFrame or DataFrame
        """
        path = Path(path)
        if lazy:
            return self._pl.scan_parquet(str(path))
        return self._pl.read_parquet(str(path))

    def read_csv(
        self,
        path: Union[str, Path],
        lazy: bool = True,
        **kwargs
    ) -> Union['pl.LazyFrame', 'pl.DataFrame']:
        """Read CSV file into Polars DataFrame.

        Args:
            path: Path to CSV file
            lazy: Use LazyFrame for memory efficiency
            **kwargs: Additional arguments for read_csv

        Returns:
            Polars LazyFrame or DataFrame
        """
        path = Path(path)
        if lazy:
            return self._pl.scan_csv(str(path), **kwargs)
        return self._pl.read_csv(str(path), **kwargs)

    def write_parquet(
        self,
        df: Union['pl.LazyFrame', 'pl.DataFrame'],
        path: Union[str, Path],
        compression: str = "zstd"
    ) -> None:
        """Write DataFrame to Parquet file.

        Args:
            df: Polars DataFrame or LazyFrame
            path: Output path
            compression: Compression algorithm (zstd, snappy, gzip, lz4)
        """
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        if isinstance(df, self._pl.LazyFrame):
            df = df.collect()

        df.write_parquet(str(path), compression=compression)

    def normalize_bboxes(
        self,
        df: Union['pl.LazyFrame', 'pl.DataFrame'],
        width_col: str = "width",
        height_col: str = "height",
        x_col: str = "bbox_x",
        y_col: str = "bbox_y",
        w_col: str = "bbox_w",
        h_col: str = "bbox_h",
    ) -> 'pl.LazyFrame':
        """Normalize bounding boxes to [0, 1] range.

        Args:
            df: Polars DataFrame with bbox columns
            width_col: Column name for image width
            height_col: Column name for image height
            x_col: Column name for bbox x
            y_col: Column name for bbox y
            w_col: Column name for bbox width
            h_col: Column name for bbox height

        Returns:
            LazyFrame with normalized bboxes
        """
        if isinstance(df, self._pl.DataFrame):
            df = df.lazy()

        return df.with_columns([
            (self._pl.col(x_col) / self._pl.col(width_col)).alias(f"{x_col}_norm"),
            (self._pl.col(y_col) / self._pl.col(height_col)).alias(f"{y_col}_norm"),
            (self._pl.col(w_col) / self._pl.col(width_col)).alias(f"{w_col}_norm"),
            (self._pl.col(h_col) / self._pl.col(height_col)).alias(f"{h_col}_norm"),
        ])

    def filter_by_area(
        self,
        df: Union['pl.LazyFrame', 'pl.DataFrame'],
        min_area: float = 0,
        max_area: Optional[float] = None,
        w_col: str = "width",
        h_col: str = "height",
    ) -> 'pl.LazyFrame':
        """Filter annotations by bbox area.

        Args:
            df: Polars DataFrame
            min_area: Minimum bbox area (pixels or normalized)
            max_area: Maximum bbox area (None for no limit)
            w_col: Column name for width
            h_col: Column name for height

        Returns:
            Filtered LazyFrame
        """
        if isinstance(df, self._pl.DataFrame):
            df = df.lazy()

        area_expr = self._pl.col(w_col) * self._pl.col(h_col)

        if max_area is not None:
            return df.filter(
                (area_expr >= min_area) & (area_expr <= max_area)
            )
        return df.filter(area_expr >= min_area)

    def filter_by_category(
        self,
        df: Union['pl.LazyFrame', 'pl.DataFrame'],
        categories: List[int],
        cat_col: str = "category_id",
    ) -> 'pl.LazyFrame':
        """Filter by category IDs.

        Args:
            df: Polars DataFrame
            categories: List of category IDs to keep
            cat_col: Column name for category ID

        Returns:
            Filtered LazyFrame
        """
        if isinstance(df, self._pl.DataFrame):
            df = df.lazy()

        return df.filter(self._pl.col(cat_col).is_in(categories))

    def filter_by_labels(
        self,
        df: Union['pl.LazyFrame', 'pl.DataFrame'],
        labels: List[str],
        label_col: str = "label",
    ) -> 'pl.LazyFrame':
        """Filter by label names.

        Args:
            df: Polars DataFrame
            labels: List of label names to keep
            label_col: Column name for label

        Returns:
            Filtered LazyFrame
        """
        if isinstance(df, self._pl.DataFrame):
            df = df.lazy()

        return df.filter(self._pl.col(label_col).is_in(labels))

    def remap_category_ids(
        self,
        df: Union['pl.LazyFrame', 'pl.DataFrame'],
        mapping: Dict[int, int],
        cat_col: str = "category_id",
    ) -> 'pl.LazyFrame':
        """Remap category IDs according to mapping.

        Args:
            df: Polars DataFrame
            mapping: Dict mapping old_id -> new_id
            cat_col: Column name for category ID

        Returns:
            LazyFrame with remapped IDs
        """
        if isinstance(df, self._pl.DataFrame):
            df = df.lazy()

        mapping_expr = self._pl.when(
            self._pl.col(cat_col).is_in(mapping.keys())
        ).then(
            self._pl.col(cat_col).map_elements(lambda x: mapping.get(x, x))
        ).otherwise(
            self._pl.col(cat_col)
        )

        return df.with_columns(mapping_expr.alias(cat_col))

    def add_metadata(
        self,
        df: Union['pl.LazyFrame', 'pl.DataFrame'],
        metadata: Dict[str, Any],
    ) -> 'pl.LazyFrame':
        """Add metadata columns to DataFrame.

        Args:
            df: Polars DataFrame
            metadata: Dict of metadata to add

        Returns:
            LazyFrame with metadata columns
        """
        if isinstance(df, self._pl.DataFrame):
            df = df.lazy()

        return df.with_columns([
            self._pl.lit(v).alias(k) for k, v in metadata.items()
        ])

    def aggregate_annotations(
        self,
        df: Union['pl.LazyFrame', 'pl.DataFrame'],
        group_by: str = "image_id",
    ) -> 'pl.LazyFrame':
        """Aggregate annotations by image.

        Args:
            df: Polars DataFrame with annotations
            group_by: Column to group by (e.g., image_id)

        Returns:
            LazyFrame with aggregated annotations
        """
        if isinstance(df, self._pl.DataFrame):
            df = df.lazy()

        return df.group_by(group_by).agg([
            self._pl.col("*").count().alias("num_annotations"),
            self._pl.col("category_id").unique().alias("categories"),
        ])

    def to_dict(self, df: 'pl.LazyFrame') -> List[Dict[str, Any]]:
        """Convert LazyFrame to list of dicts.

        Args:
            df: Polars LazyFrame

        Returns:
            List of dictionaries
        """
        return df.collect().to_dicts()


class PolarsPipeline:
    """Pipeline for high-performance data transformation using Polars.

    Usage:
        pipeline = PolarsPipeline()
        pipeline.read("input.json")
        pipeline.filter(min_area=100)
        pipeline.transform(normalize=True)
        pipeline.write("output.parquet")
    """

    def __init__(self):
        self._pl = _check_polars()
        self._lazy_df: Optional['pl.LazyFrame'] = None
        self._source_path: Optional[Path] = None

    def read(
        self,
        path: Union[str, Path],
        format: str = "auto",
        **kwargs
    ) -> 'PolarsPipeline':
        """Read data from file.

        Args:
            path: Input file path
            format: Format (auto, json, jsonl, csv, parquet)
            **kwargs: Additional format-specific arguments

        Returns:
            self for chaining
        """
        path = Path(path)
        self._source_path = path

        if format == "auto":
            suffix = path.suffix.lower()
            if suffix == ".json":
                format = "json"
            elif suffix == ".jsonl":
                format = "jsonl"
            elif suffix == ".csv":
                format = "csv"
            elif suffix == ".parquet":
                format = "parquet"

        converter = PolarsConverter()

        if format == "json":
            self._lazy_df = converter.read_json(path, lazy=True)
        elif format == "jsonl":
            self._lazy_df = converter.read_json(path, lazy=True)
        elif format == "csv":
            self._lazy_df = converter.read_csv(path, lazy=True, **kwargs)
        elif format == "parquet":
            self._lazy_df = converter.read_parquet(path, lazy=True)
        else:
            raise ValueError(f"Unsupported format: {format}")

        return self

    def filter(
        self,
        min_area: Optional[float] = None,
        max_area: Optional[float] = None,
        categories: Optional[List[int]] = None,
        labels: Optional[List[str]] = None,
    ) -> 'PolarsPipeline':
        """Add filter operations to the pipeline.

        Args:
            min_area: Minimum bbox area
            max_area: Maximum bbox area
            categories: List of category IDs to keep
            labels: List of label names to keep

        Returns:
            self for chaining
        """
        if self._lazy_df is None:
            raise ValueError("No data loaded. Call read() first.")

        converter = PolarsConverter()

        if min_area is not None or max_area is not None:
            self._lazy_df = converter.filter_by_area(
                self._lazy_df, min_area, max_area
            )

        if categories:
            self._lazy_df = converter.filter_by_category(
                self._lazy_df, categories
            )

        if labels:
            self._lazy_df = converter.filter_by_labels(
                self._lazy_df, labels
            )

        return self

    def transform(
        self,
        normalize: bool = False,
        remap_categories: Optional[Dict[int, int]] = None,
    ) -> 'PolarsPipeline':
        """Add transformation operations to the pipeline.

        Args:
            normalize: Whether to normalize bboxes
            remap_categories: Category ID remapping dict

        Returns:
            self for chaining
        """
        if self._lazy_df is None:
            raise ValueError("No data loaded. Call read() first.")

        converter = PolarsConverter()

        if normalize:
            self._lazy_df = converter.normalize_bboxes(self._lazy_df)

        if remap_categories:
            self._lazy_df = converter.remap_category_ids(
                self._lazy_df, remap_categories
            )

        return self

    def write(
        self,
        path: Union[str, Path],
        format: str = "auto",
        **kwargs
    ) -> None:
        """Write data to file.

        Args:
            path: Output file path
            format: Output format (auto, parquet, csv)
            **kwargs: Additional format-specific arguments
        """
        if self._lazy_df is None:
            raise ValueError("No data loaded. Call read() first.")

        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        converter = PolarsConverter()

        if format == "auto":
            suffix = path.suffix.lower()
            if suffix == ".parquet":
                format = "parquet"
            elif suffix == ".csv":
                format = "csv"
            else:
                format = "parquet"

        if format == "parquet":
            compression = kwargs.get("compression", "zstd")
            converter.write_parquet(self._lazy_df, path, compression)
        elif format == "csv":
            df = self._lazy_df.collect()
            df.write_csv(str(path))
        else:
            raise ValueError(f"Unsupported format: {format}")

    def collect(self) -> 'pl.DataFrame':
        """Collect the lazy frame into a DataFrame.

        Returns:
            Polars DataFrame
        """
        if self._lazy_df is None:
            raise ValueError("No data loaded. Call read() first.")

        return self._lazy_df.collect()

    def to_dicts(self) -> List[Dict[str, Any]]:
        """Convert to list of dictionaries.

        Returns:
            List of record dicts
        """
        if self._lazy_df is None:
            raise ValueError("No data loaded. Call read() first.")

        return self._lazy_df.collect().to_dicts()
