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

from MySchoolHome import models as msh
from StudentPerformance import models as sp
from StudentPerformancePrediction import models as spp

from MySchoolHome import views as mshv

from StudentPerformancePrediction.MachineLearningModels import KNNmdl
from StudentPerformancePrediction.MachineLearningModels import LinearRegression

from aagam_packages.django.view_extensions import generic
from aagam_packages.utils import utils
from aagam_packages.terminal_yoda.terminal_yoda import *
from aagam_packages.terminal_yoda import terminal_utils


# Create your views here.

# Aagam Sheth

def performance_panel(request, **kwargs):
    if request.user.groups.filter(name='Learner').exists() and kwargs.get('performance_type')=="formative":
        navbar = mshv.student_navbar(request)
        user = "learner"

        context = {
            'performance_type': kwargs.get('performance_type'),
            'navbar': navbar,
            'user_group': user,
        }
        return render(request, 'StudentPerformance/formative.html', context)

    elif request.user.groups.filter(name='Learner').exists() and kwargs.get('performance_type')=="summative":
        navbar = mshv.student_navbar(request)
        user = "learner"

        context = {
            'performance_type': kwargs.get('performance_type'),
            'navbar': navbar,
            'user_group': user,
        }
        return render(request, 'StudentPerformance/summative.html', context)

    elif request.user.groups.filter(name='Educator').exists() and kwargs.get('performance_type')=="formative":
        educator_context = mshv.educator_navbar(request)
        standard = request.GET.get('standard', educator_context['standard'].first()['subject__standard'])
        section = request.GET.get('section', educator_context['section'].first()['section'])
        learner = sp.MapMySchoolUserStandardSection.objects\
            .filter(standard=standard, section=section, status=True)\
            .values_list("myschool_user__pk")
        learner_detail = msh.MySchoolUser.objects.filter(myschool_user_id__in=learner)

        passed = 0
        failed = 0
        rau = 0
        user = "educator"

        context = {
            'learners': learner_detail,
            'passed_students': passed,
            'failed_students': failed,
            'rau': rau,
            'performance_type': kwargs.get('performance_type'),
            'navbar': educator_context,
            'user_group': user,
        }
        return render(request, 'StudentPerformance/formative.html', context)

    elif request.user.groups.filter(name='Educator').exists() and kwargs.get('performance_type')=="summative":
        educator_context = mshv.educator_navbar(request)
        standard = request.GET.get('standard', educator_context['standard'].first()['subject__standard'])
        section = request.GET.get('section', educator_context['section'].first()['section'])
        learner = sp.MapMySchoolUserStandardSection.objects\
            .filter(standard=standard, section=section, status=True)\
            .values_list("myschool_user__pk")
        learner_detail = msh.MySchoolUser.objects.filter(myschool_user_id__in=learner)

        passed = 0
        failed = 0
        rau = 0
        user = "educator"

        context = {
            'learners': learner_detail,
            'passed_students': passed,
            'failed_students': failed,
            'rau': rau,
            'performance_type': kwargs.get('performance_type'),
            'navbar': educator_context,
            'user_group': user,
        }
        return render(request, 'StudentPerformance/summative.html', context)

    elif request.user.groups.filter(name='Principal').exists() and kwargs.get('performance_type')=="formative":
        navbar = mshv.principal_navbar()
        subject_educator = sp.MapMySchoolUserSubject.objects.filter(
            subject__standard=request.GET.get('standard', navbar['standard'].first().standard))
        map_id = sp.MapMySchoolUserStandardSection.objects \
            .filter(standard=request.GET.get('standard', navbar['standard'].first().standard),
                    section=request.GET.get('section', navbar['section'].first()['section']), status=True)

        passed = 0
        failed = 0
        rau = 0
        user = "principal"

        context = {'page_context': {'title': "MySchool Principal Dashboard",
                                    'titleTag': 'MySchool'},
                   'performance_type': kwargs.get('performance_type'),
                   'subject_educators': subject_educator,
                   'learners': map_id,
                   'passed_students': passed,
                   'failed_students': failed,
                   'rau': rau,
                   'navbar': navbar,
                   'user_group': user,
                   }
        return render(request, 'StudentPerformance/formative.html', context)

    elif request.user.groups.filter(name='Principal').exists() and kwargs.get('performance_type')=="summative":
        navbar = mshv.principal_navbar()
        subject_educator = sp.MapMySchoolUserSubject.objects.filter(
            subject__standard=request.GET.get('standard', navbar['standard'].first().standard))
        map_id = sp.MapMySchoolUserStandardSection.objects \
            .filter(standard=request.GET.get('standard', navbar['standard'].first().standard),
                    section=request.GET.get('section', navbar['section'].first()['section']), status=True)

        passed = 0
        failed = 0
        rau = 0
        user = "principal"

        context = {'page_context': {'title': "MySchool Principal Dashboard",
                                    'titleTag': 'MySchool'},
                   'performance_type': kwargs.get('performance_type'),
                   'subject_educators': subject_educator,
                   'learners': map_id,
                   'passed_students': passed,
                   'failed_students': failed,
                   'rau': rau,
                   'navbar': navbar,
                   'user_group': user,
                   }
        return render(request, 'StudentPerformance/summative.html', context)

def student_performance(request, **kwargs):
    if request.user.groups.filter(name='Educator').exists():
        educator_context = mshv.educator_navbar(request)
        standard = request.GET.get('standard', educator_context['standard'].first()['subject__standard'])
        section = request.GET.get('section', educator_context['section'].first()['section'])
        learner = sp.MapMySchoolUserStandardSection.objects\
            .filter(standard=standard, section=section, status=True)\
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




# Bhavesh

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

def graph_teacher_dashboard(user_id):
    sub = "Mathematics 9709"
    std = 9
    sec = 'C'
    data = sp.MapStudentPaperPatternEntry.objects.select_related('paper_pattern_entry').\
        filter(myschool_user=user_id,
               paper_pattern_entry__paper_entry__paper_type__paper_type__contains="Assignment")
    marks = data.filter(
        paper_pattern_entry__paper_question__chapter_topic__subject_chapter__subject__subject_name=sub)
    am = list(marks.values_list('marks_obtained', flat=True))
    actual_marks = sum(am)
    dic = {
        user_id: actual_marks,
    }
    return dic

def Overall_class_performance(paperType):
    sub = "Mathematics 9709"
    data = sp.MapStudentPaperPatternEntry.objects.select_related('paper_pattern_entry').\
        filter(paper_pattern_entry__paper_entry__paper_type__paper_type__contains=paperType)
    marks = data.filter(
        paper_pattern_entry__paper_question__chapter_topic__subject_chapter__subject__subject_name=sub)
    actual_marks = marks.aggregate(Avg('marks_obtained'))
    return actual_marks


def get_teacher_dashboard(request):
   std= 9
   sec = 'C'
   data = sp.MapStudentPaperPatternEntry.objects.select_related('myschool_user_id__auth_user')
   tp = data.filter(marks_obtained__gt=21).values('myschool_user_id__auth_user__username')
   pp = data.filter(marks_obtained__gt=15).values('myschool_user_id__auth_user__username')
   lp = data.filter(marks_obtained__lte=15).values('myschool_user_id__auth_user__username')
   userId=list(sp.MapStudentPaperPatternEntry.objects.values_list('myschool_user_id', flat=True).distinct())
   minMarks={}
   for i in userId:
        minMarks.update(graph_teacher_dashboard(i))
   minMarks_values = sorted(minMarks.values())  # Sort the values
   sorted_minMarks = {}

   for i in minMarks_values:
       for k in minMarks.keys():
           if minMarks[k] == i:
               sorted_minMarks[k] = minMarks[k]
               break
   sorted_Keys=(list(sorted_minMarks.keys()))
   uname= sp.MySchoolUser.objects.select_related('auth_user').values('auth_user__username')
   actual_user = []
   for i in sorted_Keys:
        actual_user.append(list(uname.values_list('auth_user__username', flat=True).filter(myschool_user_id=i)))
   sorted_user= list(itertools.chain.from_iterable(actual_user))[:10]
   sorted_values= (list(sorted_minMarks.values()))[:10]
   unit_Marks = Overall_class_performance("Unit Test")
   mid_sem = Overall_class_performance("Mid Sem")
   assignments = Overall_class_performance("Assignment")
   practical = Overall_class_performance("Practical")
   return render(request, 'teac_dashboard.html', {'t': tp, 'p': pp, 'l': lp,
                                                  'user': sorted_user,
                                                  'values': sorted_values,
                                                  'Unit_Marks': unit_Marks,
                                                  'Mid_Marks': mid_sem,
                                                  'Assignment': assignments,
                                                  'Practical': practical, })    
    
