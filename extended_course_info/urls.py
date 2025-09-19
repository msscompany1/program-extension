"""
Defines the URL routes for this app.
"""

from django.conf import settings
from django.urls import path, re_path

app_name = "extended_course_info"

from .views import *

urlpatterns = []
