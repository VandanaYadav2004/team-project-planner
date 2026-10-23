"""Shared JSON and field validation helpers."""
import json

class ValidationError(ValueError):
    pass

class NotFoundError(LookupError):
    pass

class ConflictError(ValueError):
    pass

def parse_request(request):
    if not isinstance(request, str):
        raise ValidationError("Request must be a JSON string")
    try:
        data = json.loads(request)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ValidationError("Invalid JSON request") from exc
    if not isinstance(data, dict):
        raise ValidationError("Request JSON must be an object")
    return data

def required_string(data, key, max_length, *, allow_empty=False):
    value = data.get(key)
    if not isinstance(value, str):
        raise ValidationError(f"'{key}' must be a string")
    value = value.strip()
    if not value and not allow_empty:
        raise ValidationError(f"'{key}' cannot be empty")
    if len(value) > max_length:
        raise ValidationError(f"'{key}' cannot exceed {max_length} characters")
    return value

def require_id(data, key="id"):
    return required_string(data, key, 128)

def dump(value):
    return json.dumps(value, ensure_ascii=False)
