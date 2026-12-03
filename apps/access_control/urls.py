from django.urls import path

from . import views

app_name = "roles"
urlpatterns = [
    path("", views.role_list, name="list"),
    path("<int:pk>/cambiar/", views.role_change, name="change"),
]
