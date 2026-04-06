"""
Ouroboros Formats Module.

This module provides format adapters for reading and writing various annotation formats:

Computer Vision:
- coco: COCO format
- yolo: YOLO format
- cvat: CVAT format
- voc: Pascal VOC format
- imagefolder: Image folder structure (subdirs as labels)
- xml: Generic XML annotation format

NLP / LLM / SFT:
- alpaca: Alpaca instruction tuning format
- sharegpt: ShareGPT multi-turn conversation format
- parquet: Parquet columnar format (HuggingFace)
- webdataset: WebDataset TAR format
- iob/bio: IOB/BIO NER format

Data Interchange:
- csv: CSV (Comma-Separated Values)
- text: Plain text files
- numpy: NumPy .npy/.npz format
- hdf5: HDF5 .h5/.hdf5 format
- tfrecord: TensorFlow TFRecord format

Database:
- sql: SQL database (SQLite, MySQL, PostgreSQL)
"""

from ouroboros.formats.coco import COCOReader, COCOWriter, COCODetectionWriter
from ouroboros.formats.coco_converter import CocoConverter
from ouroboros.formats.yolo import YOLOReader, YOLOWriter, YOLOClassificationWriter
from ouroboros.formats.cvat import CVATReader, CVATWriter
from ouroboros.formats.voc import VOCReader, VOCWriter, VOC2COCOConverter
from ouroboros.formats.yolo2coco import yolo_to_coco, YOLO2COCOConverter
from ouroboros.formats.alpaca import AlpacaReader, AlpacaWriter, alpaca_to_sharegpt, sharegpt_to_alpaca
from ouroboros.formats.sharegpt import ShareGPTReader, ShareGPTWriter, flatten_conversation, merge_conversations
from ouroboros.formats.parquet import ParquetReader, ParquetWriter, HuggingFaceDatasetReader, parquet_to_alpaca, alpaca_to_parquet
from ouroboros.formats.csv import CSVReader, CSVWriter, csv_to_coco, csv_to_alpaca, alpaca_to_csv
from ouroboros.formats.text import TextReader, TextWriter, text_to_alpaca, alpaca_to_text, jsonl_to_text, text_to_jsonl
from ouroboros.formats.merger import COCOMerger, DatasetMerger, filter_annotations, merge_categories, map_ids
from ouroboros.formats.converter import Converter, BatchConverter, ensure_folder_exists_and_is_clear
from ouroboros.formats.sql import SQLReader, SQLWriter, ConnectionPool, get_pool, Dialect, SQLiteDialect, MySQLDialect, PostgreSQLDialect, sql_to_coco, coco_to_sql, sql_to_alpaca, sql_to_sharegpt
from ouroboros.formats.webdataset import WebDatasetReader, WebDatasetWriter, webdataset_to_alpaca, webdataset_to_sharegpt
from ouroboros.formats.imagefolder import ImageFolderReader, ImageFolderWriter, imagefolder_to_coco, imagefolder_to_alpaca
from ouroboros.formats.audiofolder import AudioFolderReader, AudioFolderWriter, audiofolder_to_alpaca, audiofolder_to_sharegpt
from ouroboros.formats.xml import XMLReader, XMLWriter, xml_to_coco, xml_to_alpaca
from ouroboros.formats.numpy import NumpyReader, NumpyWriter, numpy_to_alpaca, numpy_to_json
from ouroboros.formats.hdf5 import HDF5Reader, HDF5Writer, hdf5_to_json, hdf5_to_alpaca
from ouroboros.formats.iob import IOBReader, IOBWriter, iob_to_alpaca, alpaca_to_iob, iob_to_sharegpt
from ouroboros.formats.tfrecord import TFRecordReader, TFRecordWriter, tfrecord_to_json, tfrecord_to_alpaca

__all__ = [
    # COCO format
    'COCOReader',
    'COCOWriter',
    'COCODetectionWriter',
    'CocoConverter',
    # YOLO format
    'YOLOReader',
    'YOLOWriter',
    'YOLOClassificationWriter',
    # YOLO to COCO converter
    'yolo_to_coco',
    'YOLO2COCOConverter',
    # CVAT format
    'CVATReader',
    'CVATWriter',
    # VOC format
    'VOCReader',
    'VOCWriter',
    'VOC2COCOConverter',
    # Alpaca format
    'AlpacaReader',
    'AlpacaWriter',
    'alpaca_to_sharegpt',
    'sharegpt_to_alpaca',
    # ShareGPT format
    'ShareGPTReader',
    'ShareGPTWriter',
    'flatten_conversation',
    'merge_conversations',
    # Parquet format
    'ParquetReader',
    'ParquetWriter',
    'HuggingFaceDatasetReader',
    'parquet_to_alpaca',
    'alpaca_to_parquet',
    # CSV format
    'CSVReader',
    'CSVWriter',
    'csv_to_coco',
    'csv_to_alpaca',
    'alpaca_to_csv',
    # Text format
    'TextReader',
    'TextWriter',
    'text_to_alpaca',
    'alpaca_to_text',
    'jsonl_to_text',
    'text_to_jsonl',
    # Merger utilities
    'COCOMerger',
    'DatasetMerger',
    'filter_annotations',
    'merge_categories',
    'map_ids',
    # Base converter
    'Converter',
    'BatchConverter',
    'ensure_folder_exists_and_is_clear',
    # SQL database
    'SQLReader',
    'SQLWriter',
    'ConnectionPool',
    'get_pool',
    'Dialect',
    'SQLiteDialect',
    'MySQLDialect',
    'PostgreSQLDialect',
    'sql_to_coco',
    'coco_to_sql',
    'sql_to_alpaca',
    'sql_to_sharegpt',
    # WebDataset format
    'WebDatasetReader',
    'WebDatasetWriter',
    'webdataset_to_alpaca',
    'webdataset_to_sharegpt',
    # ImageFolder format
    'ImageFolderReader',
    'ImageFolderWriter',
    'imagefolder_to_coco',
    'imagefolder_to_alpaca',
    # AudioFolder format
    'AudioFolderReader',
    'AudioFolderWriter',
    'audiofolder_to_alpaca',
    'audiofolder_to_sharegpt',
    # XML format
    'XMLReader',
    'XMLWriter',
    'xml_to_coco',
    'xml_to_alpaca',
    # NumPy format
    'NumpyReader',
    'NumpyWriter',
    'numpy_to_alpaca',
    'numpy_to_json',
    # HDF5 format
    'HDF5Reader',
    'HDF5Writer',
    'hdf5_to_json',
    'hdf5_to_alpaca',
    # IOB/BIO format
    'IOBReader',
    'IOBWriter',
    'iob_to_alpaca',
    'alpaca_to_iob',
    'iob_to_sharegpt',
    # TFRecord format
    'TFRecordReader',
    'TFRecordWriter',
    'tfrecord_to_json',
    'tfrecord_to_alpaca',
]
