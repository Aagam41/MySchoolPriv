from django.urls import path
from . import views

from aagam_packages.django.view_extensions import generic


app_name = "StudentPerformancePrediction"


# region Aagam Sheth
urlpatterns = [
    path('student/prediction/<int:id>/', views.aagam_student_prediction, name="student_prediction"),
    path('staff/prediction/update-marks', views.staff_update_past_marks, name="staff_prediction_update_marks")
]
# endregion

# Bhavesh
urlpatterns += [
    path('student-prediction/', views.get_bhavesh_student_prediction, name="student_prediction_bhavesh"),

]