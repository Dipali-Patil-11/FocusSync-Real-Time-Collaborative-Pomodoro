import time
import pytest
from app import create_app
from app.repositories.memory_repo import MemoryRepository
from app.services.auth_service import AuthService, GENERIC_RESET_MESSAGE
from app.services.reset_delivery_service import ResetDeliveryService
from app.utilities.rate_limiter import rate_limiter


@pytest.fixture
def app():
    app = create_app()
    app.config['TESTING'] = True
    return app


@pytest.fixture
def client(app):
    with app.test_client() as client:
        yield client


def test_register_and_login_with_mobile_number():
    repo = MemoryRepository()
    auth = AuthService(repo)

    ok, msg, user = auth.register_user("mobileuser", "mobile@example.com", "secret123", phone_number="+91 98765-43210")
    assert ok is True
    assert user.phone_number == "+919876543210"

    # Duplicate mobile number rejected
    ok_dup, msg_dup, _ = auth.register_user("mobileuser2", "mobile2@example.com", "secret123", phone_number="+919876543210")
    assert ok_dup is False
    assert "mobile" in msg_dup.lower()

    # Invalid mobile number rejected
    ok_bad, msg_bad, _ = auth.register_user("mobileuser3", "mobile3@example.com", "secret123", phone_number="abc123")
    assert ok_bad is False

    # Login via mobile number succeeds
    ok_login, _, logged_user = auth.login_user("+91 9876543210", "secret123")
    assert ok_login is True
    assert logged_user.user_id == user.user_id


def test_password_reset_by_email(monkeypatch):
    repo = MemoryRepository()
    auth = AuthService(repo)
    auth.register_user("emailreset", "reset@example.com", "oldpass123", phone_number="+15551234567")

    sent_emails = []
    monkeypatch.setattr(
        ResetDeliveryService,
        "send_email_code",
        staticmethod(lambda to_email, code, username: sent_emails.append((to_email, code, username)) or True),
    )

    valid, msg, raw_code = auth.request_password_reset("reset@example.com", channel="email")
    assert valid is True
    assert msg == GENERIC_RESET_MESSAGE
    assert len(sent_emails) == 1
    assert sent_emails[0][0] == "reset@example.com"
    assert sent_emails[0][1] == raw_code

    # Reset with code
    ok_reset, reset_msg = auth.reset_password("reset@example.com", raw_code, "newpass456")
    assert ok_reset is True

    # Old password fails, new password works
    ok_old, _, _ = auth.login_user("reset@example.com", "oldpass123")
    assert ok_old is False
    ok_new, _, _ = auth.login_user("reset@example.com", "newpass456")
    assert ok_new is True

    # Code cannot be reused
    ok_reuse, _ = auth.reset_password("reset@example.com", raw_code, "another789")
    assert ok_reuse is False


def test_password_reset_by_mobile_number(monkeypatch):
    repo = MemoryRepository()
    auth = AuthService(repo)
    auth.register_user("smsreset", "sms@example.com", "oldpass123", phone_number="+919988776655")

    sent_sms = []
    monkeypatch.setattr(
        ResetDeliveryService,
        "send_sms_code",
        staticmethod(lambda to_phone, code, username: sent_sms.append((to_phone, code, username)) or True),
    )

    valid, msg, raw_code = auth.request_password_reset("+91 99887 76655", channel="sms")
    assert valid is True
    assert msg == GENERIC_RESET_MESSAGE
    assert len(sent_sms) == 1
    assert sent_sms[0][0] == "+919988776655"
    assert sent_sms[0][1] == raw_code

    ok_reset, _ = auth.reset_password("+919988776655", raw_code, "brandnew99")
    assert ok_reset is True

    ok_new, _, _ = auth.login_user("+919988776655", "brandnew99")
    assert ok_new is True


def test_password_reset_enumeration_lockout_and_expiry(monkeypatch):
    repo = MemoryRepository()
    auth = AuthService(repo)
    _, _, user = auth.register_user("lockuser", "lock@example.com", "pass1234", phone_number="+14155550199")

    monkeypatch.setattr(ResetDeliveryService, "send_email_code", staticmethod(lambda *a, **kw: True))

    # Unknown email returns generic success without exposing existence
    valid_unk, msg_unk, code_unk = auth.request_password_reset("nobody@example.com")
    assert valid_unk is True
    assert msg_unk == GENERIC_RESET_MESSAGE
    assert code_unk is None

    # Request valid code, then fail 5 times -> locks out
    _, _, code = auth.request_password_reset("lock@example.com")
    for _ in range(5):
        ok, _ = auth.reset_password("lock@example.com", "000000" if code != "000000" else "111111", "newpass123")
        assert ok is False

    # Even the real code is now rejected after lockout
    ok_after_lock, _ = auth.reset_password("lock@example.com", code, "newpass123")
    assert ok_after_lock is False

    # Expired code rejected
    _, _, code2 = auth.request_password_reset("lock@example.com")
    token = repo.get_latest_password_reset(user.user_id)
    token.expires_at = time.time() - 10
    repo.save_password_reset(token)
    ok_exp, exp_msg = auth.reset_password("lock@example.com", code2, "newpass123")
    assert ok_exp is False
    assert "expired" in exp_msg.lower()


def test_forgot_and_reset_http_endpoints_with_csrf(client, monkeypatch):
    captured = []
    monkeypatch.setattr(
        ResetDeliveryService,
        "send_sms_code",
        staticmethod(lambda to_phone, code, username: captured.append(code) or True),
    )

    client.get('/api/auth/me')
    csrf_token = client.get_cookie('csrf_token').value
    headers = {'X-CSRF-Token': csrf_token}

    # Register user with phone number
    reg = client.post('/api/auth/register', json={
        'username': 'HttpResetUser',
        'email': 'httpreset@example.com',
        'phone_number': '+15559998888',
        'password': 'oldpassword'
    }, headers=headers)
    assert reg.status_code == 201

    # Missing CSRF blocked
    res_nocsrf = client.post('/api/auth/forgot-password', json={'identifier': '+15559998888'})
    assert res_nocsrf.status_code == 403

    # Request reset code via mobile number
    res_forgot = client.post('/api/auth/forgot-password', json={'identifier': '+15559998888'}, headers=headers)
    assert res_forgot.status_code == 200
    assert len(captured) == 1

    # Reset password with OTP
    res_reset = client.post('/api/auth/reset-password', json={
        'identifier': '+15559998888',
        'code': captured[0],
        'new_password': 'newpassword99'
    }, headers=headers)
    assert res_reset.status_code == 200

    # Login with new password
    res_login = client.post('/api/auth/login', json={
        'username_or_email': '+15559998888',
        'password': 'newpassword99'
    }, headers=headers)
    assert res_login.status_code == 200


def test_seo_routes_security_headers_and_rate_limiting(app, client):
    # Landing page SEO tags & security headers
    landing = client.get('/')
    assert landing.status_code == 200
    assert b'application/ld+json' in landing.data
    assert b'rel="canonical"' in landing.data
    assert b'property="og:title"' in landing.data
    assert b'id="forgotPasswordModal"' in landing.data
    assert landing.headers.get('X-Content-Type-Options') == 'nosniff'
    assert landing.headers.get('X-Frame-Options') == 'SAMEORIGIN'

    # Optional Google Search Console verification tag renders when configured
    app.config['GOOGLE_SITE_VERIFICATION'] = 'test-gsc-token-123'
    landing_gsc = client.get('/')
    assert b'name="google-site-verification" content="test-gsc-token-123"' in landing_gsc.data
    app.config['GOOGLE_SITE_VERIFICATION'] = ''

    # Private pages marked noindex
    assert b'noindex, nofollow' in client.get('/dashboard').data
    assert b'noindex, nofollow' in client.get('/history').data

    # robots.txt & sitemap.xml
    robots = client.get('/robots.txt')
    assert robots.status_code == 200
    assert b'Sitemap:' in robots.data
    assert b'Disallow: /session/' in robots.data

    sitemap = client.get('/sitemap.xml')
    assert sitemap.status_code == 200
    assert b'<urlset' in sitemap.data

    # Rate limiting enforced when flag is enabled
    app.config['ENFORCE_RATE_LIMIT_IN_TESTS'] = True
    rate_limiter._hits.clear()
    client.get('/api/auth/me')
    csrf_token = client.get_cookie('csrf_token').value
    headers = {'X-CSRF-Token': csrf_token}

    for _ in range(5):
        r = client.post('/api/auth/forgot-password', json={'identifier': 'rate@example.com'}, headers=headers)
        assert r.status_code == 200

    r_limited = client.post('/api/auth/forgot-password', json={'identifier': 'rate@example.com'}, headers=headers)
    assert r_limited.status_code == 429
    assert 'Retry-After' in r_limited.headers
    app.config['ENFORCE_RATE_LIMIT_IN_TESTS'] = False
