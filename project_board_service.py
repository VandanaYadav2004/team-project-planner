from pathlib import Path
from project_board_base import ProjectBoardBase
from storage import read_all, write_all, now, new_id
from validators import parse_request, required_string, require_id, dump, NotFoundError, ConflictError, ValidationError

class ProjectBoardService(ProjectBoardBase):
    def create_board(self, request: str):
        d = parse_request(request)
        name = required_string(d, "name", 64)
        desc = required_string(d, "description", 128, allow_empty=True)
        team_id = require_id(d, "team_id")
        if not any(t["id"] == team_id for t in read_all("teams")): raise NotFoundError("Team not found")
        rows = read_all("boards")
        if any(b["team_id"] == team_id and b["name"].casefold() == name.casefold() for b in rows):
            raise ConflictError("Board name already exists for this team")
        bid = new_id()
        rows.append({"id": bid, "name": name, "description": desc, "team_id": team_id,
                     "creation_time": d.get("creation_time") or now(), "status": "OPEN", "end_time": None})
        write_all("boards", rows)
        return dump({"id": bid})

    def close_board(self, request: str) -> str:
        bid = require_id(parse_request(request)); board = self._board(bid)
        if board["status"] == "CLOSED": raise ValidationError("Board is already closed")
        tasks = [x for x in read_all("tasks") if x["board_id"] == bid]
        if any(x["status"] != "COMPLETE" for x in tasks): raise ValidationError("All tasks must be COMPLETE before closing the board")
        rows = read_all("boards"); target = next(x for x in rows if x["id"] == bid)
        target["status"] = "CLOSED"; target["end_time"] = now(); write_all("boards", rows)
        return dump({"id": bid})

    def add_task(self, request: str) -> str:
        d = parse_request(request)
        bid = require_id(d, "board_id")
        board = self._board(bid)
        if board["status"] != "OPEN": raise ValidationError("Tasks can only be added to OPEN boards")
        title = required_string(d, "title", 64)
        desc = required_string(d, "description", 128, allow_empty=True)
        uid = require_id(d, "user_id")
        team = next((t for t in read_all("teams") if t["id"] == board["team_id"]), None)
        if not team or uid not in team["members"]: raise ValidationError("Task assignee must be a member of the board's team")
        rows = read_all("tasks")
        if any(x["board_id"] == bid and x["title"].casefold() == title.casefold() for x in rows):
            raise ConflictError("Task title already exists for this board")
        task_id = new_id()
        rows.append({"id": task_id, "board_id": bid, "title": title, "description": desc, "user_id": uid,
                     "creation_time": d.get("creation_time") or now(), "status": "OPEN"})
        write_all("tasks", rows)
        return dump({"id": task_id})

    def update_task_status(self, request: str):
        d = parse_request(request); tid = require_id(d)
        status = required_string(d, "status", 16)
        if status not in {"OPEN", "IN_PROGRESS", "COMPLETE"}: raise ValidationError("Invalid task status")
        rows = read_all("tasks"); task = next((x for x in rows if x["id"] == tid), None)
        if task is None: raise NotFoundError("Task not found")
        if self._board(task["board_id"])["status"] != "OPEN": raise ValidationError("Cannot update tasks on a closed board")
        task["status"] = status; write_all("tasks", rows)
        return dump({"id": tid})

    def list_boards(self, request: str) -> str:
        team_id = require_id(parse_request(request))
        if not any(t["id"] == team_id for t in read_all("teams")): raise NotFoundError("Team not found")
        return dump([{"id": b["id"], "name": b["name"]} for b in read_all("boards")
                     if b["team_id"] == team_id and b["status"] == "OPEN"])

    def export_board(self, request: str) -> str:
        bid = require_id(parse_request(request)); board = self._board(bid)
        tasks = [t for t in read_all("tasks") if t["board_id"] == bid]
        users = {u["id"]: u for u in read_all("users")}
        lines = [
            "=" * 72, f"PROJECT BOARD: {board['name']}", "=" * 72,
            f"Description : {board['description']}", f"Status      : {board['status']}",
            f"Created     : {board['creation_time']}", f"Closed      : {board['end_time'] or 'Not closed'}",
            f"Tasks       : {len(tasks)}", "-" * 72
        ]
        if not tasks: lines.append("No tasks have been added to this board.")
        for i, task in enumerate(tasks, 1):
            user = users.get(task["user_id"], {})
            lines.extend([f"{i}. {task['title']} [{task['status']}]",
                          f"   Assigned to: {user.get('display_name', user.get('name', 'Unknown'))}",
                          f"   Created    : {task['creation_time']}",
                          f"   Description: {task['description']}", ""])
        lines.append("=" * 72)
        out_dir = Path(__file__).resolve().parent / "out"; out_dir.mkdir(exist_ok=True)
        filename = f"board_{bid}.txt"
        (out_dir / filename).write_text("\n".join(lines), encoding="utf-8")
        return dump({"out_file": filename})

    def _board(self, bid):
        for b in read_all("boards"):
            if b["id"] == bid: return b
        raise NotFoundError("Board not found")
