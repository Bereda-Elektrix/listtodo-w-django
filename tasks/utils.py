# tasks/utils.py
from django.core.mail import send_mail
from django.conf import settings

def send_notification(subject, recipient_email, intro, title, details=None):
    message = f"{intro}\n\n"
    message += f"Title: {title}\n"
    
    if details:
        if 'description' in details:
            message += f"Description: {details['description']}\n"
        if 'due_at' in details:
            message += f"Due at: {details['due_at']}\n"
        if 'priority' in details:
            message += f"Priority: {details['priority']}\n"
            
    message += "\nLog in to the app to view the latest details."
    
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [recipient_email],
        fail_silently=False,
    )