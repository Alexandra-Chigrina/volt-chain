from rest_framework.routers import DefaultRouter

from network.apps import NetworkConfig
from network.views import NetworkNodeViewSet, ProductViewSet

app_name = NetworkConfig.name

router = DefaultRouter()
router.register(r"nodes", NetworkNodeViewSet, basename="nodes")
router.register(r"products", ProductViewSet, basename="products")

urlpatterns = []
urlpatterns += router.urls
