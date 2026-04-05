"""
TFRecord format adapter for Ouroboros.

Provides read/write support for TensorFlow TFRecord files.
Commonly used for large-scale ML training datasets.
"""

import json
from typing import Dict, Any, List, Iterator, Optional, Union
from pathlib import Path

from ouroboros.core.adapter import ReaderBase, WriterBase


class TFRecordReader(ReaderBase):
    """Reader for TensorFlow TFRecord files.

    Supports reading TFRecord files with various feature types.
    """

    def __init__(
        self,
        path: str,
        featurespec: Optional[Dict[str, str]] = None,
    ):
        """Initialize the TFRecord reader.

        Args:
            path: path to the TFRecord file
            featurespec: feature specification dict
                e.g., {"image": "bytes", "label": "int", "id": "int"}
        """
        super().__init__()
        self.path = Path(path)
        self.featurespec = featurespec

    def _get_default_featurespec(self, record_bytes: bytes) -> Dict[str, str]:
        """Infer featurespec from a single record.

        Args:
            record_bytes: raw record bytes

        Returns:
            inferred feature specification
        """
        try:
            import tensorflow as tf
        except ImportError:
            raise ImportError("tensorflow is required for TFRecord support")

        from tensorflow.core.example import example_pb2

        example = example_pb2.Example()
        example.ParseFromString(record_bytes)

        features = example.features.feature
        spec = {}

        for key, feature in features.items():
            if feature.HasField("bytes_list"):
                spec[key] = "bytes"
            elif feature.HasField("int64_list"):
                spec[key] = "int"
            elif feature.HasField("float_list"):
                spec[key] = "float"

        return spec

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Stream TFRecord records.

        Yields:
            Dictionary with parsed features
        """
        try:
            import tensorflow as tf
        except ImportError:
            raise ImportError("tensorflow is required for TFRecord support")

        from tensorflow.core.example import example_pb2

        dataset = tf.data.TFRecordDataset(str(self.path))

        featurespec = self.featurespec
        if featurespec is None:
            dataset_iter = iter(dataset)
            sample = next(dataset_iter, None)
            if sample is not None:
                featurespec = self._get_default_featurespec(sample.numpy())
                dataset = tf.data.TFRecordDataset(str(self.path))
            else:
                featurespec = {}

        for raw_record in dataset:
            example = example_pb2.Example()
            example.ParseFromString(raw_record.numpy())

            features = example.features.feature
            record = {}

            for key, feature in features.items():
                if feature.HasField("bytes_list"):
                    record[key] = feature.bytes_list.value[0].decode("utf-8", errors="replace")
                elif feature.HasField("int64_list"):
                    values = list(feature.int64_list.value)
                    record[key] = values[0] if len(values) == 1 else values
                elif feature.HasField("float_list"):
                    values = list(feature.float_list.value)
                    record[key] = values[0] if len(values) == 1 else values

            yield record

    def read_all(self) -> List[Dict[str, Any]]:
        """Read all TFRecord records.

        Returns:
            List of all records
        """
        return list(self.read_stream())


class TFRecordWriter(WriterBase):
    """Writer for TensorFlow TFRecord files."""

    def __init__(
        self,
        path: str,
        featurespec: Optional[Dict[str, str]] = None,
        compression: str = "ZLIB",
    ):
        """Initialize the TFRecord writer.

        Args:
            path: path to output TFRecord file
            featurespec: feature specification dict
            compression: compression type ('ZLIB', 'GZIP', or None)
        """
        super().__init__()
        self.path = Path(path)
        self.featurespec = featurespec
        self.compression = compression
        self._record_count = 0

    def write_stream(self, records: List[Dict[str, Any]]) -> None:
        """Write TFRecord format records.

        Args:
            records: list of records with features
        """
        try:
            import tensorflow as tf
        except ImportError:
            raise ImportError("tensorflow is required for TFRecord support")

        from tensorflow.core.example import example_pb2

        options = tf.io.TFRecordOptions(
            compression_type=self.compression if self.compression else ""
        )

        with tf.io.TFRecordWriter(str(self.path), options=options) as writer:
            for record in records:
                example = example_pb2.Example()

                for key, value in record.items():
                    if self.featurespec and key in self.featurespec:
                        dtype = self.featurespec[key]
                    else:
                        dtype = self._infer_dtype(value)

                    feature = example.features.feature[key]

                    if dtype == "bytes" or isinstance(value, str):
                        feature.bytes_list.value.append(value.encode("utf-8") if isinstance(value, str) else value)
                    elif dtype == "int":
                        if isinstance(value, list):
                            feature.int64_list.value.extend(value)
                        else:
                            feature.int64_list.value.append(value)
                    elif dtype == "float":
                        if isinstance(value, list):
                            feature.float_list.value.extend(value)
                        else:
                            feature.float_list.value.append(float(value))

                writer.write(example.SerializeToString())
                self._record_count += 1

    @staticmethod
    def _infer_dtype(value) -> str:
        """Infer feature type from value.

        Args:
            value: the value to check

        Returns:
            feature type string
        """
        if isinstance(value, str):
            return "bytes"
        elif isinstance(value, bytes):
            return "bytes"
        elif isinstance(value, int):
            return "int"
        elif isinstance(value, float):
            return "float"
        elif isinstance(value, list):
            if value and isinstance(value[0], float):
                return "float"
            elif value and isinstance(value[0], int):
                return "int"
            else:
                return "bytes"
        return "bytes"

    def __enter__(self):
        """Context manager entry."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        return False


def tfrecord_to_json(
    input_path: str,
    output_path: str,
    featurespec: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Convert TFRecord to JSON.

    Args:
        input_path: path to TFRecord file
        output_path: path to output JSON file
        featurespec: feature specification dict

    Returns:
        dictionary with conversion statistics
    """
    reader = TFRecordReader(input_path, featurespec=featurespec)
    records = reader.read_all()

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)

    with open(output_p, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    return {"converted": len(records), "output_file": str(output_p)}


def tfrecord_to_alpaca(
    input_path: str,
    output_path: str,
) -> Dict[str, Any]:
    """Convert TFRecord to Alpaca format.

    Args:
        input_path: path to TFRecord file
        output_path: path to output Alpaca JSON file

    Returns:
        dictionary with conversion statistics
    """
    import json

    reader = TFRecordReader(input_path)
    records = reader.read_all()

    alpaca_records = []
    for record in records:
        alpaca_records.append({
            "instruction": "Process this TFRecord entry:",
            "input": json.dumps(record, ensure_ascii=False),
            "output": "",
        })

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)

    with open(output_p, "w", encoding="utf-8") as f:
        json.dump(alpaca_records, f, ensure_ascii=False, indent=2)

    return {"converted": len(alpaca_records), "output_file": str(output_p)}
