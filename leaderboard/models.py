# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import models

from django.contrib.auth.models import User
from model_utils.models import TimeStampedModel
from opaque_keys.edx.django.models import CourseKeyField


class LeaderBoard(TimeStampedModel):
    """
    Model for store course wise score
    """

    user = models.ForeignKey(User, on_delete=models.CASCADE, db_index=True)
    course_id = CourseKeyField(max_length=255, db_index=True)
    score = models.FloatField(max_length=255, null=True)
    has_passed = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Leaderboard"
        verbose_name_plural = "Leaderboard"

    def __unicode__(self):
        return self.user.username

    @classmethod
    def get_score(cls, user, course_key):
        """
        Returen score for given user and course id.
        """
        try:
            leaderboard = cls.objects.get(user=user, course_id=course_key)
            return leaderboard.score, leaderboard.has_passed
        except Exception as e:
            return 0.00, False
