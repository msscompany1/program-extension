"""
    Manage signal handlers here
"""

import logging

from django.dispatch import receiver
from django.db.models.signals import post_save
from xmodule.modulestore.django import SignalHandler
from openedx.core.djangoapps.content.course_overviews.models import CourseOverview
from ..models import Courses

log = logging.getLogger(__name__)


@receiver(SignalHandler.course_published)
def course_publish_signal_handler(sender, course_key, **kwargs):
    """
    Receives publishing signal and update it into course manage
    """
    try:
        overview = CourseOverview.get_from_id(course_key)
        course, _ = Courses.objects.get_or_create(course_key=course_key)
        course.name = overview.display_name_with_default
        course.save()
    except Exception as e:
        log.info("Failed to create custom course object. Error: {}".format(str(e)))


@receiver(SignalHandler.course_deleted)
def _listen_for_course_delete(sender, course_key, **kwargs):  # pylint: disable=unused-argument
    """
    Catches the signal that a course has been deleted from Studio and
    invalidates the corresponding Course cache entry if one exists.
    """
    Courses.objects.filter(course_key=course_key).delete()
