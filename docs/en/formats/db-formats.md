# Database Formats

Ouroboros supports reading from and writing to SQL databases.

## Supported Dialects

- **SQLite**: File-based database
- **MySQL**: Server-based relational database
- **PostgreSQL**: Server-based object-relational database

## Connection String Format

```
dialect://username:password@host:port/database
```

Examples:
- SQLite: `sqlite:///data.db`
- MySQL: `mysql://user:pass@localhost:3306/mydb`
- PostgreSQL: `postgresql://user:pass@localhost:5432/mydb`

## Usage

```python
from ouroboros.formats import SQLReader, SQLWriter

reader = SQLReader("sqlite:///data.db", table="annotations")
writer = SQLWriter("postgresql://user:pass@localhost/db", table="output")
```