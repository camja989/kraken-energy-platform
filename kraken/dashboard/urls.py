from django.urls import path

from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.index, name='index'),
    path('submit-reading/', views.submit_reading, name='submit_reading'),
    path('bills/', views.bills, name='bills'),
    path('tariffs/', views.tariffs_view, name='tariffs'),
]
