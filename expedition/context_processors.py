"""Small values that every template needs (Unit III / Unit VI)."""

from datetime import date


def site_settings(request):
    """Make branding, the current year and the cookie-based theme available
    to all templates without repeating them in every view."""
    return {
        'site_name': 'NORTHSTAR',
        'site_tagline': 'Polar Expedition Logistics & Asset Management',
        'current_year': date.today().year,
        'theme': request.COOKIES.get('polar_theme', 'light'),
    }
