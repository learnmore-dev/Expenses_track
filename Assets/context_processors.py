from .models import PortalLink, PasswordResetRequest


def portal_links_processor(request):
    pending_reset_count = 0
    if getattr(request, 'user', None) and request.user.is_authenticated and request.session.get('is_faculty'):
        pending_reset_count = PasswordResetRequest.objects.filter(status='PENDING').count()
    return {
        'nav_portal_links': PortalLink.objects.all().order_by('id'),
        'pending_reset_count': pending_reset_count,
    }
