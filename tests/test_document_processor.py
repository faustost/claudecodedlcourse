import pytest
from document_processor import DocumentProcessor
from models import Course, Lesson

class TestDocumentProcessor:
    
    @pytest.fixture
    def processor(self):
        return DocumentProcessor(chunk_size=50, chunk_overlap=10)

    def test_chunk_text_simple(self, processor):
        text = "This is a sentence. This is another sentence."
        chunks = processor.chunk_text(text)
        assert len(chunks) > 0
        assert "This is a sentence." in chunks[0]

    def test_chunk_text_overlap(self, processor):
        # Create a text that is definitely longer than chunk_size (50)
        # Assuming average sentence length ~15 chars, 4 sentences ~60 chars > 50
        text = "Sentence one. Sentence two. Sentence three. Sentence four."
        chunks = processor.chunk_text(text)
        assert len(chunks) > 1
        
    def test_process_course_document(self, processor, tmp_path):
        # Create a dummy file
        d = tmp_path / "course.txt"
        content = """Course Title: Test Course
Course Link: http://example.com
Course Instructor: Dr. Test

Lesson 1: Introduction
This is the intro content.

Lesson 2: Advanced Topic
This is the advanced content.
Lesson Link: http://example.com/lesson2
"""
        d.write_text(content, encoding="utf-8")
        
        course, chunks = processor.process_course_document(str(d))
        
        assert course.title == "Test Course"
        assert course.instructor == "Dr. Test"
        assert len(course.lessons) == 2
        assert course.lessons[0].title == "Introduction"
        assert course.lessons[1].lesson_link == "http://example.com/lesson2"
        assert len(chunks) > 0
        assert chunks[0].course_title == "Test Course"
