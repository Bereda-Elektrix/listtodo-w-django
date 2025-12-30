from django.test import TestCase
from django.core import mail
from tasks.utils import send_notification

class NotificationTests(TestCase):
    def test_send_notification_email_sent(self):
        subject = "New Task Assigned"
        recipient = "testuser@example.com"
        intro = "You have a new task."
        title = "Fix GitLab CI"
        details = {
            'description': 'The pipeline is failing on migrations.',
            'due_at': '2025-12-31',
            'priority': 'High'
        }
        send_notification(subject, recipient, intro, title, details)
        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertEqual(email.to, [recipient])
        self.assertEqual(email.subject, subject)

        self.assertIn(intro, email.body)
        self.assertIn(f"Title: {title}", email.body)
        self.assertIn("Description: The pipeline is failing", email.body)
        self.assertIn("Priority: High", email.body)

    def test_send_notification_no_details(self):
        """Test that the function works even when details is None."""
        send_notification("Update", "user@test.com", "Hello", "Simple Task")
        
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Simple Task", mail.outbox[0].body)