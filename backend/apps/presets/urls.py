from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("presets", views.PresetViewSet, basename="preset")
urlpatterns = router.urls
