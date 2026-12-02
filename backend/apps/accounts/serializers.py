from rest_framework import serializers

from .models import Address, User


class OTPRequestSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)


class OTPVerifySerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)
    code = serializers.CharField(max_length=10)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "phone", "name", "role", "language"]
        read_only_fields = ["id", "phone", "role"]


class AddressSerializer(serializers.ModelSerializer):
    full = serializers.CharField(source="one_line", read_only=True)

    class Meta:
        model = Address
        fields = ["id", "title", "city", "street", "house", "apartment", "entrance", "floor",
                  "landmark", "lat", "lng", "is_default", "full"]
