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

from MySchoolHome import models as msh
from StudentPerformance import models as sp
from StudentPerformancePrediction import models as spp

from StudentPerformancePrediction.MachineLearningModels import KNNmdl
from StudentPerformancePrediction.MachineLearningModels import LinearRegression

from aagam_packages.django.view_extensions import generic
from aagam_packages.utils import utils
from aagam_packages.terminal_yoda.terminal_yoda import *
from aagam_packages.terminal_yoda import terminal_utils
from aagam_packages.logger.log import log
import itertools
from django.db.models import Sum, Avg

# Create your views here.

# Aagam Sheth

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


@login_required()
def home(request):
    if Group.objects.get(name='Learner') in request.user.groups.all():
        return redirect("MySchoolHome:student_dashboard")
    elif Group.objects.get(name='Educator') in request.user.groups.all():
        return redirect("MySchoolHome:educator_dashboard")
    elif Group.objects.get(name='Principal') in request.user.groups.all():
        return redirect("MySchoolHome:principal_dashboard")
    else:
        return HttpResponse(status=403)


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


@login_required()
def student_dashboard(request):
    log.debug("Student Dashboard")
    context = {'page_context': {'title': "MySchool Student Dashboard", 'titleTag': 'MySchool'},
               'navbar': student_navbar(request)}
    return render(request, 'dashboard/student_dashboard.html', context)


@login_required()
def educator_dashboard(request):
    graph_data = get_educator_dashboard()
    context = {'page_context': {'title': "MySchool Educator Dashboard",
                                'titleTag': 'MySchool'},
               'navbar': educator_navbar(request),
               'graph_data': graph_data}
    return render(request, 'dashboard/educator_dashboard.html', context)


@login_required()
def principal_dashboard(request):
    navbar = principal_navbar()

    subject_educator = sp.MapMySchoolUserSubject.objects.filter(
        subject__standard=request.GET.get('standard', navbar['standard'].first().standard))

    map_id = sp.MapMySchoolUserStandardSection.objects \
        .filter(standard=request.GET.get('standard', navbar['standard'].first().standard),
                section=request.GET.get('section', navbar['section'].first()['section']), status=True)

    context = {'page_context': {'title': "MySchool Principal Dashboard",
                                'titleTag': 'MySchool'},
               'subject_educators': subject_educator,
               'learners': map_id,
               'navbar': navbar}
    return render(request, 'dashboard/principal_dashboard.html', context)


def sitemap(request):
    python_lines = str(utils.count_lines("*.py"))
    html_lines = str(utils.count_lines("*.html"))
    text_lines = str(utils.count_lines("*.txt"))
    json_lines = str(utils.count_lines("*.json"))
    context = {'py': python_lines, 'html': html_lines, 'txt': text_lines, 'json': json_lines}
    return render(request, "MySchool_site_nav.html", context)


# Bhavesh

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