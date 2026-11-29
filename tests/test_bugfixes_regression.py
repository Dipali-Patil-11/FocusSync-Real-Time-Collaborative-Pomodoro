import pytest
from app import create_app, socketio
from app.models.history import UserSessionHistory
from app.repositories.memory_repo import MemoryRepository
from app.repositories.postgres_repo import PostgresRepository
from app.services.history_service import HistoryService
from app.services.presence_service import PresenceService
from app.services.session_service import SessionService
from app.services.timer_service import TimerService
from app.utilities.constants import TimerMode


@pytest.fixture
def app():
    app = create_app()
    app.config['TESTING'] = True
    return app


@pytest.fixture
def client(app):
    with app.test_client() as client:
        yield client


def test_duplicate_timer_complete_from_multiple_clients_only_transitions_once(app):
    client1 = socketio.test_client(app)
    client2 = socketio.test_client(app)

    with app.test_client() as http_client:
        http_client.get('/api/auth/me')
        csrf_token = http_client.get_cookie('csrf_token').value
        headers = {'X-CSRF-Token': csrf_token}

        rv = http_client.post('/api/sessions/create', json={"username": "Host"}, headers=headers)
        code = rv.get_json()["data"]["session_code"]
        token1 = rv.get_json()["data"]["participant_token"]

        rv2 = http_client.post('/api/sessions/join', json={"session_code": code, "username": "Guest"}, headers=headers)
        token2 = rv2.get_json()["data"]["participant_token"]

    client1.emit('join_session', {'session_code': code, 'username': 'Host', 'participant_token': token1})
    client2.emit('join_session', {'session_code': code, 'username': 'Guest', 'participant_token': token2})

    client1.emit('timer_start', {'session_code': code})
    state_events = [e for e in client1.get_received() if e['name'] == 'timer_start']
    timer_payload = state_events[-1]['args'][0]['timer']

    # Clear buffered events
    client2.get_received()

    # Both clients emit timer_complete for the exact same FOCUS run
    complete_payload = {
        'session_code': code,
        'mode': timer_payload['mode'],
        'target_end_time': timer_payload['target_end_time'],
    }
    client1.emit('timer_complete', complete_payload)
    client2.emit('timer_complete', complete_payload)

    rec1 = client1.get_received()
    comp_notifs = [e for e in rec1 if e['name'] == 'timer_completed_notification']
    assert len(comp_notifs) == 1
    assert comp_notifs[0]['args'][0]['mode'] == TimerMode.FOCUS.value

    # Timer should have transitioned once to SHORT_BREAK, not double-completed back to FOCUS
    from app.utilities.db import get_repository
    timer = get_repository().get_timer(code)
    assert timer.mode == TimerMode.SHORT_BREAK.value
    assert timer.completed_sessions == 1
    assert timer.total_focus_sessions == 1


def test_memory_presence_clears_sid_on_offline():
    repo = MemoryRepository()
    session_svc = SessionService(repo)
    presence_svc = PresenceService(repo)

    _, _, res = session_svc.create_session("Alice")
    token = res["participant_token"]

    p_on = presence_svc.set_online(token, "sid-123")
    assert p_on.is_online is True
    assert p_on.sid == "sid-123"

    p_off = presence_svc.set_offline_by_sid("sid-123")
    assert p_off is not None
    assert p_off.is_online is False
    assert p_off.sid is None
    assert repo.get_participant_by_sid("sid-123") is None


def test_postgres_repo_get_participant_by_sid_includes_user_id_and_clears_sid(monkeypatch):
    executed = []

    class FakeCursor:
        def __init__(self, row=None):
            self.row = row
            self.rowcount = 1

        def execute(self, sql, params=None):
            executed.append((sql, params))

        def fetchone(self):
            return self.row

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    class FakeConn:
        def __init__(self, row):
            self.row = row

        def cursor(self, row_factory=None):
            return FakeCursor(self.row)

        def close(self):
            pass

    repo = PostgresRepository({'host': 'h', 'port': 5432, 'user': 'u', 'password': 'p', 'database': 'd'})
    sample_row = {
        'participant_token': 'tok-1',
        'session_code': 'ABC123',
        'user_id': 'user-99',
        'username': 'Alice',
        'slot': 1,
        'is_online': True,
        'sid': 'sid-99',
        'joined_at': '2026-01-01T00:00:00',
        'last_seen': '2026-01-01T00:00:00',
    }
    monkeypatch.setattr(repo, '_get_connection', lambda: FakeConn(sample_row))

    p = repo.get_participant_by_sid('sid-99')
    assert p is not None
    assert p.user_id == 'user-99'
    assert p.sid == 'sid-99'

    updated = repo.update_participant_presence('tok-1', is_online=False, sid=None)
    assert updated is not None
    assert updated.is_online is False
    assert updated.sid is None


def test_dashboard_aggregates_more_than_50_sessions():
    repo = MemoryRepository()
    history_svc = HistoryService(repo)

    for i in range(65):
        repo.save_user_history(
            UserSessionHistory(
                user_id="u_many",
                session_code=f"S{i:05d}",
                session_id=f"sid-{i}",
                focus_sessions_completed=2,
                focus_time_seconds=3000,
                cycles_completed=1 if i % 2 == 0 else 0,
            )
        )

    dash = history_svc.get_user_dashboard("u_many")
    assert dash["total_rooms_joined"] == 65
    assert dash["total_focus_sessions"] == 130
    assert dash["total_focus_time_seconds"] == 65 * 3000
    assert dash["total_completed_cycles"] == 33
    assert len(dash["recent_sessions"]) == 5


def test_dashboard_history_routes_and_endpoints(client):
    # Pages render
    assert client.get('/dashboard').status_code == 200
    assert client.get('/history').status_code == 200

    # Unauthenticated API calls return 401
    assert client.get('/api/user/dashboard').status_code == 401
    assert client.get('/api/user/history').status_code == 401

    # Register & verify authenticated dashboard/history endpoints
    client.get('/api/auth/me')
    csrf_token = client.get_cookie('csrf_token').value
    headers = {'X-CSRF-Token': csrf_token}

    reg = client.post('/api/auth/register', json={
        'username': 'DashUser',
        'email': 'dash@example.com',
        'password': 'password123'
    }, headers=headers)
    assert reg.status_code == 201

    client.post('/api/sessions/create', json={'username': 'DashUser'}, headers=headers)

    dash_res = client.get('/api/user/dashboard')
    assert dash_res.status_code == 200
    assert dash_res.get_json()['data']['total_rooms_joined'] == 1

    hist_res = client.get('/api/user/history')
    assert hist_res.status_code == 200
    assert len(hist_res.get_json()['data']['history']) == 1


def test_auto_start_defaults_true_so_short_break_starts_directly():
    repo = MemoryRepository()
    session_svc = SessionService(repo)
    timer_svc = TimerService(repo)

    ok, _, data = session_svc.create_session("AutoUser")
    assert ok is True
    code = data["session_code"]
    assert data["settings"]["auto_start"] is True

    _, _, timer, completed_mode, next_mode, auto_started = timer_svc.complete_timer(code)
    assert completed_mode == TimerMode.FOCUS.value
    assert next_mode == TimerMode.SHORT_BREAK.value
    assert auto_started is True
    assert timer.status == "RUNNING"
    assert timer.target_end_time is not None


def test_session_ui_has_zen_mode_and_auth_nav_and_history_pagination(client):
    client.get('/api/auth/me')
    csrf_token = client.get_cookie('csrf_token').value
    res = client.post('/api/sessions/create', json={'username': 'ZenUser'}, headers={'X-CSRF-Token': csrf_token})
    code = res.get_json()['data']['session_code']

    session_page = client.get(f'/session/{code}')
    assert session_page.status_code == 200
    assert b'id="session-auth-nav"' in session_page.data
    assert b'id="session-side-column"' in session_page.data
    assert b'id="setting-auto-start" checked' in session_page.data

    history_page = client.get('/history')
    assert history_page.status_code == 200
    assert b'id="history-pagination"' in history_page.data
    assert b'id="btn-history-next"' in history_page.data
