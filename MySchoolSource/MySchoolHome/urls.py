from django.urls import path
from django.contrib.auth import views as auth_views
from django.http import request

from . import views

from aagam_packages.django.view_extensions import generic

app_name = 'MySchoolHome'

page_context = {'title': "MySchool Administration",
                'footerCreatedBy': '<a href="https://aagamsheth.com"/>Aagam Sheth.</a>'}

# region Aagam Sheth
urlpatterns = [
    path('sitemap/', views.sitemap, name='sitemap'),
]

urlpatterns += [
    path('login/', auth_views.LoginView.as_view(extra_context={'page_context': page_context, 'titleTag': 'Login'}),
         name='login'),
    path('logout/', auth_views.LogoutView.as_view(extra_context={'page_context': page_context, 'titleTag': 'Logout'}),
         name='logout'),
    path('change-password/', auth_views.PasswordChangeView.as_view(), name="change_password"),
    path('settings/', auth_views.LogoutView.as_view(extra_context={'page_context': page_context, 'titleTag': 'Logout'}),
         name='settings'),
    path('documentation/',
         auth_views.LogoutView.as_view(extra_context={'page_context': page_context, 'titleTag': 'Logout'}),
         name='documentation'),
]

urlpatterns += [
    path('list/<str:app_label>/<str:model_label>/',
         views.MshModelListView.as_view(extra_context={'page_context': {'titleTag': '1'}}),
         name='modelobject_list_view'),
    path('list/<str:app_label>/<str:model_label>/<str:template_label>/',
         views.MshModelListView.as_view(extra_context={'page_context': {'titleTag': '1'}}),
         name='modelobject_list_view'),

    path('detail/<str:app_label>/<str:model_label>/<int:pk>/',
         views.MshModelDetailView.as_view(extra_context={'page_context': {'titleTag': '1'}}),
         name='modelobject_detail_view'),
    path('detail/<str:app_label>/<str:model_label>/<int:pk>/<str:template_label>/',
         views.MshModelDetailView.as_view(extra_context={'page_context': {'titleTag': '1'}}),
         name='modelobject_detail_view'),

    path('create/<str:app_label>/<str:model_label>/',
         generic.ModelObjectCreateView.as_view(extra_context={'page_context': {'titleTag': '1'}}),
         name='modelobject_create_view'),
    path('create/<str:app_label>/<str:model_label>/<int:pk>/',
         generic.ModelObjectCreateView.as_view(extra_context={'page_context': {'titleTag': '1'}}),
         name='modelobject_create_view'),
    path('create/<str:app_label>/<str:model_label>/<str:template_label>/',
         generic.ModelObjectCreateView.as_view(), name='modelobject_create_view'),

    path('update/<str:app_label>/<str:model_label>/<int:pk>/',
         views.MshModelUpdateView.as_view(extra_context={'page_context': {'titleTag': '1'}}),
         name='modelobject_update_view'),
    path('update/<str:app_label>/<str:model_label>/<int:pk>/<str:template_label>/',
         views.MshModelUpdateView.as_view(extra_context={'page_context': {'titleTag': '1'}}),
         name='modelobject_update_view'),

    path('delete/<str:app_label>/<str:model_label>/<int:pk>/',
         generic.ModelObjectDeleteView.as_view(), name='modelobject_delete_view'),
    path('delete/<str:app_label>/<str:model_label>/<int:pk>/<str:template_label>/',
         generic.ModelObjectDeleteView.as_view(), name='modelobject_delete_view'),
    path('delete/<str:app_label>/<str:model_label>/<int:pk>/<str:template_label>/<str:success_label>/',
         generic.ModelObjectDeleteView.as_view(), name='modelobject_delete_view'),
]

urlpatterns += [
    path('', views.home, name='home'),
    path('student/', views.student_dashboard, name='student_dashboard'),
    path('educator/', views.educator_dashboard, name='educator_dashboard'),
    path('principal/', views.principal_dashboard, name='principal_dashboard'),
    path('staff/', views.staff_dashboard, name='staff_dashboard'),
    path('MySchool/Admin/', views.admin_redirect, name='admin_site'),
]
# endregion


# region Brijesh Sukhadiya,Nishil Shah
urlpatterns += [
    path('add_assignment/', views.add_assignment, name='add_assignment'),
]
# endregion
