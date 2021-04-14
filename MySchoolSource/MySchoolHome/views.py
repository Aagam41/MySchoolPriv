import json
import random

from django.apps import apps
from django.conf import settings
from django.contrib.auth.decorators import login_required, permission_required
from django.db.models.functions import Concat, FirstValue
from django.db.models import CharField, Value as V
from django.shortcuts import render, redirect
from django.http.response import HttpResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User, Group
from django.contrib.auth.forms import UserCreationForm

from MySchool.settings import IS_DEVELOPMENT
#from MySchool.settings import IS_DEVELOPMENT
from MySchoolHome import forms
from django.core import serializers
from django.db.models import Sum, Max, Min, Q, Avg

from MySchoolHome import models as msh
from StudentPerformance import models as sp
from StudentPerformance.views import get_performance_type, yash_dashboard
from StudentPerformancePrediction import models as spp

from StudentPerformancePrediction.AagamMachineLearningModels import KNNmdl
from StudentPerformancePrediction.AagamMachineLearningModels import LinearRegression

from aagam_packages.django.view_extensions import generic
from aagam_packages.utils import utils
from aagam_packages.terminal_yoda.terminal_yoda import *
from aagam_packages.terminal_yoda import terminal_utils
from aagam_packages.logger.log import log
import itertools
from django.db.models import Sum, Avg

# region Aagam Sheth


# region Aagam ModelObjectViews
class MshModelListView(generic.ModelObjectListView):
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['fields'] = [field for field in self.get_modelobject_fields_label()]
        context['display_fields'] = [field.replace('_', ' ').title() for field in self.get_modelobject_fields_label()]
        context['navbar'] = student_navbar(self.request) if self.request.user.groups.filter(name='Learner').exists() \
            else educator_navbar(self.request) if self.request.user.groups.filter(name='Educator').exists() \
            else principal_navbar() if self.request.user.groups.filter(name='Principal').exists() \
            else PermissionError
        return context


class MshModelUpdateView(generic.ModelObjectUpdateView):
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['navbar'] = student_navbar(self.request) if self.request.user.groups.filter(name='Learner').exists() \
            else educator_navbar(self.request) if self.request.user.groups.filter(name='Educator').exists() \
            else principal_navbar() if self.request.user.groups.filter(name='Principal').exists() \
            else PermissionError
        return context


# endregion


@login_required()
def home(request):
    yoda_saberize_print(request.get_full_path(), YodaSaberColor.BLACK, YodaSaberColor.LIGHTGOLDENRODYELLOW)

    if Group.objects.get(name='Learner') in request.user.groups.all():
        return redirect("MySchoolHome:student_dashboard")
    elif Group.objects.get(name='Educator') in request.user.groups.all():
        return redirect("MySchoolHome:educator_dashboard")
    elif Group.objects.get(name='Principal') in request.user.groups.all():
        return redirect("MySchoolHome:principal_dashboard")
    elif Group.objects.get(name='Staff') in request.user.groups.all():
        #return redirect("admin/")
        return redirect("MySchoolHome:staff_dashboard")
    else:
        return HttpResponse(status=403)


# region Role Navbars
def student_navbar(request):
    map_id = sp.MapMySchoolUserStandardSection.objects. \
        select_related('myschool_user__auth_user') \
        .filter(myschool_user__auth_user=request.user)
    map_id = map_id.values('pk', 'section', 'standard', 'myschool_user__pk',
                           'myschool_user__auth_user__username', 'status')
    map_active_id = map_id.filter(status=True)
    sections = map_id.values('section').distinct()
    subject = sp.TblSubject.objects.filter(standard__in=map_active_id.values("standard"))
    context = {'standard_section': map_id.filter(status=True),
               'section': sections,
               'standard_section_current': map_active_id.first(),
               'subject': subject}
    return context

# def yash_dashboard(request):
#     student_navbar = msh.student_navbar(request)
#     user_id = msh.MySchoolUser.objects.get(auth_user=request.user)
#     standard = request.GET.get('standard', student_navbar['standard_section_current']['standard'])
#     subject_nav = request.GET.get('tblsubject', student_navbar['subject'].first())
#     if request.user.groups.filter(name='Learner').exists():
#         stud = sp.MapStudentPaperPatternEntry.objects.select_related('paper_pattern_entry') \
#             .filter(map_myschool_user_standard_section__myschool_user=user_id,
#                     map_myschool_user_standard_section__standard__standard=standard,
#                     map_myschool_user_standard_section__status=True,
#                     paper_pattern_entry__paper_entry__subject__subject_name=subject_nav)
#
#         r_s = stud.filter(paper_pattern_entry__rau_type='R').aggregate(Avg('marks_obtained'))
#         r_t = stud.filter(paper_pattern_entry__rau_type='R').aggregate(
#             Avg('paper_pattern_entry__total_marks'))
#         a_s = stud.filter(paper_pattern_entry__rau_type='A').aggregate(Avg('marks_obtained'))
#         a_t = stud.filter(paper_pattern_entry__rau_type='A').aggregate(
#             Avg('paper_pattern_entry__total_marks'))
#         u_s = stud.filter(paper_pattern_entry__rau_type='U').aggregate(Avg('marks_obtained'))
#         u_t = stud.filter(paper_pattern_entry__rau_type='U').aggregate(
#             Avg('paper_pattern_entry__total_marks'))
#
#         # sub_graph = dict()
#         # subject_list = list()
#         # list_type = dict()
#         # marks_list = dict()
#         # for chapter in chap:
#         #     subject_list.append(chapter)
#         #     # yoda_saberize_print(subject_list, YodaSaberColor.ALICEBLUE)
#         #     sub_graph[chapter] = a.filter(
#         #         paper_pattern_entry__chapter_topic__subject_chapter__chapter_name=chapter) \
#         #         .values('paper_pattern_entry__paper_entry__paper_type__paper_type') \
#         #         .annotate(marks=Sum('marks_obtained'),
#         #                   total=Sum('paper_pattern_entry__total_marks'))
#         #
#         #     list_type[chapter] = [type1['paper_pattern_entry__paper_entry__paper_type__paper_type'] for type1 in
#         #                           sub_graph[chapter]]
#         #
#             # for i in sub_graph[chapter]:
#             #     marks_in_percentage = float((i['marks'] / i['total']) * 100)
#             #     if i['paper_pattern_entry__paper_entry__paper_type__paper_type'] in marks_list:
#             #         marks_list[i['paper_pattern_entry__paper_entry__paper_type__paper_type']].append(
#             #             marks_in_percentage)
#             #     else:
#             #         marks_list[i['paper_pattern_entry__paper_entry__paper_type__paper_type']] = [marks_in_percentage]
#         #     yoda_saberize_print(marks_list, YodaSaberColor.INDIGO)
#         # print(list_type)
#
#         paper_type = [paper_type['paper_pattern_entry__paper_entry__paper_type__paper_type'] for paper_type in stud.values('paper_pattern_entry__paper_entry__paper_type__paper_type').distinct()]
#
#         ass = dict()
#         uni = dict()
#         mid = dict()
#         fin = dict()
#         pra = dict()
#         pra_marks = dict()
#         ass_marks = dict()
#         uni_marks = dict()
#         mid_marks = dict()
#         fin_marks = dict()
#         paper_names = list()
#
#         marks_list = dict()
#
#         all_types = dict()
#
#         types = [i['paper_pattern_entry__paper_entry__paper_type__paper_type'] for i in
#                    stud.filter(paper_pattern_entry__paper_entry__subject__subject_name=subject_nav).values(
#                        'paper_pattern_entry__paper_entry__paper_type__paper_type').distinct()]
#
#         marks_in_percentage = list()
#
#         for i in types:
#             ass = stud.filter(paper_pattern_entry__paper_entry__paper_type__paper_type="Assignment") \
#                               .values('paper_pattern_entry__paper_entry__paper_type__paper_type') \
#                               .annotate(marks=Avg('marks_obtained'), total=Avg('paper_pattern_entry__total_marks'))
#             for j in ass:
#                 marks_in_percentage = float((j['marks'] / j['total']) * 100)
#                 ass_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = [marks_in_percentage]
#                 yoda_saberize_print(ass_marks, YodaSaberColor.INDIGO)
#
#         for i in types:
#             pra = stud.filter(paper_pattern_entry__paper_entry__paper_type__paper_type="Practical") \
#                               .values('paper_pattern_entry__paper_entry__paper_type__paper_type') \
#                               .annotate(marks=Avg('marks_obtained'), total=Avg('paper_pattern_entry__total_marks'))
#             for j in pra:
#                 marks_in_percentage = float((j['marks'] / j['total']) * 100)
#                 pra_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = [marks_in_percentage]
#
#         for i in types:
#             uni = stud.filter(paper_pattern_entry__paper_entry__paper_type__paper_type="Unit Test") \
#                               .values('paper_pattern_entry__paper_entry__paper_type__paper_type') \
#                               .annotate(marks=Avg('marks_obtained'), total=Avg('paper_pattern_entry__total_marks'))
#             for j in uni:
#                 marks_in_percentage = float((j['marks'] / j['total']) * 100)
#                 uni_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = [marks_in_percentage]
#
#         for i in types:
#             mid = stud.filter(paper_pattern_entry__paper_entry__paper_type__paper_type="Mid Exam") \
#                               .values('paper_pattern_entry__paper_entry__paper_type__paper_type') \
#                               .annotate(marks=Avg('marks_obtained'), total=Avg('paper_pattern_entry__total_marks'))
#             for j in mid:
#                 marks_in_percentage = float((j['marks'] / j['total']) * 100)
#                 mid_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = [marks_in_percentage]
#
#         for i in types:
#             fin = stud.filter(paper_pattern_entry__paper_entry__paper_type__paper_type="Final Exam") \
#                               .values('paper_pattern_entry__paper_entry__paper_type__paper_type') \
#                               .annotate(marks=Avg('marks_obtained'), total=Avg('paper_pattern_entry__total_marks'))
#             for j in fin:
#                 marks_in_percentage = float((j['marks'] / j['total']) * 100)
#                 fin_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = [marks_in_percentage]
#
#         for names in types:
#             paper_names.append(names)
#             all_types[names] = stud.filter(paper_pattern_entry__paper_entry__paper_type__paper_type=names) \
#                                         .values('paper_pattern_entry__paper_entry__paper_type__paper_type') \
#                                         .annotate(marks=Avg('marks_obtained'), total=Avg('paper_pattern_entry__total_marks'))
#
#             for i in all_types[names]:
#                 marks_in_percentage = float((i['marks'] / i['total']) * 100)
#                 if i['paper_pattern_entry__paper_entry__paper_type__paper_type'] in marks_list:
#                     marks_list[i['paper_pattern_entry__paper_entry__paper_type__paper_type']].append(
#                     marks_in_percentage)
#                 else:
#                     marks_list[i['paper_pattern_entry__paper_entry__paper_type__paper_type']] = [marks_in_percentage]
#
#
#
#
#
#
#             # ass[i] = stud.filter(
#             #     paper_pattern_entry__paper_entry__paper_type__paper_type='Assignment') \
#             #     .values('marks_obtained', 'paper_pattern_entry__paper_entry__paper_type__out_of',
#             #             'paper_pattern_entry__paper_entry__paper_type__paper_type') \
#             #     .annotate(marks=Sum('marks_obtained'),
#             #               total=Sum(('paper_pattern_entry__paper_entry__paper_type__out_of')))
#             # pra[i] = stud.filter(
#             #     paper_pattern_entry__paper_entry__paper_type__paper_type='Practical') \
#             #     .values('marks_obtained', 'paper_pattern_entry__paper_entry__paper_type__out_of',
#             #             'paper_pattern_entry__paper_entry__paper_type__paper_type') \
#             #     .annotate(marks=Sum('marks_obtained'),
#             #               total=Sum(('paper_pattern_entry__paper_entry__paper_type__out_of')))
#             # uni[i] = stud.filter(
#             #     paper_pattern_entry__paper_entry__paper_type__paper_type='Unit Test') \
#             #     .values('marks_obtained', 'paper_pattern_entry__paper_entry__paper_type__out_of',
#             #             'paper_pattern_entry__paper_entry__paper_type__paper_type') \
#             #     .annotate(marks=Sum('marks_obtained'),
#             #               total=Sum(('paper_pattern_entry__paper_entry__paper_type__out_of')))
#             # mid[i] = stud.filter(
#             #     paper_pattern_entry__paper_entry__paper_type__paper_type='Mid Exam') \
#             #     .values('marks_obtained', 'paper_pattern_entry__paper_entry__paper_type__out_of',
#             #             'paper_pattern_entry__paper_entry__paper_type__paper_type') \
#             #     .annotate(marks=Sum('marks_obtained'),
#             #               total=Sum(('paper_pattern_entry__paper_entry__paper_type__out_of')))
#             # fin[i] = stud.filter(
#             #     paper_pattern_entry__paper_entry__paper_type__paper_type='Final Exam') \
#             #     .values('marks_obtained', 'paper_pattern_entry__paper_entry__paper_type__out_of',
#             #             'paper_pattern_entry__paper_entry__paper_type__paper_type') \
#             #     .annotate(marks=Sum('marks_obtained'),
#             #               total=Sum(('paper_pattern_entry__paper_entry__paper_type__out_of')))
#             # for j in pra[i]:
#             #     pra_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = float(
#             #         (j['marks'] / j['total']) * 100)
#             #     yoda_saberize_print(pra_marks, YodaSaberColor.INDIGO)
#             #
#             # for j in ass[i]:
#             #     ass_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = float(
#             #         (j['marks'] / j['total']) * 100)
#             #     yoda_saberize_print(ass_marks, YodaSaberColor.INDIGO)
#             #
#             # for j in uni[i]:
#             #     uni_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = float(
#             #         (j['marks'] / j['total']) * 100)
#             #
#             # for j in mid[i]:
#             #     mid_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = float(
#             #         (j['marks'] / j['total']) * 100)
#             #
#             # for j in fin[i]:
#             #     fin_marks[j['paper_pattern_entry__paper_entry__paper_type__paper_type']] = float(
#             #         (j['marks'] / j['total']) * 100)
#
#
#         # ass = stud.filter(
#         #     paper_pattern_entry__paper_entry__paper_type__paper_type='Assignment'). \
#         #     aggregate(Avg('marks_obtained'))
#         # pra = stud.filter(
#         #     paper_pattern_entry__paper_entry__paper_type__paper_type='Practical'). \
#         #     aggregate(Avg('marks_obtained'))
#         # uni = stud.filter(
#         #     paper_pattern_entry__paper_entry__paper_type__paper_type='Unit').aggregate(Avg('marks_obtained'))
#         # uni_t = stud.filter(
#         #     paper_pattern_entry__paper_entry__paper_type__paper_type='Unit'). \
#         #     annotate(Avg('paper_pattern_entry__paper_entry__paper_type__out_of'))
#         # mid = stud.filter(
#         #     paper_pattern_entry__paper_entry__paper_type__paper_type='Mid').aggregate(Avg('marks_obtained'))
#         # mid_t = stud.filter(
#         #     paper_pattern_entry__paper_entry__paper_type__paper_type='Mid'). \
#         #     annotate(Avg('paper_pattern_entry__paper_entry__paper_type__out_of'))
#         # fin = stud.filter(
#         #     paper_pattern_entry__paper_entry__paper_type__paper_type='Final').aggregate(Avg('marks_obtained'))
#         # fin_t = stud.filter(
#         #     paper_pattern_entry__paper_entry__paper_type__paper_type='Final'). \
#         #     annotate(Avg('paper_pattern_entry__paper_entry__paper_type__out_of'))
#
#         subjects = stud.values_list(
#             'paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name', flat=True).distinct()
#
#         sub_marks = {}
#
#         for i in subjects:
#             marks = subjects.filter(
#                 paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name=i,
#                 paper_pattern_entry__paper_entry__paper_type__assessment_type=True) \
#                 .aggregate(marks=Avg('marks_obtained'),
#                            total_marks=Avg('paper_pattern_entry__paper_entry__paper_type__out_of'))
#             sub_marks[i] = {'marks_obtained': int(marks['marks']), 'marks_total': int(marks['total_marks'])}
#
#
#         # sub =[math:[20,30]]
#         # for i in sub_marks:
#         #    print(i)
#         #    print(sub_marks[i]['marks_obtained'])
#         #    print(sub_marks[i]['marks_total'])
#
#         context = {
#             'r_s': r_s, 'r_t': r_t,
#             'a_s': a_s, 'a_t': a_t,
#             'u_s': u_s, 'u_t': u_t,
#             'ass': ass, 'ass_t': ass_marks,
#             'pra': pra, 'pra_t': pra_marks,
#             'uni': uni, 'uni_t': uni_marks,
#             'mid': mid, 'mid_t': mid_marks,
#             'fin': fin, 'fin_t': fin_marks,
#             'marks_list': marks_list,
#             'subjects': subjects, 'sub_marks': sub_marks
#         }
#         return context


def educator_navbar(request):
    map_id = sp.MapMySchoolUserSubject.objects.filter(
        myschool_user=msh.MySchoolUser.objects.get(auth_user=request.user))
    standard = map_id.values('subject__standard').distinct()
    sections = sp.MapMySchoolUserStandardSection.objects.values('section').distinct()
    context = {'user_subject': map_id,
               'section': sections,
               'standard': standard}
    return context


def principal_navbar():
    standard = sp.TblStandard.objects.all()
    sections = sp.MapMySchoolUserStandardSection.objects.values('section').distinct()
    context = {'section': sections,
               'standard': standard}
    return context


# endregion


# region Role Dashboards
@login_required()
def student_dashboard(request):
    log.debug("Student Dashboard")
    graph_data = get_student_dashboard_graph(request, )
    dash = yash_dashboard(request)
    context = {'page_context': {'title': "MySchool Student Dashboard", 'titleTag': 'MySchool'},
               'navbar': student_navbar(request),
               'graph_data': graph_data,
               'student_dashboard': dash,
               }
    yoda_saberize_print(request.get_full_path().__contains__('/student/'), YodaSaberColor.BLACK,
                        YodaSaberColor.LIGHTGOLDENRODYELLOW)
    return render(request, 'dashboard/student_dashboard.html', context)


@login_required()
def educator_dashboard(request):
    navbar = educator_navbar(request)

    map_id = sp.MapMySchoolUserStandardSection.objects \
        .filter(standard=request.GET.get('standard', navbar['standard'].first()['subject__standard']),
                section=request.GET.get('section', navbar['section'].first()['section']), status=True)

    bhavesh_graph = get_teacher_assessment_performer_level_count_graph(
        request,
        request.GET.get('tblsubject', navbar['user_subject'].first().subject),
        map_id,
        True
    )

    graph_data = get_educator_dashboard()
    context = {'page_context': {'title': "MySchool Educator Dashboard",
                                'titleTag': 'MySchool'},
               'navbar': navbar,
               'graph_data': graph_data,
               'graph': bhavesh_graph,
               }
    return render(request, 'dashboard/educator_dashboard.html', context)


@login_required()
def principal_dashboard(request):
    navbar = principal_navbar()

    subject_educator = sp.MapMySchoolUserSubject.objects.filter(
        subject__standard=request.GET.get('standard', navbar['standard'].first().standard))

    map_id = sp.MapMySchoolUserStandardSection.objects \
        .filter(standard=request.GET.get('standard', navbar['standard'].first().standard),
                section=request.GET.get('section', navbar['section'].first()['section']), status=True)

    subject = sp.TblSubject.objects.filter(standard=request.GET.get('standard', navbar['standard'].first().standard))

    rau = {'r': 0, 'a': 0, 'u': 0}

    if (not IS_DEVELOPMENT) or (request.GET.get('standard', navbar['standard'].first().standard) in ['9', '10']):
        rau = get_principal_dashboard_rau_count_graph(request, subject, map_id)
        yoda_saberize_print(rau)

    graph_data = get_princ_dashboard(request)

    context = {'page_context': {'title': "MySchool Principal Dashboard",
                                'titleTag': 'MySchool'},
               'subject_educators': subject_educator,
               'learners': map_id,
               'navbar': navbar,
               'graph_data': graph_data,
               'rau': rau}
    return render(request, 'dashboard/principal_dashboard.html', context)

@login_required()
def staff_dashboard(request):
    return render(request, 'dashboard/staff_dashboard.html')

# endregion


# region Dashboard Graph Functions
def get_principal_dashboard_rau_count_graph(request, subject, learner):
    total_marks_obtained = sp.MapStudentPaperPatternEntry.objects.filter(
        map_myschool_user_standard_section__in=learner,
        paper_pattern_entry__paper_entry__subject__in=subject,
    ).values('paper_pattern_entry__rau_type').annotate(total_marks_obtained=Avg('marks_obtained'),
                                                       outoff_total_marks=Avg('paper_pattern_entry__total_marks'))

    yoda_saberize_print(total_marks_obtained, YodaSaberColor.RED, YodaSaberColor.CORNFLOWERBLUE)

    r = total_marks_obtained.filter(paper_pattern_entry__rau_type='R')
    a = total_marks_obtained.filter(paper_pattern_entry__rau_type='A')
    u = total_marks_obtained.filter(paper_pattern_entry__rau_type='U')

    r = (int(((dict(r[0])['total_marks_obtained']) /
              (dict(r[0])['outoff_total_marks'])) * 100))
    a = (int(((dict(a[0])['total_marks_obtained']) /
              (dict(a[0])['outoff_total_marks'])) * 100))
    u = (int(((dict(u[0])['total_marks_obtained']) /
              (dict(u[0])['outoff_total_marks'])) * 100))

    context = {
        'r': r,
        'a': a,
        'u': u
    }

    return context


def get_teacher_assessment_performer_level_count_graph(request, subject, learner, performance_type):
    yoda_saberize_print("Entered Function", YodaSaberColor.RED)

    total_marks_obtained = sp.MapStudentPaperPatternEntry.objects \
        .filter(map_myschool_user_standard_section__in=learner,
                paper_pattern_entry__paper_entry__subject__subject_name=subject,
                paper_pattern_entry__paper_entry__paper_type__assessment_type=performance_type) \
        .values('paper_pattern_entry__paper_entry__paper_type__paper_type') \
        .annotate(total_marks_obtained=Sum('marks_obtained'), full_name=Concat(
        'map_myschool_user_standard_section__myschool_user__auth_user__first_name', V(' '),
        'map_myschool_user_standard_section__myschool_user__auth_user__last_name'))\
        .order_by('paper_pattern_entry__paper_entry__paper_type__paper_type_id', 'total_marks_obtained')

    yoda_saberize_print(total_marks_obtained.query)
    yoda_saberize_print(total_marks_obtained, YodaSaberColor.PALEVIOLETRED, YodaSaberColor.WHEAT)

    paper_type = sp.PaperType.objects.filter(assessment_type=performance_type)

    paper_wise_total_marks_obtained = dict()
    cutoff_marks = dict()
    top_count = dict()
    mid_count = dict()
    low_count = dict()

    for paper in paper_type:
        paper_wise_total_marks_obtained[paper.paper_type] = \
            total_marks_obtained.filter(
                paper_pattern_entry__paper_entry__paper_type=paper)

        cut_off = int((int(paper_wise_total_marks_obtained[paper.paper_type].count()) / 100) * 33)

        top_count[paper.paper_type] = paper_wise_total_marks_obtained[paper.paper_type].reverse()[:cut_off]
        mid_count[paper.paper_type] = \
            paper_wise_total_marks_obtained[paper.paper_type].reverse()[cut_off + 1:(cut_off * 2) - 1]
        low_count[paper.paper_type] = paper_wise_total_marks_obtained[paper.paper_type][:cut_off - 1]

    yoda_saberize_print(top_count, YodaSaberColor.PURPLE)
    yoda_saberize_print(mid_count, YodaSaberColor.HOTPINK)
    yoda_saberize_print(low_count, YodaSaberColor.BURLYWOOD)

    context = {
        'paper_wise': paper_wise_total_marks_obtained,
        'paper_type': paper_type,
        'cutoff_marks': cutoff_marks,
        'top_count': top_count,
        'mid_count': mid_count,
        'low_count': low_count,
    }

    return context


# endregion


# region Development Info
def sitemap(request):
    python_lines = str(utils.count_lines("*.py"))
    html_lines = str(utils.count_lines("*.html"))
    text_lines = str(utils.count_lines("*.txt"))
    json_lines = str(utils.count_lines("*.json"))
    pickled_lines = str(utils.count_lines("*.pickle"))
    total_lines = str(utils.count_lines("*.*"))
    html_static_files_lines = str(utils.count_lines("*.*", "aagam_static"))
    context = f'''
    <html>
        <head>
            <title>Aagam Sheth Site Stats</title>
        </head>
        <body>
            <h1>Python Lines : {python_lines} </h1>
            <h1>HTML Lines : {html_lines} </h1>
            <h1>Text Lines : {text_lines} </h1>
            <h1>Json Lines : {json_lines} </h1>
            <h1>Pickled Lines : {pickled_lines} </h1>
            <h1>Total Lines : {int(total_lines) - int(html_static_files_lines) - int(pickled_lines)} </h1>
            <h1>Total Lines including static files : {total_lines} </h1>
        </body>
    </html>
    '''
    return HttpResponse(context)


# endregion


# endregion Aagam Sheth


# region Yash
def get_student_dashboard_graph(request):
    navbar_context = student_navbar(request)
    standard = request.GET.get('standard', navbar_context['standard_section_current']['standard'])

    current_my_school_user = \
        sp.MapMySchoolUserStandardSection.objects.get(myschool_user__auth_user=request.user,
                                                      standard=standard,
                                                      status=True)
    yoda_saberize_print(current_my_school_user, YodaSaberColor.HOTPINK)

    stud = sp.MapStudentPaperPatternEntry.objects.all().filter(
        map_myschool_user_standard_section=current_my_school_user).select_related('paper_pattern_entry')

    r_s = stud.filter(paper_pattern_entry__rau_type='R').aggregate(Avg('marks_obtained'))
    a_s = stud.filter(paper_pattern_entry__rau_type='A').aggregate(Avg('marks_obtained'))
    u_s = stud.filter(paper_pattern_entry__rau_type='U').aggregate(Avg('marks_obtained'))

    subjects = stud.values_list(
        'paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name',
        flat=True).distinct()

    marks = ""
    for i in range(len(subjects)):
        marks = (subjects.filter(
            paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name=subjects[i])) \
            .aggregate(Avg('marks_obtained'))

    assignments = stud.filter(
        paper_pattern_entry__paper_entry__paper_type__paper_type='Assignment').aggregate(Avg('marks_obtained'))
    pra = stud.filter(
        paper_pattern_entry__paper_entry__paper_type__paper_type='Practical').aggregate(Avg('marks_obtained'))
    uni = stud.filter(
        paper_pattern_entry__paper_entry__paper_type__paper_type='Unit').aggregate(Avg('marks_obtained'))
    mid = stud.filter(
        paper_pattern_entry__paper_entry__paper_type__paper_type='Mid').aggregate(Avg('marks_obtained'))
    fin = stud.filter(
        paper_pattern_entry__paper_entry__paper_type__paper_type='Final').aggregate(Avg('marks_obtained'))
    #total marks of r a u pending add it in context and html
    #html is at MySchoolSource\SPAPAS_templates\dashboard\student_dashboard.html
    #subject_paper_marks is not working same file line number 57
    #for loops are not availabel for both the bar graphs of dashboard
    context = {
        'skill_graph': {
            'r_s': r_s,
            'a_s': a_s,
            'u_s': u_s
        },
        'subjects': subjects,
        'subject_marks': marks,
        'subject_paper_marks': {
            'assignments': assignments,
            'practicals': pra,
            'unit': uni,
            'mid': mid,
            'final': fin
        }

    }
    return context


# endregion


# region Bhavesh


def get_educator_graph_details():
    data = sp.MapStudentPaperPatternEntry.objects.select_related('map_myschool_user_standard_section__myschool_user__auth_user')
    top_performer = data.filter(marks_obtained__gt=21).values('map_myschool_user_standard_section__myschool_user__auth_user__username')
    potential_performer = data.filter(marks_obtained__gt=15).values('map_myschool_user_standard_section__myschool_user__auth_user__username')
    lower_performer = data.filter(marks_obtained__lte=15).values('map_myschool_user_standard_section__myschool_user__auth_user__username')
    marks = data.values('marks_obtained', 'map_myschool_user_standard_section__myschool_user__auth_user__username').order_by('marks_obtained')
    return {'t': top_performer, 'p': potential_performer, 'l': lower_performer, 'marks': marks}



def graph_teacher_dashboard(user_id):
    sub = "Mathematics 9709"
    std = 9
    sec = 'C'
    data = sp.MapStudentPaperPatternEntry.objects.select_related('paper_pattern_entry').\
        filter(map_myschool_user_standard_section__myschool_user=user_id,
               paper_pattern_entry__paper_entry__paper_type__paper_type__contains="Unit Test")
    marks = data.filter(
        paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name=sub,
        map_myschool_user_standard_section__standard=std,
        map_myschool_user_standard_section__section=sec,
    )
    am = list(marks.values_list('marks_obtained', flat=True))
    actual_marks = sum(am)
    dic = {
        user_id: actual_marks,
    }
    return dic


def Overall_class_performance(paperType):
    sub = "Mathematics 9709"
    std = 9
    sec = 'C'
    data = sp.MapStudentPaperPatternEntry.objects.select_related('paper_pattern_entry').\
        filter(paper_pattern_entry__paper_entry__paper_type__paper_type__contains=paperType)
    marks = data.filter(
        paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name=sub,
        map_myschool_user_standard_section__standard=std,
        map_myschool_user_standard_section__section=sec,
    )
    actual_marks = marks.aggregate(Avg('marks_obtained'))
    return actual_marks


def get_educator_dashboard():
    std = 9
    sec = 'C'
    data = sp.MapStudentPaperPatternEntry.objects.select_related('map_myschool_user_standard_section__myschool_user__auth_user')
    tp = data.filter(marks_obtained__gt=21).values('map_myschool_user_standard_section__myschool_user__auth_user__username')
    pp = data.filter(marks_obtained__gt=15).values('map_myschool_user_standard_section__myschool_user__auth_user__username')
    lp = data.filter(marks_obtained__lte=15).values('map_myschool_user_standard_section__myschool_user__auth_user__username')
    userId = list(sp.MapStudentPaperPatternEntry.objects.values_list('map_myschool_user_standard_section__myschool_user', flat=True).
                  distinct())
    minMarks = {}
    for i in userId:
        minMarks.update(graph_teacher_dashboard(i))
    minMarks_values = sorted(minMarks.values())  # Sort the values
    sorted_minMarks = {}

    for i in minMarks_values:
        for k in minMarks.keys():
            if minMarks[k] == i:
                sorted_minMarks[k] = minMarks[k]
                break
    sorted_Keys = (list(sorted_minMarks.keys()))
    uname = sp.MySchoolUser.objects.select_related('auth_user').values('auth_user__username')
    actual_user = []
    for i in sorted_Keys:
        actual_user.append(list(uname.values_list('auth_user__username', flat=True).filter(myschool_user_id=i)))
    sorted_user = list(itertools.chain.from_iterable(actual_user))[:10]
    sorted_values = (list(sorted_minMarks.values()))[:10]
    unit_Marks = Overall_class_performance("Unit Test")
    mid_sem = Overall_class_performance("Mid Unit Test")
    assignments = Overall_class_performance("Assignment")
    context = {
               't': tp, 'p': pp, 'l': lp,
               'user': sorted_user,
               'values': sorted_values,
               'Unit_Marks': unit_Marks,
               'Mid_Marks': mid_sem,
               'Assignment': assignments,
               }
    return context


# endregion


# region Aagam Sheth using Bhavesh's Functions for principal
def graph_princ_dashboard(user_id, request, std, sec):
    sub = sp.TblSubject.objects.filter(standard=std)
    data = sp.MapStudentPaperPatternEntry.objects.\
        filter(map_myschool_user_standard_section__myschool_user=user_id,
               paper_pattern_entry__paper_entry__paper_type__paper_type__contains="Unit Test")
    marks = data.filter(
        paper_pattern_entry__chapter_topic__subject_chapter__subject__in=sub,
        map_myschool_user_standard_section__standard=std,
        map_myschool_user_standard_section__section=sec,
    ).values('paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name').annotate(total=Sum('marks_obtained'))
    am = list(marks.values_list('total', flat=True))
    actual_marks = sum(am)
    dic = {
        user_id: actual_marks,
    }
    return dic


def Overall_class_perf(paperType, request, std, sec):
    sub = sp.TblSubject.objects.filter(standard=std)
    data = sp.MapStudentPaperPatternEntry.objects.\
        filter(paper_pattern_entry__paper_entry__paper_type__paper_type__contains=paperType)
    marks = data.filter(
        paper_pattern_entry__chapter_topic__subject_chapter__subject__in=sub,
        map_myschool_user_standard_section__standard=std,
        map_myschool_user_standard_section__section=sec,
    ).values('paper_pattern_entry__chapter_topic__subject_chapter__subject__subject_name').annotate(average=Avg('marks_obtained'))
    yoda_saberize_print(marks)
    am = list(marks.values_list('average', flat=True))
    actual_marks = int(sum(am))
    yoda_saberize_print(actual_marks, YodaSaberColor.RED)

    return actual_marks


def get_princ_dashboard(request):

    std = request.GET.get('standard', 9)
    sec = request.GET.get('section', 'A')

    data = sp.MapStudentPaperPatternEntry.objects.select_related('map_myschool_user_standard_section__myschool_user__auth_user')
    tp = data.filter(marks_obtained__gt=21).values('map_myschool_user_standard_section__myschool_user__auth_user__username')
    pp = data.filter(marks_obtained__gt=15).values('map_myschool_user_standard_section__myschool_user__auth_user__username')
    lp = data.filter(marks_obtained__lte=15).values('map_myschool_user_standard_section__myschool_user__auth_user__username')
    userId = list(sp.MapStudentPaperPatternEntry.objects.values_list('map_myschool_user_standard_section__myschool_user', flat=True).
                  distinct())
    minMarks = {}
    for i in userId:
        minMarks.update(graph_princ_dashboard(i, request, std, sec))
    minMarks_values = sorted(minMarks.values())  # Sort the values
    sorted_minMarks = {}

    for i in minMarks_values:
        for k in minMarks.keys():
            if minMarks[k] == i:
                sorted_minMarks[k] = minMarks[k]
                break
    sorted_Keys = (list(sorted_minMarks.keys()))
    uname = sp.MySchoolUser.objects.select_related('auth_user').values('auth_user__username')
    actual_user = []
    for i in sorted_Keys:
        actual_user.append(list(uname.values_list('auth_user__username', flat=True).filter(myschool_user_id=i)))
    sorted_user = list(itertools.chain.from_iterable(actual_user))[:10]
    sorted_values = (list(sorted_minMarks.values()))[:10]
    unit_Marks = Overall_class_perf("Unit Test", request, std, sec)
    mid_sem = Overall_class_perf("Mid Unit Test", request, std, sec)
    assignments = Overall_class_perf("Assignment", request, std, sec)
    context = {
               't': tp, 'p': pp, 'l': lp,
               'user': sorted_user,
               'values': sorted_values,
               'Unit_Marks': unit_Marks,
               'Mid_Marks': mid_sem,
               'Assignment': assignments,
               }
    return context
# endregion
# region Brijesh Sukhadiya,Nishil Shah
def add_assignment(request):
    return render(request, 'MySchoolHome/add_assignment.html')
# endregion