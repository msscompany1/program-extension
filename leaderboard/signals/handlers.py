from django.dispatch import receiver

from ..models import LeaderBoard
from openedx.core.djangoapps.signals.signals import COURSE_GRADE_CHANGED


@receiver(COURSE_GRADE_CHANGED)
def update_leaderboard(**kwargs):
    user = kwargs.get("user")
    course_grade = kwargs.get("course_grade")
    course_key = kwargs.get("course_key")
    points = course_grade.summary.get("percent") * 100
    grade = course_grade.summary.get("grade")
    has_passed = True
    if grade is None:
        has_passed = False

    leaderboard, _created = LeaderBoard.objects.get_or_create(user=user, course_id=course_key)
    leaderboard.score = points
    leaderboard.has_passed = has_passed
    leaderboard.save()
