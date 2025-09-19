"""
Django models for programs.
"""

import pytz
import hashlib
import time
import json
import logging
import smtplib
import uuid
import os
from io import StringIO
from io import BytesIO
from django.db.models import Q
from ckeditor.fields import RichTextField
from boto.exception import BotoServerError
from decimal import Decimal
from datetime import datetime, timedelta

from django.core.exceptions import ValidationError
from django.contrib.sites.models import Site
from django.db import models
from django.core.mail.message import EmailMessage
from django.conf import settings
from django.urls import reverse
from django.core.validators import URLValidator
from django.contrib.auth.models import User
from django.utils.translation import gettext as _, gettext_noop
from model_utils.models import TimeStampedModel

from common.djangoapps.student.models import *
from common.djangoapps.edxmako.shortcuts import render_to_string
from common.djangoapps.util.models import CompressedTextField
from openedx.core.djangoapps.xmodule_django.models import CourseKeyField
from openedx.core.djangoapps.site_configuration import helpers as configuration_helpers
from lms.djangoapps.certificates.models import GeneratedCertificate
from extended_course_info.models import Courses

from .pdf import PDFInvoice
from .exceptions import MultipleCouponsNotAllowedException
from .validators import validate_bannner_extension

log = logging.getLogger("custom_programs")

ENROLLMENT_REQUEST_STATUSES = (
    ("pending", _("Pending")),
    ("approve", _("Approve")),
    ("reject", _("Reject")),
)

ORDER_STATUSES = (
    # The user is selecting what he/she wants to purchase.
    ("initiate", "initiate"),
    # user paying for program
    ("paying", "paying"),
    # The user has successfully purchased the items in the order.
    ("purchased", "purchased"),
    # The user's order has been refunded.
    ("refunded", "refunded"),
)


def content_file_name(instance, filename):
    hash_ = hashlib.sha1()
    hash_.update(str(time.time()))
    name = "programs/content-" + hash_.hexdigest()[:20] + "_" + filename
    return name


class Subject(TimeStampedModel):
    """
    Model for storing subject.
    """

    name = models.CharField(max_length=512)

    def __str__(self):
        return self.name

    class Meta:
        app_label = "custom_programs"
        verbose_name = "Subject"
        verbose_name_plural = "Subjects"


class Language(TimeStampedModel):
    """
    Model for storing language.
    """

    name = models.CharField(max_length=512)
    code = models.CharField(max_length=20)

    class Meta:
        app_label = "custom_programs"
        verbose_name = "Language"
        verbose_name_plural = "Language"

    def __str__(self):
        return self.name


class Institution(TimeStampedModel):
    """
    Model for storing Institution.
    """

    name = models.CharField(max_length=512)
    website_url = models.TextField(validators=[URLValidator()], blank=True, null=True)
    logo = models.ImageField(
        help_text=_("Upload only image file with .png, .jpeg, .jpg extension."),
        validators=[validate_bannner_extension],
    )

    class Meta:
        app_label = "custom_programs"
        verbose_name = "Institution"
        verbose_name_plural = "Institution"

    def __str__(self):
        return self.name


class Instructor(TimeStampedModel):
    """
    Model for storing Instructor.
    """

    name = models.CharField(max_length=512)
    designation = models.CharField(max_length=1024)
    profile_image = models.ImageField(
        help_text=_("Upload only image file with .png, .jpeg, .jpg extension."),
        validators=[validate_bannner_extension],
    )
    institution = models.ForeignKey(Institution, on_delete=models.CASCADE)

    class Meta:
        app_label = "custom_programs"
        verbose_name = "Instructor"
        verbose_name_plural = "Instructor"

    def __str__(self):
        return self.name


def increment_serial_number():
    last_data = ProgramGeneratedCertificate.objects.all().order_by("id").last()

    if not last_data:
        return "AA00001"
    last_serial_number = last_data.candidate_serialno
    characters = last_serial_number[:2]
    digits = int(last_serial_number[2:]) + 1
    if digits > 99999:
        second_char = characters[1]
        if second_char == "Z" and digits > 99999:
            first_char = chr(ord(characters[0]) + 1)
            characters = first_char + "A"
        else:
            second_char = chr(ord(characters[1]) + 1)
            characters = characters[:1] + second_char + characters[1 + 1 :]
        digits = 1

    return characters + "{0:05}".format(digits)


class Program(TimeStampedModel):
    """
    Model for storing programs.
    """

    overview = """<section class="overview">
        <h3 class="overview-title">
            Dummay text.
        </h3>
        <div class="overview-content">
            <p>
                This is paragraph 2 of the long course description. Add more paragraphs as needed. Make sure to enclose them in paragraph tags.
            </p>
        </div>
    </section>
    <section class="job-outlook">
        <h3>About This Path</h3>
        <ul>
            <li>
                This is paragraph 2 of the long course description. Add more paragraphs as needed. Make sure to enclose them in li tags.
            </li>
            <li>
                This is paragraph 2 of the long course description. Add more paragraphs as needed. Make sure to enclose them in li tags.
            </li>
            <li>
                This is paragraph 2 of the long course description. Add more paragraphs as needed. Make sure to enclose them in li tags.
            </li>
        </ul>
    </section>
    <section class="expected-learning">
        <h3>Overview:</h3>
        <ul>
            <li>This is paragraph 2 of the long course description. Add more paragraphs as needed. Make sure to enclose them in li tags.</li>
            <li>This is paragraph 2 of the long course description. Add more paragraphs as needed. Make sure to enclose them in li tags.</li>
            <li>This is paragraph 2 of the long course description. Add more paragraphs as needed. Make sure to enclose them in li tags.</li>
            <li>How to do full-stack software development using an agile approach in a pair or team</li>
            <li>This is paragraph 2 of the long course description. Add more paragraphs as needed. Make sure to enclose them in li tags.</li>
        </ul>
    </section>
    """

    name = models.CharField(max_length=512, db_index=True)
    start = models.DateField(_("Program Start Date"), null=True, blank=True)
    end = models.DateField(
        _("Program End Date"),
        null=True,
        blank=True,
        help_text=_("After this date, the program will not visible in the index page and program listing Page."),
    )
    enrollment_start = models.DateTimeField(_("Enrollment Start Date"), null=True, blank=True)
    enrollment_end = models.DateTimeField(
        _("Enrollment End Date"),
        null=True,
        blank=True,
        help_text=_("After this date, students are not able to enroll in this program."),
    )
    short_description = models.TextField(
        max_length=1024,
        help_text="Appears on the program about page. Limit to ~250 characters",
    )
    price = models.PositiveIntegerField(default=0)
    card = models.ImageField(
        _("Program Card"),
        blank=True,
        null=True,
        help_text=_("Upload only image file with .png, .jpeg, .jpg extension."),
        validators=[validate_bannner_extension],
    )
    banner = models.ImageField(
        _("Programe Banner"),
        blank=True,
        null=True,
        help_text=_("Upload only image file with .png, .jpeg, .jpg extension."),
        validators=[validate_bannner_extension],
    )
    introductory_video = models.FileField(blank=True, null=True)
    overview = RichTextField(_("Program Overview"), null=True, blank=True, default=overview)
    addition_info = RichTextField(_("Addition Info"), null=True, blank=True)
    language = models.ForeignKey(
        Language,
        related_name="program_language",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    duration = models.CharField(max_length=200, blank=True, null=True, verbose_name="Duration")
    instructors = models.ManyToManyField(Instructor, blank=True)
    courses = models.ManyToManyField(Courses)
    is_active = models.BooleanField(default=True)
    self_enrollment = models.BooleanField(_("Allow Self Enrollment"), default=True)

    class Meta:
        app_label = "custom_programs"
        verbose_name = "Program"
        verbose_name_plural = "Programs"

    def __str__(self):
        return self.name

    @classmethod
    def course_has_part_of_programs(cls, course_id):
        """
        Check this course is part of programs
        """
        programs = cls.objects.all()
        course_programs_details = []
        for program in programs:
            if program.start <= datetime.now(pytz.UTC).date():
                for course in program.courses.select_related():
                    if str(course.course_key) == course_id:
                        program_about = reverse(
                            "openedx.core.djangoapps.custom_programs.views.program_about",
                            args=[program.id],
                        )
                        course_programs_details.append({program.name: program_about})
                        break
                        # return True
        return course_programs_details

    @classmethod
    def set_start_and_end_date(cls, form):
        """
        Set start and end date
        """
        try:
            start, end = (
                form.data["start"].split(" To ")[0],
                form.data["start"].split(" To ")[1],
            )
            form.data["start"] = start
            form.data["end"] = end
            return form
        except Exception as e:
            return form

    @classmethod
    def get_active_programs(cls):
        """
        Return Active programs
        """
        now = datetime.now()
        active_programs = cls.objects.filter(
            Q(enrollment_end__gt=now) | Q(enrollment_end__isnull=True),
            Q(end__gt=now) | Q(end__isnull=True),
            is_active=True,
        )
        return active_programs


class ProgramEnrollmentRequest(TimeStampedModel):
    """Storing Program Order"""

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    program = models.ForeignKey(Program, on_delete=models.CASCADE)
    updated_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="updated_by",
    )
    status = models.CharField(max_length=32, default="pending", choices=ENROLLMENT_REQUEST_STATUSES)

    class Meta:
        app_label = "custom_programs"
        verbose_name = "ProgramEnrollmentRequest"
        verbose_name_plural = "Program Enrollment Requests"

    def __str__(self):
        return "{username} - {program} : {status}".format(
            username=self.user.username, program=self.program.name, status=self.status
        )

    @classmethod
    def create_or_update(cls, program_id, user_id, status="pending"):
        """
        Create or update Program enrollment request.
        """
        enrollment_request, created = cls.objects.get_or_create(program_id=program_id, user_id=user_id)
        enrollment_request.status = status
        enrollment_request.save()
        return enrollment_request

    @classmethod
    def get_active_request(cls, program_id, user_id):
        """
        Return active request for given user and program
        """
        try:
            return cls.objects.get(program_id=program_id, user_id=user_id, status="pending")
        except Exception as e:
            return None


class ProgramOrder(TimeStampedModel):
    """Storing Program Order"""

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    program = models.ForeignKey(Program, on_delete=models.CASCADE)
    item_name = models.CharField(max_length=200, blank=True)
    item_price = models.IntegerField(blank=True, null=True, default=0)
    currency = models.CharField(default=settings.PAID_COURSE_REGISTRATION_CURRENCY, max_length=30, blank=True)
    discounted_price = models.IntegerField(blank=True, null=True, default=0)
    discount_applied = models.BooleanField(default=0)
    status = models.CharField(max_length=32, default="initiate", choices=ORDER_STATUSES)
    processor_response_json = CompressedTextField(verbose_name="Processor Response JSON", blank=True, null=True)
    purchase_time = models.DateTimeField(null=True, blank=True)
    refunded_time = models.DateTimeField(null=True, blank=True)
    bill_to_first = models.CharField(max_length=64, blank=True)
    bill_to_last = models.CharField(max_length=64, blank=True)
    bill_to_street1 = models.CharField(max_length=128, blank=True)
    bill_to_street2 = models.CharField(max_length=128, blank=True)
    bill_to_city = models.CharField(max_length=64, blank=True)
    bill_to_state = models.CharField(max_length=8, blank=True)
    bill_to_postalcode = models.CharField(max_length=16, blank=True)
    bill_to_country = models.CharField(max_length=64, blank=True)

    class Meta:
        app_label = "custom_programs"
        verbose_name = "Program Order"
        verbose_name_plural = "Program Order"

    @property
    def processor_response(self):
        if self.processor_response_json:
            return json.loads(self.processor_response_json)

    def __str__(self):
        return self.user.username

    @classmethod
    def get_cart_for_user(cls, user):
        """
        Always use this to preserve the property that at most 1 order per user has status = 'cart'
        """
        # find the newest element in the db
        try:
            cart_order = cls.objects.filter(user=user, status="initiate").order_by("-id")[:1].get()
        except ObjectDoesNotExist:
            # if nothing exists in the database, create a new cart
            cart_order, _created = cls.objects.get_or_create(user=user, status="initiate")
        return cart_order

    @classmethod
    def get_or_create_order(cls, user, program):
        """
        if not then create order for user

        user: user object
        program: program object

        return
            order object
        """
        cart_order, _created = ProgramOrder.objects.get_or_create(user=user, program=program, status="initiate")
        cart_order.item_name = cart_order.program.name
        cart_order.item_price = cart_order.program.price
        cart_order.save()
        return cart_order

    def generate_pdf_receipt(self):
        """
        Generates the pdf receipt for the order
        and returns the pdf_buffer.
        """
        items_data = []

        items_data.append(
            {
                "item_description": self.item_name,
                "quantity": 1,
                "list_price": self.item_price,
                "discount": self.item_price - self.discounted_price,
                "item_total": self.item_price,
            }
        )
        pdf_buffer = BytesIO()

        PDFInvoice(
            items_data=items_data,
            item_id=str(self.id),
            date=self.purchase_time,
            is_invoice=False,
            total_cost=self.item_price,
            payment_received=self.item_price,
            balance=0,
        ).generate_pdf(pdf_buffer)
        return pdf_buffer

    def send_confirmation_emails(self, pdf_file, site_name):
        """
        send confirmation e-mail
        """
        recipient_list = [(self.user.username, self.user.email, "user")]  # pylint: disable=no-member

        subject = _("Order Payment Confirmation")

        dashboard_url = "{base_url}{dashboard}".format(base_url=site_name, dashboard=reverse("dashboard"))
        try:
            from_address = configuration_helpers.get_value("email_from_address", settings.PAYMENT_SUPPORT_EMAIL)
            # Send a unique email for each recipient. Don't put all email
            # addresses in a single email.
            for recipient in recipient_list:
                message = render_to_string(
                    "custom_programs/emails/order_confirmation_email.txt",
                    {
                        "order": self,
                        "recipient_name": recipient[0],
                        "recipient_type": recipient[2],
                        "site_name": site_name,
                        "dashboard_url": dashboard_url,
                        "currency_symbol": settings.PAID_COURSE_REGISTRATION_CURRENCY[1],
                        "order_placed_by": "{username} ({email})".format(
                            username=self.user.username, email=self.user.email
                        ),
                        "has_billing_info": settings.FEATURES["STORE_BILLING_INFO"],
                        "platform_name": configuration_helpers.get_value("platform_name", settings.PLATFORM_NAME),
                        "payment_support_email": configuration_helpers.get_value(
                            "payment_support_email",
                            settings.PAYMENT_SUPPORT_EMAIL,
                        ),
                        "payment_email_signature": configuration_helpers.get_value("payment_email_signature"),
                    },
                )
                email = EmailMessage(
                    subject=subject,
                    body=message,
                    from_email=from_address,
                    to=[recipient[1]],
                )

                if pdf_file is not None:
                    email.attach("Receipt.pdf", pdf_file.getvalue(), "application/pdf")
                else:
                    file_buffer = StringIO.StringIO(_("pdf download unavailable right now, please contact support."))
                    email.attach("pdf_not_available.txt", file_buffer.getvalue(), "text/plain")
                email.send()
        # sadly need to handle diff. mail backends individually
        except (smtplib.SMTPException, BotoServerError):
            log.error("Failed sending confirmation e-mail for order %d", self.id)

    def purchase(
        self,
        first="",
        last="",
        street1="",
        street2="",
        city="",
        state="",
        postalcode="",
        country="",
        processor_reply_dump="",
    ):
        """
        Call to mark this order as purchased.  Iterates through its OrderItems and calls
        their purchased_callback

        `first` - first name of person billed (e.g. John)
        `last` - last name of person billed (e.g. Smith)
        `street1` - first line of a street address of the billing address (e.g. 11 Cambridge Center)
        `street2` - second line of a street address of the billing address (e.g. Suite 101)
        `city` - city of the billing address (e.g. Cambridge)
        `state` - code of the state, province, or territory of the billing address (e.g. MA)
        `postalcode` - postal code of the billing address (e.g. 02142)
        `country` - country code of the billing address (e.g. US)
        `processor_reply_dump` - all the parameters returned by the processor

        """
        if self.status == "purchased":
            log.error(
                "`purchase` method called on order {}, but order is already purchased.".format(
                    self.id
                )  # pylint: disable=no-member
            )
            return
        self.status = "purchased"
        self.purchase_time = datetime.now(pytz.utc)
        self.bill_to_first = first
        self.bill_to_last = last
        self.bill_to_city = city
        self.bill_to_state = state
        self.bill_to_country = country
        self.bill_to_postalcode = postalcode
        self.processor_response_json = processor_reply_dump
        self.bill_to_street1 = street1
        self.bill_to_street2 = street2

        # save these changes on the order, then we can tell when we are in an
        # inconsistent state
        self.save()
        # this should return all of the objects with the correct types of the
        # subclasses

        site_name = configuration_helpers.get_value("SITE_NAME", settings.SITE_NAME)

        try:
            pdf_file = self.generate_pdf_receipt()
        except Exception:  # pylint: disable=broad-except
            log.exception("Exception at creating pdf file.")
            pdf_file = None

        try:
            self.send_confirmation_emails(pdf_file, site_name)
        except Exception:  # pylint: disable=broad-except
            # Catch all exceptions here, since the Django view implicitly
            # wraps this in a transaction.  If the order completes successfully,
            # we don't want to roll back just because we couldn't send
            # the confirmation email.
            log.exception("Error occurred while sending payment confirmation email")

    def has_items(self, item_type=None):
        """
        Does the cart have any items in it?
        If an item_type is passed in then we check to see if there are any items of that class type
        """
        return False


class ProgramEnrollment(TimeStampedModel):
    """Storing Program Enrollment"""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="program_user")
    program = models.ForeignKey(Program, on_delete=models.CASCADE)
    is_active = models.BooleanField(default=0)

    class Meta:
        app_label = "custom_programs"
        verbose_name = "Program Enrollment"
        verbose_name_plural = "Program Enrollment"

    def __str__(self):
        return self.user.username

    @classmethod
    def is_enrolled(cls, user, program_id):
        if not user.is_authenticated:
            return False
        try:
            record = cls.objects.get(user=user, program__id=program_id)
            return record.is_active
        except cls.DoesNotExist:
            return False

    @classmethod
    def enroll(cls, user, program_id):
        try:
            program = Program.objects.get(pk=program_id)
        except:
            return False

        change_course_enrollment, _create = cls.objects.get_or_create(user=user, program=program)
        change_course_enrollment.is_active = True
        change_course_enrollment.save()

        for course in program.courses.select_related():
            CourseEnrollment.enroll(user, course.course_key)
        return True

    @classmethod
    def unenroll(cls, user, program_id):
        try:
            program = Program.objects.get(pk=program_id)
        except:
            return False

        for course in program.courses.select_related():
            CourseEnrollment.unenroll(user, course.course_key)
        change_course_enrollment = cls.objects.get(user=user, program=program)
        change_course_enrollment.is_active = False
        change_course_enrollment.save()

        return True

    @classmethod
    def get_my_programs(cls, user):
        return cls.objects.filter(user=user, is_active=True)


class ProgramCoupon(TimeStampedModel):
    """
    This table contains coupon codes
    A user can get a discount offer on course if provide coupon code for programs
    """

    code = models.CharField(max_length=32, db_index=True)
    description = models.CharField(max_length=255, null=True, blank=True)
    program = models.ForeignKey(Program, on_delete=models.CASCADE)
    percentage_discount = models.IntegerField(default=0)
    users = models.ManyToManyField(User, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    for_all_user = models.BooleanField(default=False)
    expiration_date = models.DateTimeField(null=True, blank=True)

    class Meta:
        app_label = "custom_programs"
        verbose_name = "Program Coupon"
        verbose_name_plural = "Program Coupons"

    def __str__(self):
        return "[Coupon] code: {} program: {}".format(self.code.decode("utf-8"), self.program.name.decode("utf-8"))

    @property
    def display_expiry_date(self):
        """
        return the coupon expiration date in the readable format
        """
        return (self.expiration_date - timedelta(days=1)).strftime("%B %d, %Y") if self.expiration_date else None


class ProgramCouponRedemption(TimeStampedModel):
    """
    This table contain coupon redemption info of programs
    """

    order = models.ForeignKey(ProgramOrder, db_index=True, on_delete=models.CASCADE)
    user = models.ForeignKey(User, db_index=True, on_delete=models.CASCADE)
    coupon = models.ForeignKey(ProgramCoupon, db_index=True, on_delete=models.CASCADE)

    class Meta:
        app_label = "custom_programs"
        verbose_name = "Program Coupon Redemption"
        verbose_name_plural = "Program Coupon Redemptions"

    @classmethod
    def get_discount_price(cls, percentage_discount, value):
        """
        return discounted price against coupon
        """
        discount = Decimal("{0:.2f}".format(Decimal(percentage_discount / 100.00) * value))
        return value - discount

    @classmethod
    def add_coupon_redemption(cls, coupon, order):
        """
        add coupon info into coupon_redemption model
        """
        is_redemption_applied = False
        coupon_redemptions = cls.objects.filter(order=order, user=order.user)
        for coupon_redemption in coupon_redemptions:
            if coupon_redemption.coupon.code != coupon.code or coupon_redemption.coupon.id == coupon.id:
                log.exception(
                    "Coupon redemption already exist for user '%s' against order id '%s'",
                    order.user.username,
                    order.id,
                )
                raise MultipleCouponsNotAllowedException
        for_all = False
        if coupon.for_all_user or order.user in coupon.users.select_related():
            for_all = True
        if order.program.id == coupon.program.id and for_all:
            coupon_redemption = cls(order=order, user=order.user, coupon=coupon)
            coupon_redemption.save()
            discount_price = cls.get_discount_price(coupon.percentage_discount, order.item_price)
            order.discounted_price = discount_price
            order.discount_applied = True
            order.save()
            log.info(
                "Discount generated for user %s against order id '%s'",
                order.user.username,
                order.id,
            )
            is_redemption_applied = True
        return is_redemption_applied
        return is_redemption_applied

    @classmethod
    def remove_coupon_redemption_from_cart(cls, user, order):
        """
        This method delete coupon redemption
        """
        coupon_redemption = cls.objects.filter(user=user, order=order)
        if coupon_redemption:
            coupon_redemption.delete()
            log.info(
                "Coupon redemption entry removed for user %s for order %s",
                user,
                order.id,
            )


class ProgramCertificateSignatories(TimeStampedModel):
    """
    This table Certificate Signatories of programs
    """

    program = models.ForeignKey(Program, on_delete=models.CASCADE)
    name = models.CharField(
        max_length=150,
        help_text="The name of this signatory as it should appear on certificates.",
    )
    title = models.CharField(
        max_length=100,
        help_text="Titles more than 100 characters may prevent students from printing their certificate on a single page.",
    )
    institution = models.ForeignKey(
        Institution,
        on_delete=models.CASCADE,
        help_text="The organization that this signatory belongs to, as it should appear on certificates.",
    )
    signature_image = models.ImageField(
        help_text=_("Upload only image file with .png, .jpeg, .jpg extension."),
        validators=[validate_bannner_extension],
    )

    def __str__(self):
        return self.name

    class Meta:
        app_label = "custom_programs"
        verbose_name = "Program Certificate Signatories"
        verbose_name_plural = "Program Certificate Signatories"


class ProgramGeneratedCertificate(TimeStampedModel):
    """
    This table storing Generated Certificate of user
    """

    program = models.ForeignKey(Program, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    status = models.CharField(max_length=32, default="unavailable")
    key = models.CharField(max_length=32, blank=True, default="")
    verify_uuid = models.CharField(max_length=32, blank=True, default="", db_index=True)
    issued = models.BooleanField(default=False)
    candidate_serialno = models.CharField(max_length=8, db_index=True)
    download_url = models.CharField(max_length=1024, null=True, blank=True, default="")

    def __str__(self):
        return self.program.name

    class Meta:
        app_label = "custom_programs"
        verbose_name = "Program Generated Certificate"
        verbose_name_plural = "Program Generated Certificate"

    @classmethod
    def create_user_certificate(cls, user, program, issued=False):
        if issued:
            program_certy, _created = cls.objects.get_or_create(
                user=user,
                program=program,
            )
            if _created:
                program_certy.verify_uuid = uuid.uuid4().hex
            program_certy.issued = issued
            program_certy.status = "downloadable"
            program_certy.save()
            return program_certy
        else:
            try:
                program_certy = cls.objects.get(
                    user=user,
                    program=program,
                )
                program_certy.issued = issued
                program_certy.save()
            except Exception as e:
                return False
        return False

    @classmethod
    def is_eligible_for_certificate(cls, user, program):
        """
        Check given user is eligible for program certificate
        """
        courses = program.courses.select_related()
        is_eligible = False
        for course in courses:
            try:
                certificate = GeneratedCertificate.objects.get(
                    user=user, course_id=course.course_key, status="downloadable"
                )
            except GeneratedCertificate.DoesNotExist:
                break
        else:
            is_eligible = True

        return is_eligible


def template_assets_path(instance, filename):
    """
    Delete the file if it already exist and returns the certificate template asset file path.

    :param instance: CertificateTemplateAsset object
    :param filename: file to upload
    :return path: path of asset file e.g. certificate_template_assets/1/filename
    """
    name = os.path.join("program_certificate_assets", str(instance.id), filename)
    fullname = os.path.join(settings.MEDIA_ROOT, name)
    if os.path.exists(fullname):
        os.remove(fullname)
    return name


class ProgramCertificateTemplateAsset(TimeStampedModel):
    """A set of assets to be used in custom web certificate templates.

    This model stores assets used in custom web certificate templates
    such as image, css files.

    .. no_pii:
    """

    description = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text=_("Description of the asset."),
    )
    asset = models.FileField(
        upload_to=template_assets_path,
        help_text=_("Asset file. It could be an image or css file."),
    )
    asset_slug = models.SlugField(
        max_length=255,
        unique=True,
        null=True,
        help_text=_("Asset's unique slug. We can reference the asset in templates using this value."),
    )

    def save(self, *args, **kwargs):
        """save the certificate template asset"""
        if self.pk is None:
            asset_image = self.asset
            self.asset = None
            super().save(*args, **kwargs)
            self.asset = asset_image

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.asset.url}"

    class Meta:
        app_label = "custom_programs"
        verbose_name = "Program Certificate Template Asset"
        verbose_name_plural = "Program Certificate Template Asset"


class ProgramCertificateTemplate(TimeStampedModel):
    """A set of custom web certificate templates for Program.

    Web certificate templates are Django web templates
    to replace PDF certificate.

    A particular course may have several kinds of certificate templates
    (e.g. honor and verified).

    .. no_pii:
    """

    program = models.OneToOneField(Program, on_delete=models.CASCADE)
    template = RichTextField(_("HTML Template"))
    is_active = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.program.name}"

    class Meta:
        app_label = "custom_programs"
        verbose_name = "Program Certificate Template"
        verbose_name_plural = "Program Certificate Template"
