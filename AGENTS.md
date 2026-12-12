# AGENTS.md

Stack: Python, Django, with `uv` and `make` as orchestrators.

Always check `git` status before doing any work. Ensure changes are regularly committed to working branches, so changes are not lost.

Check the `Makefile` (`make help`) for common tasks. Prefer `make` commands over devising your own scripts. Update the Makefile rather than repeatedly running custom Bash.

Prefer running tests, development commands, etc against PostgreSQL in Podman: use `podman compose up` following `docker-compose.yml` to manage the service.

Do not record status, progress, etc here -- they become stale quickly.

Don't use the built-in `question` tool: the UI for it doesn't work. Ask the user directly.

