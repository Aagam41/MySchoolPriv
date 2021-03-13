import json
import random

from django.apps import apps
from django.conf import settings
from django.contrib.auth.decorators import login_required, permission_required
from django.db.models.functions import Concat
from django.db.models import CharField, Value as V
from django.shortcuts import render, redirect
from django.http.response import HttpResponse
from django.contrib.auth.models import User, Group
from django.contrib.auth.forms import UserCreationForm

from MySchool.settings import IS_DEVELOPMENT
from MySchoolHome import forms
from django.core import serializers
from django.db.models import Sum, Max, Min, Q, Avg

from MySchoolHome import models as msh
from StudentPerformance import models as sp
from StudentPerformancePrediction import models as spp

from StudentPerformancePrediction.AagamMachineLearningModels import KNNmdl
from StudentPerformancePrediction.AagamMachineLearningModels import LinearRegression

from aagam_packages.django.view_extensions import generic
from aagam_packages.utils import utils
from aagam_packages.terminal_yoda.terminal_yoda import *
from aagam_packages.terminal_yoda import terminal_utils
from aagam_packages.logger.log import log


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
        return redirect("admin/")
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
    context = {'page_context': {'title': "MySchool Student Dashboard", 'titleTag': 'MySchool'},
               'navbar': student_navbar(request)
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

    graph = get_teacher_assessment_performer_level_count_graph(
        request,
        request.GET.get('tblsubject', navbar['user_subject'].first().subject),
        map_id,
        True
    )

    context = {'page_context': {'title': "MySchool Educator Dashboard",
                                'titleTag': 'MySchool'},
               'navbar': educator_navbar(request),
               'graph': graph,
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

    subjects = sp.TblSubject.objects.filter(standard=request.GET.get('standard', navbar['standard'].first().standard))

    scatter_rau = None
    total_rau = None

    if not IS_DEVELOPMENT or request.GET.get('standard', navbar['standard'].first().standard) in ['9', '10']:
        total_rau = get_dashboard_total_rau_count_graph(request, subjects, map_id)

    context = {'page_context': {'title': "MySchool Principal Dashboard",
                                'titleTag': 'MySchool'},
               'subject_educators': subject_educator,
               'learners': map_id,
               'navbar': navbar,
               'total_rau': total_rau,
               }
    return render(request, 'StudentPerformance/principal_panel_teacher_student_list.html', context)


# endregion


# region Dashboard Graph Functions
def get_dashboard_total_rau_count_graph(request, subject, learner):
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


def get_dashboard_scatter_rau_count_graph(request, subject, learner):
    total_marks_obtained = sp.MapStudentPaperPatternEntry.objects.filter(
        map_myschool_user_standard_section__in=learner,
        paper_pattern_entry__paper_entry__subject__in=subject,
    ).values('paper_pattern_entry__rau_type', 'paper_pattern_entry__paper_entry__subject') \
        .annotate(total_marks_obtained=Avg('marks_obtained'),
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


def load_database(request):
    # Map MySchoolUserPaperPatternEntry
    # auth_user1 = User.objects.filter(groups=1)
    # yoda_saberize_print(auth_user1, YodaSaberColor.WHITE, YodaSaberColor.PURPLE)
    #
    # for auth in auth_user1:
    #     stud = msh.MySchoolUser.objects.get(auth_user=auth)
    #     yoda_saberize_print(stud, YodaSaberColor.WHITE, YodaSaberColor.PURPLE)
    #
    #     stud_stan = sp.MapMySchoolUserStandardSection.objects.filter(myschool_user=stud, status=True)
    #     yoda_saberize_print(stud_stan, YodaSaberColor.WHITE, YodaSaberColor.PURPLE)
    #
    #     for ss in stud_stan:
    #         yoda_saberize_print(ss, YodaSaberColor.WHITE, YodaSaberColor.PURPLE)
    #
    #         for sub in sp.TblSubject.objects.filter(standard=ss.standard):
    #             yoda_saberize_print(sub, YodaSaberColor.WHITE, YodaSaberColor.PURPLE)
    #
    #             paper = sp.PaperEntry.objects.filter(subject=sub)
    #             yoda_saberize_print(paper, YodaSaberColor.WHITE, YodaSaberColor.PURPLE)
    #
    #             for entry in paper:
    #                 yoda_saberize_print(entry, YodaSaberColor.WHITE, YodaSaberColor.PURPLE)
    #
    #                 question = sp.PaperPatternEntry.objects.filter(paper_entry=entry)
    #                 yoda_saberize_print(question, YodaSaberColor.WHITE, YodaSaberColor.PURPLE)
    #
    #                 for q in question:
    #                     yoda_saberize_print(q, YodaSaberColor.WHITE, YodaSaberColor.PURPLE)
    #
    #                     marks = random.randint(0, q.total_marks)
    #                     yoda_saberize_print(marks, YodaSaberColor.WHITE, YodaSaberColor.PURPLE)
    #
    #                     mapsppe = sp.MapStudentPaperPatternEntry.objects.create(marks_obtained=marks,
    #                                                                             paper_pattern_entry=q,
    #                                                                             map_myschool_user_standard_section=ss)
    #                     yoda_saberize_print(mapsppe, YodaSaberColor.WHITE, YodaSaberColor.DARKGREEN)
    #
    #                     mapsppe.save()

    # # Auth.User
    # p = User.objects.create_superuser(username='Aagam41', password='MySchool@123', first_name='Aagam',
    #                                   last_name='Sheth', email='aagam.h.sheth@icloud.com')
    # p.save()
    # p = User.objects.create_superuser(username='Bhavesh03', password='MySchool@123', first_name='Bhavesh',
    #                                   last_name='Bhavnani', email='test@gmail.com')
    # p.save()
    # p = User.objects.create_superuser(username='Nishil53', password='MySchool@123', first_name='Aagam',
    #                                   last_name='Shah', email='test1@gmail.com')
    # p.save()
    # p = User.objects.create_superuser(username='Brijesh05', password='MySchool@123', first_name='Aagam',
    #                                   last_name='Sukhadiya', email='test2@gmail.com')
    # p.save()
    # p = User.objects.create_superuser(username='Yash01', password='MySchool@123', first_name='Yash',
    #                                   last_name='Akbari', email='test3@gmail.com')
    # p.save()
    #
    # # Auth.Group
    # g1 = Group.objects.create(name='Learner')
    # g1.save()
    # g1 = Group.objects.create(name='Educator')
    # g1.save()
    #
    #
    # Auth.User
    # with open('D:\\Aagam Projects\\Python\\Django\\MySchool\\MySchoolSource\\JsonData\\Latest\\user.json') as f:
    #     user = json.load(f)
    # for p in user:
    #     p = User(username=p['username'], password=p['password'], first_name=p['first_name'], last_name=p['last_name'],
    #              email=p['email'])
    #     p.save()
    #     group1 = Group.objects.get(id=1)
    #     group1.user_set.add(p)
    #
    # with open('D:\\Aagam Projects\\Python\\Django\\MySchool\\MySchoolSource\\JsonData\\Latest\\user.json') as f:
    #     user = json.load(f)
    # for p in user:
    #     p = User(username=p['username']+'12we3', password=p['password'], first_name=p['first_name'], last_name=p['last_name'],
    #              email='12we3' + p['email'])
    #     p.save()
    #     group1 = Group.objects.get(id=1)
    #     group1.user_set.add(p)
    #
    # with open('D:\\Aagam Projects\\Python\\Django\\MySchool\\MySchoolSource\\JsonData\\Latest\\user.json') as f:
    #     user = json.load(f)
    # for p in user:
    #     p = User(username=p['username']+'12w113', password=p['password'], first_name=p['first_name'], last_name=p['last_name'],
    #              email='12we3'+p['email'])
    #     p.save()
    #     group1 = Group.objects.get(id=1)
    #     group1.user_set.add(p)
    #
    # with open('D:\\Aagam Projects\\Python\\Django\\MySchool\\MySchoolSource\\JsonData\\Latest\\user.json') as f:
    #     user = json.load(f)
    # for p in user:
    #     p = User(username=p['username']+'12weasc', password=p['password'], first_name=p['first_name'], last_name=p['last_name'],
    #              email='12we3'+p['email'])
    #     p.save()
    #     group1 = Group.objects.get(id=1)
    #     group1.user_set.add(p)
    #
    # with open('D:\\Aagam Projects\\Python\\Django\\MySchool\\MySchoolSource\\JsonData\\Latest\\user.json') as f:
    #     user = json.load(f)
    # for p in user:
    #     p = User(username=p['username']+'12wqwe3', password=p['password'], first_name=p['first_name'], last_name=p['last_name'],
    #              email='12wesds3' + p['email'])
    #     p.save()
    #     group1 = Group.objects.get(id=1)
    #     group1.user_set.add(p)
    #
    # with open('D:\\Aagam Projects\\Python\\Django\\MySchool\\MySchoolSource\\JsonData\\Latest\\user.json') as f:
    #     user = json.load(f)
    # for p in user:
    #     p = User(username=p['username']+'sbf12w113', password=p['password'], first_name=p['first_name'], last_name=p['last_name'],
    #              email='12swe3'+p['email'])
    #     p.save()
    #     group1 = Group.objects.get(id=1)
    #     group1.user_set.add(p)
    #
    # with open('D:\\Aagam Projects\\Python\\Django\\MySchool\\MySchoolSource\\JsonData\\Latest\\user.json') as f:
    #     user = json.load(f)
    # for p in user:
    #     p = User(username=p['username']+'b12weasc', password=p['password'], first_name=p['first_name'], last_name=p['last_name'],
    #              email='1ert2htwe3'+p['email'])
    #     p.save()
    #     group1 = Group.objects.get(id=1)
    #     group1.user_set.add(p)
    #
    #     # Auth.User for teacher
    # with open('D:\\Aagam Projects\\Python\\Django\\MySchool\\MySchoolSource\\JsonData\\Latest\\teacher.json') as f:
    #     user = json.load(f)
    # for p in user:
    #     p = User(username=p['username'], password=p['password'], first_name=p['first_name'],
    #              last_name=p['last_name'],
    #              email=p['email'])
    #     p.save()
    #     group1 = Group.objects.get(id=2)
    #     group1.user_set.add(p)
    #
    # # Standard
    # for i in range(1,13):
    #     s = sp.TblStandard.objects.create(standard=i)
    #     s.save()
    #
    # # TblSubject
    # with open('D:\\Aagam Projects\\Python\\Django\\MySchool\\MySchoolSource\\JsonData\\Latest\\subject.json') as f:
    #     user = json.load(f)
    # for p in user:
    #     p = sp.TblSubject(subject_name=p['subject_name'], standard=sp.TblStandard.objects.get(standard=p['standard']),
    #                       remembrance_credit=p['remembrance_credit'],
    #                       applied_knowledge_credit=p['applied_knowledge_credit'],
    #                       understanding_credit=p['understanding_credit'], subject_credit=p['subject_credit'])
    #     p.save()
    #
    #
    # # SubjectChapter
    # with open('D:\\Aagam Projects\\Python\\Django\\MySchool\\MySchoolSource\\JsonData\\Latest\\subjectchapter.json') as f:
    #     user = json.load(f)
    # for p in user:
    #     p = sp.SubjectChapter(subject=sp.TblSubject.objects.get(subject_name=p['subject']),
    #                           chapter_id=p['chapter_id'], chapter_name=p['chapter_name'],
    #                           remembrance_credit=p['remembrance_credit'],
    #                           applied_knowledge_credit=p['applied_knowledge_credit'],
    #                           understanding_credit=p['understanding_credit'], chapter_credit=p['chapter_credit'])
    #     p.save()
    #
    # # ChapterTopic
    # with open(
    #         'D:\\Aagam Projects\\Python\\Django\\MySchool\\MySchoolSource\\JsonData\\Latest\\chaptertopic2.json') as f:
    #     user = json.load(f)
    # for p in user:
    #     subject1 = sp.TblSubject.objects.get(subject_name=p['subject'])
    #     chapter1 = sp.SubjectChapter.objects.filter(subject=subject1).get(chapter_id=p['chapter'])
    #     p = sp.ChapterTopic(subject_chapter=chapter1,
    #                         topic_id=p['topic_id'], topic_name=p['topic_name'])
    #     p.save()
    #
    # # MySchoolUser  Educator
    # with open(
    #        'D:\\Aagam Projects\\Python\\Django\\MySchool\\MySchoolSource\\JsonData\\Latest\\teacher.json') as f:
    #     user = json.load(f)
    # for p in user:
    #     p = msh.MySchoolUser(auth_user=User.objects.get(username=p['username']))
    #     p.save()
    #
    # # StandardSection
    # for i in range(1, 13):  # for 1 to 12, default starts for 0 and ends before stop value
    #     for j in ['A', 'B']:
    #         p = sp.StandardSection(standard=sp.TblStandard.objects.get(standard=i), section=j)
    #         p.save()
    #     rand = random.randint(0, 1)
    #     if 1 == rand:
    #         p = sp.StandardSection(standard=sp.TblStandard.objects.get(standard=i), section="C")
    #         p.save()
    #         p = sp.StandardSection(standard=sp.TblStandard.objects.get(standard=i), section="D")
    #         p.save()
    #     else:
    #         p = sp.StandardSection(standard=sp.TblStandard.objects.get(standard=i), section="C")
    #         p.save()
    #
    #
    # # MySchoolUser
    # user = User.objects.all()
    #
    # for p in user:
    #     p = msh.MySchoolUser(auth_user=p)
    #     p.save()
    #
    # # MapMySchoolUserStandardSection
    # auth_user1 = User.objects.filter(groups=1)
    # for auth in auth_user1:
    #     stud = msh.MySchoolUser.objects.filter(auth_user=auth)
    #     stan = random.randint(1, 12)
    #     sec = random.choice(sp.StandardSection.objects.filter(standard=stan))
    #     stss = sp.MapMySchoolUserStandardSection(myschool_user=stud[0],
    #                                              standard_section=sec, status=True)
    #     stss.save()

    # Serialize tables
    # a = sp.PaperQuestion.objects.all()
    # serialized = serializers.serialize('json', a)
    # yoda_saberize_print(serialized, YodaSaberColor.BLACK, YodaSaberColor.CORNFLOWERBLUE)

    return HttpResponse("<h1>Done</h1>")
# endregion


# endregion Aagam Sheth
