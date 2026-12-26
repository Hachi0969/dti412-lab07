from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers
from .models import StudentProfile, InternshipRequest


class StudentProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source='user.get_full_name', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)
    # Owner of the profile. Optional: defaults to the logged-in user.
    user = serializers.PrimaryKeyRelatedField(
        queryset=get_user_model().objects.all(), required=False, write_only=True)

    class Meta:
        model = StudentProfile
        fields = ['id', 'user', 'student_id', 'full_name', 'email', 'gpa', 'major']

    def validate_gpa(self, value):
        if value < 2.00:
            raise serializers.ValidationError("GPA must be at least 2.00 to apply for an internship.")
        return value

    def validate(self, data):
        if self.parent is not None:  # nested inside another serializer
            return data
        if self.instance is not None:
            data.pop('user', None)  # a profile never changes owner
            return data
        user = data.get('user') or self.context['request'].user
        if StudentProfile.objects.filter(user=user).exists():
            raise serializers.ValidationError({"user": "This user already has a student profile."})
        data['user'] = user
        return data


class InternshipRequestSerializer(serializers.ModelSerializer):
    # Writable: send "student" (an existing profile id) OR "student_detail" (nested object).
    student_detail = StudentProfileSerializer(source='student', required=False)

    class Meta:
        model = InternshipRequest
        fields = [
            'id', 'student', 'student_detail', 'company_name',
            'position', 'start_date', 'end_date', 'status', 'created_at'
        ]
        read_only_fields = ['status', 'created_at']
        extra_kwargs = {'student': {'required': False}}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Lets the nested unique check on student_id ignore the profile being updated.
        if isinstance(self.instance, InternshipRequest):
            self.fields['student_detail'].instance = self.instance.student

    def validate(self, data):
        sent = getattr(self, 'initial_data', {})
        if 'student' in sent and 'student_detail' in sent:
            raise serializers.ValidationError(
                {"student_detail": "Send either 'student' or 'student_detail', not both."})
        if self.instance is None and 'student' not in data:
            raise serializers.ValidationError(
                {"student": "Provide 'student' (profile id) or 'student_detail'."})

        # On PATCH only some fields are sent, so fall back to the stored values.
        start_date = data.get('start_date', getattr(self.instance, 'start_date', None))
        end_date = data.get('end_date', getattr(self.instance, 'end_date', None))

        if start_date and end_date and end_date <= start_date:
            raise serializers.ValidationError({
                "end_date": "End date must be strictly after the start date."
            })
        return data

    @transaction.atomic
    def create(self, validated_data):
        profile = validated_data.get('student')
        if isinstance(profile, dict):  # nested payload: create the profile first
            user = profile.pop('user', None) or self.context['request'].user
            if StudentProfile.objects.filter(user=user).exists():
                raise serializers.ValidationError({"student_detail": (
                    "This user already has a student profile. Send its id in 'student'.")})
            validated_data['student'] = StudentProfile.objects.create(user=user, **profile)
        return super().create(validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        if isinstance(validated_data.get('student'), dict):
            changes = validated_data.pop('student')
            changes.pop('user', None)  # a profile never changes owner
            for field, value in changes.items():
                setattr(instance.student, field, value)
            instance.student.save()
        return super().update(instance, validated_data)
