# Contributing to Coordinate
 
This covers how the team works together. For installing and running the project, see the [README](README.md).
 
## Git workflow
 
1. Start from the latest `main`:
```bash
   git checkout main
   git pull
```
2. Create a branch for your task.
3. Make small commits as you work.
4. Before opening a pull request, rebase on the latest `main`:
```bash
   git fetch origin
   git rebase origin/main
```
   If there are conflicts, fix them, then run `git add <file>` and `git rebase --continue`.

5. Push your branch and open a pull request.
6. Once CI passes and a teammate approves, merge then delete the branch.
 
 
## Branch names
 
Name branches after the user story they belong to:
 
```
story-<number>-<short-description>
```
 
For example: `story-13-overlap-check`, `story-1-login-page`.
 
## Commit messages
 
Start each message with the story number, followed by a short description of what changed:
 
```
#13: add overlap query for activities
#1: build login page form
```
 
## Pull requests
 
- Keep each pull request focused on one task where possible.
- In the description, name the user story and task, and summarize what changed.
- CI must pass before merging.
## Code quality
 
These checks run automatically before each commit (pre-commit) and on every pull request (CI). You can also run them yourself:
 
| Check | Folder | Command |
|---|---|---|
| Lint Python | `server/` | `uv run ruff check --fix .` |
| Format Python | `server/` | `uv run ruff format .` |
| Docstring coverage | `server/` | `uv run interrogate .` |
| Backend tests | `server/` | `uv run pytest` |
| Lint frontend | `client/` | `npm run lint` |
| Build frontend | `client/` | `npm run build` |
 
Python functions and classes need docstrings. Interrogate fails below 80% coverage.
 
If pre-commit changes a file during a commit, the commit stops. Run `git add` on the changed files and commit again.
 
## Adding packages
 
- Backend: `uv add <package>` (or `uv add --dev <package>` for development tools), from `server/`
- Frontend: `npm install <package>`, from `client/`
Mention new packages in your pull request description. Commit the updated `pyproject.toml` and `uv.lock`, or `package.json` and `package-lock.json`, in the same pull request.
 
When you pull changes that add packages, run `uv sync` or `npm install` again.
