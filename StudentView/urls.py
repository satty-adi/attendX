from . import views
from django.urls import path

app_name = 'StudentView'

urlpatterns = [
    path("", views.index, name="index"),
    path("add_manually_post", views.add_manually_post, name="add_manually_post"),
    path("submitted", views.submitted, name="submitted"),
    path('scan/', views.scanner_view, name='scanner'),
    path('verify_attendance/', views.verify_attendance, name='verify_attendance'),
    path('student/<str:student_roll>/', views.student_dashboard, name='student_dashboard'),
]
