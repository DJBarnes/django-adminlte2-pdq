from django.urls import path

from . import views


urlpatterns = [
    path("home/", views.home, name="home"),
    path("sample_form/", views.sample_form, name="sample_form"),
    path("sample1/", views.sample1, name="sample1"),
    path("sample2/", views.sample2, name="sample2"),
    path("demo-css/", views.demo_css, name="demo-css"),
]
