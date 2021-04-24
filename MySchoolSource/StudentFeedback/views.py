from datetime import datetime, date
from pprint import pprint

from django.shortcuts import render, HttpResponseRedirect, HttpResponse
from django.views.decorators.csrf import csrf_exempt

from StudentPerformance import models as sp
from MySchoolHome import views, models
from StudentFeedback.models import *
from StudentPerformancePrediction import models as spp
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.db.models import Avg, CharField
from django.db.models.functions import Concat
from django.db.models import F, Value, CharField
from django.shortcuts import render
from MySchoolHome import views as mshv
from MySchoolHome import models as msh
from django.db.models import Sum, Max, Min, Q, Avg, F
from StudentFeedback.forms import FormFeedback
from django.forms import inlineformset_factory, modelformset_factory
from django.shortcuts import render, HttpResponseRedirect, HttpResponse, redirect
from django.http import JsonResponse
from django.db.models import Avg, CharField
from StudentPerformance import models as sp
from MySchoolHome import views, models

# Create your views here.
from aagam_packages.terminal_yoda.terminal_yoda import YodaSaberColor, yoda_saberize_print


# region Aagam Sheth


def aagam_select_feedback(request):
    stud_nav = views.student_navbar(request)
    feedback_forms = None
    if str(request.GET.get('standard', str(stud_nav['standard_section_current']['standard']))) == str(stud_nav['standard_section_current']['standard']):
        subject = TblSubject.objects.filter(standard=request.GET.get('standard',
                                                                     stud_nav['standard_section_current']['standard']))
        stud_educators_list = MapMySchoolUserSubject.objects.filter(subject__in=subject)
        today = str(date.today())
        total_feedback_forms = FeedbackForm.objects.filter(subject_teacher__in=stud_educators_list,
                                                           feedback_form_status=True, feedback_form_date__lte=today)
        yoda_saberize_print(total_feedback_forms, YodaSaberColor.RED)
        feedback_done = list(
            Feedback.objects.filter(feedback_form_question__feedback_form__in=total_feedback_forms.all()).values_list(
                'feedback_form_question__feedback_form', flat=True))
        feedback_forms = total_feedback_forms.exclude(pk__in=feedback_done)
        yoda_saberize_print(feedback_done, YodaSaberColor.RED)
        yoda_saberize_print(feedback_forms, YodaSaberColor.RED)
    context = {
        'navbar': stud_nav,
        'feedback_forms': feedback_forms
    }
    return render(request, 'StudentFeedback/select_feedback.html', context)


def aagam_feedback(request, pk):
    model_formset = inlineformset_factory(MapMySchoolUserStandardSection,
                                          Feedback,
                                          fields=['feedback_form_question',
                                                  'feedback_rating',
                                                  'feedback_comments'],
                                          form=FormFeedback, can_delete=False)
    stud_nav = views.student_navbar(request)
    stud = MapMySchoolUserStandardSection.objects.get(standard=
                                                      request.GET.get('standard',
                                                                      stud_nav['standard_section_current']['standard']),
                                                      myschool_user__auth_user=request.user,
                                                      status=True)
    feedback_form = FeedbackForm.objects.get(pk=pk)
    feedback_questions = FeedbackFormQuestion.objects.filter(feedback_form=feedback_form)
    pprint(feedback_questions.values())
    question_list = list(feedback_questions.annotate(feedback_form_question=F('feedback_form_question_id')).values(
        'feedback_form_question'))
    formset = model_formset(queryset=Feedback.objects.none(),
                            instance=stud,
                            initial=question_list)
    if request.method == "POST":
        formset = model_formset(request.POST, instance=stud)
        if formset.is_valid():
            formset.save()
            return redirect("/")

    context = {
        'formset': formset,
        'feedback_form': feedback_form,
        'navbar': stud_nav
    }

    return render(request, 'StudentFeedback/aagam_feedback.html', context)


# endregion

# region Yash Akbari
def feedback_panel(request):
    if request.user.groups.filter(name='Learner').exists():
        navbar = mshv.student_navbar(request)
        user = "learner"
        feedback_student = Student_Feedback(request)
        context = {
            'navbar': navbar,
            'user_group': user,
            'feed': feedback_student,
        }
        return render(request, 'StudentFeedback/feedback.html', context)
    elif request.user.groups.filter(name='Educator').exists():
        educator_context = mshv.educator_navbar(request)
        user = "educator"
        feedback_tech = teacher_alternate(request)
        context = {
            'navbar': educator_context,
            'user_group': user,
            'feed_tech': feedback_tech
        }
        return render(request, 'StudentFeedback/feedback.html', context)
    elif request.user.groups.filter(name='Principal').exists():
        navbar = mshv.principal_navbar(request)
        user = "principal"
        feedback_tech = teacher_alternate(request)
        context = {
            'navbar': navbar,
            'user_group': user,
            'feed_tech': feedback_tech
        }
        return render(request, 'StudentFeedback/feedback.html', context)


def add(request):
    if request.method == 'POST':
        if request.POST.get('feedback_comments') and request.POST.get('question_id') and request.POST.get('rating0'):
            rate = request.POST.get('rating0')
            com = request.POST.get('feedback_comments')
            que_id = request.POST.get('question_id')
            user_id = request.POST.get('id')
            add_feed = Feedback.objects.create(map_myschool_user_standard_section_id=user_id,
                                               feedback_rating=rate, feedback_comments=com,
                                               feedback_form_question_id=que_id)
            add_feed.save()

            # post = Feedback()
            # post.feedback_rating = request.POST.get('rating0')
            # post.feedback_form_question_id = request.POST.get('question_id')
            # post.feedback_comments = request.POST.get('feedback_comments')
            # post.map_myschool_user_standard_section__myschool_user_id = request.POST.get('id')
            # post.myschool_user.add(*[request.user])
            # user_id = msh.MySchoolUser.objects.get(auth_user=request.user)
            # post.map_myschool_user_standard_section.myschool_user_id = request.user
            # post.save()

    # if request.method == "POST":
    #     rate = request.POST['rating0']
    #     com = request.POST['feedback_comments']
    #     que_id = request.POST['question_id']
    #     print(com)
    #     # hjdcjhsv= question ???
    #     # url: '{% url '' %}',
    #
    #     # < !-- url: '{% url 'student / feedback / home / ' %}', -->
    #
    #     add_feed = Feedback.yash_objects.retrive_feedback_forms(rate=rate, com=com,
    #                                                             user_id=user_id,
    #                                                             que_id=que_id)
    #     print("yes")
    return HttpResponse("Your Feedback saved...  :-) ")


def add_feedback(request):
    student_navbar = mshv.student_navbar(request)
    user_id = msh.MySchoolUser.objects.get(auth_user=request.user)
    subject_nav = request.GET.get('tblsubject', student_navbar['subject'].first())
    if request.user.groups.filter(name='Learner').exists():
        ab = FeedbackFormQuestion.objects.select_related('feedback_form').select_related('feedback_question') \
            .filter(feedback_form__subject_teacher__subject__subject_name=subject_nav)
        subjects = [i['feedback_form__subject_teacher__subject__subject_name'] for i in
                    ab.values('feedback_form__subject_teacher__subject__subject_name')]

        subject_name = list(
            ab.values_list('feedback_form__subject_teacher__subject__subject_name', flat=True).distinct())
        teacher_name = list(ab.filter(feedback_form__subject_teacher__myschool_user__auth_user__is_staff=True) \
                            .annotate(
            full_teacher_name=Concat(F('feedback_form__subject_teacher__myschool_user__auth_user__first_name'),
                                     Value(' '),
                                     F('feedback_form__subject_teacher__myschool_user__auth_user__last_name'))) \
                            .values_list('full_teacher_name', flat=True))
        form_question = ab.values_list('feedback_question__question_text', flat=True)
        question_credit = ab.values_list('feedback_question__feedback_question_credit', flat=True)
        question_group = ab.values_list('feedback_question__question_group__question_group', flat=True)
        question_description = ab.values_list('feedback_question__question_group__description', flat=True)
        subjects_list = list()
        questions = dict()
        questions_id = dict()
        sub = dict()

        for i in subject_name:
            subjects_list.append(i)
            sub[i] = ab.filter(
                feedback_form__subject_teacher__subject__subject_name=i) \
                .values('feedback_form__subject_teacher__subject__subject_name') \
                .annotate(
                teach_name=Concat(F('feedback_form__subject_teacher__myschool_user__auth_user__first_name'),
                                  Value(' '),
                                  F('feedback_form__subject_teacher__myschool_user__auth_user__last_name')),
                feed_que=F('feedback_question__question_text'),
                feed_que_id=F('feedback_form_question_id'),
                que_crd=F('feedback_question__feedback_question_credit'),
                que_grp=F('feedback_question__question_group__question_group'),
                que_des=F('feedback_question__question_group__description'))

            for k in sub[i]:
                if k['feedback_form__subject_teacher__subject__subject_name'] in questions_id:
                    questions_id[k['feedback_form__subject_teacher__subject__subject_name']].append(
                        k['feed_que_id'])
                else:
                    questions_id[k['feedback_form__subject_teacher__subject__subject_name']] = [k['feed_que_id']]

            for j in sub[i]:
                if j['feedback_form__subject_teacher__subject__subject_name'] in questions:
                    questions[j['feedback_form__subject_teacher__subject__subject_name']].append(
                        j['feed_que'])
                else:
                    questions[j['feedback_form__subject_teacher__subject__subject_name']] = [j['feed_que']]

            # < !--                                { %
            # for value in value_list %}-->
            # for k in sub[i]:
            #     if request.method == "POST":
            #         rate = request.POST.get('feedback_rating')
            #         com = request.POST.get('feedback_comments')
            #         try:
            #             add_feed = Feedback.objects.create(map_myschool_user_standard_section__myschool_user=user_id, feedback_rating=rate, feedback_comments=com)
            #             add_feed.save()
            #             # print.success(request, "  Feedback Sent..... :-)  ")
            #             print("yes")
            #             return render(request, 'StudentFeedback/add_feedback.html')
            #         except:
            #             print("no")
            #         # r_c = Feedback.yash_objects.retrive_feedback_forms(rate=rate, com=com, user_id=user_id)
            #         # r_c.save()

            # for k in sub[i]:
            #     if request.method == "POST":
            #         rate = request.POST['rate']
            #         com = request.POST['com']
            #         r_c = Feedback.yash_objects.retrive_feedback_forms(rate=rate, com=com, user_id=user_id)

        questions_list = list(get_all_values(questions))
        questions_id_list = list(get_all_values(questions_id))

        # questions_list = list()
        list_of_dict_values = questions.values()
        for i, j in questions.items():
            questions_list = j
        # questions_id_list = list()
        for i, j in questions_id.items():
            questions_id_list = j

        res = {questions_id_list[i]: questions_list[i] for i in range(len(questions_id_list))}

        context = {
            'form_question': form_question,
            'question_group': question_group,
            'question_credit': question_credit,
            'question_description': question_description,
            'subject': subject_name,
            'sub': sub,
            'all': questions,
            'all_id': questions_id,
            'mix': res,
        }
        return render(request, 'StudentFeedback/add_feedback.html', context)


def get_all_values(d):
    if isinstance(d, dict):
        for v in d.values():
            yield from get_all_values(v)
    elif isinstance(d, list):
        for v in d:
            yield from get_all_values(v)
    else:
        yield d


def form_list(request):
    if request.method == "POST":
        data = FeedbackFormQuestion.yash_objects.retrive_feedback_forms()
        rate = request.POST['rate']
        com = request.POST['com']
        # try:
        user_id = mshv.MySchoolUser.objects.get(auth_user=request.user)
        r_c = Feedback.yash_objects.retrive_feedback_forms(rate=rate, com=com, user_id=user_id)
        sub = data.values('feedback_form__subject_teacher__subject__subject_name')
        yoda_saberize_print(sub, YodaSaberColor.RED)
        # except:
        # print('Some Error occured')
        context = {
            'username': data.feedback_form.subject_teacher.myschool_user.auth_user.username,
            'subject': data.feedback_form.subject_teacher.subject.subject_name,
            'status': data.feedback_form.feedback_form_status,
            'question': data.feedback_question.question_text,
            'data': data,
            'r_c': r_c,
        }
        return context  # render(request, 'SPAPAS_template/StudentFeedback/feedback.html', context, data, r_c)
    else:
        pass

def teacher_feedback(request):
    user_id = msh.MySchoolUser.objects.get(auth_user=request.user)
    myschool_user = MySchoolUser.objects.get(auth_user=User.objects.get(id=user_id))
    map = MapMySchoolUserSubject.objects.filter(myschool_user=myschool_user)
    # ma = FeedbackForm.objects.filter(subject_teacher=map)
    # m = FeedbackFormQuestion.objects.filter(feedback_form=ma)
    # mm = FeedbackQuestion.objects.filter(question_text=m)
    # mmm = FeedbackQuestionGroup.objects.filter(question_group=mm)
    rate = {}
    com = {}
    for t in map:
        t_data = Feedback.yash_objects.map_teacher_subject(t.subject.subject_name)
        com[t.subject.subject_name] = []
        for x in t_data:
            com[t.subject.subject_name].append(x[0].feedback_comments)
    return render(request, '', {'rate': rate, 'com': com})


def feed(request):
    context = {}
    subject = request.POST.get('subject', None)
    context['subject'] = subject
    return render(request, 'add_feedback.html', context)


def Student_Feedback(request):
    student_navbar = mshv.student_navbar(request)
    user_id = msh.MySchoolUser.objects.get(auth_user=request.user)
    standard = request.GET.get('standard', student_navbar['standard_section_current']['standard'])
    subject_nav = request.GET.get('tblsubject', student_navbar['subject'].first())
    if request.user.groups.filter(name='Learner').exists():
        # a = Feedback.objects.select_related('feedback_form_question').\
        #     filter(map_myschool_user_standard_section__myschool_user=user_id,
        #            map_myschool_user_standard_section__standard__standard=standard,
        #            feedback_form_question__feedback_form__subject_teacher__subject__subject_name=subject_nav)
        # feedback_form_question__feedback_form__feedback_form_status = True
        ab = FeedbackFormQuestion.objects.select_related('feedback_form').select_related('feedback_question') \
            .filter(feedback_form__subject_teacher__subject__subject_name=subject_nav)
        subjects = [i['feedback_form__subject_teacher__subject__subject_name'] for i in
                    ab.values('feedback_form__subject_teacher__subject__subject_name')]
        subject_name = ab.values_list('feedback_form__subject_teacher__subject__subject_name', flat=True)
        teacher_name = list(ab.filter(feedback_form__subject_teacher__myschool_user__auth_user__is_staff=True) \
                            .annotate(
            full=Concat(F('feedback_form__subject_teacher__myschool_user__auth_user__first_name'), Value(' '),
                        F('feedback_form__subject_teacher__myschool_user__auth_user__last_name'))) \
                            .values_list('full', flat=True))

        res = {subjects[i]: teacher_name[i] for i in range(len(subjects))}
        c = dict(zip(subjects, teacher_name))
        # sub_tech = {}
        # s_t = {}
        # t =[]
        # r = {}
        # for i in subject_name:
        #     r[i] = teacher_name[0]
        #     for j in teacher_name:
        #         r[j] = subject_name[0]
        # r[i] = ab.filter(feedback_form__subject_teacher__subject__subject_name=i
        #                  ,feedback_form__subject_teacher__myschool_user__auth_user__is_staff=True).\
        #        values_list('feedback_form__subject_teacher__myschool_user__auth_user__first_name',
        #        'feedback_form__subject_teacher__myschool_user__auth_user__last_name')

        # for key, values in r:
        #     print(key, values)
        # for i in subjects:
        #     sub_tech[i] = ab.filter(
        #         feedback_form__subject_teacher__subject__subject_name=i) \
        #         .values('feedback_form__subject_teacher__subject__subject_name')
        #     for j in sub_tech[i]:
        #         if j['feedback_form__subject_teacher__subject__subject_name'] in s_t:
        #             s_t[j['feedback_form__subject_teacher__subject__subject_name']].append(teacher_name)
        #         else:
        #             s_t[j['feedback_form__subject_teacher__subject__subject_name']] = [teacher_name]

        # < !--{ % for i in feed.r %}-->
        # < !--{{i | safe}} -->
        # < !--{{feed.r | safe}} -->
        # < !--{ % endfor %}-->
        # t.append(
        #     sub_tech[j].filter(feedback_form__subject_teacher__myschool_user__auth_user__is_staff=True). \
        #     values('feedback_form__subject_teacher__myschool_user__auth_user__first_name',
        #     'feedback_form__subject_teacher__myschool_user__auth_user__last_name'))

        context = {
            'subject': subject_name,
            'subject_nav': subject_nav,
            'teacher_name': teacher_name,

            'subjects': subjects,
            'res': res,
            # 'r': r,
            # 's_t': s_t,
            # 't': t,
        }
        return context


def teacher_alternate(request):
    if request.user.groups.filter(name='educator').exists():
        educator_navbar = mshv.educator_navbar(request)
        user_id = msh.MySchoolUser.objects.get(auth_user=request.user)
        standard = request.GET.get('standard', educator_navbar['standard'].first()['subject__standard'])
        section = request.GET.get('section', educator_navbar['section'].first()['section'])
        # subject = request.GET.get('tblsubject', educator_navbar['subject'].first())
        a = Feedback.objects.select_related('feedback_form_question') \
            .filter(feedback_form_question__feedback_form__subject_teacher__myschool_user=user_id,
                    map_myschool_user_standard_section__standard__standard=standard)

        get_subjects = Feedback.objects.filter(map_myschool_user_standard_section__standard__standard=standard).values(
            'feedback_form_question__feedback_form__subject_teacher__subject__subject_name').distinct()

        # rating = []
        # com = []
        # for i in range(a):
        #     rating += int(i[0].feedback_rating)
        #     com.append(i[0].feedback_comments)

        question_groups = [i['feedback_form_question__feedback_question__question_group__question_group'] for i in
                           a.values('feedback_form_question__feedback_question__question_group__question_group').distinct()]

        comments = [i['feedback_comments'] for i in a.values('feedback_comments').distinct()]

        g_r_t = {}
        final_rating = {}
        types = []

        for i in question_groups:
            g_r_t[i] = a.filter(feedback_form_question__feedback_question__question_group__question_group=i) \
                .values('feedback_form_question__feedback_question__question_group__question_group') \
                .annotate(rating=Sum('feedback_rating'),
                          total=Sum('feedback_form_question__feedback_question__feedback_question_credit'))
            types.append(i)
            for j in g_r_t[i]:
                rating_in_percentage = round(float((j['rating'] / j['total']) * 100))
                if j['feedback_form_question__feedback_question__question_group__question_group'] in final_rating:
                    final_rating[j['feedback_form_question__feedback_question__question_group__question_group']].append(
                        rating_in_percentage)
                else:
                    final_rating[j['feedback_form_question__feedback_question__question_group__question_group']] = [
                        rating_in_percentage]
        context = {
            'types': types,
            'final_rating': final_rating,
            'comments': comments,
        }
        return context
        # [{% for i in feed_tech.types %}{{i|safe}},{% endfor %}]
        # {% for rate in feed_tech.final_rating %}
        # {{feed_tech.final_rating | get_dic_item: rate | safe}}
        # { % endfor %}

        # {% for i in feed_tech.comments %}
        # {{i}}
        # { % endfor %}
    elif request.user.groups.filter(name='principal').exists():
        principal_navbar = mshv.principal_navbar(request)
        standard = request.GET.get('standard', principal_navbar['standard'].first().standard)
        section = request.GET.get('section', principal_navbar['section'].first()['section'])
        a = Feedback.objects.select_related('feedback_form_question') \
            .filter(map_myschool_user_standard_section__standard__standard=standard)

        get_subjects = Feedback.objects.filter(map_myschool_user_standard_section__standard__standard=standard).values(
            'feedback_form_question__feedback_form__subject_teacher__subject__subject_name').distinct()

        # rating = []
        # com = []
        # for i in range(a):
        #     rating += int(i[0].feedback_rating)
        #     com.append(i[0].feedback_comments)

        question_groups = [i['feedback_form_question__feedback_question__question_group__question_group'] for i in
                           a.values(
                               'feedback_form_question__feedback_question__question_group__question_group').distinct()]

        comments = [i['feedback_comments'] for i in a.values('feedback_comments').distinct()]

        g_r_t = {}
        final_rating = {}
        types = []

        for i in question_groups:
            g_r_t[i] = a.filter(feedback_form_question__feedback_question__question_group__question_group=i) \
                .values('feedback_form_question__feedback_question__question_group__question_group') \
                .annotate(rating=Sum('feedback_rating'),
                          total=Sum('feedback_form_question__feedback_question__feedback_question_credit'))
            types.append(i)
            for j in g_r_t[i]:
                rating_in_percentage = round(float((j['rating'] / j['total']) * 100))
                if j['feedback_form_question__feedback_question__question_group__question_group'] in final_rating:
                    final_rating[j['feedback_form_question__feedback_question__question_group__question_group']].append(
                        rating_in_percentage)
                else:
                    final_rating[j['feedback_form_question__feedback_question__question_group__question_group']] = [
                        rating_in_percentage]
        context = {
            'types': types,
            'final_rating': final_rating,
            'comments': comments,
        }
        return context


def feedback_principal(request):
    principal_navbar = mshv.principal_navbar(request)
    standard = request.GET.get('standard', principal_navbar['standard'].first().standard)
    section = request.GET.get('section', principal_navbar['section'].first()['section'])
    a = Feedback.objects.select_related('feedback_form_question') \
        .filter(map_myschool_user_standard_section__standard__standard=standard)

    get_subjects = Feedback.objects.filter(map_myschool_user_standard_section__standard__standard=standard).values(
        'feedback_form_question__feedback_form__subject_teacher__subject__subject_name').distinct()

    # rating = []
    # com = []
    # for i in range(a):
    #     rating += int(i[0].feedback_rating)
    #     com.append(i[0].feedback_comments)

    question_groups = [i['feedback_form_question__feedback_question__question_group__question_group'] for i in
                       a.values('feedback_form_question__feedback_question__question_group__question_group').distinct()]

    comments = [i['feedback_comments'] for i in a.values('feedback_comments').distinct()]

    g_r_t = {}
    final_rating = {}
    types = []

    for i in question_groups:
        g_r_t[i] = a.filter(feedback_form_question__feedback_question__question_group__question_group=i) \
            .values('feedback_form_question__feedback_question__question_group__question_group') \
            .annotate(rating=Sum('feedback_rating'),
                      total=Sum('feedback_form_question__feedback_question__feedback_question_credit'))
        types.append(i)
        for j in g_r_t[i]:
            rating_in_percentage = round(float((j['rating'] / j['total']) * 100))
            if j['feedback_form_question__feedback_question__question_group__question_group'] in final_rating:
                final_rating[j['feedback_form_question__feedback_question__question_group__question_group']].append(
                    rating_in_percentage)
            else:
                final_rating[j['feedback_form_question__feedback_question__question_group__question_group']] = [
                    rating_in_percentage]
    context = {
        'types': types,
        'final_rating': final_rating,
        'comments': comments,
    }
    return context
# endregion
