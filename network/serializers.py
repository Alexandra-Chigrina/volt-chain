from rest_framework import serializers

from .models import NetworkNode, Product


class ProductSerializer(serializers.ModelSerializer):
    """Сериализатор продукта для CRUD-операций."""

    class Meta:
        model = Product
        fields = ["id", "title", "model", "release_date", "owner"]


class NetworkNodeSerializer(serializers.ModelSerializer):
    """Сериализатор звена сети."""

    level = serializers.IntegerField(read_only=True)
    products = ProductSerializer(many=True, read_only=True)

    class Meta:
        model = NetworkNode
        fields = [
            "id",
            "type",
            "name",
            "email",
            "country",
            "city",
            "street",
            "house_number",
            "supplier",
            "debt_to_supplier",
            "created_at",
            "level",
            "products",
        ]
        read_only_fields = ("debt_to_supplier", "created_at", "level")

    def validate(self, attrs):
        """ "Валидируем иерархию: 3 уровня максимум, без циклов, цепочка заканчивается заводом."""

        candidate = self.instance or NetworkNode(**attrs)
        for key, value in attrs.items():
            setattr(candidate, key, value)

        candidate.full_clean()
        return attrs
