# Contributing to OrderFlow Platform

Thank you for contributing to OrderFlow! To maintain production reliability and clean git history, please follow these standards.

## Development Workflow

1. Create a feature or bugfix branch from `main`:
   ```bash
   git checkout -b feat/short-description
   # or: fix/issue-123-short-description
   ```
2. Install development dependencies:
   ```bash
   pip install -r requirements-dev.txt
   ```
3. Make focused, well-tested changes. Add or update unit tests in `tests/` for every bugfix or feature.
4. Run formatting, linting, and tests before pushing:
   ```bash
   ruff check src tests
   PYTHONPATH=src pytest -v --cov=orderflow
   ```

## Commit Message Convention

We follow [Conventional Commits](https://www.conventionalcommits.org/):
- `feat:` New feature or endpoint
- `fix:` Bug fix
- `perf:` Performance optimization
- `security:` Security hardening or vulnerability fix
- `docs:` Documentation updates
- `test:` Adding or updating tests
- `chore:` Build, dependency, or CI updates

## Pull Request Checklist

- [ ] Linked to a tracked GitHub issue (`Closes #<issue-number>`)
- [ ] Unit/integration tests added and passing locally
- [ ] No hardcoded secrets, credentials, or internal URLs
- [ ] Updated `CHANGELOG.md` and `docs/openapi.yaml` (if API contracts changed)
