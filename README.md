# Events Platform Backend (Django)

A comprehensive Events Platform built with Django and Django REST Framework. The platform allows users to manage events as Facilitators or enroll in events as Seekers.

## Features

### Core Features
- **Authentication & Authorization**
  - Email OTP verification flow
  - JWT-based authentication
  - Role-based access control (Seeker & Facilitator)
  - Token refresh mechanism

- **Event Management**
  - Create, read, update, delete events (Facilitators only)
  - Search events with filters (title, description, language, location, date range)
  - Event capacity management
  - Event status tracking

- **Enrollment Management**
  - Seekers can enroll in events
  - View upcoming and past enrollments
  - Cancel enrollments
  - Unique constraint to prevent duplicate enrollments

- **Facilitator Features**
  - Create and manage own events
  - View all enrollments for each event
  - Track event statistics (total enrollments, available seats)

- **Seeker Features**
  - Browse and search available events
  - Enroll in events with capacity checks
  - View upcoming and past event enrollments

### Bonus Features
- **Email Notifications** (via Brevo/SendinBlue)
  - OTP verification emails
  - Event enrollment confirmations
  - Event reminders (1 hour before event starts)
  - Follow-up emails to recent enrollees

- **Task Scheduling** (via Celery & Redis)
  - Automated event reminder emails
  - Follow-up email campaigns
  - Scheduled background tasks

## Technology Stack

### Backend
- **Framework**: Django 4.2.11
- **REST API**: Django REST Framework 3.14.0
- **Authentication**: djangorestframework-simplejwt 5.3.1
- **Database**: PostgreSQL (optional, SQLite for development)
- **Email Service**: Brevo API (SendinBlue)
- **Task Queue**: Celery with Redis
- **Server**: Gunicorn
- **CORS**: django-cors-headers

### Development
- Python 3.9+
- Redis (for Celery & caching)
- PostgreSQL (recommended for production)

## Installation & Setup

### 1. Prerequisites
- Python 3.9+ installed
- Git installed
- PostgreSQL (optional, for production)

### 2. Clone and Setup

```bash
# Navigate to backend directory
cd backend

# Create virtual environment (optional but recommended)
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Configuration

Copy `.env.example` to `.env` and update with your configuration:

```bash
cp .env.example .env
```

Edit `.env` with your settings:

```env
# Django
DEBUG=True
SECRET_KEY=your-secret-key-change-in-production
ALLOWED_HOSTS=localhost,127.0.0.1

# Database (PostgreSQL)
DB_ENGINE=django.db.backends.postgresql
DB_NAME=events_db
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432

# Database (SQLite - for development)
# DB_ENGINE=django.db.backends.sqlite3
# DB_NAME=db.sqlite3

# Email Configuration - Brevo
BREVO_API_KEY=your-brevo-api-key-here
BREVO_SENDER_EMAIL=your-email@example.com
BREVO_SENDER_NAME=Events Platform

# JWT Settings
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# OTP Settings
OTP_EXPIRE_MINUTES=5
OTP_MAX_ATTEMPTS=3

# CORS
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:5173

# Redis (for Celery)
REDIS_URL=redis://localhost:6379/0
```

### 4. Database Setup

```bash
# Run migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser for admin panel
python manage.py createsuperuser
```

### 5. Running the Server

```bash
# Development server
python manage.py runserver

# Server will be available at http://localhost:8000
```

### 6. Running with Production Server (Optional)

```bash
# Using Gunicorn
gunicorn config.wsgi:application --bind 0.0.0.0:8000
```

## API Documentation

### Authentication Endpoints

#### 1. User Signup
```
POST /api/v1/auth/signup/

Request Body:
{
    "email": "user@example.com",
    "password": "securepassword123",
    "role": "seeker"  // or "facilitator"
}

Response:
{
    "message": "User created. OTP sent to email.",
    "email": "user@example.com"
}
```

#### 2. Verify Email OTP
```
POST /api/v1/auth/verify-email/

Request Body:
{
    "email": "user@example.com",
    "otp": "123456"
}

Response:
{
    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "user": {
        "id": 1,
        "email": "user@example.com",
        "role": "seeker"
    }
}
```

#### 3. User Login
```
POST /api/v1/auth/login/

Request Body:
{
    "email": "user@example.com",
    "password": "securepassword123"
}

Response:
{
    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "user": {
        "id": 1,
        "email": "user@example.com",
        "role": "seeker"
    }
}
```

#### 4. Refresh Access Token
```
POST /api/v1/auth/refresh/

Request Body:
{
    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}

Response:
{
    "access": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

### Event Endpoints

#### 1. List Events (with filters)
```
GET /api/v1/events/

Query Parameters:
- q: Search term (title/description)
- language: Filter by language (EN, ES, FR, etc.)
- location: Filter by location
- starts_after: Filter events starting after date
- starts_before: Filter events starting before date
- upcoming: Filter upcoming events (true/false)
- ordering: Order by field (starts_at, created_at, etc.)
- page: Page number (default: 1)

Response:
{
    "count": 10,
    "next": "http://localhost:8000/api/v1/events/?page=2",
    "previous": null,
    "results": [
        {
            "id": 1,
            "title": "Python Workshop",
            "description": "Learn Python basics",
            "language": "EN",
            "location": "New York",
            "starts_at": "2026-06-15T10:00:00Z",
            "ends_at": "2026-06-15T12:00:00Z",
            "capacity": 50,
            "created_by": {...},
            "created_at": "2026-05-31T10:00:00Z",
            "updated_at": "2026-05-31T10:00:00Z",
            "available_seats": 45
        }
    ]
}
```

#### 2. Create Event (Facilitators only)
```
POST /api/v1/events/

Headers:
Authorization: Bearer {access_token}

Request Body:
{
    "title": "Python Workshop",
    "description": "Learn Python basics",
    "language": "EN",
    "location": "New York",
    "starts_at": "2026-06-15T10:00:00Z",
    "ends_at": "2026-06-15T12:00:00Z",
    "capacity": 50
}

Response:
{
    "id": 1,
    "title": "Python Workshop",
    "description": "Learn Python basics",
    "language": "EN",
    "location": "New York",
    "starts_at": "2026-06-15T10:00:00Z",
    "ends_at": "2026-06-15T12:00:00Z",
    "capacity": 50,
    "created_by": {...},
    "created_at": "2026-05-31T10:00:00Z",
    "updated_at": "2026-05-31T10:00:00Z",
    "available_seats": 50
}
```

#### 3. Get Event Details
```
GET /api/v1/events/{id}/

Response:
{
    "id": 1,
    "title": "Python Workshop",
    "description": "Learn Python basics",
    "language": "EN",
    "location": "New York",
    "starts_at": "2026-06-15T10:00:00Z",
    "ends_at": "2026-06-15T12:00:00Z",
    "capacity": 50,
    "created_by": {...},
    "created_at": "2026-05-31T10:00:00Z",
    "updated_at": "2026-05-31T10:00:00Z",
    "available_seats": 45,
    "enrollment_count": 5,
    "is_user_enrolled": false
}
```

#### 4. Update Event (Creator only)
```
PATCH /api/v1/events/{id}/

Headers:
Authorization: Bearer {access_token}

Request Body:
{
    "title": "Advanced Python Workshop",
    "capacity": 60
}
```

#### 5. Delete Event (Creator only)
```
DELETE /api/v1/events/{id}/

Headers:
Authorization: Bearer {access_token}
```

#### 6. Enroll in Event
```
POST /api/v1/events/{id}/enroll/

Headers:
Authorization: Bearer {access_token}

Response:
{
    "id": 1,
    "event": {...},
    "seeker": {...},
    "status": "enrolled",
    "enrolled_at": "2026-05-31T10:00:00Z",
    "updated_at": "2026-05-31T10:00:00Z"
}
```

#### 7. Cancel Enrollment
```
POST /api/v1/events/{id}/cancel_enrollment/

Headers:
Authorization: Bearer {access_token}

Response:
{
    "id": 1,
    "event": {...},
    "seeker": {...},
    "status": "canceled",
    "enrolled_at": "2026-05-31T10:00:00Z",
    "updated_at": "2026-05-31T10:00:00Z"
}
```

### Facilitator Endpoints

#### 1. List My Events
```
GET /api/v1/facilitator/events/

Headers:
Authorization: Bearer {access_token}

Response: List of events created by current user
```

#### 2. Get Event Enrollments
```
GET /api/v1/facilitator/events/{id}/enrollments/

Headers:
Authorization: Bearer {access_token}

Response: List of all enrollments for the event
```

#### 3. Get Event Statistics
```
GET /api/v1/facilitator/events/event_stats/

Headers:
Authorization: Bearer {access_token}

Response:
[
    {
        "event_id": 1,
        "title": "Python Workshop",
        "total_enrollments": 5,
        "available_seats": 45,
        "capacity": 50
    }
]
```

### Seeker Endpoints

#### 1. List My Enrollments
```
GET /api/v1/seeker/enrollments/

Headers:
Authorization: Bearer {access_token}

Response: List of all enrollments for current user
```

#### 2. List Upcoming Enrollments
```
GET /api/v1/seeker/enrollments/upcoming/

Headers:
Authorization: Bearer {access_token}

Response: List of upcoming event enrollments
```

#### 3. List Past Enrollments
```
GET /api/v1/seeker/enrollments/past/

Headers:
Authorization: Bearer {access_token}

Response: List of past event enrollments
```

## Admin Panel

Access the Django admin panel at:
```
http://localhost:8000/admin/

Login with superuser credentials created during setup
```

## Database Models

### Event
- Fields: title, description, language, location, starts_at, ends_at, capacity, created_by, timestamps
- Indexes: starts_at, language, location, created_by
- Properties: is_active, available_seats

### Enrollment
- Fields: event (FK), seeker (FK), status, timestamps
- Unique constraint: (event, seeker)
- Status choices: enrolled, canceled

### OTP
- Fields: email, otp, is_verified, attempts, created_at, expires_at
- Properties: is_expired, attempts_remaining

### UserRole
- Fields: user (OneToOne), role, created_at
- Role choices: seeker, facilitator

## Permissions & Access Control

- **Unauthenticated Users**: Can list and search events
- **Authenticated Seekers**: Can enroll in events, view enrollments
- **Authenticated Facilitators**: Can create, update, delete own events
- **Event Creators**: Can only update/delete their own events

## Error Handling

All API responses follow a consistent error format:

```json
{
    "detail": "Error message",
    "code": "error_code"
}
```

Common HTTP Status Codes:
- 200: Success
- 201: Created
- 400: Bad Request
- 401: Unauthorized
- 403: Forbidden
- 404: Not Found
- 429: Too Many Requests

## Deployment

### Using Docker (Bonus)
```dockerfile
# Build image
docker build -t events-backend .

# Run container
docker run -p 8000:8000 --env-file .env events-backend
```

### Using Railway
1. Create a new project on Railway
2. Connect your GitHub repository
3. Add environment variables
4. Deploy

### Manual Deployment
1. Install required system dependencies
2. Clone repository
3. Create virtual environment
4. Install dependencies
5. Set up environment variables
6. Run migrations
7. Collect static files
8. Start with Gunicorn/Supervisor

## Troubleshooting

### Database Connection Issues
- Ensure PostgreSQL is running
- Check database credentials in `.env`
- Verify DB_HOST and DB_PORT

### Email Not Sending
- Verify BREVO_API_KEY is valid
- Check BREVO_SENDER_EMAIL is configured
- Review email service logs

### Port Already in Use
```bash
# Find process using port 8000
lsof -i :8000

# Kill process
kill -9 <PID>
```

## Testing

```bash
# Run tests
python manage.py test

# Run tests with coverage
coverage run --source='.' manage.py test
coverage report
```

## Project Structure

```
backend/
├── config/
│   ├── __init__.py
│   ├── settings.py          # Django settings
│   ├── urls.py              # URL routing
│   ├── wsgi.py              # WSGI application
│   └── celery.py            # Celery configuration
├── events/
│   ├── migrations/          # Database migrations
│   ├── __init__.py
│   ├── models.py            # Data models
│   ├── views.py             # API views
│   ├── serializers.py       # DRF serializers
│   ├── permissions.py       # Custom permissions
│   ├── services.py          # Business logic (Brevo emails)
│   ├── tasks.py             # Celery tasks
│   ├── urls.py              # App URL routing
│   ├── admin.py             # Admin configuration
│   └── apps.py              # App configuration
├── auth_system/             # Auth system app (reserved)
├── logs/                    # Application logs
├── manage.py                # Django management script
├── requirements.txt         # Python dependencies
├── .env.example             # Environment variables template
└── README.md                # This file
```

## Contributing

1. Create a feature branch
2. Make your changes
3. Run tests
4. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues or questions:
1. Check this README
2. Review API documentation
3. Check admin panel for data integrity
4. Review logs in `logs/` directory

## Author

Built as an internship selection task - Events Platform Backend
