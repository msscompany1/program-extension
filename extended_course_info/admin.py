from django.contrib import admin
from .models import Courses


class CoursesAdmin(admin.ModelAdmin):
    """Admin Interface for Courses model."""

    list_display = ["course_key", "name"]
    search_fields = ["course_key", "name"]


admin.site.register(Courses, CoursesAdmin)
