# 贡献

欢迎为 Ouroboros 贡献代码！

## 贡献方式

- 报告 bugs 和问题
- 提出新功能建议
- 提交 Pull Request
- 完善文档

## 开发环境设置

1. Fork 仓库
2. 克隆你的 fork
3. 创建虚拟环境
4. 安装开发依赖：

```bash
pip install -e ".[dev]"
```

## 运行测试

```bash
pytest
```

## 代码规范

我们使用 ruff 进行代码检查：

```bash
ruff check .
```

## 提交更改

1. 创建功能分支
2. 进行更改
3. 运行测试
4. 提交 Pull Request

## 许可证

贡献代码即表示您同意您的贡献将使用 MIT 许可证授权。