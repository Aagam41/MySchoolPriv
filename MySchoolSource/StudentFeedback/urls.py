from django.urls import path
from . import views

from StudentFeedback import views
from aagam_packages.django.view_extensions import generic


app_name = "StudentFeedback"


urlpatterns = [
    #path('student/feedback/home/', generic.ModelObjectListView.as_view(), name="student_feedback_home")
    path('student/feedback/home/', views.feedback_panel, name="student_feedback_home"),
    path('student/add_feedback/', views.add_feedback, name="add_feedback")
]


urlpatterns += [
    path('get_prediction_data/', views.get_prediction_data, name='get_prediction_data'),
    path('get_teacher_dashboard/', views.get_teacher_dashboard, name='get_teacher_dashboard'),
    path('student_prediction/',views.student_prediction, name='student_prediction'),
    path('student_data_prediction' , views.student_data_prediction , name='student_data_prediction')
]