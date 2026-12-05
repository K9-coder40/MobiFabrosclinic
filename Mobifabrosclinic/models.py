import re

from django.db import models
from urllib.parse import quote




class Appointment(models.Model):
    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Confirmed", "Confirmed"),
        ("Completed", "Completed"),
        ("Cancelled", "Cancelled"),
    ]

    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    date = models.DateField()
    department = models.CharField(max_length=100, blank=True, null=True)
    doctor = models.CharField(max_length=100, blank=True, null=True)
    message = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Pending")
    admin_reply = models.TextField(blank=True, null=True)
    replied_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def whatsapp_url(self):
        digits = "".join(ch for ch in (self.phone or "") if ch.isdigit())
        if digits.startswith("0") and len(digits) == 10:
            digits = "254" + digits[1:]
        elif digits.startswith("7") or digits.startswith("1"):
            digits = "254" + digits
        text = quote(
            f"Hello {self.name}, thank you for booking an appointment at MobiFabros Clinic for {self.date}."
        )
        return f"https://wa.me/{digits}?text={text}" if digits else ""

    def __str__(self):
        return f"Appointment: {self.name} on {self.date}"


class ContactMessage(models.Model):
    name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    subject = models.CharField(max_length=200, blank=True, default='')
    message = models.TextField()
    admin_reply = models.TextField(blank=True,default='')
    is_replied = models.BooleanField(default=False)
    replied_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def whatsapp_url(self):
        digits = re.sub(r'\D', '', self.phone or '')
        if not digits:
            return ''
        if digits.startswith('0') and len(digits) == 10:
            digits = '254' + digits[1:]
        elif len(digits) == 9 and digits[0] in ('7', '1'):
            digits = '254' + digits
        text = quote(
            f"Hello {self.name}, thank you for contacting MobiFabros Clinic regarding '{self.subject or 'your inquiry'}'."
        )
        return f"https://wa.me/{digits}?text={text}"