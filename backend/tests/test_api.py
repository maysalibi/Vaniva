
import os
from pathlib import Path
from fastapi.testclient import TestClient

# Use temp data dir before importing app
os.environ['VANIVA_DATA_DIR'] = str((Path(__file__).resolve().parents[2] / 'data_test').resolve())
db_path = Path(os.environ['VANIVA_DATA_DIR']) / 'vaniva.db'
if db_path.exists():
    db_path.unlink()

from app.main import app  # noqa: E402


def auth_headers(client):
    token = client.get('/api/meta').json()['local_auth_token']
    return {'X-Vaniva-Token': token}


def test_health():
    with TestClient(app) as client:
        r = client.get('/api/health')
        assert r.status_code == 200
        assert r.json()['ok'] is True


def test_meta_and_auth():
    with TestClient(app) as client:
        r = client.get('/api/meta')
        assert r.status_code == 200
        token = r.json()['local_auth_token']
        r2 = client.get('/api/notes')
        assert r2.status_code == 401
        r3 = client.get('/api/notes', headers={'X-Vaniva-Token': token})
        assert r3.status_code == 200
        assert isinstance(r3.json(), list)


def test_note_crud():
    with TestClient(app) as client:
        h = auth_headers(client)
        r = client.post('/api/notes', json={'title': 'Research Ideas', 'content': 'AI and cybersecurity'}, headers=h)
        assert r.status_code == 200
        note = r.json()
        assert note['title'] == 'Research Ideas'
        r2 = client.get('/api/notes', headers=h)
        assert any(n['id'] == note['id'] for n in r2.json())
        r3 = client.patch(f"/api/notes/{note['id']}", json={'content': 'Updated'}, headers=h)
        assert r3.status_code == 200
        assert r3.json()['content'] == 'Updated'
        r4 = client.delete(f"/api/notes/{note['id']}", headers=h)
        assert r4.status_code == 200


def test_chat_creates_note():
    with TestClient(app) as client:
        h = auth_headers(client)
        r = client.post('/api/chat', json={'message': "Crée une note appelée Idées stage et écris: IA cybersécurité"}, headers=h)
        assert r.status_code == 200
        data = r.json()
        assert data['intent'] == 'create_note'
        assert any(a['action'] == 'create_note' and a['ok'] for a in data['actions'])
        notes = client.get('/api/notes', headers=h).json()
        assert any(n['title'] == 'Idées stage' for n in notes)


def test_chat_time():
    with TestClient(app) as client:
        h = auth_headers(client)
        r = client.post('/api/chat', json={'message': 'Quelle heure est-il ?'}, headers=h)
        assert r.status_code == 200
        data = r.json()
        assert data['intent'] == 'get_time'
        assert "Il est" in data['reply'] or ':' in data['reply']


def test_reminder_due_and_complete():
    with TestClient(app) as client:
        h = auth_headers(client)
        # create a past-due reminder
        r = client.post('/api/reminders', json={'title': 'Test due', 'due_at': '2000-01-01T09:00:00', 'timezone': 'UTC'}, headers=h)
        assert r.status_code == 200
        rid = r.json()['id']
        due = client.get('/api/reminders/due', headers=h)
        assert due.status_code == 200
        assert any(x['id'] == rid for x in due.json())
        done = client.post(f'/api/reminders/{rid}/complete', headers=h)
        assert done.status_code == 200
        assert done.json()['status'] == 'done'
        due2 = client.get('/api/reminders/due', headers=h)
        assert all(x['id'] != rid for x in due2.json())


def test_setup_status():
    with TestClient(app) as client:
        r = client.get('/api/setup/status')
        assert r.status_code == 200
        data = r.json()
        assert data['ok'] is True
        assert 'checks' in data
