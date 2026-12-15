from typing import Any, Dict

from .models import AuditLog


def _extract_client_ip(request) -> str:
    if not request:
        return None
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_admin_action(
    actor,
    action: str,
    entity_type: str,
    entity_id: str,
    before_state: Dict[str, Any] = None,
    after_state: Dict[str, Any] = None,
    request=None,
) -> AuditLog:
    return AuditLog.objects.create(
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        before_state=before_state or {},
        after_state=after_state or {},
        ip_address=_extract_client_ip(request),
    )
