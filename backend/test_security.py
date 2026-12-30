import os
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ['DJANGO_SETTINGS_MODULE'] = 'roomsetu_backend.settings'

import django
django.setup()

from django.conf import settings
settings.ALLOWED_HOSTS.append('testserver')
settings.SECURE_SSL_REDIRECT = False

from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from django.db import transaction
from users.models import User
from properties.models import Property
from chat.models import Chat, Message
from rooms.models import Room, Booking

results = []

def check(name, condition, detail=''):
    status = 'PASS' if condition else 'FAIL'
    results.append((status, name, detail))
    print(f'[{status}] {name}' + (f' -- {detail}' if detail else ''))

with transaction.atomic():
    # Create temporary isolated test users (rolled back at the end!)
    tenant = User.objects.create_user(
        username='sec_tenant_tmp', email='sec_tenant_tmp@test.invalid',
        password='StrongTestPassword!1', role='tenant', is_staff=False, is_superuser=False
    )
    owner = User.objects.create_user(
        username='sec_owner_tmp', email='sec_owner_tmp@test.invalid',
        password='StrongTestPassword!2', role='owner', is_staff=False, is_superuser=False
    )
    other_owner = User.objects.create_user(
        username='sec_owner2_tmp', email='sec_owner2_tmp@test.invalid',
        password='StrongTestPassword!3', role='owner', is_staff=False, is_superuser=False
    )
    admin = User.objects.create_user(
        username='sec_admin_tmp', email='sec_admin_tmp@test.invalid',
        password='StrongTestPassword!4', role='admin', is_staff=True, is_superuser=False
    )

    prop = Property.objects.create(
        owner=owner, title='Test Flat', location='Pune', rent=15000,
        property_type='Flat', furnished='Furnished', gender='Any',
        verified='Basic', scam_risk='Low', compatibility=80,
        image='', rooms=2, bathrooms=1, amenities=[], available='Now',
        deposit=30000, description='Test'
    )
    room = Room.objects.create(title='Test Room', description='Desc', price=10000, address='Pune', owner=owner)
    booking = Booking.objects.create(room=room, user=tenant, start_date='2026-12-30', end_date='2027-01-30', status='pending')
    chat = Chat.objects.create()
    chat.participants.add(tenant, owner)
    Message.objects.create(chat=chat, sender=tenant, text='Secret message')

    def client_for(user=None, raw_token=None):
        c = APIClient()
        if user is not None:
            token = str(RefreshToken.for_user(user).access_token)
            c.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        elif raw_token is not None:
            c.credentials(HTTP_AUTHORIZATION=f'Bearer {raw_token}')
        return c

    anon = client_for()

    # 1. Unauthenticated requests MUST return 401
    for path in ['/api/properties/', '/api/chats/', '/api/messages/', '/api/rooms/', '/api/bookings/', '/api/users/current/', '/api/developer/stats/']:
        r = anon.get(path)
        check(f'Unauthenticated GET {path} -> 401', r.status_code == 401, f'got {r.status_code}')

    # 2. Invalid/forged token MUST return 401
    forged = client_for(raw_token='eyJhbGciOiJub25lIn0.eyJ1aWQiOiJmYWtlIiwicm9sZSI6ImFkbWluIn0.')
    r = forged.get('/api/properties/')
    check('Forged unsigned JWT -> 401', r.status_code == 401, f'got {r.status_code}')

    # 3. Demo credentials rejected (abc@gmail.com / 9339)
    r = anon.post('/api/users/login/', {'email': 'abc@gmail.com', 'password': '9339'}, format='json')
    check('Demo creds abc@gmail.com/9339 rejected -> 401', r.status_code == 401, f'got {r.status_code}')

    # 4. Wrong password rejected with generic 401 (no account enumeration)
    r = anon.post('/api/users/login/', {'email': 'sec_tenant_tmp@test.invalid', 'password': 'WrongPassword'}, format='json')
    check('Wrong password rejected -> 401', r.status_code == 401, f'got {r.status_code}')

    # 5. Valid credentials accepted -> 200 + token
    r = anon.post('/api/users/login/', {'email': 'sec_tenant_tmp@test.invalid', 'password': 'StrongTestPassword!1'}, format='json')
    check('Valid registered login -> 200 + token', r.status_code == 200 and 'token' in r.data, f'got {r.status_code}')

    # 6. Admin signup self-escalation rejected -> 400
    r = anon.post('/api/users/signup/', {
        'username': 'hacker_tmp', 'email': 'hacker_tmp@test.invalid',
        'password': 'ValidPassword123', 'role': 'admin'
    }, format='json')
    check('Self-register as admin rejected -> 400', r.status_code == 400, f'got {r.status_code}')

    # 7. Unauthenticated firebase-session / verify-phone-login / save-role rejected -> 401
    r = anon.post('/api/users/firebase-session/', {}, format='json')
    check('firebase-session without token -> 401', r.status_code == 401, f'got {r.status_code}')
    r = anon.post('/api/users/save-role/', {'firebase_uid': 'fake', 'phone_number': '+919999999999', 'role': 'admin'}, format='json')
    check('save-role without token -> 401', r.status_code == 401, f'got {r.status_code}')
    r = anon.post('/api/users/verify-phone-login/', {'id_token': 'invalid_token'}, format='json')
    check('verify-phone-login with invalid token -> 401', r.status_code == 401, f'got {r.status_code}')

    # 8. Role-based access: developer stats -> 403 for tenant/owner, 200 for admin
    t_client = client_for(tenant)
    o_client = client_for(owner)
    o2_client = client_for(other_owner)
    a_client = client_for(admin)

    check('Tenant GET /api/developer/stats/ -> 403', t_client.get('/api/developer/stats/').status_code == 403)
    check('Owner GET /api/developer/stats/ -> 403', o_client.get('/api/developer/stats/').status_code == 403)
    check('Admin GET /api/developer/stats/ -> 200', a_client.get('/api/developer/stats/').status_code == 200)

    # 9. Role-based property creation & ownership checks
    r = t_client.post('/api/properties/', {
        'title': 'Tenant Illegal Prop', 'location': 'Pune', 'rent': 5000,
        'property_type': 'Room', 'furnished': 'Basic', 'gender': 'Any',
        'verified': 'No', 'scam_risk': 'Low', 'compatibility': 50,
        'image': '', 'rooms': 1, 'bathrooms': 1, 'amenities': [],
        'available': 'Now', 'deposit': 5000, 'description': 'Illegal'
    }, format='json')
    check('Tenant POST /api/properties/ -> 403', r.status_code == 403, f'got {r.status_code}')

    check('Other owner toggle_status on unowned property -> 403',
          o2_client.post(f'/api/properties/{prop.id}/toggle_status/').status_code == 403)
    check('Other owner DELETE unowned property -> 403',
          o2_client.delete(f'/api/properties/{prop.id}/').status_code == 403)
    check('Real owner toggle_status -> 200',
          o_client.post(f'/api/properties/{prop.id}/toggle_status/').status_code == 200)

    # 10. Private chat isolation: other_owner cannot read or send to tenant<->owner chat
    check('Non-participant GET chat -> 404/403',
          o2_client.get(f'/api/chats/{chat.id}/').status_code in (403, 404))
    check('Non-participant send_message -> 404/403',
          o2_client.post(f'/api/chats/{chat.id}/send_message/', {'text': 'snooping'}, format='json').status_code in (403, 404))
    check('Non-participant GET /api/messages/ excludes private chat',
          len(o2_client.get('/api/messages/').data) == 0)

    # 11. Booking isolation: other_owner cannot read tenant booking
    check('Other owner GET unowned booking -> 404/403',
          o2_client.get(f'/api/bookings/{booking.id}/').status_code in (403, 404))
    check('Owner GET booking for own room -> 200',
          o_client.get(f'/api/bookings/{booking.id}/').status_code == 200)

    # 12. User privilege escalation: tenant cannot list all users or change own role to admin
    check('Tenant GET /api/users/users/ -> 403', t_client.get('/api/users/users/').status_code == 403)
    r = t_client.patch(f'/api/users/users/{tenant.id}/', {'role': 'admin'}, format='json')
    tenant.refresh_from_db()
    check('Tenant PATCH own role to admin ignored', tenant.role == 'tenant', f'role={tenant.role}')

    # 13. Check user enumeration blocked
    check('Anon POST /api/users/check-user/ -> 401',
          anon.post('/api/users/check-user/', {'email': 'sec_tenant_tmp@test.invalid'}, format='json').status_code == 401)
    check('Tenant check-user for someone else -> 403',
          t_client.post('/api/users/check-user/', {'email': 'sec_owner_tmp@test.invalid'}, format='json').status_code == 403)

    # 14. Legacy mock OTP disabled
    check('Mock OTP register -> 401/410',
          anon.post('/api/auth/register/', {}, format='json').status_code in (401, 410))
    check('Auth mock OTP register -> 410',
          t_client.post('/api/auth/register/', {}, format='json').status_code == 410)

    # 15. Delete account endpoint: unauth -> 401, auth deletes ONLY self -> 200
    check('Unauthenticated DELETE /api/users/delete-account/ -> 401',
          anon.delete('/api/users/delete-account/').status_code == 401)
    del_user = User.objects.create_user(
        username='sec_del_tmp', email='sec_del_tmp@test.invalid',
        password='DeleteTest!1', role='tenant', is_staff=False, is_superuser=False
    )
    del_client = client_for(del_user)
    r = del_client.delete('/api/users/delete-account/', {'user_id': owner.id}, format='json')
    check('DELETE /api/users/delete-account/ -> 200', r.status_code == 200, f'got {r.status_code}')
    check('Self account permanently deleted', not User.objects.filter(pk=del_user.pk).exists())
    check('Other user untouched despite spoofed user_id', User.objects.filter(pk=owner.pk).exists())
    r_login = anon.post('/api/users/login/', {'email': 'sec_del_tmp@test.invalid', 'password': 'DeleteTest!1'}, format='json')
    check('Deleted account cannot log back in -> 401', r_login.status_code == 401, f'got {r_login.status_code}')

    # Roll back all temporary test DB rows cleanly
    transaction.set_rollback(True)

passed = sum(1 for s, _, _ in results if s == 'PASS')
failed = sum(1 for s, _, _ in results if s == 'FAIL')
print(f'\nSUMMARY: {passed} PASSED, {failed} FAILED out of {len(results)} checks')
if failed:
    sys.exit(1)
