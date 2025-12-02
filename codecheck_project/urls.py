from django.contrib import admin
from django.urls import path
from codecheck import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.index, name='index'),
    path('submit/', views.submit_code, name='submit'),
    path('history/', views.history, name='history'),
    path('submission/<int:pk>/', views.submission_detail, name='submission_detail'),
    path('delete/<int:pk>/', views.delete_submission, name='delete'),
    path('contact/', views.contact, name='contact'),
]