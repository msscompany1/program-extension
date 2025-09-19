import logging
from django.conf import settings
from django.views.generic import View
from django.utils import timezone
from django.db.models import Count, Q
from common.djangoapps.edxmako.shortcuts import render_to_response, render_to_string
from common.djangoapps.util.json_request import JsonResponse

log = logging.getLogger(__name__)
