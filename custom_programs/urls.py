from django.urls import path, re_path
from .views import *


app_name = "custom_programs"

urlpatterns = [
    re_path(
        "certificates/(?P<certificate_uuid>[0-9a-f]{32})/", prorgam_user_certificate, name="prorgam_user_certificate"
    ),
    re_path("(?P<program_id>[0-9]+)/info", program_info, name="program_info"),
    re_path("(?P<program_id>[0-9]+)/enroll", program_enroll, name="program_enroll"),
    re_path("(?P<program_id>[0-9]+)/", program_about, name="program_about"),
    path("unenroll/", program_unenroll, name="program_unenroll"),
    re_path("receipt/(?P<ordernum>[0-9]+)/", show_program_receipt, name="show_program_receipt"),
    re_path("buy/(?P<program_id>[0-9]+)/", program_buy, name="program_buy"),
    path("program_postpay_callback/", program_postpay_callback, name="program_postpay_callback"),
    path("program_listing/", program_listing, name="program_listing"),
    path("reset_code_redemption/", reset_code_redemption, name="reset_code_redemption"),
    path("use_code/", use_code, name="use_code"),
    path("get_site_courses/", get_site_courses, name="get_site_courses"),
]
