import json
import random

from django.apps import apps
from django.conf import settings
from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import render, redirect
from django.http.response import HttpResponse, HttpResponseRedirect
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
        navbar = mshv.student_navbar(request)
        user = "learner"

        yash_graph = performance_formative(request)
        # yash_dashboard = student_dashboard(request)
        yash_mid = performance_mid(request)
        yash_final = performance_final(request)
        # yoda_saberize_print(yash_dashboard,YodaSaberColor.RED)

        context = {
            'performance_type': kwargs.get('performance_type'),
            'navbar': navbar,
            'user_group': user,
            'yash_graph': yash_graph,
            'yash_mid': yash_mid,
            'yash_final': yash_final,
            'yash_dashboard': yash_dashboard
        }

        if kwargs.get('performance_type') == "Formative":
            return render(request, 'StudentPerformance/formative.html', context)
        elif kwargs.get('performance_type') == "Summative":
            return render(request, 'StudentPerformance/summative.html', context)

    elif request.user.groups.filter(name='Educator').exists():
        educator_context = mshv.educator_navbar(request)
        standard = request.GET.get('standard', educator_context['standard'].first()['subject__standard'])
        section = request.GET.get('section', educator_context['section'].first()['section'])
        subject = request.GET.get('tblsubject', educator_context['user_subject'].first().subject)

        learner = sp.MapMySchoolUserStandardSection.objects \
            .filter(standard=standard, section=section, status=True)
        learner_detail = msh.MySchoolUser.objects.filter(myschool_user_id__in=learner.values('myschool_user__pk'))

        graph = None
        rau = None

        if not kwargs.get('performance_type') == 'Prediction':
            graph = get_teacher_assessment_performer_level_count_graph(request,
                                                                       subject,
                                                                       learner,
                                                                       kwargs.get('performance_type'))
            if kwargs.get('performance_type') == 'Formative':
                rau = get_teacher_formative_chapter_wise_rau_count_graph(request, subject, learner,
                                                                         kwargs.get('performance_type'))
            elif kwargs.get('performance_type') == 'Summative':
                rau = get_teacher_summative_rau_count_graph(request, subject, learner, kwargs.get('performance_type'))
        user = "educator"

        context = {
            'learners': learner_detail,
            'graph': graph,
            'rau': rau,
            'performance_type': kwargs.get('performance_type'),
            'navbar': educator_context,
            'user_group': user,
        }
        if kwargs.get('performance_type') == "Formative":
            return render(request, 'StudentPerformance/formative.html', context)
        elif kwargs.get('performance_type') == "Summative":
            return render(request, 'StudentPerformance/summative.html', context)
        elif kwargs.get('performance_type') == "Prediction":
            return render(request, 'StudentPerformance/educator_panel_student_list.html', context)

    elif request.user.groups.filter(name='Principal').exists():
        navbar = mshv.principal_navbar()
        subject_educator = sp.MapMySchoolUserSubject.objects.filter(
            subject__standard=request.GET.get('standard', navbar['standard'].first().standard))
        map_id = sp.MapMySchoolUserStandardSection.objects \
            .filter(standard=request.GET.get('standard', navbar['standard'].first().standard),
                    section=request.GET.get('section', navbar['section'].first()['section']), status=True)
        subject = \
            sp.TblSubject.objects.filter(standard=request.GET.get('standard', navbar['standard'].first().standard))

        graph = dict()
        rau = dict()

        if not kwargs.get('performance_type') == 'Prediction':
            for sub in subject:
                graph[sub.subject_name] = get_teacher_assessment_performer_level_count_graph(request,
                                                                                             sub.subject_name,
                                                                                             map_id,
                                                                                             kwargs.get(
                                                                                                 'performance_type'))
                if kwargs.get('performance_type') == 'Formative':
                    rau[sub.subject_name] = \
                        get_teacher_formative_chapter_wise_rau_count_graph(request,
                                                                           sub.subject_name,
                                                                           map_id,
                                                                           kwargs.get('performance_type'))
                elif kwargs.get('performance_type') == 'Summative':
                    rau[sub.subject_name] = \
                        get_teacher_summative_rau_count_graph(request,
                                                              sub.subject_name,
                                                              map_id,
                                                              kwargs.get('performance_type'))
        user = "principal"
        context = {'page_context': {'title': "MySchool Principal Dashboard",
                                    'titleTag': 'MySchool'},
                   'performance_type': kwargs.get('performance_type'),
                   'subject_educators': subject_educator,
                   'learners': map_id,
                   'subject': subject,
                   'graph': graph,
                   'rau': rau,
                   'navbar': navbar,
                   'user_group': user, }
        if kwargs.get('performance_type') == "Formative":
            return render(request, 'StudentPerformance/formative.html', context)
        elif kwargs.get('performance_type') == "Summative":
            return render(request, 'StudentPerformance/summative.html', context)
        elif kwargs.get('performance_type') == "Prediction":
            return render(request, 'StudentPerformance/principal_panel_teacher_student_list.html', context)


def student_performance(request, **kwargs):
    if request.user.groups.filter(name='Educator').exists():
        educator_context = mshv.educator_navbar(request)
        standard = request.GET.get('standard', educator_context['standard'].first()['subject__standard'])
        section = request.GET.get('section', educator_context['section'].first()['section'])
        learner = sp.MapMySchoolUserStandardSection.objects \
            .filter(standard=standard, section=section, status=True) \
            .values_list("myschool_user__pk")
        learner_detail = msh.MySchoolUser.objects.filter(myschool_user_id__in=learner)

        passed = 0
        failed = 0
        rau = 0

        context = {
            'learners': learner_detail,
            'passed_students': passed,
            'failed_students': failed,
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

        passed = 0
        failed = 0
        rau = 0

        context = {'page_context': {'title': "MySchool Principal Dashboard",
                                    'titleTag': 'MySchool'},
                   'performance_type': kwargs.get('performance_type'),
                   'subject_educators': subject_educator,
                   'learners': map_id,
                   'passed_students': passed,
                   'failed_students': failed,
                   'rau': rau,
                   'navbar': navbar,
                   }
        return render(request, 'StudentPerformance/principal_panel_teacher_student_list.html', context)


def get_performance_type(performance_type) -> bool:
    if performance_type == 'Formative':
        return True
    elif performance_type == 'Summative':
        return False
    else:
        raise AttributeError('performance_type should either be Formative or Summative')


def get_teacher_assessment_performer_level_count_graph(request, subject, learner, performance_type):
    total_marks_obtained = sp.MapStudentPaperPatternEntry.objects \
        .filter(map_myschool_user_standard_section__in=learner,
                paper_pattern_entry__paper_entry__subject__subject_name=subject,
                paper_pattern_entry__paper_entry__paper_type__assessment_type=get_performance_type(performance_type)) \
        .values('paper_pattern_entry__paper_entry', 'map_myschool_user_standard_section') \
        .order_by('map_myschool_user_standard_section', 'paper_pattern_entry__paper_entry', ) \
        .annotate(total_marks_obtained=Sum('marks_obtained'))

    paper_type = sp.PaperType.objects.filter(assessment_type=get_performance_type(performance_type))

    paper_wise_total_marks_obtained = dict()
    cutoff_marks = dict()
    top_count = dict()
    mid_count = dict()
    low_count = dict()

    for paper in paper_type:
        paper_wise_total_marks_obtained[paper.paper_type] = \
            total_marks_obtained.filter(
                paper_pattern_entry__paper_entry__paper_type=paper)

        cutoff_marks[paper.paper_type] = int((paper.out_of / 100) * 33)

        top_cutoff = (cutoff_marks[paper.paper_type] * 2) + (cutoff_marks[paper.paper_type] / 2)

        top_count[paper.paper_type] = paper_wise_total_marks_obtained[paper.paper_type] \
            .filter(total_marks_obtained__gte=top_cutoff).count()
        mid_count[paper.paper_type] = paper_wise_total_marks_obtained[paper.paper_type] \
            .filter(total_marks_obtained__lt=top_cutoff,
                    total_marks_obtained__gt=cutoff_marks[paper.paper_type]).count()
        low_count[paper.paper_type] = paper_wise_total_marks_obtained[paper.paper_type] \
            .filter(total_marks_obtained__lte=cutoff_marks[paper.paper_type]).count()

    context = {
        'paper_wise': paper_wise_total_marks_obtained,
        'cutoff_marks': cutoff_marks,
        'top_count': top_count,
        'mid_count': mid_count,
        'low_count': low_count,
    }

    return context


def get_teacher_formative_chapter_wise_rau_count_graph(request, subject, learner, performance_type):
    total_marks_obtained = sp.MapStudentPaperPatternEntry.objects.filter(
        map_myschool_user_standard_section__in=learner,
        paper_pattern_entry__paper_entry__subject__subject_name=subject,
        paper_pattern_entry__paper_entry__paper_type__assessment_type=get_performance_type(performance_type)
    ).values('paper_pattern_entry__paper_entry__subject__subject_name',
             'paper_pattern_entry__chapter_topic__subject_chapter',
             'paper_pattern_entry__rau_type') \
        .annotate(total_marks_obtained=Avg('marks_obtained'),
                  outoff_total_marks=Avg('paper_pattern_entry__total_marks'))

    # yoda_saberize_print(total_marks_obtained)

    chapter_list = list()
    chapter_wise_r = dict()
    chapter_wise_a = dict()
    chapter_wise_u = dict()

    chapter_wise_r_list = list()
    chapter_wise_a_list = list()
    chapter_wise_u_list = list()

    for chapter in total_marks_obtained.values('paper_pattern_entry__chapter_topic__subject_chapter',
                                               'paper_pattern_entry__chapter_topic__subject_chapter__chapter_name') \
            .distinct():
        chapter_list.append(chapter['paper_pattern_entry__chapter_topic__subject_chapter__chapter_name'])

        chapter_wise_r[chapter_list[-1]] = total_marks_obtained.filter(
            paper_pattern_entry__chapter_topic__subject_chapter=
            chapter['paper_pattern_entry__chapter_topic__subject_chapter'],
            paper_pattern_entry__rau_type='R').values('paper_pattern_entry__rau_type') \
            .annotate(total_marks_obtained=Avg('marks_obtained'),
                      outoff_total_marks=Avg('paper_pattern_entry__total_marks'))

        chapter_wise_a[chapter_list[-1]] = total_marks_obtained.filter(
            paper_pattern_entry__chapter_topic__subject_chapter=
            chapter['paper_pattern_entry__chapter_topic__subject_chapter'],
            paper_pattern_entry__rau_type='A').values('paper_pattern_entry__rau_type') \
            .annotate(total_marks_obtained=Avg('marks_obtained'),
                      outoff_total_marks=Avg('paper_pattern_entry__total_marks'))

        chapter_wise_u[chapter_list[-1]] = total_marks_obtained.filter(
            paper_pattern_entry__chapter_topic__subject_chapter=
            chapter['paper_pattern_entry__chapter_topic__subject_chapter'],
            paper_pattern_entry__rau_type='U').values('paper_pattern_entry__rau_type') \
            .annotate(total_marks_obtained=Avg('marks_obtained'),
                      outoff_total_marks=Avg('paper_pattern_entry__total_marks'))

        # yoda_saberize_print(chapter_wise_r, YodaSaberColor.RED)
        # yoda_saberize_print(chapter_wise_a, YodaSaberColor.DARKGREEN)
        # yoda_saberize_print(chapter_wise_u, YodaSaberColor.CADETBLUE)

        chapter_wise_r_list.append(int(((dict(chapter_wise_r[chapter_list[-1]][0])['total_marks_obtained']) /
                                        (dict(chapter_wise_r[chapter_list[-1]][0])['outoff_total_marks'])) * 100))
        chapter_wise_a_list.append(int(((dict(chapter_wise_a[chapter_list[-1]][0])['total_marks_obtained']) /
                                        (dict(chapter_wise_a[chapter_list[-1]][0])['outoff_total_marks'])) * 100))
        chapter_wise_u_list.append(int(((dict(chapter_wise_u[chapter_list[-1]][0])['total_marks_obtained']) /
                                        (dict(chapter_wise_u[chapter_list[-1]][0])['outoff_total_marks'])) * 100))

    # yoda_saberize_print(chapter_wise_r_list, YodaSaberColor.DARKCYAN)
    # yoda_saberize_print(chapter_wise_a_list, YodaSaberColor.LAVENDER)
    # yoda_saberize_print(chapter_wise_u_list, YodaSaberColor.MEDIUMPURPLE)

    context = {
        'chapter_list': chapter_list,
        'chapter_wise_r': chapter_wise_r_list,
        'chapter_wise_a': chapter_wise_a_list,
        'chapter_wise_u': chapter_wise_u_list
    }

    return context


def get_teacher_summative_rau_count_graph(request, subject, learner, performance_type):
    total_marks_obtained = sp.MapStudentPaperPatternEntry.objects.filter(
        map_myschool_user_standard_section__in=learner,
        paper_pattern_entry__paper_entry__subject__subject_name=subject,
        paper_pattern_entry__paper_entry__paper_type__assessment_type=get_performance_type(performance_type)
    ).values('paper_pattern_entry__paper_entry__subject__subject_name',
             'paper_pattern_entry__rau_type') \
        .annotate(total_marks_obtained=Avg('marks_obtained'),
                  outoff_total_marks=Avg('paper_pattern_entry__total_marks'))

    # yoda_saberize_print(total_marks_obtained)

    r = total_marks_obtained.filter(paper_pattern_entry__rau_type='R')
    a = total_marks_obtained.filter(paper_pattern_entry__rau_type='A')
    u = total_marks_obtained.filter(paper_pattern_entry__rau_type='U')

    rau = [(int(((dict(r[0])['total_marks_obtained']) /
                 (dict(r[0])['outoff_total_marks'])) * 100)),
           (int(((dict(a[0])['total_marks_obtained']) /
                 (dict(a[0])['outoff_total_marks'])) * 100)),
           (int(((dict(u[0])['total_marks_obtained']) /
                 (dict(u[0])['outoff_total_marks'])) * 100))
           ]

    # yoda_saberize_print(rau, YodaSaberColor.AQUA, YodaSaberColor.MISTYROSE)

    return rau


# endregion


# region Yash
def yash_dashboard(request):
    student_navbar = mshv.student_navbar(request)
    user_id = msh.MySchoolUser.objects.get(auth_user=request.user)
    standard = request.GET.get('standard', student_navbar['standard_section_current']['standard'])
    subject_nav = request.GET.get('tblsubject', student_navbar['subject'].first())
    if request.user.groups.filter(name='Learner').exists():
        stud = sp.MapStudentPaperPatternEntry.objects.select_related('paper_pattern_entry') \
            .filter(map_myschool_user_standard_section__myschool_user=user_id,
                    map_myschool_user_standard_section__standard__standard=standard,
                    map_myschool_user_standard_section__status=True)

        r_s = stud.filter(paper_pattern_entry__rau_type='R').aggregate(marks=Sum('marks_obtained'))
        print(r_s)
        r_t = stud.filter(paper_pattern_entry__rau_type='R').aggregate(total=
            Sum('paper_pattern_entry__total_marks'))
        r_e = r_s['marks']/r_t['total']*100
        r_p = round(r_e, 2)
        a_s = stud.filter(paper_pattern_entry__rau_type='A').aggregate(marks=Sum('marks_obtained'))
        a_t = stud.filter(paper_pattern_entry__rau_type='A').aggregate(total=
                                                                       Sum('paper_pattern_entry__total_marks'))
        a_e = a_s['marks'] / a_t['total'] * 100
        a_p = round(a_e, 2)
        u_s = stud.filter(paper_pattern_entry__rau_type='U').aggregate(marks=Sum('marks_obtained'))
        u_t = stud.filter(paper_pattern_entry__rau_type='U').aggregate(total=
                                                                       Sum('paper_pattern_entry__total_marks'))
        u_e = u_s['marks'] / u_t['total'] * 100
        u_p = round(u_e, 2)

        # sub_graph = dict()
        # subject_list = list()
        # list_type = dict()
        # marks_list = dict()
        # for chapter in chap:
        #     subject_list.append(chapter)
        #     # yoda_saberize_print(subject_list, YodaSaberColor.ALICEBLUE)
        #     sub_graph[chapter] = a.filter(
        #         paper_pattern_entry__chapter_topic__subject_chapter__chapter_name=chapter) \
        #         .values('paper_pattern_entry__paper_entry__paper_type__paper_type') \
        #         .annotate(marks=Sum('marks_obtained'),
        #                   total=Sum('paper_pattern_entry__total_marks'))
        #
        #     list_type[chapter] = [type1['paper_pattern_entry__paper_entry__paper_type__paper_type'] for type1 in
        #                           sub_graph[chapter]]
        #
            # for i in sub_graph[chapter]:
            #     marks_in_percentage = float((i['marks'] / i['total']) * 100)
            #     if i['paper_pattern_entry__paper_entry__paper_type__paper_type'] in marks_list:
            #         marks_list[i['paper_pattern_entry__paper_entry__paper_type__paper_type']].append(
            #             marks_in_percentage)
            #     else:
            #         marks_list[i['paper_pattern_entry__paper_entry__paper_type__paper_type']] = [marks_in_percentage]
        #     yoda_saberize_print(marks_list, YodaSaberColor.INDIGO)
        # print(list_type)

        paper_type = [paper_type['paper_pattern_entry__paper_entry__paper_type__paper_type'] for paper_type in stud.values('paper_pattern_entry__paper_entry__paper_type__paper_type').distinct()]

        ass = dict()
        uni = dict()
        mid = dict()
        fin = dict()
        pra = dict()
        pra_marks = dict()
        ass_marks = dict()
        uni_marks = dict()
        mid_marks = dict()
        fin_marks = dict()
        paper_names = list()

        marks_list = dict()

        all_types = dict()

        types = [i['paper_pattern_entry__paper_entry__paper_type__paper_type'] for i in
                   stud.filter(paper_pattern_entry__paper_entry__subject__subject_name=subject_nav).values(
                       'paper_pattern_entry__paper_entry__paper_type__paper_type').distinct()]

        marks_in_percentage = list()

        for i in types:
            ass = stud.filter(paper_pattern_entry__paper_entry__paper_type__paper_type="Assignment") \
                              .values('paper_pattern_entry__paper_entry__paper_type__paper_type') \
                              .annotate(marks=Avg('marks_obtained'), total=Avg('paper_pattern_entry__total_marks'))
            for j in ass:
                marks_in_percentage = float((j['marks'] / j['total']) * 100)
                ass_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = [marks_in_percentage]
                yoda_saberize_print(ass_marks, YodaSaberColor.INDIGO)

        for i in types:
            pra = stud.filter(paper_pattern_entry__paper_entry__paper_type__paper_type="Practical") \
                              .values('paper_pattern_entry__paper_entry__paper_type__paper_type') \
                              .annotate(marks=Avg('marks_obtained'), total=Avg('paper_pattern_entry__total_marks'))
            for j in pra:
                marks_in_percentage = float((j['marks'] / j['total']) * 100)
                pra_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = [marks_in_percentage]

        for i in types:
            uni = stud.filter(paper_pattern_entry__paper_entry__paper_type__paper_type="Unit Test") \
                              .values('paper_pattern_entry__paper_entry__paper_type__paper_type') \
                              .annotate(marks=Avg('marks_obtained'), total=Avg('paper_pattern_entry__total_marks'))
            for j in uni:
                marks_in_percentage = float((j['marks'] / j['total']) * 100)
                uni_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = [marks_in_percentage]

        for i in types:
            mid = stud.filter(paper_pattern_entry__paper_entry__paper_type__paper_type="Mid Exam") \
                              .values('paper_pattern_entry__paper_entry__paper_type__paper_type') \
                              .annotate(marks=Avg('marks_obtained'), total=Avg('paper_pattern_entry__total_marks'))
            for j in mid:
                marks_in_percentage = float((j['marks'] / j['total']) * 100)
                mid_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = [marks_in_percentage]

        for i in types:
            fin = stud.filter(paper_pattern_entry__paper_entry__paper_type__paper_type="Final Exam") \
                              .values('paper_pattern_entry__paper_entry__paper_type__paper_type') \
                              .annotate(marks=Avg('marks_obtained'), total=Avg('paper_pattern_entry__total_marks'))
            for j in fin:
                marks_in_percentage = float((j['marks'] / j['total']) * 100)
                fin_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = [marks_in_percentage]

        for names in types:
            paper_names.append(names)
            all_types[names] = stud.filter(paper_pattern_entry__paper_entry__paper_type__paper_type=names) \
                                        .values('paper_pattern_entry__paper_entry__paper_type__paper_type') \
                                        .annotate(marks=Avg('marks_obtained'), total=Avg('paper_pattern_entry__total_marks'))

            for i in all_types[names]:
                marks_in_percentage = float((i['marks'] / i['total']) * 100)
                if i['paper_pattern_entry__paper_entry__paper_type__paper_type'] in marks_list:
                    marks_list[i['paper_pattern_entry__paper_entry__paper_type__paper_type']].append(
                    marks_in_percentage)
                else:
                    marks_list[i['paper_pattern_entry__paper_entry__paper_type__paper_type']] = [marks_in_percentage]


        it = iter(paper_names)
        paper_dict = dict(zip(it, it))

        print(paper_dict)

        # def Convert(a):
        #     it = iter(a)
        #     paper_dict = dict(zip(it, it))
        #     return paper_dict
        #
        # print(Convert(paper_names))

        # paper_names={}

        # for i in paper_names:
        #     paper_dict.update(i)
        # print(paper_dict)



            # ass[i] = stud.filter(
            #     paper_pattern_entry__paper_entry__paper_type__paper_type='Assignment') \
            #     .values('marks_obtained', 'paper_pattern_entry__paper_entry__paper_type__out_of',
            #             'paper_pattern_entry__paper_entry__paper_type__paper_type') \
            #     .annotate(marks=Sum('marks_obtained'),
            #               total=Sum(('paper_pattern_entry__paper_entry__paper_type__out_of')))
            # pra[i] = stud.filter(
            #     paper_pattern_entry__paper_entry__paper_type__paper_type='Practical') \
            #     .values('marks_obtained', 'paper_pattern_entry__paper_entry__paper_type__out_of',
            #             'paper_pattern_entry__paper_entry__paper_type__paper_type') \
            #     .annotate(marks=Sum('marks_obtained'),
            #               total=Sum(('paper_pattern_entry__paper_entry__paper_type__out_of')))
            # uni[i] = stud.filter(
            #     paper_pattern_entry__paper_entry__paper_type__paper_type='Unit Test') \
            #     .values('marks_obtained', 'paper_pattern_entry__paper_entry__paper_type__out_of',
            #             'paper_pattern_entry__paper_entry__paper_type__paper_type') \
            #     .annotate(marks=Sum('marks_obtained'),
            #               total=Sum(('paper_pattern_entry__paper_entry__paper_type__out_of')))
            # mid[i] = stud.filter(
            #     paper_pattern_entry__paper_entry__paper_type__paper_type='Mid Exam') \
            #     .values('marks_obtained', 'paper_pattern_entry__paper_entry__paper_type__out_of',
            #             'paper_pattern_entry__paper_entry__paper_type__paper_type') \
            #     .annotate(marks=Sum('marks_obtained'),
            #               total=Sum(('paper_pattern_entry__paper_entry__paper_type__out_of')))
            # fin[i] = stud.filter(
            #     paper_pattern_entry__paper_entry__paper_type__paper_type='Final Exam') \
            #     .values('marks_obtained', 'paper_pattern_entry__paper_entry__paper_type__out_of',
            #             'paper_pattern_entry__paper_entry__paper_type__paper_type') \
            #     .annotate(marks=Sum('marks_obtained'),
            #               total=Sum(('paper_pattern_entry__paper_entry__paper_type__out_of')))
            # for j in pra[i]:
            #     pra_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = float(
            #         (j['marks'] / j['total']) * 100)
            #     yoda_saberize_print(pra_marks, YodaSaberColor.INDIGO)
            #
            # for j in ass[i]:
            #     ass_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = float(
            #         (j['marks'] / j['total']) * 100)
            #     yoda_saberize_print(ass_marks, YodaSaberColor.INDIGO)
            #
            # for j in uni[i]:
            #     uni_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = float(
            #         (j['marks'] / j['total']) * 100)
            #
            # for j in mid[i]:
            #     mid_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = float(
            #         (j['marks'] / j['total']) * 100)
            #
            # for j in fin[i]:
            #     fin_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = float(
            #         (j['marks'] / j['total']) * 100)


        # ass = stud.filter(
        #     paper_pattern_entry__paper_entry__paper_type__paper_type='Assignment'). \
        #     aggregate(Avg('marks_obtained'))
        # pra = stud.filter(
        #     paper_pattern_entry__paper_entry__paper_type__paper_type='Practical'). \
        #     aggregate(Avg('marks_obtained'))
        # uni = stud.filter(
        #     paper_pattern_entry__paper_entry__paper_type__paper_type='Unit').aggregate(Avg('marks_obtained'))
        # uni_t = stud.filter(
        #     paper_pattern_entry__paper_entry__paper_type__paper_type='Unit'). \
        #     annotate(Avg('paper_pattern_entry__paper_entry__paper_type__out_of'))
        # mid = stud.filter(
        #     paper_pattern_entry__paper_entry__paper_type__paper_type='Mid').aggregate(Avg('marks_obtained'))
        # mid_t = stud.filter(
        #     paper_pattern_entry__paper_entry__paper_type__paper_type='Mid'). \
        #     annotate(Avg('paper_pattern_entry__paper_entry__paper_type__out_of'))
        # fin = stud.filter(
        #     paper_pattern_entry__paper_entry__paper_type__paper_type='Final').aggregate(Avg('marks_obtained'))
        # fin_t = stud.filter(
        #     paper_pattern_entry__paper_entry__paper_type__paper_type='Final'). \
        #     annotate(Avg('paper_pattern_entry__paper_entry__paper_type__out_of'))

        subjects = [i['paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name'] for i in
                 stud.values('paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name').distinct()]

        print(subjects)
        sub_marks = {}
        marks = {}
        sub_m = {}

        for i in subjects:
            marks[i] = stud.filter(
                paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name=i) \
                .values('paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name')\
                .annotate(marks=Sum('marks_obtained'),
                          total=Sum('paper_pattern_entry__total_marks'))
            for j in marks[i]:
                marks_in_percentage = float((j['marks'] / j['total']) * 100)
                if j['paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name'] in sub_m:
                    sub_m[j['paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name']].append(
                        marks_in_percentage)
                else:
                    sub_m[j['paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name']] = [marks_in_percentage]

        print(sub_m)
        print(marks)


        # sub =[math:[20,30]]
        # for i in sub_marks:
        #    print(i)
        #    print(sub_marks[i]['marks_obtained'])
        #    print(sub_marks[i]['marks_total'])

        context = {
            'r_s': r_s, 'r_t': r_t, 'r_p': r_p,
            'a_s': a_s, 'a_t': a_t, 'a_p': a_p,
            'u_s': u_s, 'u_t': u_t, 'u_p': u_p,
            'ass': ass, 'ass_t': ass_marks,
            'pra': pra, 'pra_t': pra_marks,
            'uni': uni, 'uni_t': uni_marks,
            'mid': mid, 'mid_t': mid_marks,
            'fin': fin, 'fin_t': fin_marks,
            'marks_list': marks_list, 'paper_dict': paper_dict, 'paper_names': paper_names,
            'subjects': subjects, 'sub_marks': sub_marks, 'sub_m': sub_m
        }
        return context


def performance_formative(request):
    student_navbar = mshv.student_navbar(request)
    user_id = msh.MySchoolUser.objects.get(auth_user=request.user)
    standard = request.GET.get('standard', student_navbar['standard_section_current']['standard'])
    subject_nav = request.GET.get('tblsubject', student_navbar['subject'].first())
    if request.user.groups.filter(name='Learner').exists():
        a = sp.MapStudentPaperPatternEntry.objects.select_related('paper_pattern_entry') \
            .filter(map_myschool_user_standard_section__myschool_user=user_id,
                    map_myschool_user_standard_section__standard__standard=standard,
                    map_myschool_user_standard_section__status=True,
                    paper_pattern_entry__paper_entry__paper_type__assessment_type=True)
        subjects = a.values_list(
            'paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name',
            flat=True).distinct()

        ass = a.filter(paper_pattern_entry__paper_entry__paper_type__paper_type='Assignment')
        pra = a.filter(paper_pattern_entry__paper_entry__paper_type__paper_type='Practical')
        uni = a.filter(paper_pattern_entry__paper_entry__paper_type__paper_type='Unit')

        chapter = [chap['paper_pattern_entry__chapter_topic__subject_chapter__chapter_name'] for chap in a.filter(paper_pattern_entry__paper_entry__subject__subject_name=subject_nav).values('paper_pattern_entry__chapter_topic__subject_chapter__chapter_name').distinct()]

        r_graph = dict()
        r_list = dict()
        r_marks = dict()
        a_graph = dict()
        a_list = dict()
        a_marks = dict()
        u_graph = dict()
        u_list = dict()
        u_marks = dict()

        chapter_list = list()

        for subject in chapter:
            chapter_list.append(subject)

            r_graph[subject] = a.filter(paper_pattern_entry__rau_type='R',
                          paper_pattern_entry__chapter_topic__subject_chapter__chapter_name=subject)\
                 .values('paper_pattern_entry__rau_type')\
                 .annotate(marks=Sum('marks_obtained'), total=Sum('paper_pattern_entry__total_marks'))
            r_list[subject] = [type1['paper_pattern_entry__rau_type'] for type1 in r_graph[subject]]

            a_graph[subject] = a.filter(paper_pattern_entry__rau_type='A',
                                        paper_pattern_entry__chapter_topic__subject_chapter__chapter_name=subject) \
                .values('paper_pattern_entry__rau_type') \
                .annotate(marks=Sum('marks_obtained'), total=Sum('paper_pattern_entry__total_marks'))
            a_list[subject] = [type2['paper_pattern_entry__rau_type'] for type2 in a_graph[subject]]

            u_graph[subject] = a.filter(paper_pattern_entry__rau_type='U',
                                        paper_pattern_entry__chapter_topic__subject_chapter__chapter_name=subject) \
                .values('paper_pattern_entry__rau_type') \
                .annotate(marks=Sum('marks_obtained'), total=Sum('paper_pattern_entry__total_marks'))
            u_list[subject] = [type3['paper_pattern_entry__rau_type'] for type3 in u_graph[subject]]

            for i in r_graph[subject]:
                marks_r = float((i['marks'] / i['total']) * 100)
                if i['paper_pattern_entry__rau_type'] in r_marks:
                    r_marks[i['paper_pattern_entry__rau_type']].append(
                        marks_r)
                else:
                    r_marks[i['paper_pattern_entry__rau_type']] = [marks_r]

            yoda_saberize_print(r_marks, YodaSaberColor.INDIGO)

            for i in a_graph[subject]:
                marks_a = float((i['marks'] / i['total']) * 100)
                if i['paper_pattern_entry__rau_type'] in a_marks:
                    a_marks[i['paper_pattern_entry__rau_type']].append(
                        marks_a)
                else:
                    a_marks[i['paper_pattern_entry__rau_type']] = [marks_a]

            yoda_saberize_print(a_marks, YodaSaberColor.INDIGO)

            for i in u_graph[subject]:
                marks_u = float((i['marks'] / i['total']) * 100)
                if i['paper_pattern_entry__rau_type'] in u_marks:
                    u_marks[i['paper_pattern_entry__rau_type']].append(
                        marks_u)
                else:
                    u_marks[i['paper_pattern_entry__rau_type']] = [marks_u]

            yoda_saberize_print(u_marks, YodaSaberColor.INDIGO)

        print(subject_nav)

        print(a)

        chap = [chap['paper_pattern_entry__chapter_topic__subject_chapter__chapter_name'] for chap in a.values('paper_pattern_entry__chapter_topic__subject_chapter__chapter_name').distinct()]
        print(chap)

        sub_graph = dict()
        subject_list = list()
        list_type = dict()
        marks_list = dict()
        for chapter in chap:
            subject_list.append(chapter)
            # yoda_saberize_print(subject_list, YodaSaberColor.ALICEBLUE)
            sub_graph[chapter] = a.filter(
                paper_pattern_entry__chapter_topic__subject_chapter__chapter_name=chapter) \
                .values('paper_pattern_entry__paper_entry__paper_type__paper_type') \
                .annotate(marks=Sum('marks_obtained'),
                          total=Sum('paper_pattern_entry__total_marks'))

            list_type[chapter] = [type1['paper_pattern_entry__paper_entry__paper_type__paper_type'] for type1 in
                                  sub_graph[chapter]]

            for i in sub_graph[chapter]:
                marks_in_percentage = float((i['marks'] / i['total']) * 100)
                if i['paper_pattern_entry__paper_entry__paper_type__paper_type'] in marks_list:
                    marks_list[i['paper_pattern_entry__paper_entry__paper_type__paper_type']].append(
                        marks_in_percentage)
                else:
                    marks_list[i['paper_pattern_entry__paper_entry__paper_type__paper_type']] = [marks_in_percentage]
            yoda_saberize_print(marks_list, YodaSaberColor.INDIGO)
        print(list_type)

        for marks in marks_list:
            print(marks)
            print(marks_list[marks])

        # sub_graph = dict()
        # subject_list = list()
        # list_type = dict()
        # marks_list = dict()
        # for subject in subjects:
        #     subject_list.append(subject)
        #     yoda_saberize_print(subject_list, YodaSaberColor.ALICEBLUE)
        #     sub_graph[subject] = a.filter(
        #         paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name=subject,
        #         paper_pattern_entry__paper_entry__paper_type__assessment_type=True)\
        #         .values('paper_pattern_entry__paper_entry__paper_type__paper_type')\
        #         .annotate(marks=Sum('marks_obtained'),
        #                   total=Sum('paper_pattern_entry__total_marks'))
        #
        #     yoda_saberize_print(sub_graph[subject].query, YodaSaberColor.BLUE)
        #
        #     list_type[subject] = [type1['paper_pattern_entry__paper_entry__paper_type__paper_type'] for type1 in sub_graph[subject]]
        #
        #     for i in sub_graph[subject]:
        #         marks_in_percentage = float((i['marks']/i['total']) * 100)
        #         if i['paper_pattern_entry__paper_entry__paper_type__paper_type'] in marks_list:
        #             marks_list[i['paper_pattern_entry__paper_entry__paper_type__paper_type']].append(marks_in_percentage)
        #         else:
        #             marks_list[i['paper_pattern_entry__paper_entry__paper_type__paper_type']] = [marks_in_percentage]
        #     yoda_saberize_print(marks_list, YodaSaberColor.INDIGO)
        # print(list_type)
        #
        # for marks in marks_list:
        #     print(marks)
        #     print(marks_list[marks])

        context = {
            'subjects': subjects,
            'ass': ass,
            'pra': pra,
            'uni': uni,
            'chapter': chapter,

            'r_marks': r_marks,
            'a_marks': a_marks,
            'u_marks': u_marks,
            'sub_graph': sub_graph,
            'chapter_list': chapter_list,

            'subject_list': subject_list,
            'marks_list': marks_list
        }
        return context
    else:
        pass


def performance_mid(request):
    if request.user.groups.filter(name='Learner').exists():
        student_navbar = mshv.student_navbar(request)
        user_id = msh.MySchoolUser.objects.get(auth_user=request.user)
        # select_related('myschool_user', 'auth_user') \
        # .filter(myschool_user_id=13).values('myschool_user__auth_user__username')
        standard = request.GET.get('standard', student_navbar['standard_section_current']['standard'])
        subject_nav = request.GET.get('tblsubject', student_navbar['subject'].first())

        # b = sp.MapMySchoolUserStandardSection.objects.select_related('standard_section').filter(standard_section__standard__standard=3, standard_section__section='A')

        a = sp.MapStudentPaperPatternEntry.objects.select_related('paper_pattern_entry') \
            .filter(map_myschool_user_standard_section__myschool_user=user_id,
                    map_myschool_user_standard_section__standard__standard=standard,
                    paper_pattern_entry__paper_entry__paper_type__paper_type__contains="Mid Exam")

        obt = list(a.values_list('marks_obtained', flat=True))  # .aggregate(Sum('marks_obtained'))
        obtained_mid = sum(obt)

        total_mid = a.aggregate(Sum('paper_pattern_entry__paper_entry__paper_type__out_of'))

        # .values('marks_obtained',
        # 'paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name',
        # \ 'paper_pattern_entry__paper_entry__paper_type__paper_type',
        # 'paper_pattern_entry__paper_entry__paper_entry_name')

        #############################   MID Performance Graph    ######################################

        subjects = a.values_list(
            'paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name',
            flat=True).distinct()
        # for i in range(len(subjects)):
        # ...     print(subjects[i])

        # for i in range(subjects):
        #     print(subjects[i])
        #     a = list(subjects.values_list('marks_obtained', flat=True))
        #     k = sum(a)
        #     print(k)

        # ma = s.aggregate(Max('marks_obtained'))
        # mi = s.aggregate(Min('marks_obtained'))

        ######################################################################################################################

        #############################   MID R A U Graph    ###################################################################

        # subjects = a.values_list(
        #     'paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name',
        #     flat=True).distinct()

        # for i in range(len(subjects)):
        # ...     print(subjects[i])

        # for i in subjects:
        #     marks = subjects.filter(
        #         paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name=i,
        #         paper_pattern_entry__paper_entry__paper_type__assessment_type=True)\
        #         .aggregate(marks=Avg('marks_obtained'), total_marks=Avg('paper_pattern_entry__paper_entry__paper_type__out_of'))
        #     sub_marks[i] = {'marks_obtained': int(marks['marks']), 'marks_total': int(marks['total_marks'])}
        #

        chap = [chap['paper_pattern_entry__chapter_topic__subject_chapter__chapter_name'] for chap in
                a.values('paper_pattern_entry__chapter_topic__subject_chapter__chapter_name').distinct()]
        print(chap)

        # ----------------------------

        sub_type = list()
        r_dict = dict()
        r_marks = dict()
        a_dict = dict()
        a_marks = dict()
        u_dict = dict()
        u_marks = dict()

        names = [sub['paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name'] for sub in a.values('paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name').distinct()]

        for i in names:
            sub_type.append(i)
            r_dict[i] = a.filter(
                paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name=i,
                paper_pattern_entry__rau_type='R') \
                .values('paper_pattern_entry__rau_type') \
                .annotate(marks=Sum('marks_obtained'),
                          total=Sum('paper_pattern_entry__total_marks'))
            for j in r_dict[i]:
                marks_in_percentage = float((j['marks'] / j['total']) * 100)
                if j['paper_pattern_entry__rau_type'] in r_marks:
                    r_marks[j['paper_pattern_entry__rau_type']].append(
                        marks_in_percentage)
                else:
                    r_marks[j['paper_pattern_entry__rau_type']] = [marks_in_percentage]
            # yoda_saberize_print(rau_marks, YodaSaberColor.INDIGO)


            # r = s.filter(paper_pattern_entry__rau_type='R').aggregate(marks=Avg('marks_obtained'), total_marks=Avg(
            #     'paper_pattern_entry__total_marks'))
            #
            # a = s.filter(paper_pattern_entry__rau_type='A')
            # am = list(a.values_list('marks_obtained', flat=True))
            # ak = sum(am)
            # u = s.filter(paper_pattern_entry__rau_type='U')
            # um = list(u.values_list('marks_obtained', flat=True))
            # uk = sum(um)
            #
            # print(subjects[i])
            # # print(rk)
            # print(ak)
            # print(uk)

        t = a.values_list('paper_pattern_entry__paper_entry__paper_type__out_of')
        total = sum(t)

        ######################################################################################################################

        #############################   MID MARKS TABLE    ###################################################################

        ab = a.filter(
            paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name=subject_nav)

        sub = ab.values_list(
            'paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name',
            flat=True).distinct()

        rr = ab.filter(paper_pattern_entry__rau_type='R')
        rm = list(rr.values_list('marks_obtained', flat=True))
        r_mark = sum(rm)

        aa = ab.filter(paper_pattern_entry__rau_type='A')
        am = list(aa.values_list('marks_obtained', flat=True))
        a_mark = sum(am)

        uu = ab.filter(paper_pattern_entry__rau_type='U')
        um = list(uu.values_list('marks_obtained', flat=True))
        u_mark = sum(um)

        total_sub_mid = ab.aggregate(Sum('paper_pattern_entry__paper_entry__paper_type__out_of'))

        obtained_sub_mid = ab.aggregate(Sum('marks_obtained'))

        # for i in range(len(subjects)):
        #     a = list(subjects.values_list('marks_obtained', flat=True))
        #     k = sum(a)
        #     print(k)

        #   tot = list(a.values_list('marks_obtained', flat=True))
        context = {
            'sub': sub,
            'r_mark': r_mark,
            'a_mark': a_mark,
            'u_mark': u_mark,
            'total_sub_mid': total_sub_mid,
            'obtained_sub_mid': obtained_sub_mid,

            'subjects': subjects,
            'total_mid': total_mid,
            'obtained_mid': obtained_mid,

            'names': names,
        }

        ######################################################################################################################

        # cursor = connection.cursor()
        # cursor.execute(
        #     ''' SELECT sum(marks_obtained), sum(total_marks) FROM map_myschool_user_paper_pattern_entry as m, paper_pattern_entry as a,myschool_user as b, paper_question as c, paper_entry as d, paper_type as t where m.paper_pattern_entry_id=a.paper_pattern_entry_id AND m.myschool_user_id=13 and paper_type = "mid_exam" ''')
        # mid_total_marks = cursor.fetchall()
        return context
    else:
        return HttpResponse("<h1>Educator |!| Principal</h1>")


def performance_final(request, **kwargs):
    if request.user.groups.filter(name='Learner').exists():
        student_navbar = mshv.student_navbar(request)
        user_id = msh.MySchoolUser.objects.get(auth_user=request.user)
        # select_related('myschool_user', 'auth_user') \
        # .filter(myschool_user_id=13).values('myschool_user__auth_user__username')
        standard = request.GET.get('standard', student_navbar['standard_section_current']['standard'])
        subject_nav = request.GET.get('tblsubject', student_navbar['subject'].first())

        # b = sp.MapMySchoolUserStandardSection.objects.select_related('standard_section').filter(standard_section__standard__standard=3, standard_section__section='A')

        a = sp.MapStudentPaperPatternEntry.objects.select_related('paper_pattern_entry') \
            .filter(map_myschool_user_standard_section__myschool_user=user_id,
                    map_myschool_user_standard_section__standard__standard=standard,
                    paper_pattern_entry__paper_entry__paper_type__paper_type__contains="Final")

        obt = list(a.values_list('marks_obtained', flat=True))  # .aggregate(Sum('marks_obtained'))
        obtained_fin = sum(obt)

        total_fin = a.aggregate(Sum('paper_pattern_entry__paper_entry__paper_type__out_of'))

        # .values('marks_obtained',
        # 'paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name',
        # \ 'paper_pattern_entry__paper_entry__paper_type__paper_type',
        # 'paper_pattern_entry__paper_entry__paper_entry_name')

        #############################   MID Performance Graph    ######################################

        subjects = a.values_list(
            'paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name',
            flat=True).distinct()
        # for i in range(len(subjects)):
        # ...     print(subjects[i])

        # for i in range(subjects):
        #     print(subjects[i])
        #     a = list(subjects.values_list('marks_obtained', flat=True))
        #     k = sum(a)
        #     print(k)

        # ma = s.aggregate(Max('marks_obtained'))
        # mi = s.aggregate(Min('marks_obtained'))

        ######################################################################################################################

        #############################   MID R A U Graph    ###################################################################

        # subjects = a.values_list(
        #     'paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name',
        #     flat=True).distinct()

        # for i in range(len(subjects)):
        # ...     print(subjects[i])

        for i in subjects:
            s = subjects.filter(
                paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name=i)
            r = s.filter(paper_pattern_entry__rau_type='R')
            rm = list(r.values_list('marks_obtained', flat=True))
            rk = sum(rm)
            a = s.filter(paper_pattern_entry__rau_type='A')
            am = list(a.values_list('marks_obtained', flat=True))
            ak = sum(am)
            u = s.filter(paper_pattern_entry__rau_type='U')
            um = list(u.values_list('marks_obtained', flat=True))
            uk = sum(um)

            # print(subjects[i])
            print(rk)
            print(ak)
            print(uk)

        t = a.values_list('paper_pattern_entry__paper_entry__paper_type__out_of')
        # total = sum(t)

        ######################################################################################################################

        #############################   MID MARKS TABLE    ###################################################################

        ab = a.filter(
            paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name=subject_nav)

        sub = ab.values_list(
            'paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name',
            flat=True).distinct()

        rr = ab.filter(paper_pattern_entry__rau_type='R')
        rm = list(rr.values_list('marks_obtained', flat=True))
        r_mark = sum(rm)

        aa = ab.filter(paper_pattern_entry__rau_type='A')
        am = list(aa.values_list('marks_obtained', flat=True))
        a_mark = sum(am)

        uu = ab.filter(paper_pattern_entry__rau_type='U')
        um = list(uu.values_list('marks_obtained', flat=True))
        u_mark = sum(um)

        total_sub_fin = ab.aggregate(Sum('paper_pattern_entry__paper_entry__paper_type__out_of'))

        obtained_sub_fin = ab.aggregate(Sum('marks_obtained'))

        #   for i in range(len(subjects)):
        #       s = subjects.filter(paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name=subjects[i])
        #       print(subjects[i])
        #       r = s.filter(paper_pattern_entry__rau_type='R').
        #       rm = list(r.values_list('marks_obtained', flat=True))
        #       rk = sum(rm)
        #       print(rk)
        #       a = s.filter(paper_pattern_entry__rau_type='A').
        #       am = list(a.values_list('marks_obtained', flat=True))
        #       ak = sum(am)
        #       print(ak)
        #       u = s.filter(paper_pattern_entry__rau_type='U').
        #       um = list(u.values_list('marks_obtained', flat=True))
        #       uk = sum(um)
        #       print(uk)

        # for i in range(len(subjects)):
        #     a = list(subjects.values_list('marks_obtained', flat=True))
        #     k = sum(a)
        #     print(k)

        #   tot = list(a.values_list('marks_obtained', flat=True))
        context = {
            'sub': sub,
            'r_mark': r_mark,
            'a_mark': a_mark,
            'u_mark': u_mark,
            'total_sub_fin': total_sub_fin,
            'obtained_sub_fin': obtained_sub_fin,

            'subjects': subjects,
            'total_mid': total_fin,
            'obtained_mid': obtained_fin,
        }

        ######################################################################################################################

        # cursor = connection.cursor()
        # cursor.execute(
        #     ''' SELECT sum(marks_obtained), sum(total_marks) FROM map_myschool_user_paper_pattern_entry as m, paper_pattern_entry as a,myschool_user as b, paper_question as c, paper_entry as d, paper_type as t where m.paper_pattern_entry_id=a.paper_pattern_entry_id AND m.myschool_user_id=13 and paper_type = "mid_exam" ''')
        # mid_total_marks = cursor.fetchall()
        return context
    else:
        return HttpResponse("<h1>Educator |!| Principal</h1>")


# endregion


# region Bhavesh

def class_detail(request):
    data = sp.MapMySchoolUserStandardSection.objects.all()
    return render(request, 'class_detail.html', {"da": data})


def edit_class(request, standard_section_id):
    std = [1]
    sec = ['A']
    standard_sec = sp.MapMySchoolUserStandardSection.objects.get(pk=standard_section_id)
    return render(request, 'edit_class.html', {'st_se': standard_sec, 'st': std, 'se': sec})


def add_class(request):
    if request.method == 'POST':
        std = request.POST["Standard"]
        sec = request.POST["Section"]
        data = sp.MapMySchoolUserStandardSection(section=sec, standard_id=std)
        data.save()
        return render(request, 'add_class.html')
    else:
        return render(request, 'add_class.html')


def delete_class(request, standard_section_id):
    if request.method == "POST":
        pi = sp.MapMySchoolUserStandardSection.objects.get(standard_section_id=standard_section_id)
        pi.delete()
        return HttpResponseRedirect('/class_detail.html')

# endregion
