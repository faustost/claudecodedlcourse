import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock
from app import app
from rag_system import RAGSystem

class TestAPI:
    
    @pytest.fixture
    def client(self):
        return TestClient(app)
        
    @pytest.fixture
    def mock_rag(self, monkeypatch):
        mock = MagicMock(spec=RAGSystem)
        mock.session_manager = MagicMock()
        mock.query.return_value = ("Test Answer", [{"title": "Source 1", "url": "http://example.com"}])
        mock.get_course_analytics.return_value = {"total_courses": 10, "course_titles": ["C1", "C2"]}
        mock.session_manager.create_session.return_value = "sess_123"
        
        # Patch the global rag_system instance in app
        monkeypatch.setattr("app.rag_system", mock)
        return mock
        
    def test_get_courses(self, client, mock_rag):
        response = client.get("/api/courses")
        assert response.status_code == 200
        data = response.json()
        assert data["total_courses"] == 10
        assert len(data["course_titles"]) == 2
        
    def test_query_endpoint(self, client, mock_rag):
        response = client.post("/api/query", json={"query": "hello"})
        assert response.status_code == 200
        data = response.json()
        assert data["answer"] == "Test Answer"
        assert len(data["sources"]) == 1
        assert data["session_id"] == "sess_123"
