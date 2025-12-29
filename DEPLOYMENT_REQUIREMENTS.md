# Old Faujdarhat Association (OFA)
## Backend Deployment Requirements (Django API)

---

**Organization:** Old Faujdarhat Association (OFA)  
**Institution:** Faujdarhat Cadet College (FCC)  
**System Name:** OFA Management System  
**Component:** Backend Application (REST API & Admin Panel)  
**Framework:** Django 5.0.6 with Django REST Framework  
**Database:** PostgreSQL (Docker-ready)  
**Containerization:** Docker & Docker Compose (Production-Ready)  

**Prepared by:** Abid Hasan Anik  
**Date:** December 15, 2025  
**Version:** 1.0  

## Purpose

The backend system for the Old Faujdarhat Association (OFA) of Faujdarhat Cadet College (FCC), designed to manage:

- Member profiles
- Education and profession records
- Authentication and authorization
- Audit logging
- System notifications

---
## Backend Overview

The OFA Management System Backend is a Django-based RESTful application developed for the Old Faujdarhat Association (OFA) of Faujdarhat Cadet College (FCC).

It serves as the core system responsible for data management, security, business logic, and integrations.

---
## Backend Responsibilities

- REST APIs for OFA web and mobile clients
- Django Admin panel for OFA administrators
- JWT-based authentication and role management
- OFA member profile management
- Education and profession data management
- Audit logging for all data changes
- Secure file upload handling
- Email notifications and system alerts

---
## 1. Backend Software Stack

### Core Runtime

- Python 3.12.2
- Django 5.0.6
- Django REST Framework 3.15.1
- Gunicorn 23.0.0

### Supporting Services

- PostgreSQL 14+
- Redis 6+ (cache, sessions, rate limiting)
- Nginx 1.18+ (reverse proxy and static handling)

### Python Dependencies

- psycopg2-binary 2.9.9
- djangorestframework-simplejwt 5.3.1
- Pillow 10.3.0
- django-cors-headers 4.3.1
- openpyxl 3.1.5
- django-phonenumber-field 8.0.0
- django-simple-history 3.7.0

---
## 2. Database Requirements

### PostgreSQL Configuration

- **Database Name:** ofa
- **Username:** ofauser
- **Password:** Secure production password
- **Host:** Docker service (`db`) or managed database
- **Port:** 5432

### Database Usage

- User authentication and roles
- OFA member profiles
- Education and profession records
- Audit history tables
- Media file references

### Docker Database Setup

- PostgreSQL container with persistent volumes
- Automatic migrations on deployment
- pgAdmin for database administration

---
## 3. Security Requirements

### Backend Security Controls

- JWT authentication
- Role-based access control (RBAC)
- CSRF protection for admin endpoints
- Secure password hashing
- Full audit logging

### Production Environment Variables

```env
DJANGO_SECRET_KEY=secure-production-key
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=api.ofa-fcc.org
DATABASE_URL=postgresql://user:password@host:port/ofa
