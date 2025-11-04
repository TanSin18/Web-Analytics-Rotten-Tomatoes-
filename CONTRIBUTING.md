# Contributing to Rotten Tomatoes Analytics Platform

Thank you for your interest in contributing! This document provides guidelines for contributing to the project.

## Development Setup

### Prerequisites
- Python 3.11+
- Node.js 18+
- Docker and Docker Compose
- PostgreSQL 15+
- Redis 7+

### Local Setup

1. **Clone the repository**
```bash
git clone <repository-url>
cd Web-Analytics-Rotten-Tomatoes-
```

2. **Backend Setup**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
```

3. **Frontend Setup**
```bash
cd frontend
npm install
```

4. **Environment Configuration**
```bash
cp .env.example .env
# Edit .env with your configuration
```

5. **Start Services**
```bash
# Using Docker
docker-compose up

# Or manually
# Terminal 1: Start backend
cd backend
uvicorn app.main:app --reload

# Terminal 2: Start frontend
cd frontend
npm run dev
```

## Code Style

### Python (Backend)
- Follow PEP 8 guidelines
- Use type hints
- Maximum line length: 120 characters
- Use Black for formatting
- Use isort for import sorting

```bash
# Format code
black app tests
isort app tests

# Lint code
flake8 app tests
mypy app
```

### TypeScript (Frontend)
- Follow TypeScript best practices
- Use ESLint for linting
- Use Prettier for formatting

```bash
npm run lint
```

## Testing

### Backend Tests
```bash
cd backend
pytest
pytest --cov=app  # With coverage
```

### Frontend Tests
```bash
cd frontend
npm test
```

## Pull Request Process

1. **Create a feature branch**
```bash
git checkout -b feature/your-feature-name
```

2. **Make your changes**
- Write clean, documented code
- Add tests for new functionality
- Update documentation as needed

3. **Run tests**
```bash
make test
```

4. **Commit your changes**
```bash
git add .
git commit -m "feat: add amazing feature"
```

Use conventional commit messages:
- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation changes
- `style:` Code style changes
- `refactor:` Code refactoring
- `test:` Test changes
- `chore:` Build/tooling changes

5. **Push and create PR**
```bash
git push origin feature/your-feature-name
```

## Adding New Features

### Backend API Endpoint
1. Create endpoint in `backend/app/api/v1/endpoints/`
2. Add schema in `backend/app/schemas/`
3. Add model if needed in `backend/app/models/`
4. Write tests in `backend/tests/`
5. Update API documentation

### Frontend Component
1. Create component in `frontend/src/components/`
2. Add types if needed
3. Update routing if needed
4. Write tests

### ML Model
1. Add model in `backend/app/ml/`
2. Update feature extraction
3. Add training pipeline
4. Write tests
5. Document model usage

## Documentation

- Update README.md for major changes
- Add docstrings to Python functions
- Add JSDoc comments to TypeScript functions
- Update API documentation
- Add examples for new features

## Code Review Guidelines

- Code should be clean and readable
- All tests should pass
- Code should be properly documented
- No unnecessary dependencies
- Follow existing patterns
- Performance considerations documented

## Questions?

Feel free to open an issue for:
- Bug reports
- Feature requests
- Questions about the code
- Documentation improvements

Thank you for contributing!
