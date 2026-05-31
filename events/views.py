from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from django.db.models import Q
import random

from events.models import Event, Enrollment, OTP, UserRole
from events.serializers import (
    EventSerializer, EventDetailSerializer, EnrollmentSerializer,
    UserRoleSerializer, SignupSerializer, LoginSerializer,
    RefreshTokenSerializer, OTPSerializer
)
from events.permissions import IsSeeker, IsFacilitator, IsEventCreator
from events.services import BrevoEmailService

from rest_framework_simplejwt.tokens import RefreshToken


class AuthSignupView(APIView):
    """User signup endpoint with email OTP verification"""
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = SignupSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            
            # Generate and send OTP
            otp_code = str(random.randint(100000, 999999))
            expires_at = timezone.now() + timedelta(minutes=5)
            
            otp_record = OTP.objects.create(
                email=user.email,
                otp=otp_code,
                expires_at=expires_at
            )
            
            # Send OTP email
            email_service = BrevoEmailService()
            email_service.send_otp(user.email, otp_code)
            
            return Response({
                'message': 'User created. OTP sent to email.',
                'email': user.email
            }, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AuthVerifyEmailView(APIView):
    """Verify email with OTP"""
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        email = request.data.get('email')
        otp = request.data.get('otp')
        
        if not email or not otp:
            return Response(
                {'detail': 'Email and OTP required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            otp_record = OTP.objects.filter(email=email).latest('created_at')
        except OTP.DoesNotExist:
            return Response(
                {'detail': 'No OTP found'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if otp_record.is_expired:
            return Response(
                {'detail': 'OTP expired'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if otp_record.attempts >= 3:
            return Response(
                {'detail': 'Too many attempts'},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )
        
        if otp != otp_record.otp:
            otp_record.attempts += 1
            otp_record.save()
            return Response(
                {'detail': 'Invalid OTP', 'attempts_remaining': otp_record.attempts_remaining},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Mark OTP as verified
        otp_record.is_verified = True
        otp_record.save()
        
        # Get user and generate tokens
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response(
                {'detail': 'User not found'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'user': {
                'id': user.id,
                'email': user.email,
                'role': user.user_role.role
            }
        }, status=status.HTTP_200_OK)


class AuthLoginView(APIView):
    """Login endpoint"""
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        email = request.data.get('email')
        password = request.data.get('password')
        
        if not email or not password:
            return Response(
                {'detail': 'Email and password required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response(
                {'detail': 'Invalid credentials'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        if not user.check_password(password):
            return Response(
                {'detail': 'Invalid credentials'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        # Check if email is verified
        try:
            otp_record = OTP.objects.filter(email=email).latest('created_at')
            if not otp_record.is_verified:
                return Response(
                    {'detail': 'Email not verified'},
                    status=status.HTTP_403_FORBIDDEN
                )
        except OTP.DoesNotExist:
            return Response(
                {'detail': 'Email not verified'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'user': {
                'id': user.id,
                'email': user.email,
                'role': user.user_role.role
            }
        }, status=status.HTTP_200_OK)


class AuthRefreshView(APIView):
    """Refresh access token"""
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = RefreshTokenSerializer(data=request.data)
        if serializer.is_valid():
            refresh_token = RefreshToken(serializer.validated_data['refresh'])
            return Response({
                'access': str(refresh_token.access_token),
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AuthResendOTPView(APIView):
    """Resend OTP to unverified users"""
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        email = request.data.get('email')
        if not email:
            return Response(
                {'detail': 'Email is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response(
                {'detail': 'User not found'},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        # Check if already verified
        try:
            otp_record = OTP.objects.filter(email=email).latest('created_at')
            if otp_record.is_verified:
                return Response(
                    {'detail': 'Email already verified'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        except OTP.DoesNotExist:
            pass
            
        # Generate new OTP
        otp_code = str(random.randint(100000, 999999))
        expires_at = timezone.now() + timedelta(minutes=5)
        
        OTP.objects.create(
            email=email,
            otp=otp_code,
            expires_at=expires_at
        )
        
        # Send OTP email
        email_service = BrevoEmailService()
        email_service.send_otp(email, otp_code)
        
        return Response({
            'message': 'OTP resent successfully.',
            'email': email
        }, status=status.HTTP_200_OK)





class EventViewSet(viewsets.ModelViewSet):
    """Event ViewSet with search and filtering"""
    queryset = Event.objects.all()
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    
    def get_permissions(self):
        if self.action == 'create':
            return [permissions.IsAuthenticated(), IsFacilitator()]
        if self.action in ['update', 'partial_update']:
            return [permissions.IsAuthenticated(), IsEventCreator()]
        return super().get_permissions()
        
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return EventDetailSerializer
        return EventSerializer
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
    
    def get_queryset(self):
        queryset = Event.objects.all()
        
        # Search by title or description
        query = self.request.query_params.get('q')
        if query:
            queryset = queryset.filter(
                Q(title__icontains=query) | Q(description__icontains=query)
            )
        
        # Filter by language
        language = self.request.query_params.get('language')
        if language:
            queryset = queryset.filter(language=language)
        
        # Filter by location
        location = self.request.query_params.get('location')
        if location:
            queryset = queryset.filter(location__icontains=location)
        
        # Filter by date range
        starts_after = self.request.query_params.get('starts_after')
        if starts_after:
            queryset = queryset.filter(starts_at__gte=starts_after)
        
        starts_before = self.request.query_params.get('starts_before')
        if starts_before:
            queryset = queryset.filter(starts_at__lte=starts_before)
        
        # Filter upcoming events (default)
        upcoming = self.request.query_params.get('upcoming', 'true')
        if upcoming.lower() == 'true':
            queryset = queryset.filter(starts_at__gte=timezone.now())
        
        # Ordering
        ordering = self.request.query_params.get('ordering', 'starts_at')
        queryset = queryset.order_by(ordering)
        
        return queryset
    
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def enroll(self, request, pk=None):
        """Enroll user in an event"""
        event = self.get_object()
        user = request.user
        
        # Check if user is a Seeker
        try:
            if user.user_role.role != 'seeker':
                return Response(
                    {'detail': 'Only seekers can enroll in events'},
                    status=status.HTTP_403_FORBIDDEN
                )
        except UserRole.DoesNotExist:
            return Response(
                {'detail': 'User role not found'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check capacity
        if event.capacity and event.available_seats <= 0:
            return Response(
                {'detail': 'Event is full'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if already enrolled
        enrollment, created = Enrollment.objects.get_or_create(
            event=event,
            seeker=user,
            defaults={'status': 'enrolled'}
        )
        
        if not created:
            if enrollment.status == 'enrolled':
                return Response(
                    {'detail': 'Already enrolled in this event'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            else:
                # Re-enroll if canceled
                enrollment.status = 'enrolled'
                enrollment.save()
        
        serializer = EnrollmentSerializer(enrollment)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def cancel_enrollment(self, request, pk=None):
        """Cancel enrollment from an event"""
        event = self.get_object()
        user = request.user
        
        try:
            enrollment = Enrollment.objects.get(event=event, seeker=user)
        except Enrollment.DoesNotExist:
            return Response(
                {'detail': 'Not enrolled in this event'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        enrollment.status = 'canceled'
        enrollment.save()
        
        serializer = EnrollmentSerializer(enrollment)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    def destroy(self, request, *args, **kwargs):
        """Delete event - only creator can delete"""
        event = self.get_object()
        if event.created_by != request.user:
            return Response(
                {'detail': 'Only creator can delete this event'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().destroy(request, *args, **kwargs)


class FacilitatorEventViewSet(viewsets.ReadOnlyModelViewSet):
    """Facilitator specific event management"""
    serializer_class = EventDetailSerializer
    permission_classes = [permissions.IsAuthenticated, IsFacilitator]
    
    def get_queryset(self):
        """Get events created by current user"""
        return Event.objects.filter(created_by=self.request.user)
    
    @action(detail=True, methods=['get'])
    def enrollments(self, request, pk=None):
        """Get all enrollments for an event"""
        event = self.get_object()
        enrollments = event.enrollments.all()
        serializer = EnrollmentSerializer(enrollments, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def event_stats(self, request):
        """Get stats for all events"""
        events = self.get_queryset()
        stats = []
        for event in events:
            enrollment_count = event.enrollments.filter(status='enrolled').count()
            stats.append({
                'event_id': event.id,
                'title': event.title,
                'total_enrollments': enrollment_count,
                'available_seats': event.available_seats,
                'capacity': event.capacity
            })
        return Response(stats)


class SeekerEnrollmentViewSet(viewsets.ReadOnlyModelViewSet):
    """Seeker specific enrollment management"""
    serializer_class = EnrollmentSerializer
    permission_classes = [permissions.IsAuthenticated, IsSeeker]
    
    def get_queryset(self):
        """Get enrollments for current user"""
        return Enrollment.objects.filter(seeker=self.request.user)
    
    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        """Get upcoming event enrollments"""
        now = timezone.now()
        enrollments = self.get_queryset().filter(
            event__starts_at__gte=now,
            status='enrolled'
        ).order_by('event__starts_at')
        serializer = self.get_serializer(enrollments, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def past(self, request):
        """Get past event enrollments"""
        now = timezone.now()
        enrollments = self.get_queryset().filter(
            event__ends_at__lt=now,
            status='enrolled'
        ).order_by('-event__starts_at')
        serializer = self.get_serializer(enrollments, many=True)
        return Response(serializer.data)
