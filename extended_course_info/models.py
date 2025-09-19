"""
Models for Extended Course Info

If you make changes to this model, be sure to create an appropriate migration
file and check it in at the same time as your model changes. To do that,

1. Go to the edx-platform dir
2. ./manage.py lms makemigrations --settings=production 
3. ./manage.py lms migrate --settings=production
"""

from django.db import models

from model_utils.models import TimeStampedModel
from openedx.core.djangoapps.xmodule_django.models import CourseKeyField


class Courses(TimeStampedModel):
    """
    Model for storing course id and name.
    """

    course_key = CourseKeyField(db_index=True, max_length=512)
    name = models.CharField(max_length=512, db_index=True)

    def __str__(self):
        # Display both course name and course key
        return f"{self.name} ({self.course_key})"

    class Meta:
        app_label = "extended_course_info"
        verbose_name = "Course"
        verbose_name_plural = "Courses"
