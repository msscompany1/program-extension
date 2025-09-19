# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.contrib import admin
from .models import LeaderBoard


class LeaderBoardAdmin(admin.ModelAdmin):
    list_display = ["user", "course_id", "score", "has_passed"]
    search_fields = ["user__email", "course_id"]
    list_filter = ["has_passed"]


admin.site.register(LeaderBoard, LeaderBoardAdmin)
