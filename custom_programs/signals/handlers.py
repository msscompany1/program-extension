"""
    Manage signal handlers here
"""

import logging

from django.dispatch import receiver
from django.db.models.signals import post_save
from xmodule.modulestore.django import SignalHandler
from openedx.core.djangoapps.content.course_overviews.models import CourseOverview
from lms.djangoapps.certificates.models import GeneratedCertificate
from ..models import Courses, Program, ProgramGeneratedCertificate

log = logging.getLogger(__name__)


@receiver(SignalHandler.course_deleted)
def _listen_for_course_delete(sender, course_key, **kwargs):  # pylint: disable=unused-argument
    """
    Catches the signal that a course has been deleted from Studio and
    invalidates the corresponding Course cache entry if one exists.
    """
    Courses.objects.filter(course_key=course_key).delete()


@receiver(SignalHandler.course_published)
def course_publish_signal_handler(sender, course_key, **kwargs):
    """
    Receives publishing signal and update it into course manage
    """
    Courses.create_or_update_from_course_overview(instance)


@receiver(post_save, sender=GeneratedCertificate)
def program_certificate_update(sender, instance, **kwargs):
    """
    Recive course certificate generation task and generate program certificate.
    """
    if instance.status == "downloadable":
        programs = Program.objects.filter(courses__course_key=instance.course_id)
        for program in programs:
            if ProgramGeneratedCertificate.is_eligible_for_certificate(instance.user, program):
                ProgramGeneratedCertificate.create_user_certificate(instance.user, program, issued=True)
