from . import views
from django.urls import path

app_name = 'FacultyView'

urlpatterns = [
    path("", views.faculty_view, name="faculty_view"),
    path("add_manually", views.add_manually, name="add_manually"),
    path("mark_attendance", views.mark_attendance, name="mark_attendance"),
    path("analytics", views.analytics_dashboard, name="analytics_dashboard"),
    path("get_new_qr/", views.get_new_qr, name="get_new_qr"),
]
