from team_base import TeamBase
from storage import read_all, write_all, now, new_id
from validators import parse_request, required_string, require_id, dump, NotFoundError, ConflictError, ValidationError

class TeamService(TeamBase):
    def create_team(self, request: str) -> str:
        d = parse_request(request)
        name = required_string(d, "name", 64)
        desc = required_string(d, "description", 128, allow_empty=True)
        admin = require_id(d, "admin")
        if not any(u["id"] == admin for u in read_all("users")):
            raise NotFoundError("Admin user not found")
        rows = read_all("teams")
        if any(t["name"].casefold() == name.casefold() for t in rows):
            raise ConflictError("Team name already exists")
        tid = new_id()
        rows.append({"id": tid, "name": name, "description": desc, "admin": admin, "members": [admin], "creation_time": now()})
        write_all("teams", rows)
        return dump({"id": tid})

    def list_teams(self) -> str:
        return dump([{k: t[k] for k in ("name", "description", "creation_time", "admin")} for t in read_all("teams")])

    def describe_team(self, request: str) -> str:
        t = self._get(require_id(parse_request(request)))
        return dump({k: t[k] for k in ("name", "description", "creation_time", "admin")})

    def update_team(self, request: str) -> str:
        d = parse_request(request); tid = require_id(d)
        payload = d.get("team")
        if not isinstance(payload, dict):
            raise ValidationError("'team' must be an object")
        name = required_string(payload, "name", 64)
        desc = required_string(payload, "description", 128, allow_empty=True)
        admin = require_id(payload, "admin")
        if not any(u["id"] == admin for u in read_all("users")):
            raise NotFoundError("Admin user not found")
        rows = read_all("teams")
        target = next((t for t in rows if t["id"] == tid), None)
        if target is None: raise NotFoundError("Team not found")
        if any(t["id"] != tid and t["name"].casefold() == name.casefold() for t in rows):
            raise ConflictError("Team name already exists")
        target.update(name=name, description=desc, admin=admin)
        if admin not in target["members"]: target["members"].append(admin)
        write_all("teams", rows)
        return dump({"id": tid})

    def add_users_to_team(self, request: str):
        d = parse_request(request); t = self._get(require_id(d))
        users = d.get("users")
        if not isinstance(users, list) or any(not isinstance(x, str) or not x.strip() for x in users):
            raise ValidationError("'users' must be a list of user IDs")
        if len(set(users)) != len(users): raise ValidationError("Duplicate user IDs are not allowed")
        all_users = {u["id"] for u in read_all("users")}
        missing = set(users) - all_users
        if missing: raise NotFoundError("One or more users not found")
        new_members = list(dict.fromkeys(t["members"] + users))
        if len(new_members) > 50: raise ValidationError("A team cannot have more than 50 members")
        rows = read_all("teams")
        next(x for x in rows if x["id"] == t["id"])["members"] = new_members
        write_all("teams", rows)
        return dump({"id": t["id"]})

    def remove_users_from_team(self, request: str):
        d = parse_request(request); t = self._get(require_id(d))
        users = d.get("users")
        if not isinstance(users, list) or any(not isinstance(x, str) for x in users):
            raise ValidationError("'users' must be a list of user IDs")
        if t["admin"] in users: raise ValidationError("The team admin cannot be removed; assign another admin first")
        rows = read_all("teams")
        next(x for x in rows if x["id"] == t["id"])["members"] = [u for u in t["members"] if u not in users]
        write_all("teams", rows)
        return dump({"id": t["id"]})

    def list_team_users(self, request: str):
        t = self._get(require_id(parse_request(request)))
        members = set(t["members"])
        return dump([{"id": u["id"], "name": u["name"], "display_name": u["display_name"]}
                     for u in read_all("users") if u["id"] in members])

    def _get(self, tid):
        for t in read_all("teams"):
            if t["id"] == tid: return t
        raise NotFoundError("Team not found")
