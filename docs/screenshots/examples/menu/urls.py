from django.urls import path

from . import views


urlpatterns = [
    path("dynamic/", views.dynamic, name="dynamic"),
]
