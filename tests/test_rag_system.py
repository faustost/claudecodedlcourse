import pytest
from unittest.mock import MagicMock
from rag_system import RAGSystem

class TestRAGSystem:
    
    @pytest.fixture
    def rag_system(self, test_config, mock_chroma_client, mock_anthropic, mock_sentence_transformer):
        # Initialize RAGSystem
        # Note: VectorStore uses SentenceTransformer internally, which we mocked via sys.modules patch or similar
        # But we used monkeypatch on the class, so it should be fine.
        return RAGSystem(test_config)
    
    def test_initialization(self, rag_system):
        assert rag_system is not None
        assert rag_system.vector_store is not None
        assert rag_system.ai_generator is not None
        
    def test_add_course_document(self, rag_system, tmp_path):
        # Create a dummy file
        d = tmp_path / "test_course.txt"
        d.write_text("Course Title: Test\nLesson 1: Intro\nContent", encoding="utf-8")
        
        course, count = rag_system.add_course_document(str(d))
        
        assert course is not None
        assert count > 0
        assert course.title == "Test"
        
        # Verify vector store interaction via the mocked client inside it
        # rag_system.vector_store.course_catalog and course_content are the mocked collections
        assert rag_system.vector_store.course_catalog.add.called or rag_system.vector_store.course_catalog.upsert.called
        assert rag_system.vector_store.course_content.add.called or rag_system.vector_store.course_content.upsert.called
    
    def test_query(self, rag_system):
        query = "What is this?"
        # Mock the tool manager or just rely on the AI mock returning text immediately (no tool use)
        response, sources = rag_system.query(query, session_id="test_session")
        
        assert response == "Test response"
        # Since our mock AI response is just text, no tools are called, so sources should be empty
        assert isinstance(sources, list)
        
        # Verify history was updated
        history = rag_system.session_manager.get_conversation_history("test_session")
        assert len(history) > 0
