from leaderboard.models import LeaderBoard
from openedx.core.djangoapps.content.course_overviews.models import CourseOverview
from .models import ProgramEnrollment


def get_dashboard_context(existing_context, *args, **kwargs):
    """
    Retun list of enrolled program in dashboard context.
    """
    user = existing_context.get("user")
    my_programs = ProgramEnrollment.get_my_programs(user)
    program_list = []
    for enrollment in my_programs:
        program = enrollment.program
        courses = program.courses.select_related()
        c_progress = 0
        program_courses = list()
        for course in courses:
            overview = CourseOverview.get_from_id(course.course_key)
            points, passed = LeaderBoard.get_score(user, course.course_key)
            c_progress += points
            progress = "not-started"
            if passed:
                progress = "completed"
            elif int(points) > 0:
                progress = "in-progress"
            course_info = {
                "id": overview.id,
                "name": overview.display_name_with_default,
                "points": points,
                "progress": progress,
            }
            program_courses.append(course_info)
        program_progress = int(c_progress / len(courses))
        program_info = {
            "id": program.id,
            "name": program.name,
            "card_image": program.card.url,
            "courses": program_courses,
            "progress": program_progress,
        }
        program_list.append(program_info)
    additional_context = {"my_programs": program_list}
    return additional_context
