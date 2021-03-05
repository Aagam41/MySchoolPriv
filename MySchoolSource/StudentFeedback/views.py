from django.shortcuts import render, HttpResponseRedirect, HttpResponse
from StudentPerformance import models as sp
from MySchoolHome import views
from StudentFeedback import models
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






