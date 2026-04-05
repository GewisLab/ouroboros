# Contributing to Ouroboros

Thank you for your interest in contributing to Ouroboros!

## Development Setup

1. Fork the repository on GitCode/GitHub
2. Clone your fork:

```bash
git clone https://gitcode.com/YOUR_USERNAME/ouroboros.git
cd ouroboros
```

3. Create a virtual environment:

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
```

4. Install in development mode:

```bash
pip install -e ".[dev]"
```

## Making Changes

1. Create a feature branch:

```bash
git checkout -b feature/your-feature-name
```

2. Make your changes and commit them:

```bash
git commit -m "Add: your feature description"
```

3. Push to your fork:

```bash
git push origin feature/your-feature-name
```

4. Open a Pull Request

## Code Style

- Follow PEP 8
- Use type hints where possible
- Write docstrings for public functions and classes
- Keep lines under 100 characters

## Running Tests

```bash
pytest
```

## Linting

```bash
ruff check .
```

## Reporting Issues

Please report issues with:
- Clear description of the problem
- Minimal reproducible example
- Expected vs actual behavior
- Environment details (Python version, OS, etc.)

## License

By contributing, you agree that your contributions will be licensed under the MIT License.