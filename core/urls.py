from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"), path("upload/", views.upload_pdf, name="upload"),
    path("material/", views.study_material, name="material"), path("tutor/", views.tutor, name="tutor"),
    path("questions/", views.questions, name="questions"), path("test/", views.test, name="test"),
    path("performance/", views.performance, name="performance"), path("plan/", views.study_plan, name="plan"),
    path("settings/", views.settings_view, name="settings"), path("api/tutor/", views.tutor_api, name="tutor_api"),
    path("api/plan-toggle/", views.plan_toggle, name="plan_toggle"),
]
