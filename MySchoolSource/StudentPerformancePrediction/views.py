from django.db.models import Avg, Sum
from django.shortcuts import render
from django.http import JsonResponse, HttpResponse
from MySchoolHome import views as mshv
from . import models
from MySchoolHome.views import student_navbar
from MySchoolHome import models as msh
from StudentPerformancePrediction import models as spp
from StudentPerformance.views import get_performance_type
from aagam_packages.terminal_yoda.terminal_yoda import yoda_saberize_print, YodaSaberColor
from .models import StudentEfficacy
from .models import PredictionData
from StudentPerformance.models import PaperType, MapStudentPaperPatternEntry
from StudentPerformance.models import PaperEntry
from StudentPerformance.models import TblSubject
from StudentPerformance.models import PaperPatternEntry
from StudentPerformance.models import MapMySchoolUserStandardSection
from MySchoolHome.models import MySchoolUser

from MySchoolHome import views
from .AagamMachineLearningModels import LinearRegression


# region Aagam Sheth
def aagam_student_prediction(request, **kwargs):
    if request.user.groups.filter(name='Learner').exists():
        if request.user.pk != kwargs.get("id"):
            raise PermissionError

    learner_data = MySchoolUser.objects.get(auth_user=kwargs.get("id"))

    prediction_data = StudentEfficacy.objects.get(student=learner_data)

    father_education = ""
    internet_facility = ""
    study_time = ""
    paid_tuition = ""
    past_failures = ""
    free_time = ""
    extra_curricular_activities = ""
    absences = ""
    class_engagement = ""
    health = ""

    if prediction_data.father_education == 0:
        father_education = "No Education"
    elif prediction_data.father_education == 1:
        father_education = "Primary Education"
    elif prediction_data.father_education == 2:
        father_education = "Secondary Education"
    elif prediction_data.father_education == 3:
        father_education = "Graduate Study"
    elif prediction_data.father_education == 4:
        father_education = "Post Graduate Study"
    elif prediction_data.father_education == 5:
        father_education = "Doctor of Philosophy"

    if prediction_data.internet_facility == 0:
        internet_facility = "Not Available"
    elif prediction_data.internet_facility == 1:
        internet_facility = "Available"

    study_time = prediction_data.study_time

    if prediction_data.paid_tuition == 0:
        paid_tuition = "None"
    elif prediction_data.paid_tuition == 1:
        paid_tuition = "Yes"

    past_failures = prediction_data.past_failures

    free_time = prediction_data.free_time

    if prediction_data.extra_curricular_activities == 0:
        extra_curricular_activities = "None"
    elif prediction_data.extra_curricular_activities == 1:
        extra_curricular_activities = "Yes"

    absences = prediction_data.absences

    if prediction_data.class_engagement == 1:
        class_engagement = "No Engagement"
    elif prediction_data.class_engagement == 2:
        class_engagement = "Only When Asked"
    elif prediction_data.class_engagement == 3:
        class_engagement = "Rarely Engaged"
    elif prediction_data.class_engagement == 4:
        class_engagement = "Engaging Often"
    elif prediction_data.class_engagement == 5:
        class_engagement = "Highly Engaged"

    if prediction_data.health == 1:
        health = "Not Healthy"
    elif prediction_data.health == 2:
        health = "Not Fit"
    elif prediction_data.health == 3:
        health = "Sick"
    elif prediction_data.health == 4:
        health = "Good Health"
    elif prediction_data.health == 5:
        health = "At the Pink of Health"

    last_marks = 0

    map_id_current = MapMySchoolUserStandardSection.objects.filter(myschool_user=learner_data, status=True) \
                         .order_by('standard').reverse()[:1]
    marks_per_subject = dict()
    for sub in TblSubject.objects.filter(standard=map_id_current.first().standard):
        marks_per_subject[sub.subject_name] = get_summative_rau_marks(sub, map_id_current, 'Summative')
        last_marks += marks_per_subject[sub.subject_name]

    last_marks = int((last_marks / (marks_per_subject.__len__())))

    predicted_marks = LinearRegression.fetch_prediction_data(MySchoolUser.objects.get(auth_user=kwargs.get('id')))

    total_marks = PaperType.objects.get(paper_type="Final Exam")
    total_marks = total_marks.out_of

    percentage = (predicted_marks / total_marks) * 100

    group = 'Low Performer' if predicted_marks < 36 \
        else 'Average Performance' if 35 < predicted_marks < 75 \
        else 'Top Performer'

    past_marks = prediction_data.past_marks
    past_marks1 = prediction_data.past_marks1
    save_predictions(prediction_data.pk, past_marks, past_marks1, group, predicted_marks)

    context = {'page_context': {'title': "MySchool Student Prediction", 'titleTag': 'Student Prediction'},
               'navbar': views.student_navbar(request) if request.user.groups.filter(name='Learner').exists() \
                   else views.educator_navbar(request) if request.user.groups.filter(name='Educator').exists() \
                   else views.principal_navbar(request) if request.user.groups.filter(name='Principal').exists() \
                   else PermissionError,
               'learner_data': learner_data,
               'prediction_data': prediction_data,
               'prediction': {
                   'father_education': father_education,
                   'internet_facility': internet_facility,
                   'study_time': study_time,
                   'paid_tuition': paid_tuition,
                   'past_failures': past_failures,
                   'free_time': free_time,
                   'extra_curricular_activities': extra_curricular_activities,
                   'absences': absences,
                   'class_engagement': class_engagement,
                   'health': health,
                   'last_marks': last_marks,
                   'predicted_marks': predicted_marks,
                   'total_marks': total_marks,
                   'percentage': percentage,
                   'group': group
               }}
    return render(request, 'StudentPerformancePrediction/student_prediction.html', context)


def save_predictions(pk, past_marks, past_marks1, group, predictions):
    def save_pred_data():
        pred_data = PredictionData(
            pk=pk,
            past_marks=past_marks,
            past_marks1=past_marks1,
            student_group=group,
            predictions=predictions
        )
        pred_data.save()

    try:
        if PredictionData.objects.get(pk=pk):
            PredictionData.objects.get(pk=pk).delete()
            save_pred_data()
        else:
            save_pred_data()
    except PredictionData.DoesNotExist:
        save_pred_data()
    except PredictionData.MultipleObjectsReturned:
        PredictionData.objects.get(pk=pk).delete()
        save_pred_data()


def staff_update_past_marks(request):
    past_marks = dict()
    past_marks1 = dict()

    LinearRegression.train_linear_regression_model()

    data = dict()
    for stud in StudentEfficacy.objects.all():
        print("----------------- Stud Query ---------------------")
        yoda_saberize_print(stud.student, YodaSaberColor.REBECCAPURPLE)
        print("--------------- End Stud Query --------------------")

        map_id_current = MapMySchoolUserStandardSection.objects.filter(myschool_user=stud.student, status=True) \
                             .order_by('standard').reverse()[:1]
        map_id_previous = MapMySchoolUserStandardSection.objects.filter(myschool_user=stud.student, status=True) \
                              .order_by('standard').reverse()[1:2]

        print("----------------- First Query ---------------------")
        yoda_saberize_print(map_id_current, YodaSaberColor.REBECCAPURPLE)
        yoda_saberize_print(map_id_previous, YodaSaberColor.BLUEVIOLET)
        print("--------------- End First Query --------------------")

        total_marks_percentage = 0
        total_marks_percentage1 = 0

        marks_per_subject = dict()
        for sub in TblSubject.objects.filter(standard=map_id_current.first().standard):
            marks_per_subject[sub.subject_name] = get_summative_rau_marks(sub, map_id_current, 'Summative')
            total_marks_percentage += marks_per_subject[sub.subject_name]

        marks_per_subject1 = dict()
        if map_id_previous.exists():
            for sub in TblSubject.objects.filter(standard=map_id_previous.first().standard):
                marks_per_subject1[sub.subject_name] = get_summative_rau_marks(sub, map_id_previous, 'Summative')
                total_marks_percentage1 += marks_per_subject1[sub.subject_name]
        else:
            total_marks_percentage1 = 0

        total_marks_percentage = int((total_marks_percentage / (marks_per_subject.__len__())))

        if total_marks_percentage1 != 0:
            total_marks_percentage1 = int((total_marks_percentage1 / (marks_per_subject1.__len__())))

        yoda_saberize_print(total_marks_percentage, YodaSaberColor.PEACHPUFF)
        yoda_saberize_print(total_marks_percentage1, YodaSaberColor.MEDIUMPURPLE)

        StudentEfficacy.objects.filter(student_efficacy_id=stud.pk).update(past_marks=total_marks_percentage, past_marks1=total_marks_percentage1)

        data[stud.student.pk] = {
            'stud': stud.student,
            'past_marks': total_marks_percentage,
            'past_marks1': total_marks_percentage1,
        }

    context = {
        'data': data,
    }

    yoda_saberize_print(data, YodaSaberColor.GREEN)

    return render(request, 'StudentPerformancePrediction/staff_prediction_update_marks.html', context)


def get_summative_rau_marks(subject, learner, performance_type):
    total_marks_obtained = MapStudentPaperPatternEntry.objects.filter(
        map_myschool_user_standard_section=learner,
        paper_pattern_entry__paper_entry__subject=subject,
        paper_pattern_entry__paper_entry__paper_type__assessment_type=get_performance_type(performance_type),
        paper_pattern_entry__paper_entry__paper_type__paper_type='Final Exam'
    ).values('paper_pattern_entry__paper_entry__subject') \
        .annotate(total_marks_obtained=Sum('marks_obtained'),
                  outoff_total_marks=Sum('paper_pattern_entry__total_marks'))

    yoda_saberize_print(total_marks_obtained)

    marks_obtained = (int(((dict(total_marks_obtained[0])['total_marks_obtained']) /
                           (dict(total_marks_obtained[0])['outoff_total_marks'])) * 100))

    return marks_obtained

# endregion

# region Bhavesh


def get_prediction_data(request):
    pre_data = models.StudentEfficacy.objects.select_related('student_id__auth_user')
    prediction = pre_data.values('student_id__auth_user__username', 'predictions', 'student_id__auth_user__first_name',
                                 'student_id__auth_user__last_name')
    marks = pre_data.filter(predictions__gt=75).values('predictions').count()
    pmarks = pre_data.filter(predictions__gt=45, predictions__lt=75).values('predictions').count()
    lmarks = pre_data.filter(predictions__gt=23, predictions__lt=45).values('predictions').count()
    fail = pre_data.filter(predictions__lt=23).values('predictions').count()
    d = [marks, pmarks, lmarks, fail]
    return render(request, 'teac_prediction.html', {'pm': prediction, 'd': d})  # noqa


def get_bhavesh_student_prediction(request):
    predicted_marks = get_predicted_marks(request.user)
    b = float(predicted_marks)
    group = ""
    if predicted_marks >= 80:
        group = "Top"
    elif predicted_marks >= 40 and predicted_marks < 80:
        group ="Average"
    elif predicted_marks < 40:
        group ="Low"
    learner = StudentEfficacy.objects.get(student=MySchoolUser.objects.get(auth_user=request.user.id))
    context = {
        'group': group,
        'b': b,
        'navbar': student_navbar(request),
        'user_group': "learner",
        'learner': learner
    }
    return render(request, 'StudentPerformancePrediction/prediction.html', context)


def get_predicted_marks(id):
    predcited_marks = LinearRegression.fetch_prediction_data(MySchoolUser.objects.get(auth_user=id))
    print(predcited_marks)
    return predcited_marks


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
        data = StudentEfficacy(father_education=father_education,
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
        return render(request, 'add_class.html')  # noqa
    else:
        return render(request, 'prediction_data.html')  # noqa
# endregion



