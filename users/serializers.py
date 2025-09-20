from rest_framework import serializers

from users.models import User


class UserSerializer(serializers.ModelSerializer):
    """
    Сериализатор профиля пользователя для чтения/обновления.
    """

    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name"]


class UserRegisterSerializer(serializers.ModelSerializer):
    """
    Сериализатор регистрации пользователя.
    """

    password = serializers.CharField(write_only=True, required=True, min_length=8)

    class Meta:
        model = User
        fields = ["email", "password", "first_name", "last_name"]

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User.objects.create_user(password=password, **validated_data)

        return user
