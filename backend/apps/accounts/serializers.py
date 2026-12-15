from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Role, User, UserProfile


class UserProfileSerializer(serializers.ModelSerializer):
    preferred_city_name = serializers.CharField(
        source="preferred_city.name", read_only=True, default=None
    )

    class Meta:
        model = UserProfile
        fields = [
            "phone",
            "preferred_city",
            "preferred_city_name",
            "avatar_url",
            "loyalty_points",
            "date_of_birth",
            "updated_at",
        ]
        read_only_fields = ["loyalty_points", "updated_at"]


class UserSerializer(serializers.ModelSerializer):
    role = serializers.CharField(source="role.name", read_only=True)
    profile = UserProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "full_name",
            "role",
            "is_active",
            "date_joined",
            "profile",
        ]
        read_only_fields = ["id", "email", "role", "is_active", "date_joined"]


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    full_name = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, min_length=8)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)

    def validate_email(self, value):
        normalized = value.strip().lower()
        if User.objects.filter(email=normalized).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return normalized

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        phone = validated_data.pop("phone", "")
        customer_role, _ = Role.objects.get_or_create(name=Role.CUSTOMER)
        user = User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
            full_name=validated_data["full_name"].strip(),
            role=customer_role,
        )
        if phone:
            user.profile.phone = phone.strip()
            user.profile.save(update_fields=["phone"])
        return user


class MeUpdateSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150, required=False)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    preferred_city = serializers.IntegerField(required=False, allow_null=True)
    avatar_url = serializers.URLField(max_length=500, required=False, allow_blank=True)
    date_of_birth = serializers.DateField(required=False, allow_null=True)

    def validate_preferred_city(self, value):
        if value is None:
            return None
        from apps.theatres.models import City

        if not City.objects.filter(id=value, is_active=True).exists():
            raise serializers.ValidationError("Selected city is not active or does not exist.")
        return value

    def update(self, instance: User, validated_data):
        if "full_name" in validated_data:
            instance.full_name = validated_data["full_name"].strip()
            instance.save(update_fields=["full_name", "updated_at"])

        profile, _ = UserProfile.objects.get_or_create(user=instance)
        for field in ("phone", "avatar_url", "date_of_birth"):
            if field in validated_data:
                setattr(profile, field, validated_data[field])
        if "preferred_city" in validated_data:
            profile.preferred_city_id = validated_data["preferred_city"]
        profile.save()
        return instance


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_old_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate_new_password(self, value):
        validate_password(value, user=self.context["request"].user)
        return value


class CineflixTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["email"] = user.email
        token["full_name"] = user.full_name
        token["role"] = user.role.name if user.role_id else Role.CUSTOMER
        return token

    def validate(self, attrs):
        attrs[self.username_field] = attrs[self.username_field].strip().lower()
        data = super().validate(attrs)
        data["user"] = UserSerializer(self.user).data
        return data


class AdminCustomerSerializer(serializers.ModelSerializer):
    role = serializers.CharField(source="role.name", read_only=True)
    profile = UserProfileSerializer(read_only=True)
    bookings_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "full_name",
            "role",
            "is_active",
            "date_joined",
            "last_login",
            "profile",
            "bookings_count",
        ]
        read_only_fields = ["id", "email", "role", "date_joined", "last_login"]
