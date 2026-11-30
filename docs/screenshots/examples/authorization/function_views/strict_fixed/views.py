from django.shortcuts import render

from adminlte2_pdq.decorators import (
    allow_without_permissions,
    permission_required,
    permission_required_one,
)
from adminlte2_pdq.forms import SampleForm


def home(request):
    """Show home page"""
    return render(request, "adminlte2/home.html", {})


@allow_without_permissions
def sample_form(request):
    """Show sample form"""
    form = SampleForm()
    return render(request, "adminlte2/sample_form.html", {"form": form})


@permission_required(["auth.add_permission", "auth.view_permission"])
def sample1(request):
    """Show sample1 page"""
    return render(request, "adminlte2/sample1.html", {})


@permission_required_one(["auth.add_permission", "auth.view_permission"])
def sample2(request):
    """Show sample2 page"""
    return render(request, "adminlte2/sample2.html", {})


def demo_css(request):
    """Show the demo CSS home page."""
    return render(request, "adminlte2_demo_css/home.html")
