from django.urls import path

from . import views

app_name = "users"
urlpatterns = [
    path("", views.account_list, name="list"),
    path("nueva/", views.account_create, name="create"),
    path("<int:pk>/", views.account_detail, name="detail"),
    path("<int:pk>/editar/", views.account_edit, name="edit"),
    path("<int:pk>/estado/", views.account_status, name="status"),
]
