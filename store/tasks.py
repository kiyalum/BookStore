from celery import shared_task
from django.core.management import call_command


@shared_task
def cleanup_expired_sessions_task():
    """Periodic cleanup of expired Django sessions."""
    call_command('clearsessions')
    return "Expired sessions cleared successfully"
