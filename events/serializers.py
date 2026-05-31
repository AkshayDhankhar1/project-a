from rest_framework import serializers
from django.contrib.auth.models import User
from events.models import Event, Enrollment, OTP, UserRole
from django.utils import timezone


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name']
        read_only_fields = ['id']


class UserRoleSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = UserRole
        fields = ['user', 'role', 'created_at']
        read_only_fields = ['created_at']


class EventSerializer(serializers.ModelSerializer):
    created_by = UserSerializer(read_only=True)
    available_seats = serializers.SerializerMethodField()
    enrollment_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Event
        fields = [
            'id', 'title', 'description', 'language', 'location',
            'starts_at', 'ends_at', 'capacity', 'created_by',
            'created_at', 'updated_at', 'available_seats', 'enrollment_count'
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']
    
    def get_available_seats(self, obj):
        return obj.available_seats

    def get_enrollment_count(self, obj):
        return obj.enrollments.filter(status='enrolled').count()


class EventDetailSerializer(EventSerializer):
    is_user_enrolled = serializers.SerializerMethodField()
    
    class Meta(EventSerializer.Meta):
        fields = EventSerializer.Meta.fields + ['is_user_enrolled']
    
    def get_is_user_enrolled(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.enrollments.filter(
                seeker=request.user,
                status='enrolled'
            ).exists()
        return False


class EnrollmentSerializer(serializers.ModelSerializer):
    event = EventSerializer(read_only=True)
    seeker = UserSerializer(read_only=True)
    
    class Meta:
        model = Enrollment
        fields = ['id', 'event', 'seeker', 'status', 'enrolled_at', 'updated_at']
        read_only_fields = ['id', 'event', 'seeker', 'enrolled_at', 'updated_at']


class OTPSerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp = serializers.CharField(max_length=6, required=False)
    
    def validate(self, data):
        email = data.get('email')
        otp = data.get('otp')
        
        if not email:
            raise serializers.ValidationError("Email is required")
        
        # Check if OTP exists for email
        try:
            otp_record = OTP.objects.filter(email=email).latest('created_at')
        except OTP.DoesNotExist:
            raise serializers.ValidationError("No OTP sent to this email")
        
        if otp_record.is_expired:
            raise serializers.ValidationError("OTP has expired")
        
        if otp_record.attempts >= 3:
            raise serializers.ValidationError("Maximum OTP attempts exceeded")
        
        if otp and otp != otp_record.otp:
            otp_record.attempts += 1
            otp_record.save()
            raise serializers.ValidationError("Invalid OTP")
        
        return data


class SignupSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    role = serializers.ChoiceField(choices=['seeker', 'facilitator'])
    
    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("User with this email already exists")
        return value
    
    def create(self, validated_data):
        email = validated_data['email']
        password = validated_data['password']
        role = validated_data['role']
        
        user = User.objects.create_user(
            username=email,
            email=email,
            password=password
        )
        
        UserRole.objects.create(user=user, role=role)
        
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class RefreshTokenSerializer(serializers.Serializer):
    refresh = serializers.CharField()
