from django.shortcuts import render
from django.http import JsonResponse, HttpResponse
from MySchoolHome import views as mshv
from . import models

from .models import StudentEfficacy
from .models import PredictionData
from StudentPerformance.models import PaperType
from MySchoolHome.models import MySchoolUser

from MySchoolHome import views
from .MachineLearningModels import LinearRegression


# Create your views here.

# Aagam Sheth
#
# def aagam_student_prediction(request, **kwargs):
#     if request.user.groups.filter(name='Learner').exists():
#         if request.user.pk != kwargs.get("id"):
#             raise PermissionError
#
#     learner_data = MySchoolUser.objects.get(auth_user=kwargs.get("id"))
#
#     prediction_data = StudentEfficacy.objects.get(student=learner_data)
#
#     father_education = ""
#     internet_facility = ""
#     study_time = ""
#     paid_tuition = ""
#     past_failures = ""
#     free_time = ""
#     extra_curricular_activities = ""
#     absences = ""
#     class_engagement = ""
#     health = ""
#
#     if prediction_data.father_education == 0:
#         father_education = "No education"
#     elif prediction_data.father_education == 1:
#         father_education = "Primary Education"
#     elif prediction_data.father_education == 2:
#         father_education = "Secondary Education"
#     elif prediction_data.father_education == 3:
#         father_education = "Graduate Study"
#     elif prediction_data.father_education == 4:
#         father_education = "Post Graduate Study"
#     elif prediction_data.father_education == 5:
#         father_education = "Doctor of Philosophy"
#
#     if prediction_data.internet_facility == 0:
#         internet_facility = "Not Available"
#     elif prediction_data.internet_facility == 1:
#         internet_facility = "Available"
#
#     study_time = prediction_data.study_time
#
#     if prediction_data.paid_tuition == 0:
#         paid_tuition = "None"
#     elif prediction_data.paid_tuition == 1:
#         paid_tuition = "Yes"
#
#     past_failures = prediction_data.past_failures
#
#     free_time = prediction_data.free_time
#
#     if prediction_data.extra_curricular_activities == 0:
#         extra_curricular_activities = "None"
#     elif prediction_data.extra_curricular_activities == 1:
#         extra_curricular_activities = "Yes"
#
#     absences = prediction_data.absences
#
#     if prediction_data.class_engagement == 1:
#         class_engagement = "No Engagement"
#     elif prediction_data.class_engagement == 2:
#         class_engagement = "Only When Asked"
#     elif prediction_data.class_engagement == 3:
#         class_engagement = "Rarely Engaged"
#     elif prediction_data.class_engagement == 4:
#         class_engagement = "Engaging Often"
#     elif prediction_data.class_engagement == 5:
#         class_engagement = "Highly Engaged"
#
#     if prediction_data.health == 1:
#         health = "Not Healthy"
#     elif prediction_data.health == 2:
#         health = "Not Fit"
#     elif prediction_data.health == 3:
#         health = "Sick"
#     elif prediction_data.health == 4:
#         health = "Good Health"
#     elif prediction_data.health == 5:
#         health = "At the Pink of Health"
#
#     predicted_marks = LinearRegression.fetch_prediction_data(MySchoolUser.objects.get(auth_user=kwargs.get('id')))
#
#     total_marks = PaperType.objects.get(paper_type="Final Exam")
#     total_marks = total_marks.out_of
#
#     percentage = (predicted_marks / total_marks) * 100
#
#     group = 'Low Performer' if predicted_marks < 36 \
#         else 'Average Performance' if 35 < predicted_marks < 75 \
#         else 'Top Performer'
#
#     p = 0
#     p1 = 2
#     save_predictions(prediction_data.pk, p, p1, group, predicted_marks)
#
#     context = {'page_context': {'title': "MySchool Student Prediction", 'titleTag': 'Student Prediction'},
#                'navbar': views.student_navbar(request) if request.user.groups.filter(name='Learner').exists() \
#                    else views.educator_navbar(request) if request.user.groups.filter(name='Educator').exists() \
#                    else views.principal_navbar() if request.user.groups.filter(name='Principal').exists() \
#                    else PermissionError,
#                'learner_data': learner_data,
#                'prediction': {
#                    'father_education': father_education,
#                    'internet_facility': internet_facility,
#                    'study_time': study_time,
#                    'paid_tuition': paid_tuition,
#                    'past_failures': past_failures,
#                    'free_time': free_time,
#                    'extra_curricular_activities': extra_curricular_activities,
#                    'absences': absences,
#                    'class_engagement': class_engagement,
#                    'health': health,
#                    'predicted_marks': predicted_marks,
#                    'total_marks': total_marks,
#                    'percentage': percentage,
#                    'group': group
#                }}
#     return render(request, 'StudentPerformancePrediction/student_prediction.html', context)
#
#
# def save_predictions(pk, past_marks, past_marks1, group, predictions):
#     try:
#         PredictionData.objects.get(pk=pk)
#     except PredictionData.DoesNotExist:
#         pred_data = PredictionData(
#             pk=pk,
#             past_marks=past_marks,
#             past_marks1=past_marks1,
#             student_group=group,
#             predictions=predictions
#         )
#         pred_data.save()
#     except PredictionData.MultipleObjectsReturned:
#         pass

# Bhavesh

def get_prediction_data(request):
    pre_data = models.StudentEfficacy.objects.select_related('student_id__auth_user')
    prediction = pre_data.values('student_id__auth_user__username', 'predictions', 'student_id__auth_user__first_name','student_id__auth_user__last_name')
    marks = pre_data.filter(predictions__gt=75).values('predictions').count()
    pmarks = pre_data.filter(predictions__gt=45, predictions__lt=75).values('predictions').count()
    lmarks = pre_data.filter(predictions__gt=23, predictions__lt=45).values('predictions').count()
    fail = pre_data.filter(predictions__lt=23).values('predictions').count()
    d = [marks, pmarks, lmarks, fail]
    return render(request, 'teac_prediction.html', {'pm': prediction, 'd': d})


def student_prediction(request):
    return render(request, 'stu_prediction.html')


def student_data_prediction(request):
    if request.method == 'POST':
        father_education = request.POST["Father_education"]
        internet_facility = request.POSt["Internet_Facility"]
        study_time = request.POST["Study_Time"]
        paid_tuition = request.POST["Paid_Tution"]
        past_failures = request.POST["Past_Failures"]
        free_time = request.POST["Free_Time"]
        extra_curricular_activities = request.POST["Extra_Curricular_activites"]
        health = request.POST["Health"]
        data = spp.StudentEfficacy(father_education=father_education,
                                   internet_facility=internet_facility,
                                   study_time=study_time,
                                   paid_tuition=paid_tuition,
                                   past_failures=past_failures,
                                   free_time=free_time,
                                   extra_curricular_activities=extra_curricular_activities,
                                   health=health)
        data.save()
        print("data is gone to database")
        # return HttpResponseRedirect('/class_detail')
        return render(request, 'add_class.html')
    else:
        return render(request, 'prediction_data.html')
