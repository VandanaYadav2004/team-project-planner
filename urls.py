from django.urls import path
from views import api, home

urlpatterns = [
    path("", home, name="home"),
    path("api/<str:method>/", api, name="planner-api"),
]
