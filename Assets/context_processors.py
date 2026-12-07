from .models import PortalLink, PasswordResetRequest


def portal_links_processor(request):
    pending_reset_count = 0
    is_portal_admin = False
    user = getattr(request, 'user', None)
    if user and user.is_authenticated:
        role_val = ''
        if hasattr(user, 'profile') and user.profile.role:
            role_val = user.profile.role.strip().lower()
        if request.session.get('is_faculty') or user.is_superuser or role_val == 'admin':
            is_portal_admin = True
            pending_reset_count = PasswordResetRequest.objects.filter(status='PENDING').count()
    return {
        'nav_portal_links': PortalLink.objects.all().order_by('id'),
        'pending_reset_count': pending_reset_count,
        'is_portal_admin': is_portal_admin,
    }
