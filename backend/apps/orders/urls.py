from django.urls import path

from . import views as v

urlpatterns = [
    path("orders/", v.OrderListCreateView.as_view()),
    path("orders/<int:pk>/", v.OrderDetailView.as_view()),
    path("orders/<int:pk>/cancel/", v.OrderCancelView.as_view()),
    path("worker/collect/queue/", v.CollectQueueView.as_view()),
    path("worker/collect/mine/", v.CollectMineView.as_view()),
    path("worker/orders/<int:pk>/claim-collect/", v.ClaimCollectView.as_view()),
    path("worker/order-items/<int:pk>/", v.OrderItemView.as_view()),
    path("worker/orders/<int:pk>/ready/", v.ReadyView.as_view()),
    path("worker/deliver/queue/", v.DeliverQueueView.as_view()),
    path("worker/deliver/mine/", v.DeliverMineView.as_view()),
    path("worker/orders/<int:pk>/claim-deliver/", v.ClaimDeliverView.as_view()),
    path("worker/orders/<int:pk>/delivered/", v.DeliveredView.as_view()),
]
