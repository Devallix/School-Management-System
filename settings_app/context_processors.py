"""Template context processors for the settings application."""

from datetime import date

from .models import SchoolProfile, UserPreference
from .services import active_login_slides, login_slide_interval


def school_profile(request):
    """Expose the singleton school profile (name, logo, motto) to every template."""
    return {"school_profile": SchoolProfile.get(), "current_year": date.today().year}


def login_slideshow(request):
    """Expose the login page slideshow images and interval to every template."""
    return {
        "login_slides": list(active_login_slides()),
        "login_slide_interval": login_slide_interval(),
    }


def user_preferences(request):
    """Expose the logged-in user's theme so templates can switch the UI theme."""
    if not request.user.is_authenticated:
        return {"user_theme": "light"}
    return {"user_theme": UserPreference.get(request.user).theme.lower()}
