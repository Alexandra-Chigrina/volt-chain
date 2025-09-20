from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import ModelViewSet

from network.models import NetworkNode, Product
from network.serializers import NetworkNodeSerializer, ProductSerializer
from users.permissions import IsActiveStaff


class NetworkNodeViewSet(ModelViewSet):
    """
    CRUD для модели NetworkNode.
    Доступ: только активные сотрудники (IsAuthenticated & IsActiveStaff).
    Фильтрация: параметр "country".
    """

    queryset = NetworkNode.objects.all()
    serializer_class = NetworkNodeSerializer
    permission_classes = (IsAuthenticated, IsActiveStaff)
    filter_backends = (DjangoFilterBackend,)
    filterset_fields = ["country"]


class ProductViewSet(ModelViewSet):
    """
    CRUD для модели Product.
    Доступ: только активные сотрудники (IsAuthenticated & IsActiveStaff).
    """

    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = (IsAuthenticated, IsActiveStaff)
