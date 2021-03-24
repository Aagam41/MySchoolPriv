from django.shortcuts import render, HttpResponseRedirect, HttpResponse
from StudentPerformance import models as sp
from MySchoolHome import views
from StudentFeedback.models import *
from StudentPerformancePrediction import models as spp
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.db.models import Avg
from django.shortcuts import render
from MySchoolHome import views as mshv



# Create your views here.
def feedback_panel(request):
    if request.user.groups.filter(name='Learner').exists():
        navbar = mshv.student_navbar(request)
        user = "learner"
        context = {
            'navbar': navbar,
            'user_group': user,
        }
        return render(request, 'StudentFeedback/feedback.html', context)
    elif request.user.groups.filter(name='Educator').exists():
        educator_context = mshv.educator_navbar(request)
        user = "educator"
        context = {
            'navbar': educator_context,
            'user_group': user,
        }
        return render(request, 'StudentFeedback/feedback.html', context)
    elif request.user.groups.filter(name='Principal').exists():
        navbar = mshv.principal_navbar()
        user = "principal"
        context = {
            'navbar': navbar,
            'user_group': user,
        }
        return render(request, 'StudentFeedback/feedback.html', context)

def add_feedback(request):
    return render(request, 'StudentFeedback/add_feedback.html')


#All the functions have issue and context is also not passed
#Also add the html code at MySchoolSource\SPAPAS_templates\StudentFeedback\feedback.html and add feedback form at MySchoolSource\SPAPAS_templates\StudentFeedback\add_feedback.html
def form_list(request):
    if request.method == "POST":
        data = FeedbackFormQuestion.yash_objects.retrive_feedback_forms()
        rate = request.POST['rate']
        com = request.POST['com']
        try:
            user_id = '1'
            r_c = Feedback.yash_objects.retrive_feedback_forms(rate=rate, com=com, user_id=user_id)
        except:
            print('Some Error occured')
        context = {
            'username':data.feedback_form.subject_teacher.myschool_user.auth_user.username,
            'subject':data.feedback_form.subject_teacher.subject.subject_name,
            'status':data.feedback_form.feedback_form_status,
            'question':data.feedback_question.question_text,
        }
        return render(request, 'feedback.html', context, data, r_c)
    else:
        return render(request, 'feedback.html')
'''
{% for d in data %}
{% if d.feedback_form.feedback_form_status %}
<p> <b> {{ d.feedback_form.subject_teacher.myschool_user.auth_user.username }} </b> 
<i> {{ d.feedback_form.subject_teacher.subject.subject_name }} </i>
<u> {{ d.feedback_form.feedback_form_status }} </u> 
<b> {{d.feedback_question.question_text}} </b> 
</p>
{% endif %}
{% endfor %}
<p>
{{ subject.subject_name }}
{{ f[0].feedback_form_question.feedback_form.subject_teacher.subject.subject_name }}
{{ a = Feedback.yash_objects.map_teacher_subject("Mathematics 9709") }}
</p>
'''

'''
for x in t:
...     print(x.feedback_form_question.feedback_form.subject_teacher.subject.subject_name)
'''

def teacher_feedback(request):
    user_id = 27
    myschool_user = MySchoolUser.objects.get(auth_user=User.objects.get(id=user_id))
    map = MapMySchoolUserSubject.objects.filter(myschool_user=myschool_user)
    rate = {}
    com = {}
    for t in map:
        t_data = Feedback.yash_objects.map_teacher_subject(t.subject.subject_name)
        rate[t.subject.subject_name] = 0
        com[t.subject.subject_name] = []
        for x in t_data:
            rate[t.subject.subject_name] += int(x[0].feedback_rating)
            com[t.subject.subject_name].append(x[0].feedback_comments)
    return render(request, '', {'t_data': t_data, 'rate': rate, 'com': com})

def teacher_alternate(request):
    educator_navbar = mshv.educator_navbar(request)
    user_id = MySchoolUser.objects.get(request.user).values('myschool_user_id')
    standard = request.GET.get('standard', educator_navbar['standard'].first()['subject__standard'])
    section = request.GET.get('section', educator_navbar['section'].first()['section'])
    a = Feedback.objects.select_related('map_myschool_user_standard_section') \
        .filter(map_myschool_user_standard_section__myschool_user=user_id,
                map_myschool_user_standard_section__standard__standard=standard,
                map_myschool_user_standard_section__section=section)
    rating = []
    com = []
    for i in range(a):
        rating += int(i[0].feedback_rating)
        com.append(i[0].feedback_comments)
    return render(request, '', {'rating': rating, 'com': com})

def feedback_principal(request):
    f = Feedback.yash_objects.all()
    # f[0].feedback_form_question.feedback_form.subject_teacher.myschool_user.auth_user.username = Teacher name
    # for t in f:
    # ...     print(t.feedback_rating) = Feedback rating according to teacher
    return f

