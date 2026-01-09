import pytest
import sys
import os
from unittest.mock import MagicMock

# Add backend to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))

from config import Config

@pytest.fixture
def test_config():
    return Config(
        ANTHROPIC_API_KEY="test_key",
        CHROMA_PATH="test_db",
        CHUNK_SIZE=100,
        CHUNK_OVERLAP=20,
        MAX_RESULTS=2,
        MAX_HISTORY=2
    )

@pytest.fixture
def mock_chroma_collection():
    collection = MagicMock()
    collection.count.return_value = 5
    collection.get.return_value = {
        "ids": ["course1"], 
        "metadatas": [{"title": "Test Course"}]
    }
    # Mock query response
    collection.query.return_value = {
        "ids": [["1"]],
        "documents": [["Test content"]],
        "metadatas": [[{"title": "Test Course", "lesson_number": 1, "source": "test.txt", "chunk_index": 0}]]
    }
    return collection

@pytest.fixture
def mock_chroma_client(monkeypatch, mock_chroma_collection):
    client = MagicMock()
    client.get_or_create_collection.return_value = mock_chroma_collection
    monkeypatch.setattr("chromadb.PersistentClient", MagicMock(return_value=client))
    return client

@pytest.fixture
def mock_anthropic(monkeypatch):
    client = MagicMock()
    mock_response = MagicMock()
    mock_content = MagicMock()
    mock_content.text = "Test response"
    mock_content.type = "text"
    mock_response.content = [mock_content]
    
    client.messages.create.return_value = mock_response
    monkeypatch.setattr("anthropic.Anthropic", MagicMock(return_value=client))
    return client

@pytest.fixture
def mock_sentence_transformer(monkeypatch):
    model = MagicMock()
    # Return a dummy embedding list
    model.encode.return_value = [[0.1] * 10] 
    monkeypatch.setattr("sentence_transformers.SentenceTransformer", MagicMock(return_value=model))
    return model
