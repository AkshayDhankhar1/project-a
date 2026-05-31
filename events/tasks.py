import logging
from django.utils import timezone
from datetime import timedelta
from django.db.models.signals import post_save
from django.dispatch import receiver
from celery import shared_task
from events.models import Event, Enrollment
from events.services import BrevoEmailService

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Enrollment)
def send_enrollment_notification(sender, instance, created, **kwargs):
    """Sends enrollment confirmation when seeker enrolls in an event"""
    if instance.status == 'enrolled':
        send_enrollment_email_async.delay(instance.seeker.email, instance.event.title)


@shared_task
def send_enrollment_email_async(email, event_title):
    """Asynchronous task to send event enrollment email"""
    logger.info(f"Sending enrollment notification for '{event_title}' to {email}")
    email_service = BrevoEmailService()
    email_service.send_event_notification(email, event_title)


@shared_task
def send_event_reminders():
    """Finds events starting in the next 1 hour and sends email reminders to enrollees"""
    now = timezone.now()
    one_hour_later = now + timedelta(hours=1)
    
    # Find upcoming events starting between now and one hour from now
    events = Event.objects.filter(starts_at__range=(now, one_hour_later))
    
    logger.info(f"Running send_event_reminders. Found {events.count()} events starting soon.")
    
    email_service = BrevoEmailService()
    reminders_sent = 0
    
    for event in events:
        enrollments = event.enrollments.filter(status='enrolled')
        for enrollment in enrollments:
            seeker = enrollment.seeker
            starts_at_str = event.starts_at.strftime('%Y-%m-%d %H:%M:%S UTC')
            success = email_service.send_event_reminder(
                recipient_email=seeker.email,
                event_title=event.title,
                starts_at=starts_at_str
            )
            if success:
                reminders_sent += 1
                
    logger.info(f"Finished send_event_reminders. Sent {reminders_sent} reminders.")
    return reminders_sent


@shared_task
def send_follow_up_emails():
    """Finds events that ended in the last 1 hour and sends thank you/follow-up emails to enrollees"""
    now = timezone.now()
    one_hour_ago = now - timedelta(hours=1)
    
    # Find events that ended in the last hour
    events = Event.objects.filter(ends_at__range=(one_hour_ago, now))
    
    logger.info(f"Running send_follow_up_emails. Found {events.count()} recently ended events.")
    
    email_service = BrevoEmailService()
    follow_ups_sent = 0
    
    for event in events:
        enrollments = event.enrollments.filter(status='enrolled')
        for enrollment in enrollments:
            seeker = enrollment.seeker
            success = email_service.send_follow_up_email(
                recipient_email=seeker.email,
                event_title=event.title
            )
            if success:
                follow_ups_sent += 1
                
    logger.info(f"Finished send_follow_up_emails. Sent {follow_ups_sent} follow-ups.")
    return follow_ups_sent
