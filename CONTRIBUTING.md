# Contributing to StudentBot AI

Thank you for collaborating on **StudentBot AI**!

## Development Workflow

1. **Clone & Setup**:
   - Create a local virtual environment (`python -m venv venv`) and install `requirements.txt`.
   - Copy `.env.example` to `.env` and never commit `.env` or any API keys.
2. **Branching**:
   - Create a feature branch from `main`: `git checkout -b feature/your-feature-name`.
3. **Code & Security Standards**:
   - Never commit `studentbot.db`, `vector_store/`, `models/*.pkl`, or private student data.
   - Keep all database queries parameterized (`?`) and enforce `@login_required` / `@role_required` on protected endpoints.
4. **Testing**:
   - Run `python -m unittest tests/test_studentbot.py -v` before opening a Pull Request.
