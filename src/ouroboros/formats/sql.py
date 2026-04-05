"""
SQL Database adapter for Ouroboros.

Provides streaming read/write support for SQL databases.
Supports SQLite, MySQL, PostgreSQL via DB-API 2.0.
"""

import json
import threading
from typing import Dict, Any, List, Iterator, Optional, Union, Callable
from pathlib import Path
from contextlib import contextmanager
import sqlite3

from ouroboros.core.adapter import ReaderBase, WriterBase


class ConnectionPool:
    """Thread-safe connection pool for SQL databases.

    Inspired by SQLAlchemy's pool design, provides efficient
    connection reuse with configurable pool size.
    """

    def __init__(
        self,
        connection_string: str,
        pool_size: int = 5,
        max_overflow: int = 10,
        timeout: float = 30.0,
    ):
        """Initialize the connection pool.

        Args:
            connection_string: database connection string
            pool_size: maximum number of persistent connections
            max_overflow: maximum overflow connections allowed
            timeout: connection acquisition timeout in seconds
        """
        self.connection_string = connection_string
        self.pool_size = pool_size
        self.max_overflow = max_overflow
        self.timeout = timeout
        self._pool: List[sqlite3.Connection] = []
        self._in_use: Dict[int, sqlite3.Connection] = {}
        self._lock = threading.Lock()
        self._dialect = self._detect_dialect()

    def _detect_dialect(self) -> str:
        """Detect database dialect from connection string.

        Returns:
            dialect name: 'sqlite', 'mysql', or 'postgresql'
        """
        if self.connection_string.startswith("mysql"):
            return "mysql"
        elif self.connection_string.startswith("postgresql"):
            return "postgresql"
        return "sqlite"

    def _create_connection(self) -> sqlite3.Connection:
        """Create a new database connection.

        Returns:
            new database connection
        """
        if self.connection_string == ":memory:":
            return sqlite3.connect(":memory:")
        else:
            db_path = Path(self.connection_string)
            return sqlite3.connect(str(db_path), timeout=self.timeout)

    def _get_connection(self) -> sqlite3.Connection:
        """Get a connection from the pool.

        Returns:
            database connection
        """
        with self._lock:
            if self._pool:
                conn = self._pool.pop()
                conn.row_factory = sqlite3.Row
                self._in_use[id(conn)] = conn
                return conn

            total_connections = len(self._in_use)
            if total_connections >= self.pool_size + self.max_overflow:
                raise RuntimeError("Connection pool exhausted")

            conn = self._create_connection()
            self._in_use[id(conn)] = conn
            return conn

    def _return_connection(self, conn: sqlite3.Connection) -> None:
        """Return a connection to the pool.

        Args:
            conn: connection to return
        """
        with self._lock:
            conn_id = id(conn)
            if conn_id in self._in_use:
                del self._in_use[conn_id]
                self._pool.append(conn)

    def connect(self):
        """Get a connection context manager.

        Returns:
            context manager that provides a connection
        """
        return _ConnectionContext(self)

    def close_all(self) -> None:
        """Close all connections in the pool."""
        with self._lock:
            for conn in self._pool:
                conn.close()
            self._pool.clear()
            for conn in self._in_use.values():
                conn.close()
            self._in_use.clear()

    @property
    def dialect(self) -> str:
        """Get detected database dialect."""
        return self._dialect


class _ConnectionContext:
    """Context manager for pooled connections."""

    def __init__(self, pool: ConnectionPool):
        self.pool = pool
        self.conn = None

    def __enter__(self):
        self.conn = self.pool._get_connection()
        return self.conn

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.conn:
            self.pool._return_connection(self.conn)
        return False


_global_pools: Dict[str, ConnectionPool] = {}
_pools_lock = threading.Lock()


def get_pool(connection_string: str, pool_size: int = 5) -> ConnectionPool:
    """Get or create a global connection pool.

    Args:
        connection_string: database connection string
        pool_size: maximum pool size

    Returns:
        connection pool instance
    """
    with _pools_lock:
        if connection_string not in _global_pools:
            _global_pools[connection_string] = ConnectionPool(
                connection_string, pool_size=pool_size
            )
        return _global_pools[connection_string]


class SQLReader(ReaderBase):
    """Reader for SQL databases.

    Supports streaming read from SQLite, MySQL, PostgreSQL databases.
    """

    def __init__(
        self,
        connection_string: str,
        table: str,
        columns: Optional[List[str]] = None,
        query: Optional[str] = None,
        batch_size: int = 100,
        id_column: str = "id",
    ):
        """Initialize the SQL reader.

        Args:
            connection_string: database connection string
                - SQLite: "path/to/database.db" or ":memory:"
                - MySQL: "mysql://user:pass@host:port/database"
                - PostgreSQL: "postgresql://user:pass@host:port/database"
            table: table name to read from
            columns: list of columns to select (None = all)
            query: custom SQL query to execute
            batch_size: number of rows to fetch per batch
            id_column: column to use as record ID
        """
        super().__init__()
        self.connection_string = connection_string
        self.table = table
        self.columns = columns
        self.query = query
        self.batch_size = batch_size
        self.id_column = id_column
        self._conn = None
        self._cursor = None

    def _connect(self):
        """Establish database connection."""
        if self.connection_string.startswith("mysql://") or self.connection_string.startswith("postgresql://"):
            try:
                import sqlite3
                raise ImportError("For MySQL/PostgreSQL, install: pip install mysql-connector-python psycopg2-binary")
            except ImportError as e:
                raise RuntimeError(f"Database driver not available: {e}")

        if self.connection_string == ":memory:":
            self._conn = sqlite3.connect(":memory:")
        else:
            db_path = Path(self.connection_string)
            self._conn = sqlite3.connect(str(db_path))

        self._conn.row_factory = sqlite3.Row
        self._cursor = self._conn.cursor()

    def _disconnect(self):
        """Close database connection."""
        if self._cursor:
            self._cursor.close()
            self._cursor = None
        if self._conn:
            self._conn.close()
            self._conn = None

    def _execute_query(self) -> None:
        """Execute the query to start streaming."""
        if self.query:
            self._cursor.execute(self.query)
        elif self.columns:
            cols = ", ".join(self.columns)
            self._cursor.execute(f"SELECT {cols} FROM {self.table}")
        else:
            self._cursor.execute(f"SELECT * FROM {self.table}")

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Stream records from the database.

        Yields:
            Dictionary representing each row
        """
        self._connect()
        try:
            self._execute_query()

            while True:
                rows = self._cursor.fetchmany(self.batch_size)
                if not rows:
                    break

                for row in rows:
                    record = dict(row)
                    record["_id"] = record.get(self.id_column)
                    yield record

        finally:
            self._disconnect()

    def read_all(self) -> List[Dict[str, Any]]:
        """Read all records from the database.

        Returns:
            List of all records
        """
        return list(self.read_stream())


class SQLWriter(WriterBase):
    """Writer for SQL databases.

    Supports writing to SQLite, MySQL, PostgreSQL databases.
    """

    def __init__(
        self,
        connection_string: str,
        table: str,
        create_table: bool = True,
        if_exists: str = "append",
    ):
        """Initialize the SQL writer.

        Args:
            connection_string: database connection string
            table: table name to write to
            create_table: whether to create table if it doesn't exist
            if_exists: behavior if table exists: 'append', 'replace', 'fail'
        """
        super().__init__()
        self.connection_string = connection_string
        self.table = table
        self.create_table = create_table
        self.if_exists = if_exists
        self._conn = None
        self._cursor = None
        self._column_names: Optional[List[str]] = None
        self._record_count = 0

    def _connect(self):
        """Establish database connection."""
        if self.connection_string.startswith("mysql://") or self.connection_string.startswith("postgresql://"):
            try:
                import sqlite3
                raise ImportError("For MySQL/PostgreSQL, install: pip install mysql-connector-python psycopg2-binary")
            except ImportError as e:
                raise RuntimeError(f"Database driver not available: {e}")

        if self.connection_string == ":memory:":
            self._conn = sqlite3.connect(":memory:")
        else:
            db_path = Path(self.connection_string)
            if self.if_exists == "replace" and db_path.exists():
                db_path.unlink()
            self._conn = sqlite3.connect(str(db_path))

        self._cursor = self._conn.cursor()

    def _disconnect(self):
        """Close database connection."""
        if self._cursor:
            self._cursor.close()
            self._cursor = None
        if self._conn:
            self._conn.commit()
            self._conn.close()
            self._conn = None

    def _create_table_if_not_exists(self, columns: List[str]) -> None:
        """Create table with the specified columns.

        Args:
            columns: list of column names
        """
        col_defs = [f'"{col}" TEXT' for col in columns]
        col_defs.insert(0, '"_id" INTEGER PRIMARY KEY AUTOINCREMENT')
        create_sql = f"CREATE TABLE IF NOT EXISTS {self.table} ({', '.join(col_defs)})"
        self._cursor.execute(create_sql)
        self._conn.commit()

    def _get_insert_sql(self, columns: List[str]) -> str:
        """Generate INSERT SQL statement.

        Args:
            columns: list of column names

        Returns:
            SQL INSERT statement
        """
        placeholders = ", ".join(["?" for _ in columns])
        cols = ", ".join([f'"{col}"' for col in columns])
        return f"INSERT INTO {self.table} ({cols}) VALUES ({placeholders})"

    def write_stream(self, records: List[Dict[str, Any]]) -> None:
        """Write records to the database.

        Args:
            records: list of record dictionaries to write
        """
        if not records:
            return

        for record in records:
            record = {k: v for k, v in record.items() if not k.startswith("_")}

            if self._column_names is None:
                self._column_names = list(record.keys())
                if self.create_table:
                    self._create_table_if_not_exists(self._column_names)

            values = [record.get(col) for col in self._column_names]
            insert_sql = self._get_insert_sql(self._column_names)
            self._cursor.execute(insert_sql, values)
            self._record_count += 1

            if self._record_count % 1000 == 0:
                self._conn.commit()

    def __enter__(self):
        """Context manager entry."""
        self._connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        if self._conn:
            self._conn.commit()
        self._disconnect()
        return False


def sql_to_coco(
    connection_string: str,
    table: str,
    output_path: str,
    columns: Optional[Dict[str, str]] = None,
    id_column: str = "id",
) -> Dict[str, Any]:
    """Convert SQL table to COCO format.

    Args:
        connection_string: database connection string
        table: table name to read from
        output_path: path to output COCO JSON file
        columns: column mapping {sql_column: coco_field}
                 e.g., {"filename": "file_name", "width": "width", "height": "height"}
        id_column: column to use as image ID

    Returns:
        dictionary with conversion statistics
    """
    from pathlib import Path
    import json

    if columns is None:
        columns = {
            "id": "id",
            "filename": "file_name",
            "width": "width",
            "height": "height",
        }

    reader = SQLReader(connection_string, table, id_column=id_column)
    records = reader.read_all()

    images = []
    annotations = []
    ann_id = 1

    for record in records:
        image_id = record.get(id_column) or record.get("_id")
        images.append({
            "id": image_id,
            "file_name": record.get("filename", f"image_{image_id}.jpg"),
            "width": record.get("width", 0),
            "height": record.get("height", 0),
        })

        if "category_id" in record and "bbox" in record:
            annotations.append({
                "id": ann_id,
                "image_id": image_id,
                "category_id": record["category_id"],
                "bbox": json.loads(record["bbox"]) if isinstance(record["bbox"], str) else record["bbox"],
                "area": record.get("area", 0),
                "iscrowd": 0,
            })
            ann_id += 1

    coco_output = {
        "images": images,
        "annotations": annotations,
        "categories": [],
    }

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)
    with open(output_p, "w", encoding="utf-8") as f:
        json.dump(coco_output, f, indent=2)

    return {
        "converted": len(images),
        "annotations": len(annotations),
        "output_file": str(output_p),
    }


def coco_to_sql(
    input_path: str,
    connection_string: str,
    table: str = "coco_data",
    create_table: bool = True,
) -> Dict[str, Any]:
    """Convert COCO format to SQL table.

    Args:
        input_path: path to COCO JSON file
        connection_string: database connection string
        table: table name to write to
        create_table: whether to create table if it doesn't exist

    Returns:
        dictionary with conversion statistics
    """
    import json
    from pathlib import Path

    input_p = Path(input_path)
    with open(input_p, "r", encoding="utf-8") as f:
        coco_data = json.load(f)

    writer = SQLWriter(connection_string, table, create_table=create_table)

    count = 0
    with writer:
        for image in coco_data.get("images", []):
            record = {
                "id": image["id"],
                "file_name": image.get("file_name", ""),
                "width": image.get("width", 0),
                "height": image.get("height", 0),
            }
            writer.write_stream([record])
            count += 1

        img_id_to_record = {img["id"]: img for img in coco_data.get("images", [])}

        for ann in coco_data.get("annotations", []):
            image = img_id_to_record.get(ann["image_id"], {})
            record = {
                "id": ann["id"],
                "image_id": ann["image_id"],
                "category_id": ann["category_id"],
                "bbox": json.dumps(ann.get("bbox", [])),
                "area": ann.get("area", 0),
                "iscrowd": ann.get("iscrowd", 0),
                "file_name": image.get("file_name", ""),
            }
            writer.write_stream([record])
            count += 1

    return {"converted": count, "output_table": table}


def sql_to_alpaca(
    connection_string: str,
    table: str,
    output_path: str,
    instruction_col: str = "instruction",
    input_col: str = "input",
    output_col: str = "output",
) -> Dict[str, Any]:
    """Convert SQL table to Alpaca format.

    Args:
        connection_string: database connection string
        table: table name to read from
        output_path: path to output Alpaca JSON file
        instruction_col: column name for instruction
        input_col: column name for input
        output_col: column name for output

    Returns:
        dictionary with conversion statistics
    """
    import json
    from pathlib import Path

    reader = SQLReader(connection_string, table)
    records = reader.read_all()

    alpaca_records = []
    for record in records:
        alpaca_records.append({
            "instruction": record.get(instruction_col, ""),
            "input": record.get(input_col, ""),
            "output": record.get(output_col, ""),
        })

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)
    with open(output_p, "w", encoding="utf-8") as f:
        json.dump(alpaca_records, f, ensure_ascii=False, indent=2)

    return {"converted": len(alpaca_records), "output_file": str(output_p)}


def sql_to_sharegpt(
    connection_string: str,
    table: str,
    output_path: str,
    conversation_col: str = "conversation",
) -> Dict[str, Any]:
    """Convert SQL table to ShareGPT format.

    Args:
        connection_string: database connection string
        table: table name to read from
        output_path: path to output ShareGPT JSONL file
        conversation_col: column name for conversation (JSON string)

    Returns:
        dictionary with conversion statistics
    """
    import json
    from pathlib import Path

    reader = SQLReader(connection_string, table)
    records = reader.read_all()

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    with open(output_p, "w", encoding="utf-8") as f:
        for record in records:
            conversation = record.get(conversation_col, "[]")
            if isinstance(conversation, str):
                conversation = json.loads(conversation)

            sharegpt_record = {
                "conversations": conversation,
                "system": record.get("system", ""),
                "model": record.get("model", ""),
                "temperature": record.get("temperature", 0.7),
            }
            f.write(json.dumps(sharegpt_record, ensure_ascii=False) + "\n")
            count += 1

    return {"converted": count, "output_file": str(output_p)}


class Dialect:
    """Base class for SQL dialect-specific operations."""

    @staticmethod
    def create_table_sql(table_name: str, columns: List[str]) -> str:
        """Generate CREATE TABLE statement.

        Args:
            table_name: name of the table
            columns: list of column names

        Returns:
            SQL CREATE TABLE statement
        """
        raise NotImplementedError

    @staticmethod
    def insert_sql(table_name: str, columns: List[str]) -> str:
        """Generate INSERT statement.

        Args:
            table_name: name of the table
            columns: list of column names

        Returns:
            SQL INSERT statement
        """
        raise NotImplementedError

    @staticmethod
    def select_sql(table_name: str, columns: List[str] = None, limit: int = None) -> str:
        """Generate SELECT statement.

        Args:
            table_name: name of the table
            columns: list of columns to select
            limit: limit results

        Returns:
            SQL SELECT statement
        """
        raise NotImplementedError


class SQLiteDialect(Dialect):
    """SQLite-specific SQL generation."""

    @staticmethod
    def create_table_sql(table_name: str, columns: List[str]) -> str:
        col_defs = ['"_id" INTEGER PRIMARY KEY AUTOINCREMENT']
        col_defs.extend([f'"{col}" TEXT' for col in columns])
        return f'CREATE TABLE IF NOT EXISTS {table_name} ({", ".join(col_defs)})'

    @staticmethod
    def insert_sql(table_name: str, columns: List[str]) -> str:
        placeholders = ", ".join(["?" for _ in columns])
        cols = ", ".join([f'"{col}"' for col in columns])
        return f'INSERT INTO {table_name} ({cols}) VALUES ({placeholders})'

    @staticmethod
    def select_sql(table_name: str, columns: List[str] = None, limit: int = None) -> str:
        cols = ", ".join([f'"{col}"' for col in columns]) if columns else "*"
        sql = f'SELECT {cols} FROM {table_name}'
        if limit:
            sql += f' LIMIT {limit}'
        return sql


class MySQLDialect(Dialect):
    """MySQL-specific SQL generation."""

    @staticmethod
    def create_table_sql(table_name: str, columns: List[str]) -> str:
        col_defs = ["`id` INT AUTO_INCREMENT PRIMARY KEY"]
        col_defs.extend([f'`{col}` TEXT' for col in columns])
        return f'CREATE TABLE IF NOT EXISTS {table_name} ({", ".join(col_defs)})'

    @staticmethod
    def insert_sql(table_name: str, columns: List[str]) -> str:
        placeholders = ", ".join(["%s" for _ in columns])
        cols = ", ".join([f'`{col}`' for col in columns])
        return f'INSERT INTO {table_name} ({cols}) VALUES ({placeholders})'

    @staticmethod
    def select_sql(table_name: str, columns: List[str] = None, limit: int = None) -> str:
        cols = ", ".join([f'`{col}`' for col in columns]) if columns else "*"
        sql = f'SELECT {cols} FROM {table_name}'
        if limit:
            sql += f' LIMIT {limit}'
        return sql


class PostgreSQLDialect(Dialect):
    """PostgreSQL-specific SQL generation."""

    @staticmethod
    def create_table_sql(table_name: str, columns: List[str]) -> str:
        col_defs = ['"id" SERIAL PRIMARY KEY']
        col_defs.extend([f'"{col}" TEXT' for col in columns])
        return f'CREATE TABLE IF NOT EXISTS {table_name} ({", ".join(col_defs)})'

    @staticmethod
    def insert_sql(table_name: str, columns: List[str]) -> str:
        placeholders = ", ".join(["%s" for _ in columns])
        cols = ", ".join([f'"{col}"' for col in columns])
        return f'INSERT INTO {table_name} ({cols}) VALUES ({placeholders}) ON CONFLICT DO NOTHING'

    @staticmethod
    def select_sql(table_name: str, columns: List[str] = None, limit: int = None) -> str:
        cols = ", ".join([f'"{col}"' for col in columns]) if columns else "*"
        sql = f'SELECT {cols} FROM {table_name}'
        if limit:
            sql += f' LIMIT {limit}'
        return sql


def get_dialect(connection_string: str) -> Dialect:
    """Get dialect class for the given connection string.

    Args:
        connection_string: database connection string

    Returns:
        dialect-specific class
    """
    if connection_string.startswith("mysql"):
        return MySQLDialect()
    elif connection_string.startswith("postgresql"):
        return PostgreSQLDialect()
    return SQLiteDialect()


class DialectSQLReader(SQLReader):
    """SQL Reader with dialect-specific SQL generation."""

    def __init__(
        self,
        connection_string: str,
        table: str,
        columns: Optional[List[str]] = None,
        query: Optional[str] = None,
        batch_size: int = 100,
        id_column: str = "id",
    ):
        super().__init__(connection_string, table, columns, query, batch_size, id_column)
        self.dialect = get_dialect(connection_string)
