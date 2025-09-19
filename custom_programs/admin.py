import os

from django import forms
from django.contrib import admin
from django.core.validators import ValidationError
from django.forms import SelectMultiple, Textarea
from django.db import models

from opaque_keys.edx.keys import CourseKey
from common.djangoapps.student.models import CourseEnrollment

from .models import *
from .forms import ProgramCouponForm
from .helpers import enrollment_request_status_notification


class SubjectAdmin(admin.ModelAdmin):
    list_display = ["name"]
    search_fields = ["name"]


class LanguageAdmin(admin.ModelAdmin):
    list_display = ["name", "code"]
    search_fields = ["name", "code"]


class InstitutionAdmin(admin.ModelAdmin):

    list_display = ["name", "website_url"]
    search_fields = ["name", "website_url"]


class InstructorAdmin(admin.ModelAdmin):
    list_display = ["name", "designation", "get_institution"]
    list_filter = ["designation", "institution__name"]
    search_fields = ["name"]

    def get_institution(self, obj):
        return obj.institution.name

    get_institution.admin_order_field = "institution"  # Allows column order sorting
    get_institution.short_description = "institution name"  # Renames column head


class ProgramForm(forms.ModelForm):
    """
    Create Program Form for changes field label, add help text and make field required.
    """

    def __init__(self, *args, **kwargs):
        super(ProgramForm, self).__init__(*args, **kwargs)
        self.fields["end"].required = True
        self.fields["start"].required = True
        self.fields["enrollment_start"].required = True
        self.fields["enrollment_end"].required = True
        self.fields["card"].required = True
        self.fields["banner"].required = True


class ProgramAdmin(admin.ModelAdmin):
    form = ProgramForm
    list_display = ["name", "start", "enrollment_start", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["name"]
    filter_horizontal = ["courses"]
    fields = [
        "name",
        "start",
        "end",
        "enrollment_start",
        "enrollment_end",
        "short_description",
        "card",
        "banner",
        "introductory_video",
        "overview",
        "addition_info",
        "duration",
        "courses",
        "is_active",
        "self_enrollment",
    ]


class ProgramEnrollmentRequestAdmin(admin.ModelAdmin):
    list_display = ["get_user_email", "user", "program", "status", "updated_by", "created", "modified"]
    list_filter = ["program", "status"]
    search_fields = ["program__name", "user__username"]
    raw_id_fields = ["user", "program"]

    def save_model(self, request, obj, form, change):
        if obj.status == "approve":
            ProgramEnrollment.enroll(obj.user, obj.program.id)
        if obj.status in ["approve", "reject"]:
            enrollment_request_status_notification(obj)
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)

    def get_user_email(self, instance):
        return instance.user.email

    get_user_email.short_description = "Email"


class ProgramEnrollmentAdmin(admin.ModelAdmin):
    list_display = ["user", "program", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["program__name", "user__username"]
    raw_id_fields = ["user"]

    def save_model(self, request, obj, form, change):
        try:
            for course in obj.program.courses.values():
                CourseEnrollment.enroll(obj.user, CourseKey.from_string(course.get("course_key")))
        except Exception:
            pass
        return super(ProgramEnrollmentAdmin, self).save_model(request, obj, form, change)


class ProgramCouponAdmin(admin.ModelAdmin):
    form = ProgramCouponForm
    list_display = [
        "code",
        "program",
        "percentage_discount",
        "is_active",
        "expiration_date",
    ]
    list_filter = ["is_active", "percentage_discount", "program"]
    search_fields = ["program__name", "code", "percentage_discount"]


class ProgramCouponRedemptionAdmin(admin.ModelAdmin):
    raw_id_fields = ["user"]
    list_display = ["user", "coupon", "order"]


class ProgramOrderAdmin(admin.ModelAdmin):
    list_display = ["user", "program"]


class ProgramCertificateSignatoriesAdmin(admin.ModelAdmin):
    list_display = ["name", "title", "institution", "program"]
    list_filter = ["institution__name", "program__name"]
    search_fields = ["name", "title"]


class ProgramGeneratedCertificateAdmin(admin.ModelAdmin):
    list_display = ["user", "program", "issued", "candidate_serialno"]
    list_filter = ["program", "issued"]
    raw_id_fields = ["user"]


class ProgramCertificateTemplateAssetAdmin(admin.ModelAdmin):
    """
    Django admin customizations for CertificateTemplateAsset model
    """

    list_display = (
        "description",
        "asset_slug",
    )
    prepopulated_fields = {"asset_slug": ("description",)}


class ProgramCertificateTemplateAdmin(admin.ModelAdmin):
    """
    Django admin customizations for CertificateTemplate model
    """

    search_fields = ["program__name"]
    list_display = ("id", "program", "is_active")


admin.site.register(Program, ProgramAdmin)
admin.site.register(ProgramEnrollmentRequest, ProgramEnrollmentRequestAdmin)
admin.site.register(ProgramEnrollment, ProgramEnrollmentAdmin)
admin.site.register(ProgramGeneratedCertificate, ProgramGeneratedCertificateAdmin)
# admin.site.register(ProgramCertificateSignatories, ProgramCertificateSignatoriesAdmin)
admin.site.register(ProgramCertificateTemplateAsset, ProgramCertificateTemplateAssetAdmin)
admin.site.register(ProgramCertificateTemplate, ProgramCertificateTemplateAdmin)

# admin.site.register(Subject, SubjectAdmin)
# admin.site.register(Language, LanguageAdmin)
# admin.site.register(Institution, InstitutionAdmin)
# admin.site.register(Instructor, InstructorAdmin)
# admin.site.register(ProgramCoupon, ProgramCouponAdmin)
# admin.site.register(ProgramCouponRedemption, ProgramCouponRedemptionAdmin)
# admin.site.register(ProgramOrder, ProgramOrderAdmin)
