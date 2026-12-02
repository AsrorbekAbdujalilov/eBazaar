from django.urls import path

from . import views

urlpatterns = [
    path("delivery/slots/", views.SlotsView.as_view()),
    path("delivery/info/", views.DeliveryInfoView.as_view()),
]
