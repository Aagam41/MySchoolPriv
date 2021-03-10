from django.urls import path
from . import views

from aagam_packages.django.view_extensions import generic


app_name = "StudentPerformancePrediction"


# region Aagam Sheth
urlpatterns = [
    path('student/prediction/<int:id>/', views.aagam_student_prediction, name="student_prediction"),
    path('student/prediction/', views.aagam_student_prediction, name="student_prediction")
]
# endregion
