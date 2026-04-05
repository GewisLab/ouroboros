# 数据库格式

Ouroboros 支持从 SQL 数据库读取和写入数据。

## 支持的数据库

- **SQLite**：基于文件的数据库
- **MySQL**：服务器级关系数据库
- **PostgreSQL**：服务器级对象关系数据库

## 连接字符串格式

```
dialect://username:password@host:port/database
```

示例：
- SQLite: `sqlite:///data.db`
- MySQL: `mysql://user:pass@localhost:3306/mydb`
- PostgreSQL: `postgresql://user:pass@localhost:5432/mydb`

## 使用方法

```python
from ouroboros.formats import SQLReader, SQLWriter

reader = SQLReader("sqlite:///data.db", table="annotations")
writer = SQLWriter("postgresql://user:pass@localhost/db", table="output")
```