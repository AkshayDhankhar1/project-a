from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from events.models import Event, Enrollment, OTP, UserRole


class EventsPlatformAPITest(APITestCase):

    def setUp(self):
        # Clear out database state for each test if necessary
        User.objects.all().delete()
        Event.objects.all().delete()
        Enrollment.objects.all().delete()
        OTP.objects.all().delete()

    def test_signup_flow(self):
        """Test that signing up creates a user and sends an OTP"""
        url = '/api/v1/auth/signup/'
        data = {
            'email': 'testseeker@example.com',
            'password': 'testpassword123',
            'role': 'seeker'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('OTP sent to email', response.data['message'])

        # Verify user and OTP exist in database
        self.assertTrue(User.objects.filter(email='testseeker@example.com').exists())
        self.assertTrue(OTP.objects.filter(email='testseeker@example.com').exists())
        
        # Verify the role assignment
        user = User.objects.get(email='testseeker@example.com')
        self.assertEqual(user.user_role.role, 'seeker')

    def test_verify_email_flow(self):
        """Test OTP verification and JWT token return"""
        # First signup
        user = User.objects.create_user(username='seeker@example.com', email='seeker@example.com', password='testpassword123')
        UserRole.objects.create(user=user, role='seeker')
        
        otp_record = OTP.objects.create(
            email='seeker@example.com',
            otp='123456',
            expires_at=timezone.now() + timedelta(minutes=5)
        )

        url = '/api/v1/auth/verify-email/'
        data = {
            'email': 'seeker@example.com',
            'otp': '123456'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertEqual(response.data['user']['role'], 'seeker')

        # Check OTP is now verified
        otp_record.refresh_from_db()
        self.assertTrue(otp_record.is_verified)

    def test_login_blocks_unverified_email(self):
        """Test that unverified users are blocked from logging in"""
        user = User.objects.create_user(username='unverified@example.com', email='unverified@example.com', password='testpassword123')
        UserRole.objects.create(user=user, role='seeker')
        OTP.objects.create(
            email='unverified@example.com',
            otp='111111',
            is_verified=False,
            expires_at=timezone.now() + timedelta(minutes=5)
        )

        url = '/api/v1/auth/login/'
        data = {
            'email': 'unverified@example.com',
            'password': 'testpassword123'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.data['detail'], 'Email not verified')

    def test_resend_otp(self):
        """Test the new custom resend OTP API endpoint"""
        user = User.objects.create_user(username='resend@example.com', email='resend@example.com', password='testpassword123')
        UserRole.objects.create(user=user, role='seeker')
        OTP.objects.create(
            email='resend@example.com',
            otp='222222',
            is_verified=False,
            expires_at=timezone.now() + timedelta(minutes=5)
        )

        url = '/api/v1/auth/resend-otp/'
        data = {
            'email': 'resend@example.com'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'OTP resent successfully.')

        # Verify a new OTP record was created (so count is 2)
        self.assertEqual(OTP.objects.filter(email='resend@example.com').count(), 2)

    def test_facilitator_event_crud(self):
        """Test event creation by a facilitator"""
        facilitator = User.objects.create_user(username='fac@example.com', email='fac@example.com', password='testpassword123')
        UserRole.objects.create(user=facilitator, role='facilitator')
        
        # Authenticate
        self.client.force_authenticate(user=facilitator)

        url = '/api/v1/events/'
        data = {
            'title': 'React 19 Workshop',
            'description': 'Deep dive into React 19 features.',
            'language': 'EN',
            'location': 'Online',
            'starts_at': (timezone.now() + timedelta(days=2)).isoformat(),
            'ends_at': (timezone.now() + timedelta(days=2, hours=3)).isoformat(),
            'capacity': 50
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['title'], 'React 19 Workshop')
        self.assertEqual(response.data['available_seats'], 50)

    def test_seeker_event_creation_blocked(self):
        """Test seekers are blocked from creating events"""
        seeker = User.objects.create_user(username='seeker_fac@example.com', email='seeker_fac@example.com', password='testpassword123')
        UserRole.objects.create(user=seeker, role='seeker')
        self.client.force_authenticate(user=seeker)

        url = '/api/v1/events/'
        data = {
            'title': 'Hackathon by Seeker',
            'description': 'This should fail.',
            'language': 'EN',
            'location': 'Offline',
            'starts_at': (timezone.now() + timedelta(days=2)).isoformat(),
            'ends_at': (timezone.now() + timedelta(days=2, hours=3)).isoformat(),
            'capacity': 100
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_seeker_enrollment_flow(self):
        """Test seeker enrolling and canceling enrollment for an event"""
        facilitator = User.objects.create_user(username='f@example.com', email='f@example.com', password='password123')
        UserRole.objects.create(user=facilitator, role='facilitator')
        
        event = Event.objects.create(
            title='Python 3.13 Class',
            description='Learn Python 3.13',
            language='EN',
            location='Online',
            starts_at=timezone.now() + timedelta(days=2),
            ends_at=timezone.now() + timedelta(days=2, hours=2),
            capacity=2,
            created_by=facilitator
        )

        seeker = User.objects.create_user(username='s@example.com', email='s@example.com', password='password123')
        UserRole.objects.create(user=seeker, role='seeker')

        self.client.force_authenticate(user=seeker)

        # Enroll seeker
        enroll_url = f'/api/v1/events/{event.id}/enroll/'
        response = self.client.post(enroll_url, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], 'enrolled')

        # Verify capacity decreased
        event.refresh_from_db()
        self.assertEqual(event.available_seats, 1)

        # Cancel enrollment
        cancel_url = f'/api/v1/events/{event.id}/cancel_enrollment/'
        response = self.client.post(cancel_url, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'canceled')

        # Verify capacity restored
        event.refresh_from_db()
        self.assertEqual(event.available_seats, 2)
