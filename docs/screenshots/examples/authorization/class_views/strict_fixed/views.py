from django.shortcuts import render
from django.views import View

from adminlte2_pdq.forms import SampleForm
from adminlte2_pdq.mixins import (
    AllowWithoutPermissionsMixin,
    PermissionRequiredMixin,
)


class Home(View):
    """Show home page"""

    def get(self, request, *args, **kwargs):
        return render(request, "adminlte2/home.html", {})


class SampleFormView(AllowWithoutPermissionsMixin, View):
    """Show sample form"""

    def get(self, request, *args, **kwargs):
        form = SampleForm()
        return render(request, "adminlte2/sample_form.html", {"form": form})


class Sample1(PermissionRequiredMixin, View):
    """Show sample1 page"""

    permission_required = ["auth.add_permission", "auth.view_permission"]

    def get(self, request, *args, **kwargs):
        return render(request, "adminlte2/sample1.html", {})


class Sample2(PermissionRequiredMixin, View):
    """Show sample2 page"""

    permission_required_one = ["auth.add_permission", "auth.view_permission"]

    def get(self, request, *args, **kwargs):
        return render(request, "adminlte2/sample2.html", {})


class DemoCss(View):
    """Show the demo CSS home page."""

    def get(self, request, *args, **kwargs):
        return render(request, "adminlte2_demo_css/home.html")
