from django.urls import path
from . import views

from StudentFeedback import views
from aagam_packages.django.view_extensions import generic


app_name = "StudentFeedback"

# region Aagam Sheth
urlpatterns = [
    path('student/aagam_feedback/', views.aagam_select_feedback, name="aagam_select_feedback"),
    path('student/aagam_add_feedback/<int:pk>/', views.aagam_feedback, name="aagam_add_feedback"),
]
# endregion

# region Yash Akbari
urlpatterns += [
    #path('student/feedback/home/', generic.ModelObjectListView.as_view(), name="student_feedback_home")
    path('student/feedback/home/', views.feedback_panel, name="student_feedback_home"),
    path('student/add_feedback/', views.add_feedback, name="add_feedback"),
    path('student/add_feedback_save', views.add, name="feed_save"),
    path('student/feedback', views.form_list, name="form_list"),
    path('educator/feedback', views.teacher_alternate, name="teacher_feedback")
]
# endregion
