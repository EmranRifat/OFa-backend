from django.urls import path
from . import views

app_name = 'api_logs'

urlpatterns = [
    path('archive-logs/', views.archive_api_logs, name='archive_logs'),
    # path('archive-status/', views.archive_status, name='archive_status'),
]