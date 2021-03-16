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

        context = {'page_context': {'title': "MySchool Principal Dashboard",
                                    'titleTag': 'MySchool'},
                   'performance_type': kwargs.get('performance_type'),
                   'subject_educators': subject_educator,
                   'learners': map_id,
                   'subject': subject,
                   'graph': graph,
                   'rau': rau,
                   'navbar': navbar}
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

    yoda_saberize_print(total_marks_obtained)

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

        yoda_saberize_print(chapter_wise_r, YodaSaberColor.RED)
        yoda_saberize_print(chapter_wise_a, YodaSaberColor.DARKGREEN)
        yoda_saberize_print(chapter_wise_u, YodaSaberColor.CADETBLUE)

        chapter_wise_r_list.append(int(((dict(chapter_wise_r[chapter_list[-1]][0])['total_marks_obtained']) /
                                        (dict(chapter_wise_r[chapter_list[-1]][0])['outoff_total_marks'])) * 100))
        chapter_wise_a_list.append(int(((dict(chapter_wise_a[chapter_list[-1]][0])['total_marks_obtained']) /
                                        (dict(chapter_wise_a[chapter_list[-1]][0])['outoff_total_marks'])) * 100))
        chapter_wise_u_list.append(int(((dict(chapter_wise_u[chapter_list[-1]][0])['total_marks_obtained']) /
                                        (dict(chapter_wise_u[chapter_list[-1]][0])['outoff_total_marks'])) * 100))

    yoda_saberize_print(chapter_wise_r_list, YodaSaberColor.DARKCYAN)
    yoda_saberize_print(chapter_wise_a_list, YodaSaberColor.LAVENDER)
    yoda_saberize_print(chapter_wise_u_list, YodaSaberColor.MEDIUMPURPLE)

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

    yoda_saberize_print(total_marks_obtained)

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

    yoda_saberize_print(rau, YodaSaberColor.AQUA, YodaSaberColor.MISTYROSE)

    return rau


# endregion
