# Instructions for AI coding assistants

## Commands

- Install dependencies: `uv sync`
- Run the site: `uv run main.py`
- Run the tests: `uv run pytest`
- Add a dependency: `uv add <package>` (`uv add --dev <package>` for development tools)

## Rules

- Write all code, comments, documentation, and commit messages in English.
- Never commit secrets or hard-code them. Read them from environment variables.
- Commit `uv.lock` together with any change to dependencies.
- Read `docs/REQUIREMENTS.md` before implementing a feature, and cover its acceptance criteria with tests.
- Follow the layers in `docs/ARCHITECTURE.md`. Create a layer only when a feature needs it.
- Do not describe unfinished features in `README.md` as if they exist.
