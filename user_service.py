import json
from user_base import UserBase
from storage import read_all, write_all, now, new_id
from validators import parse_request, required_string, require_id, dump, NotFoundError, ConflictError, ValidationError

class UserService(UserBase):
    def create_user(self, request: str) -> str:
        d = parse_request(request)
        name = required_string(d, "name", 64)
        display = required_string(d, "display_name", 64)
        rows = read_all("users")
        if any(x["name"].casefold() == name.casefold() for x in rows):
            raise ConflictError("User name already exists")
        uid = new_id()
        rows.append({"id": uid, "name": name, "display_name": display, "creation_time": now()})
        write_all("users", rows)
        return dump({"id": uid})

    def list_users(self) -> str:
        return dump([{k: u[k] for k in ("name", "display_name", "creation_time")} for u in read_all("users")])

    def describe_user(self, request: str) -> str:
        uid = require_id(parse_request(request))
        u = self._get(uid)
        return dump({"name": u["name"], "display_name": u["display_name"], "creation_time": u["creation_time"]})

    def update_user(self, request: str) -> str:
        d = parse_request(request)
        uid = require_id(d)
        payload = d.get("user")
        if not isinstance(payload, dict):
            raise ValidationError("'user' must be an object")
        if "name" in payload and payload["name"] != self._get(uid)["name"]:
            raise ValidationError("User name cannot be updated")
        display = required_string(payload, "display_name", 128)
        rows = read_all("users")
        for u in rows:
            if u["id"] == uid:
                u["display_name"] = display
                write_all("users", rows)
                return dump({"id": uid})
        raise NotFoundError("User not found")

    def get_user_teams(self, request: str) -> str:
        uid = require_id(parse_request(request))
        self._get(uid)
        users_teams = []
        for t in read_all("teams"):
            if uid == t["admin"] or uid in t["members"]:
                users_teams.append({k: t[k] for k in ("name", "description", "creation_time")})
        return dump(users_teams)

    def _get(self, uid):
        for u in read_all("users"):
            if u["id"] == uid:
                return u
        raise NotFoundError("User not found")
