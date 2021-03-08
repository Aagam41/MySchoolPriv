from django.urls import path

from aagam_packages.django.view_extensions import generic


app_name = "StudentFeedback"

# region Aagam Sheth
urlpatterns = [
    path('student/feedback/home/', generic.ModelObjectListView.as_view(), name="student_feedback_home")
]
# endregion
