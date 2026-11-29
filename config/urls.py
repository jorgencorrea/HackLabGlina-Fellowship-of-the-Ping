from django.urls import include, path

urlpatterns = [
    path("", include("cadastro.urls")),
]
