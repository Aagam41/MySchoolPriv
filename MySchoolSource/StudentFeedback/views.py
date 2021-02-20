from django.shortcuts import render
from MySchoolHome import views as mshv

# Create your views here.
def feedback_panel(request):
    if request.user.groups.filter(name='Learner').exists():
        navbar = mshv.student_navbar(request)
        context = {
            'navbar': navbar,
        }
        return render(request, 'StudentFeedback/stu_feedback.html', context)
    elif request.user.groups.filter(name='Educator').exists():
        educator_context = mshv.educator_navbar(request)
        context = {
            'navbar': educator_context,
        }
        return render(request, 'StudentFeedback/teac_feedback.html', context)
    elif request.user.groups.filter(name='Principal').exists():
        navbar = mshv.principal_navbar()
        context = {
            'navbar': navbar,
        }
        return render(request, 'StudentFeedback/prin_feedback.html', context)

def add_feedback(request):
    return render(request, 'StudentFeedback/add_feedback.html')