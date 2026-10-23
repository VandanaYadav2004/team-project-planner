# Team Project Planner

A lightweight team project planner implemented in Python with Django-compatible JSON API routes and JSON-file persistence. It supports user and team management, project boards, task assignment and status updates, board closure, and text export.

## Design choices
- **JSON files in `db/`:** meets the local-file persistence requirement without requiring a database server. Writes use a temporary file followed by replacement to reduce the chance of partial files.
- **Concrete services:** `UserService`, `TeamService`, and `ProjectBoardService` extend the provided base classes. The original interfaces are retained.
- **UUID identifiers:** avoid collisions and keep identifiers independent of list ordering.
- **ISO 8601 timestamps:** machine-readable and timezone-aware.
- **Validation helpers:** centralize JSON parsing, required fields, length checks, and common exception types.
- **Django adapter:** exposes the service methods at `/api/<method>/`; services can also be called directly by an evaluator.

## Run
```bash
python -m pip install -r requirements.txt
python manage.py runserver
```

Example request:
```bash
curl -X POST http://127.0.0.1:8000/api/create_user/ ^
  -H "Content-Type: application/json" ^
  -d "{\"name\":\"alex\",\"display_name\":\"Alex Morgan\"}"
```

For direct use, import `UserService`, `TeamService`, or `ProjectBoardService` and pass JSON strings to the methods.

## API assumptions
- User and team names are compared case-insensitively for uniqueness.
- Creating a team automatically includes its admin as a member.
- The team admin cannot be removed until a different admin is assigned.
- `add_task` requires `board_id` in addition to the documented task fields because the task must be associated with a specific board.
- If `creation_time` is omitted for a board or task, the current UTC timestamp is used.
- Closing a board with no tasks is allowed because all zero tasks are complete by definition.
- Service methods return JSON strings; validation failures raise `ValueError`-compatible exceptions. The Django adapter translates expected errors into HTTP responses.

## Storage and submission
Runtime JSON files are created in `db/`; exported text files are created in `out/`. Do not include generated database files in the submission ZIP.
