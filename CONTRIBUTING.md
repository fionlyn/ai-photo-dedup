# Contributing to AI Photo Dedup

Thanks for your interest in contributing! 🎉

## How to Contribute

### Bug Reports
- Use the [issue tracker](https://github.com/YOUR_USERNAME/ai-photo-dedup/issues)
- Include: OS, Python version, steps to reproduce, expected vs actual behavior

### Feature Requests
- Open an issue with the `enhancement` label
- Describe the use case and proposed solution

### Pull Requests

1. Fork the repo and create a branch: `git checkout -b feature/my-feature`
2. Install dev dependencies: `pip install -e ".[dev]"`
3. Make your changes
4. Add tests for new functionality
5. Run the test suite: `pytest`
6. Run linting: `ruff check .`
7. Submit the PR!

## Development Setup

```bash
git clone https://github.com/YOUR_USERNAME/ai-photo-dedup.git
cd ai-photo-dedup
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Code Style

- We use [ruff](https://github.com/astral-sh/ruff) for linting
- Line length: 100 characters
- Type hints are encouraged
- Docstrings for all public functions (Google style)

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=ai_photo_dedup

# Run specific test file
pytest tests/test_hash_engine.py
```

## Adding a New Engine

1. Create `src/ai_photo_dedup/engines/my_engine.py`
2. Extend `BaseEngine`
3. Implement `compute_fingerprint()` and `similarity()`
4. Register in `engines/__init__.py`
5. Add to CLI choices in `cli.py`
6. Write tests!

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
