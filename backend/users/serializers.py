from django.contrib.auth.models import User
from rest_framework import serializers

from .models import Profile


class RegisterSerializer(serializers.ModelSerializer):
    """
    Accepts: email, password, full_name, username (all required except full_name).
    Creates a real Django User + Profile in one call.
    """
    password   = serializers.CharField(write_only=True, min_length=8)
    full_name  = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    username   = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")

    class Meta:
        model  = User
        fields = ["id", "email", "password", "full_name", "username"]

    def validate_email(self, value):
        v = value.strip().lower()
        if not v:
            raise serializers.ValidationError("Email is required.")
        if User.objects.filter(email__iexact=v).exists():
            raise serializers.ValidationError("This email is already registered.")
        return v

    def validate_username(self, value):
        v = value.strip()
        if v and User.objects.filter(username__iexact=v).exists():
            raise serializers.ValidationError("This username is already taken.")
        # Basic character check
        import re
        if v and not re.match(r'^[\w.@+-]+$', v):
            raise serializers.ValidationError("Username can only contain letters, numbers, and . @ + - _")
        return v

    def validate_password(self, value):
        if len(value) < 8:
            raise serializers.ValidationError("Password must be at least 8 characters.")
        # Must have at least one letter and one number
        if not any(c.isalpha() for c in value):
            raise serializers.ValidationError("Password must contain at least one letter.")
        if not any(c.isdigit() for c in value):
            raise serializers.ValidationError("Password must contain at least one number.")
        return value

    def create(self, validated_data):
        email     = validated_data["email"]
        full_name = validated_data.get("full_name", "").strip()
        username  = validated_data.get("username", "").strip()

        # Use email as username if none provided
        if not username:
            username = email

        # Ensure username uniqueness (edge case: email used as username collides)
        base = username
        i = 1
        while User.objects.filter(username__iexact=username).exists():
            username = f"{base}{i}"
            i += 1

        user = User.objects.create_user(
            username=username,
            email=email,
            password=validated_data["password"],
        )
        if full_name:
            user.first_name = full_name.split()[0] if full_name.split() else full_name
            user.last_name  = " ".join(full_name.split()[1:]) if len(full_name.split()) > 1 else ""
            user.save(update_fields=["first_name", "last_name"])

        # Pre-populate Profile with full_name
        Profile.objects.update_or_create(
            user=user,
            defaults={"full_name": full_name},
        )
        return user


class AccountSerializer(serializers.ModelSerializer):
    """Read-only account info — email and username of the authenticated user."""
    class Meta:
        model  = User
        fields = ["id", "username", "email", "date_joined"]
        read_only_fields = fields


def _clean_list(value, label):
    if not isinstance(value, list):
        raise serializers.ValidationError(f"{label} must be a list")
    out = []
    for item in value:
        s = str(item).strip().lower()[:40]
        if s and s not in out:
            out.append(s)
    return out[:30]


class ProfileSerializer(serializers.ModelSerializer):
    email    = serializers.SerializerMethodField(read_only=True)
    username = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model  = Profile
        fields = [
            "full_name", "branch", "year", "skills", "interests",
            "career_goal", "onboarded",
            "email", "username",   # from the linked User
        ]

    def get_email(self, obj):
        return obj.user.email

    def get_username(self, obj):
        return obj.user.username

    def validate_year(self, value):
        if not 1 <= value <= 4:
            raise serializers.ValidationError("Year must be between 1 and 4")
        return value

    def validate_skills(self, value):
        return _clean_list(value, "Skills")

    def validate_interests(self, value):
        return _clean_list(value, "Interests")
