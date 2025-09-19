"""
Course extra features - App Configuration
"""

import logging

from django.apps import AppConfig

from edx_django_utils.plugins import PluginSettings, PluginURLs, PluginContexts
from openedx.core.djangoapps.plugins.constants import ProjectType, SettingsType

log = logging.getLogger(__name__)


class ProgramConfig(AppConfig):
    name = "custom_programs"
    label = "custom_programs"

    # This is the text that appears in the Django admin console in all caps
    # as the title box encapsulating all Django app models that are registered
    # in admin.py.
    verbose_name = "Custom Programs"

    # See: https://edx.readthedocs.io/projects/edx-django-utils/en/latest/edx_django_utils.plugins.html
    plugin_app = {
        PluginURLs.CONFIG: {
            ProjectType.LMS: {
                PluginURLs.NAMESPACE: name,
                PluginURLs.REGEX: "^programs/",
                PluginURLs.RELATIVE_PATH: "urls",
            }
        },
        PluginSettings.CONFIG: {
            ProjectType.LMS: {
                # uncomment these to activate
                SettingsType.PRODUCTION: {PluginSettings.RELATIVE_PATH: "settings.production"},
                SettingsType.COMMON: {PluginSettings.RELATIVE_PATH: "settings.common"},
            }
        },
        # Configuration setting for Plugin Contexts for this app.
        PluginContexts.CONFIG: {
            # Configure the Plugin Signals for each Project Type, as needed.
            ProjectType.LMS: {
                # Key is the view that the app wishes to add context to and the value
                # is the function within the app that will return additional context
                # when called with the original context
                "course_dashboard": "custom_programs.context_api.get_dashboard_context"
            }
        },
    }

    def ready(self):
        from .signals import handlers

        log.debug("{label} is ready.".format(label=self.label))
