from django.urls import path, include
from rest_framework.routers import DefaultRouter
from events.views import (
    AuthSignupView, AuthVerifyEmailView, AuthLoginView, AuthRefreshView,
    AuthResendOTPView, EventViewSet, FacilitatorEventViewSet, SeekerEnrollmentViewSet
)

router = DefaultRouter()
router.register(r'events', EventViewSet, basename='event')
router.register(r'facilitator/events', FacilitatorEventViewSet, basename='facilitator-event')
router.register(r'seeker/enrollments', SeekerEnrollmentViewSet, basename='seeker-enrollment')

urlpatterns = [
    path('auth/signup/', AuthSignupView.as_view(), name='signup'),
    path('auth/verify-email/', AuthVerifyEmailView.as_view(), name='verify-email'),
    path('auth/login/', AuthLoginView.as_view(), name='login'),
    path('auth/refresh/', AuthRefreshView.as_view(), name='refresh-token'),
    path('auth/resend-otp/', AuthResendOTPView.as_view(), name='resend-otp'),
    path('', include(router.urls)),
]
