from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.mail import send_mail
from django.db.models import Q
from django.http import HttpResponse
from django.urls import reverse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Appointment, ContactMessage


def index(request):
    return render(request, 'index.html')


def about(request):
    return render(request, 'about.html')


def departments(request):
    return render(request, 'departments.html')


def services(request):
    return render(request, 'services.html')


def appointment(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        date = request.POST.get('date')
        department = request.POST.get('department')
        doctor = request.POST.get('doctor')
        message_text = request.POST.get('message')

        Appointment.objects.create(
            name=name,
            email=email,
            phone=phone,
            date=date,
            department=department,
            doctor=doctor,
            message=message_text,
        )
        messages.success(request, 'Your appointment request has been successfully submitted!')
        return redirect('index')

    return render(request, 'appointment.html')


def contact(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        phone=request.POST.get('phone', '').strip(),
        subject = request.POST.get('subject')
        message_text = request.POST.get('message')

        ContactMessage.objects.create(
            name=name,
            email=email,
            phone=phone,
            subject=subject,
            message=message_text,
        )
        messages.success(request, 'Your message has been sent successfully. We will get back to you soon!')
        return redirect('index')

    return render(request, 'contact.html')


def is_staff_user(user):
    return user.is_authenticated and user.is_staff


def login_view(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('admin_dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_staff:
            login(request, user)
            return redirect('admin_dashboard')
        messages.error(request, 'Invalid staff credentials or insufficient permissions.')

    return render(request, 'login.html')


@require_POST
def logout_view(request):
    logout(request)
    return redirect('login')


@login_required(login_url='login_view')
@user_passes_test(is_staff_user, login_url='login_view')
def admin_dashboard(request):
    query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()

    appointments = Appointment.objects.all().order_by('-created_at')
    contact_messages = ContactMessage.objects.all().order_by('-created_at')

    if query:
        appointments = appointments.filter(
            Q(name__icontains=query)
            | Q(phone__icontains=query)
            | Q(email__icontains=query)
            | Q(department__icontains=query)
            | Q(doctor__icontains=query)
        )
        contact_messages = contact_messages.filter(
            Q(name__icontains=query)
            | Q(email__icontains=query)
            | Q(subject__icontains=query)
            | Q(message__icontains=query)
        )

    if status_filter:
        appointments = appointments.filter(status=status_filter)

    context = {
        'appointments': appointments,
        'contact_messages': contact_messages,
        'total_appointments': Appointment.objects.count(),
        'pending_appointments': Appointment.objects.filter(status='Pending').count(),
        'confirmed_appointments': Appointment.objects.filter(status='Confirmed').count(),
        'unread_messages': ContactMessage.objects.filter(is_replied=False).count(),
        'query': query,
        'status_filter': status_filter,
    }
    return render(request, 'admin_dashboard.html', context)


@login_required(login_url='login_view')
@user_passes_test(is_staff_user, login_url='login_view')
@require_POST
def reply_appointment(request, pk):
    appt = get_object_or_404(Appointment, pk=pk)
    status = request.POST.get('status', appt.status)
    reply_text = request.POST.get('admin_reply', '').strip()

    if status in dict(Appointment.STATUS_CHOICES):
        appt.status = status

    if reply_text:
        appt.admin_reply = reply_text
        appt.replied_at = timezone.now()

    appt.save()

    if reply_text and appt.email:
        try:
            send_mail(
                subject=f'MobiFabros Clinic - Appointment Update ({appt.date})',
                message=(
                    f'Dear {appt.name},\n\n'
                    f'{reply_text}\n\n'
                    f'Appointment Status: {appt.status}\n'
                    f'Date: {appt.date}\n\n'
                    f'Warm regards,\nMobiFabros Clinic'
                ),
                from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', None),
                recipient_list=[appt.email],
                fail_silently=False,
            )
            messages.success(request, f'Updated appointment and emailed {appt.name}.')
        except Exception:
            messages.warning(
                request,
                f'Saved reply for {appt.name}, but email delivery failed (check SMTP settings).',
            )
    else:
        messages.success(request, f'Appointment for {appt.name} marked as {appt.status}.')

    return redirect('admin_dashboard')


@login_required(login_url='login_view')
@user_passes_test(is_staff_user, login_url='login_view')
@require_POST
def reply_contact_message(request, pk):
    msg = get_object_or_404(ContactMessage, pk=pk)
    reply_text = request.POST.get('admin_reply', '').strip()

    if not reply_text:
        messages.error(request, 'Reply message cannot be empty.')
        return redirect('admin_dashboard')

    msg.admin_reply = reply_text
    msg.is_replied = True
    msg.replied_at = timezone.now()
    msg.save()

    try:
        send_mail(
            subject=f"Re: {msg.subject or 'Your Inquiry'} - MobiFabros Clinic",
            message=(
                f'Dear {msg.name},\n\n'
                f'{reply_text}\n\n'
                f'Warm regards,\nMobiFabros Clinic'
            ),
            from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', None),
            recipient_list=[msg.email],
            fail_silently=False,
        )
        messages.success(request, f'Reply sent to {msg.name} ({msg.email}).')
    except Exception:
        messages.warning(
            request,
            f'Reply saved in dashboard, but email delivery to {msg.email} failed (check SMTP settings).',
        )

    return redirect('admin_dashboard')
def sitemap_xml(request):
    public_routes = [
        ("index", "1.0", "weekly"),
        ("about", "0.8", "monthly"),
        ("departments", "0.8", "monthly"),
        ("services", "0.8", "monthly"),
        ("appointment", "0.9", "weekly"),
        ("contact", "0.7", "monthly"),
    ]
    base_url = "https://mobifabrosclinic-owcl.onrender.com"
    url_entries = []
    for route_name, priority, changefreq in public_routes:
        loc = f"{base_url}{reverse(route_name)}"
        url_entries.append(
            f"  <url>\n"
            f"    <loc>{loc}</loc>\n"
            f"    <changefreq>{changefreq}</changefreq>\n"
            f"    <priority>{priority}</priority>\n"
            f"  </url>"
        )

    xml_body = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(url_entries)
        + "\n</urlset>"
    )
    return HttpResponse(xml_body, content_type="application/xml; charset=utf-8")


def robots_txt(request):
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin/",
        "Disallow: /admin_dashboard/",
        "Disallow: /login/",
        "Disallow: /logout/",
        "Sitemap: https://mobifabrosclinic-owcl.onrender.com/sitemap.xml",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")