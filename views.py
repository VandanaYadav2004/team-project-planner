import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from validators import ValidationError, NotFoundError, ConflictError
from user_service import UserService
from team_service import TeamService
from project_board_service import ProjectBoardService

_USERS = UserService()
_TEAMS = TeamService()
_BOARDS = ProjectBoardService()

ROUTES = {
    "create_user": (_USERS, "create_user"),
    "list_users": (_USERS, "list_users"),
    "describe_user": (_USERS, "describe_user"),
    "update_user": (_USERS, "update_user"),
    "get_user_teams": (_USERS, "get_user_teams"),
    "create_team": (_TEAMS, "create_team"),
    "list_teams": (_TEAMS, "list_teams"),
    "describe_team": (_TEAMS, "describe_team"),
    "update_team": (_TEAMS, "update_team"),
    "add_users_to_team": (_TEAMS, "add_users_to_team"),
    "remove_users_from_team": (_TEAMS, "remove_users_from_team"),
    "list_team_users": (_TEAMS, "list_team_users"),
    "create_board": (_BOARDS, "create_board"),
    "close_board": (_BOARDS, "close_board"),
    "add_task": (_BOARDS, "add_task"),
    "update_task_status": (_BOARDS, "update_task_status"),
    "list_boards": (_BOARDS, "list_boards"),
    "export_board": (_BOARDS, "export_board"),
}

# These methods do not accept a request argument.
NO_ARGUMENT_METHODS = {"list_users", "list_teams"}


@csrf_exempt
def api(request, method):
    if method not in ROUTES:
        return JsonResponse({"error": "Unknown API method"}, status=404)

    service, method_name = ROUTES[method]

    if method_name in NO_ARGUMENT_METHODS:
        if request.method != "GET":
            return JsonResponse(
                {"error": f"{method_name} requires GET"},
                status=405,
            )
    elif request.method not in ("POST", "PUT", "PATCH", "DELETE"):
        return JsonResponse(
            {"error": "This API requires a JSON request body"},
            status=405,
        )

    try:
        if method_name in NO_ARGUMENT_METHODS:
            result = getattr(service, method_name)()
        else:
            if not request.body:
                raise ValidationError("A JSON request body is required")

            body = json.loads(request.body.decode("utf-8"))
            result = getattr(service, method_name)(json.dumps(body))

        parsed = json.loads(result) if isinstance(result, str) else result
        return JsonResponse(parsed, safe=not isinstance(parsed, list))

    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON request"}, status=400)
    except ConflictError as exc:
        return JsonResponse({"error": str(exc)}, status=409)
    except NotFoundError as exc:
        return JsonResponse({"error": str(exc)}, status=404)
    except ValidationError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    except (TypeError, KeyError) as exc:
        return JsonResponse({"error": str(exc)}, status=400)


def home(request):
    return JsonResponse({
        "message": "Team Project Planner API is running",
        "available_apis": list(ROUTES.keys()),
    })