import os
from decouple import config
import sib_api_v3_sdk
from sib_api_v3_sdk.rest import ApiException
import logging

logger = logging.getLogger(__name__)


class BrevoEmailService:
    """Service to handle email sending via Brevo (SendinBlue)"""
    
    def __init__(self):
        self.api_key = config('BREVO_API_KEY', default='')
        self.sender_email = config('BREVO_SENDER_EMAIL', default='noreply@example.com')
        self.sender_name = config('BREVO_SENDER_NAME', default='Events Platform')
        
        if self.api_key:
            configuration = sib_api_v3_sdk.Configuration()
            configuration.api_key['api-key'] = self.api_key
            self.api_instance = sib_api_v3_sdk.TransactionalEmailsApi(
                sib_api_v3_sdk.ApiClient(configuration)
            )
        else:
            self.api_instance = None
    
    def send_otp(self, recipient_email, otp_code):
        """Send OTP to user email"""
        if not self.api_instance:
            logger.warning(f"Brevo API key not configured. OTP {otp_code} for {recipient_email} not sent")
            return False
        
        try:
            send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
                to=[{"email": recipient_email}],
                sender={"name": self.sender_name, "email": self.sender_email},
                subject="Your OTP Code",
                html_content=f"""
                <html>
                <body>
                    <h2>Email Verification</h2>
                    <p>Your OTP code is: <strong>{otp_code}</strong></p>
                    <p>This code will expire in 5 minutes.</p>
                    <p>If you didn't request this, please ignore this email.</p>
                </body>
                </html>
                """
            )
            response = self.api_instance.send_transac_email(send_smtp_email)
            logger.info(f"OTP email sent to {recipient_email}")
            return True
        except ApiException as e:
            logger.error(f"Failed to send OTP email: {str(e)}")
            return False
    
    def send_event_notification(self, recipient_email, event_title):
        """Send event notification email"""
        if not self.api_instance:
            logger.warning(f"Brevo API key not configured. Notification for {event_title} not sent to {recipient_email}")
            return False
        
        try:
            send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
                to=[{"email": recipient_email}],
                sender={"name": self.sender_name, "email": self.sender_email},
                subject=f"Event Notification: {event_title}",
                html_content=f"""
                <html>
                <body>
                    <h2>Event Confirmation</h2>
                    <p>You have successfully enrolled in <strong>{event_title}</strong></p>
                    <p>Check your profile for more details.</p>
                </body>
                </html>
                """
            )
            response = self.api_instance.send_transac_email(send_smtp_email)
            logger.info(f"Event notification sent to {recipient_email}")
            return True
        except ApiException as e:
            logger.error(f"Failed to send event notification: {str(e)}")
            return False
    
    def send_event_reminder(self, recipient_email, event_title, starts_at):
        """Send event reminder email"""
        if not self.api_instance:
            logger.warning(f"Brevo API key not configured. Reminder for {event_title} not sent to {recipient_email}")
            return False
        
        try:
            send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
                to=[{"email": recipient_email}],
                sender={"name": self.sender_name, "email": self.sender_email},
                subject=f"Reminder: {event_title} starts in 1 hour",
                html_content=f"""
                <html>
                <body>
                    <h2>Event Reminder</h2>
                    <p><strong>{event_title}</strong> is starting in 1 hour!</p>
                    <p>Starts at: <strong>{starts_at}</strong></p>
                    <p>Don't miss it!</p>
                </body>
                </html>
                """
            )
            response = self.api_instance.send_transac_email(send_smtp_email)
            logger.info(f"Event reminder sent to {recipient_email}")
            return True
        except ApiException as e:
            logger.error(f"Failed to send event reminder: {str(e)}")
            return False
    
    def send_follow_up_email(self, recipient_email, event_title):
        """Send follow-up email to recent enrollees"""
        if not self.api_instance:
            logger.warning(f"Brevo API key not configured. Follow-up email not sent to {recipient_email}")
            return False
        
        try:
            send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
                to=[{"email": recipient_email}],
                sender={"name": self.sender_name, "email": self.sender_email},
                subject=f"Thank you for enrolling in {event_title}",
                html_content=f"""
                <html>
                <body>
                    <h2>Thank You for Enrolling!</h2>
                    <p>Thank you for enrolling in <strong>{event_title}</strong></p>
                    <p>We look forward to seeing you at the event!</p>
                    <p>If you have any questions, feel free to reach out.</p>
                </body>
                </html>
                """
            )
            response = self.api_instance.send_transac_email(send_smtp_email)
            logger.info(f"Follow-up email sent to {recipient_email}")
            return True
        except ApiException as e:
            logger.error(f"Failed to send follow-up email: {str(e)}")
            return False
