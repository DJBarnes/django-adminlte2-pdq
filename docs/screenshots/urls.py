"""
URLs for the docs screenshots: the test project's URLs, plus the example pages from the docs.
"""

# Third-Party Imports.
from django.contrib import messages
from django.shortcuts import render
from django.urls import include, path
from django.utils.safestring import mark_safe
from django.views.generic import TemplateView


def messages_page(request):
    """A page with messages of several levels, for the ADMINLTE2_GROUP_MESSAGES screenshots."""
    for level, text in (
        (messages.INFO, "Your report is ready."),
        (messages.ERROR, "The export failed."),
        (messages.INFO, "3 new orders."),
        (messages.SUCCESS, "Settings saved."),
        (messages.ERROR, "The mail server didn't answer."),
        (
            messages.ERROR,
            mark_safe(
                "The import stopped at 2 rows:"
                "<ul><li>Row 4: no email address</li><li>Row 9: the date isn't valid</li></ul>"
            ),
        ),
        (messages.WARNING, "Your password expires in 3 days."),
    ):
        messages.add_message(request, level, text)
    return render(request, "adminlte2/base.html", {})


def sample_page(request, name):
    """A sample page for a screenshot, from samples/<name>.html, with the colors in the colors query parameter."""
    colors = request.GET.get("colors", "primary,teal,orange,purple,maroon,indigo").split(",")
    return render(
        request,
        f"samples/{name}.html",
        {
            "colors": colors,
            "bootstrap_colors": ["primary", "info", "success", "warning", "danger"],
            "adminlte_colors": ["light-blue", "aqua", "green", "yellow", "red"],
        },
    )


urlpatterns = [
    path("reports/monthly/", TemplateView.as_view(template_name="reports/monthly_report.html"), name="monthly_report"),
    # The user dropdown example links to a profile page.
    path("profile/", TemplateView.as_view(template_name="adminlte2/home.html"), name="profile"),
    path("messages/", messages_page),
    path("samples/<slug:name>/", sample_page),
    path("", include("tests.django_adminlte2_pdq.django_test_project.urls")),
]
