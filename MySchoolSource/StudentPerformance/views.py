import json
import random

from django.apps import apps
from django.conf import settings
from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import render, redirect
from django.http.response import HttpResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User, Group
from django.contrib.auth.forms import UserCreationForm
from MySchoolHome import forms
from django.core import serializers
from django.db.models import Sum, Max, Min, Q, Avg, Count

from MySchoolHome import models as msh
from StudentPerformance import models as sp
from StudentPerformancePrediction import models as spp

from MySchoolHome import views as mshv

from StudentPerformancePrediction.AagamMachineLearningModels import KNNmdl
from StudentPerformancePrediction.AagamMachineLearningModels import LinearRegression

from aagam_packages.django.view_extensions import generic
from aagam_packages.utils import utils
from aagam_packages.terminal_yoda.terminal_yoda import *
from aagam_packages.terminal_yoda import terminal_utils


# region Aagam Sheth
def performance_panel(request, **kwargs):
    if request.user.groups.filter(name='Learner').exists():
        return HttpResponse("<h1>Student</h1>")
    elif request.user.groups.filter(name='Educator').exists():
        educator_context = mshv.educator_navbar(request)
        standard = request.GET.get('standard', educator_context['standard'].first()['subject__standard'])
        section = request.GET.get('section', educator_context['section'].first()['section'])
        subject = request.GET.get('tblsubject', educator_context['user_subject'].first().subject)

        learner = sp.MapMySchoolUserStandardSection.objects \
            .filter(standard=standard, section=section, status=True) \
            .values_list("myschool_user__pk")
        learner_detail = msh.MySchoolUser.objects.filter(myschool_user_id__in=learner)

        graph = get_teacher_formative_graph(request, subject, learner)
        rau = 0

        context = {
            'learners': learner_detail,
            'graph': graph,
            'rau': rau,
            'performance_type': kwargs.get('performance_type'),
            'navbar': educator_context,
        }
        return render(request, 'StudentPerformance/educator_panel_student_list.html', context)
    elif request.user.groups.filter(name='Principal').exists():
        navbar = mshv.principal_navbar()
        subject_educator = sp.MapMySchoolUserSubject.objects.filter(
            subject__standard=request.GET.get('standard', navbar['standard'].first().standard))
        map_id = sp.MapMySchoolUserStandardSection.objects \
            .filter(standard=request.GET.get('standard', navbar['standard'].first().standard),
                    section=request.GET.get('section', navbar['section'].first()['section']), status=True)

        rau = 0

        context = {'page_context': {'title': "MySchool Principal Dashboard",
                                    'titleTag': 'MySchool'},
                   'performance_type': kwargs.get('performance_type'),
                   'subject_educators': subject_educator,
                   'learners': map_id,
                   'rau': rau,
                   'navbar': navbar}
        return render(request, 'StudentPerformance/principal_panel_teacher_student_list.html', context)


def get_teacher_formative_graph(request, subject, learner):
    total_marks_obtained = \
        sp.MapStudentPaperPatternEntry.objects.filter(map_myschool_user_standard_section__in=learner,
                                                      paper_pattern_entry__paper_entry__subject=subject) \
            .values('paper_pattern_entry__paper_entry__paper_entry_name', 'map_myschool_user_standard_section') \
            .order_by('map_myschool_user_standard_section', 'paper_pattern_entry__paper_entry__paper_entry_name', ) \
            .annotate(total_marks_obtained=Sum('marks_obtained'))

    yoda_saberize_print(total_marks_obtained.query)

    paper_type = total_marks_obtained.values('paper_pattern_entry__paper_entry__paper_type') \
            .annotate(total=Count('paper_pattern_entry__paper_entry__paper_type'))
    paper_wise_total_marks_obtained = dict()
    for type1 in paper_type:
        paper_wise_total_marks_obtained[type1['paper_pattern_entry__paper_entry__paper_type']] = \
            total_marks_obtained.filter(
                paper_pattern_entry__paper_entry__paper_type=type1['paper_pattern_entry__paper_entry__paper_type'])

    context = {
        'paper_wise': paper_wise_total_marks_obtained,
        'paper_type': paper_type
    }
    return context
# endregion


# region Yash
def get_performance_formative_grpah(request):
    navbar_context = mshv.student_navbar(request)
    current_my_school_user = sp.MapMySchoolUserStandardSection.objects.get(myschool_user__auth_user=request.user,
                                                                           section=
                                                                           navbar_context['standard_section_current'][
                                                                               'section'],
                                                                           standard=
                                                                           navbar_context['standard_section_current'][
                                                                               'standard'],
                                                                           status=True)
    a = sp.MapStudentPaperPatternEntry.objects.select_related('paper_pattern_entry') \
        .filter(map_myschool_user_standard_section=current_my_school_user).exclude(
        Q(paper_pattern_entry__paper_entry__paper_type__paper_type__icontains='mid')
        & Q(paper_pattern_entry__paper_entry__paper_type__paper_type__icontains='final'))
    yoda_saberize_print(a, YodaSaberColor.WHITE, YodaSaberColor.HOTPINK)
    subjects = a.values_list(
        'paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name',
        flat=True).distinct()

    ass = a.filter(paper_pattern_entry__paper_entry__paper_type__paper_type='assignment')
    assign = ass.aggregate(Avg('marks_obtained'))
    pra = a.filter(paper_pattern_entry__paper_entry__paper_type__paper_type='practical')
    prac = pra.aggregate(Avg('marks_obtained'))
    un = a.filter(paper_pattern_entry__paper_entry__paper_type__paper_type='unit')
    uni = un.aggregate(Avg('marks_obtained'))

    subject_assignment = ass

    for sub in subjects:
        subject_assignment = ass.filter(paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name=sub)
        yoda_saberize_print(subject_assignment, YodaSaberColor.WHITE, YodaSaberColor.HOTPINK)

        ass = subject_assignment.filter(paper_pattern_entry__paper_entry__paper_type__paper_type='assignment')
        assign = ass.aggregate(Avg('marks_obtained'))
        pra = subject_assignment.filter(paper_pattern_entry__paper_entry__paper_type__paper_type='practical')
        prac = pra.aggregate(Avg('marks_obtained'))
        un = a.filter(paper_pattern_entry__paper_entry__paper_type__paper_type='unit')
        uni = un.aggregate(Avg('marks_obtained'))
        pass

    #############################   R A U Graph    ###################################################################
    chapter = subjects.values_list(
        'paper_pattern_entry__chapter_topic__subject_chapter__chapter_name', flat=True).distinct()

    for i in range(len(subjects)):
        rm = chapter.filter(
            paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name=subjects[i],
            paper_pattern_entry__rau_type='R')
        r = rm.aggregate(Avg('marks_obtained'))
        am = chapter.filter(
            paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name=subjects[i],
            paper_pattern_entry__rau_type='R')
        aa = am.aggregate(Avg('marks_obtained'))
        um = chapter.filter(
            paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name=subjects[i],
            paper_pattern_entry__rau_type='R')
        u = um.aggregate(Avg('marks_obtained'))


def performance_mid(request, **kwargs):
    if request.user.groups.filter(name='Learner').exists():
        student_navbar = mshv.student_navbar(request)
        stud_id = sp.MapStudentPaperPatternEntry.objects. \
            select_related('myschool_user', 'auth_user') \
            .filter(myschool_user_id=13).values('myschool_user__auth_user__username')
        standard = request.GET.get('standard', student_navbar['standard'].first()['subject__standard'])
        section = request.GET.get('section', student_navbar['section'].first()['section'])
        subject = request.GET.get('subject', student_navbar['subject'].first()['subject'])

        a = sp.MapStudentPaperPatternEntry.objects.select_related('paper_pattern_entry') \
            .filter(myschool_user=13, paper_pattern_entry__paper_entry__paper_type__paper_type__contains="mid")

        # .values('marks_obtained',
        # 'paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name',
        # \ 'paper_pattern_entry__paper_entry__paper_type__paper_type',
        # 'paper_pattern_entry__paper_question__paper_question_text')

        #############################   MID Performance Graph    ######################################

        # subjects = a.values_list(
        # 'paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name',
        # flat=True).distinct()

        # for i in range(len(subjects)):
        # ...     print(subjects[i])

        # for i in range(len(subjects)):
        #     a = list(subjects.values_list('marks_obtained', flat=True))
        #     k = sum(a)
        #     print(k)

        s = sp.MapStudentPaperPatternEntry.objects.select_related('paper_pattern_entry') \
            .filter(paper_pattern_entry__paper_entry__paper_type__paper_type__contains="mid")

        ma = s.aggregate(Max('marks_obtained'))
        mi = s.aggregate(Min('marks_obtained'))

        ######################################################################################################################

        #############################   MID R A U Graph    ###################################################################

        subjects = a.values_list(
            'paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name',
            flat=True).distinct()

        # for i in range(len(subjects)):
        # ...     print(subjects[i])

        for i in range(len(subjects)):
            r = subjects.filter(paper_pattern_entry__rau_type='R')
            rm = list(r.values_list('marks_obtained', flat=True))
            rk = sum(rm)
            a = subjects.filter(paper_pattern_entry__rau_type='A')
            am = list(a.values_list('marks_obtained', flat=True))
            ak = sum(am)
            u = subjects.filter(paper_pattern_entry__rau_type='U')
            um = list(u.values_list('marks_obtained', flat=True))
            uk = sum(um)
            print(subjects[i])
            print(rk)
            print(ak)
            print(uk)

        ######################################################################################################################

        #############################   MID MARKS TABLE    ###################################################################

        ab = a.filter(
            paper_pattern_entry__paper_question__chapter_topic__subject_chapter__subject__subject_name="Mathematics 9709")

        sub = ab.values_list(
            'paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name',
            flat=True).distinct()

        rr = ab.filter(paper_pattern_entry__paper_question__rau_type='R')
        rm = list(rr.values_list('marks_obtained', flat=True))
        r_mark = sum(rm)

        aa = ab.filter(paper_pattern_entry__paper_question__rau_type='A')
        am = list(aa.values_list('marks_obtained', flat=True))
        a_mark = sum(am)

        uu = ab.filter(paper_pattern_entry__paper_question__rau_type='U')
        um = list(uu.values_list('marks_obtained', flat=True))
        u_mark = sum(um)

        total_mid = ab.aggregate(Sum('paper_pattern_entry__total_marks'))

        obtained_mid = ab.aggregate(Sum('marks_obtained'))

        ######################################################################################################################

        # cursor = connection.cursor()
        # cursor.execute(
        #     ''' SELECT sum(marks_obtained), sum(total_marks) FROM map_myschool_user_paper_pattern_entry as m, paper_pattern_entry as a,myschool_user as b, paper_question as c, paper_entry as d, paper_type as t where m.paper_pattern_entry_id=a.paper_pattern_entry_id AND m.myschool_user_id=13 and paper_type = "mid_exam" ''')
        # mid_total_marks = cursor.fetchall()

    else:
        return HttpResponse("<h1>Educator |!| Principal</h1>")


def performance_final(request, **kwargs):
    if request.user.groups.filter(name='Learner').exists():
        student_navbar = mshv.student_navbar(request)
        stud_id = sp.MapStudentPaperPatternEntry.objects. \
            select_related('myschool_user', 'auth_user') \
            .filter(myschool_user_id=18).values('myschool_user__auth_user__username')
        standard = request.GET.get('standard', student_navbar['standard'].first()['subject__standard'])
        section = request.GET.get('section', student_navbar['section'].first()['section'])
        subject = request.GET.get('subject', student_navbar['subject'].first()['subject'])

        a = sp.MapStudentPaperPatternEntry.objects.select_related('paper_pattern_entry') \
            .filter(myschool_user=13, paper_pattern_entry__paper_entry__paper_type__paper_type__contains="final")

        # .values('marks_obtained', 'paper_pattern_entry__paper_question__chapter_topic__subject_chapter__subject__subject_name', \
        # 'paper_pattern_entry__paper_entry__paper_type__paper_type', 'paper_pattern_entry__paper_question__paper_question_text')

        #############################   MID Performance Graph    ###################################################################

        # subjects = a.values_list('paper_pattern_entry__paper_question__chapter_topic__subject_chapter__subject__subject_name', flat=True).distinct()

        # for i in range(len(subjects)):
        # ...     print(subjects[i])

        # for i in range(len(subjects)):
        #     a = list(subjects.values_list('marks_obtained', flat=True))
        #     k = sum(a)
        #     print(k)

        s = sp.MapStudentPaperPatternEntry.objects.select_related('paper_pattern_entry') \
            .filter(paper_pattern_entry__paper_entry__paper_type__paper_type__contains="mid")

        ma = s.aggregate(Max('marks_obtained'))
        mi = s.aggregate(Min('marks_obtained'))

        ######################################################################################################################

        #############################   MID R A U Graph    ###################################################################

        subjects = a.values_list(
            'paper_pattern_entry__paper_question__chapter_topic__subject_chapter__subject__subject_name',
            flat=True).distinct()

        # for i in range(len(subjects)):
        # ...     print(subjects[i])

        for i in range(len(subjects)):
            r = subjects.filter(paper_pattern_entry__rau_type='R')
            rm = list(r.values_list('marks_obtained', flat=True))
            rk = sum(rm)
            a = subjects.filter(paper_pattern_entry__rau_type='A')
            am = list(a.values_list('marks_obtained', flat=True))
            ak = sum(am)
            u = subjects.filter(paper_pattern_entry__rau_type='U')
            um = list(u.values_list('marks_obtained', flat=True))
            uk = sum(um)
            print(subjects[i])
            print(rk)
            print(ak)
            print(uk)

        ######################################################################################################################

        #############################   MID MARKS TABLE    ###################################################################

        ab = a.filter(
            paper_pattern_entry__paper_question__chapter_topic__subject_chapter__subject__subject_name="Mathematics 9709")

        sub = ab.values_list(
            'paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name',
            flat=True).distinct()

        rr = ab.filter(paper_pattern_entry__paper_question__rau_type='R')
        rm = list(rr.values_list('marks_obtained', flat=True))
        r_mark = sum(rm)

        aa = ab.filter(paper_pattern_entry__paper_question__rau_type='A')
        am = list(aa.values_list('marks_obtained', flat=True))
        a_mark = sum(am)

        uu = ab.filter(paper_pattern_entry__paper_question__rau_type='U')
        um = list(uu.values_list('marks_obtained', flat=True))
        u_mark = sum(um)

        total_mid = ab.aggregate(Sum('paper_pattern_entry__total_marks'))

        obtained_mid = ab.aggregate(Sum('marks_obtained'))

        ######################################################################################################################

        # cursor = connection.cursor()
        # cursor.execute(
        #     ''' SELECT sum(marks_obtained), sum(total_marks) FROM map_myschool_user_paper_pattern_entry as m, paper_pattern_entry as a,myschool_user as b, paper_question as c, paper_entry as d, paper_type as t where m.paper_pattern_entry_id=a.paper_pattern_entry_id AND m.myschool_user_id=13 and paper_type = "mid_exam" ''')
        # mid_total_marks = cursor.fetchall()

    else:
        return HttpResponse("<h1>Educator |!| Principal</h1>")
# endregion
