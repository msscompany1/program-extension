from django.contrib.admin import widgets
from dal import autocomplete
from django import forms

from .models import *


class ProgramCouponForm(forms.ModelForm):
    """
    A ProgramCoupon Form.
    """

    def __init__(self, *args, **kwargs):
        super(ProgramCouponForm, self).__init__(*args, **kwargs)
        self.fields["users"].help_text = "You can type Username Or Email, It will give suggestions accordingly."
        self.fields["for_all_user"].help_text = "All Users will access this coupon."
        self.fields["for_all_user"].label = "ALLOW ALL USER"

    class Meta:
        model = ProgramCoupon
        # widgets = {
        #     'users': autocomplete.ModelSelect2Multiple(url='user-autocomplete', attrs={'data-placeholder': 'Select Users', 'data-minimum-input-length': 3}),
        # }
        fields = [
            "code",
            "description",
            "program",
            "percentage_discount",
            "for_all_user",
            "users",
            "is_active",
            "expiration_date",
        ]
