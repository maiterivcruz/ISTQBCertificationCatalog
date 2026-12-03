from django.urls import path
from . import views
from .api import certification_list, submit_exam

urlpatterns = [
    path('', views.catalog, name='catalog'),
    path('exam/<str:cert_id>/<str:exam>/',
         views.question_list, name='question_list'),
    path('api/certifications/', certification_list, name='certification_list'),
    path('api/exam/<str:cert_id>/<str:exam>/submit/',
         submit_exam, name='submit_exam'),
    path('syllabus/<str:cert_id>/', views.syllabus, name='syllabus'),
    path('chapter/<str:cert_id>/<int:number>/',
         views.chapter, name='chapter'),
]
