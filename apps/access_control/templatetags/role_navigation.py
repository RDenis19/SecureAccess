from django import template
from django.core.exceptions import PermissionDenied

from apps.access_control.services import ROLE_MANAGER_PERMISSIONS, configured_groups, require_role_manager
from apps.accounts.authorization import current_session_actor

register = template.Library()


@register.simple_tag
def show_roles_navigation(user):
    if not user.is_authenticated or user.is_staff or user.is_superuser:
        return False
    if not user.has_perms(ROLE_MANAGER_PERMISSIONS):
        return False
    try:
        require_role_manager(current_session_actor(user, lock=False), configured_groups())
    except PermissionDenied:
        return False
    return True
