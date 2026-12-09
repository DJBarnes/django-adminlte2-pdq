"""Django AdminLTE2 app configuration."""

# Third-Party Imports.
from django.apps import AppConfig


class AdminLte2PdqConfig(AppConfig):
    """App configuration. Registers the package's system checks, and checks the policy settings."""

    name = "adminlte2_pdq"
    verbose_name = "Django AdminLTE2 PDQ"

    def ready(self) -> None:
        # Importing the module registers its checks.
        from adminlte2_pdq import checks  # noqa: F401, PLC0415
        from adminlte2_pdq.app_settings import app_settings  # noqa: PLC0415

        # A whitelist used without its policy stops the project from starting, as when settings were read on import.
        # The policy is checked again each time it is read, for settings changed later, such as in tests.
        app_settings.check_policy()
        # An unknown ADMINLTE2_CONSISTENT_COLORS part stops the project from starting too, not only the first page.
        app_settings.CONSISTENT_COLORS  # noqa: B018
