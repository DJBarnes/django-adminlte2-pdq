from django.urls import path

from . import views


urlpatterns = [
    path("home/", views.Home.as_view(), name="home"),
    path("sample_form/", views.SampleFormView.as_view(), name="sample_form"),
    path("sample1/", views.Sample1.as_view(), name="sample1"),
    path("sample2/", views.Sample2.as_view(), name="sample2"),
    path("demo-css/", views.DemoCss.as_view(), name="demo-css"),
]
