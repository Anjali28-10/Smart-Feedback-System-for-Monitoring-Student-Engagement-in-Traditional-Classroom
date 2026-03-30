from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('', views.reports_list, name='list'),
    path('<int:report_id>/', views.view_report, name='view'),
    path('<int:report_id>/download/pdf/', views.download_pdf, name='download_pdf'),
    path('<int:report_id>/download/excel/', views.download_excel, name='download_excel'),
    path('generate/<int:session_id>/', views.generate_report, name='generate'),
]
