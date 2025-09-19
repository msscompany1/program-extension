import logging

from django.conf import settings
from common.djangoapps.edxmako.shortcuts import render_to_string
from django.core.mail import EmailMessage
from django.utils.translation import gettext as _, gettext_noop
from .models import *


log = logging.getLogger(__name__)


def enrollment_request_notification(enrollment_request):
    """
    Send program enrollment request email notificztions to admin users
    """
    subject = _("New Program Enrollment Request")
    approve_link = "{LMS_ROOT}/admin/custom_programs/programenrollmentrequest/{id}/change/".format(
        LMS_ROOT=settings.LMS_ROOT_URL, id=enrollment_request.id
    )
    context = {
        "username": enrollment_request.user.get_full_name() or enrollment_request.user.username,
        "program_name": enrollment_request.program.name,
        "approve_link": approve_link,
        "platform_name": settings.PLATFORM_NAME,
    }
    message = render_to_string("custom_programs/emails/admin_enrollment_request_notification.txt", context)

    for receiver in settings.ADMIN_USERS:
        try:
            log.info(message)
            email = EmailMessage(
                subject=subject,
                body=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[receiver],
            )
            email.send()
            log.info("Successfully email sent to {}.".format(receiver))
        except Exception as e:
            log.info(
                "Failed to send email notification to {email}. Error: {error}".format(email=receiver, error=str(e))
            )


def enrollment_request_status_notification(enrollment_request):
    """
    Send program enrollment request status email notificztions to end user
    """
    subject = _("Program Enrollment Request Status")
    context = {
        "username": enrollment_request.user.get_full_name() or enrollment_request.user.username,
        "program_name": enrollment_request.program.name,
        "status": enrollment_request.status,
        "platform_name": settings.PLATFORM_NAME,
    }
    message = render_to_string("custom_programs/emails/enrollment_request_status_email.txt", context)
    try:
        log.info(message)
        email = EmailMessage(
            subject=subject,
            body=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[enrollment_request.user.email],
        )
        email.send()
        log.info("Successfully email sent to {}.".format(enrollment_request.user.email))
    except Exception as e:
        log.info(
            "Failed to send email notification to {email}. Error: {error}".format(
                email=enrollment_request.user.email, error=str(e)
            )
        )
