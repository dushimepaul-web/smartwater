def session_simulation(request):
    """Session de simulation en cours, pour l'en-tête de toutes les pages Smart Environment."""
    if not request.path.startswith('/env/') or not getattr(request, 'user', None) \
            or not request.user.is_authenticated:
        return {}
    from .services import session_courante
    return {'session_simulation': session_courante()}
