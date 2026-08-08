"""Custom template filters shared across EBSMS templates."""

from django import template

register = template.Library()


@register.simple_tag(takes_context=True)
def has_any_perm(context, *permissions):
    """Return True if the current user holds any of the given permissions.

    Superusers always pass. Usage:

        {% has_any_perm "academics.view_term" "academics.view_classroom" as can_view_academics %}
    """
    user = context.request.user
    return user.is_superuser or any(user.has_perm(perm) for perm in permissions)


@register.filter
def get_attr(obj, path):
    """Resolve a dotted attribute path on an object, e.g. ``level.name``."""
    value = obj
    for part in str(path).split("."):
        try:
            value = getattr(value, part)
        except (AttributeError, ValueError, TypeError):
            return ""
        if value is None:
            return ""
    if callable(value):
        try:
            return value()
        except Exception:
            return ""
    return value


@register.filter
def get_item(mapping, key):
    """Look up a key in a mapping (dict or similar)."""
    try:
        return mapping.get(key, "")
    except (AttributeError, TypeError):
        return ""


@register.filter
def get_nested_item(mapping, key_path):
    """Look up a nested key in a mapping using a list of keys."""
    try:
        keys = str(key_path).split("_")
        value = mapping
        for key in keys:
            value = value.get(key, "")
            if not value:
                return ""
        return value
    except (AttributeError, TypeError):
        return ""


@register.simple_tag(takes_context=True)
def lookup(context, mapping, *keys):
    """Look up nested keys in a mapping."""
    try:
        value = mapping
        for key in keys:
            value = value.get(str(key), "")
            if not value:
                return ""
        return value
    except (AttributeError, TypeError):
        return ""


@register.filter
def split(value, separator=","):
    """Split a string into a list, trimming whitespace."""
    if not value:
        return []
    return [part.strip() for part in str(value).split(separator) if part.strip()]


@register.simple_tag(takes_context=True)
def pagination_url(context, page_number):
    """Build a page URL that preserves the current query string.

    Returns e.g. ``?q=Ama&gender=F&page=2`` so filters/search survive
    pagination on every list page.
    """
    request = context.get("request")
    if request is None:
        return f"?page={page_number}"
    params = request.GET.copy()
    params["page"] = page_number
    return f"?{params.urlencode()}"


_PAGE_ICONS = {
    "student": "fa-user-graduate",
    "teacher": "fa-chalkboard-user",
    "class": "fa-school",
    "subject": "fa-book",
    "user": "fa-user-circle",
    "users": "fa-users",
    "profile": "fa-user-circle",
    "password": "fa-key",
    "notification": "fa-bell",
    "search": "fa-magnifying-glass",
    "analytics": "fa-chart-line",
    "academic": "fa-graduation-cap",
    "attendance": "fa-calendar-check",
    "finance": "fa-coins",
    "library": "fa-book-open-reader",
    "book": "fa-book",
    "issue": "fa-hand-holding",
    "inventory": "fa-boxes-stacked",
    "report": "fa-file-chart-line",
    "result": "fa-file-pen",
    "promotion": "fa-arrow-right-arrow-left",
    "risk": "fa-shield-halved",
    "audit": "fa-list-check",
    "settings": "fa-gear",
    "backup": "fa-database",
    "health": "fa-heart-pulse",
    "maintenance": "fa-wrench",
    "admission": "fa-file-signature",
    "invoice": "fa-receipt",
    "payment": "fa-money-bill-wave",
    "login": "fa-right-to-bracket",
    "preference": "fa-sliders",
    "audit": "fa-list-check",
}

_FALLBACK_ICON = "fa-folder-open"


@register.simple_tag
def page_icon_for(title):
    """Infer a Font Awesome icon class from a page title.

    Used by the shared page header so every page gets a branded icon chip
    without each template having to pass one explicitly.
    """
    name = str(title or "").strip().lower()
    if not name:
        return _FALLBACK_ICON
    # Word-by-word match first (e.g. "Student List" -> student).
    for word in name.split():
        word = word.rstrip("s")
        if word in _PAGE_ICONS:
            return _PAGE_ICONS[word]
    # Then a substring match on the whole title (e.g. "Attendance Analytics").
    for key, icon in _PAGE_ICONS.items():
        if key in name:
            return icon
    return _FALLBACK_ICON
