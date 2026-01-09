import os
import re
from typing import List, Tuple
from models import Course, Lesson, CourseChunk

class DocumentProcessor:
    """Processes course documents and extracts structured information"""
    
    def __init__(self, chunk_size: int, chunk_overlap: int):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def read_file(self, file_path: str) -> str:
        """Read content from file with UTF-8 encoding"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except UnicodeDecodeError:
            # If UTF-8 fails, try with error handling
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                return file.read()
    


    def chunk_text(self, text: str) -> List[str]:
        """Split text into sentence-based chunks with overlap using config settings"""
        
        # Clean up the text
        text = re.sub(r'\s+', ' ', text.strip())  # Normalize whitespace
        
        # Better sentence splitting that handles abbreviations
        # This regex looks for periods followed by whitespace and capital letters
        # but ignores common abbreviations
        sentence_endings = re.compile(r'(?<!\w\.\w.)(?<![A-Z][a-z]\.)(?<=\.|\!|\?)\s+(?=[A-Z])')
        sentences = sentence_endings.split(text)
        
        # Clean sentences
        sentences = [s.strip() for s in sentences if s.strip()]
        
        chunks = []
        i = 0
        
        while i < len(sentences):
            current_chunk = []
            current_size = 0
            
            # Build chunk starting from sentence i
            for j in range(i, len(sentences)):
                sentence = sentences[j]
                
                # Calculate size with space
                space_size = 1 if current_chunk else 0
                total_addition = len(sentence) + space_size
                
                # Check if adding this sentence would exceed chunk size
                if current_size + total_addition > self.chunk_size and current_chunk:
                    break
                
                current_chunk.append(sentence)
                current_size += total_addition
            
            # Add chunk if we have content
            if current_chunk:
                chunks.append(' '.join(current_chunk))
                
                # Calculate overlap for next chunk
                if hasattr(self, 'chunk_overlap') and self.chunk_overlap > 0:
                    # Find how many sentences to overlap
                    overlap_size = 0
                    overlap_sentences = 0
                    
                    # Count backwards from end of current chunk
                    for k in range(len(current_chunk) - 1, -1, -1):
                        sentence_len = len(current_chunk[k]) + (1 if k < len(current_chunk) - 1 else 0)
                        if overlap_size + sentence_len <= self.chunk_overlap:
                            overlap_size += sentence_len
                            overlap_sentences += 1
                        else:
                            break
                    
                    # Move start position considering overlap
                    next_start = i + len(current_chunk) - overlap_sentences
                    i = max(next_start, i + 1)  # Ensure we make progress
                else:
                    # No overlap - move to next sentence after current chunk
                    i += len(current_chunk)
            else:
                # No sentences fit, move to next
                i += 1
        
        return chunks




    
    def process_course_document(self, file_path: str) -> Tuple[Course, List[CourseChunk]]:
        """
        Process a course document with expected format:
        Course Title: [title]
        Course Link: [url]
        Course Instructor: [instructor]
        
        Following lines: Lesson markers and content
        """
        content = self.read_file(file_path)
        filename = os.path.basename(file_path)
        
        lines = content.split('\n')
        
        # Extract course metadata
        course_title = filename  # Default fallback
        course_link = None
        instructor_name = "Unknown"
        
        metadata_end_index = 0
        for i, line in enumerate(lines):
            line_strip = line.strip()
            if not line_strip:
                metadata_end_index = i + 1
                continue
            
            title_match = re.match(r'^Course Title:\s*(.+)$', line_strip, re.IGNORECASE)
            if title_match:
                course_title = title_match.group(1).strip()
                metadata_end_index = i + 1
                continue
                
            link_match = re.match(r'^Course Link:\s*(.+)$', line_strip, re.IGNORECASE)
            if link_match:
                course_link = link_match.group(1).strip()
                metadata_end_index = i + 1
                continue
                
            instructor_match = re.match(r'^Course Instructor:\s*(.+)$', line_strip, re.IGNORECASE)
            if instructor_match:
                instructor_name = instructor_match.group(1).strip()
                metadata_end_index = i + 1
                continue
            
            # If it doesn't match any metadata pattern, we've reached the content
            break
            
        # Create course object
        course = Course(
            title=course_title,
            course_link=course_link,
            instructor=instructor_name if instructor_name != "Unknown" else None
        )
        
        # Process lessons and create chunks
        course_chunks = []
        current_lesson_num = None
        lesson_title = None
        lesson_link = None
        lesson_content = []
        chunk_counter = 0
        
        def add_current_lesson():
            nonlocal chunk_counter
            if current_lesson_num is not None:
                lesson_text = '\n'.join(lesson_content).strip()
                if lesson_text or lesson_link:
                    # Add lesson to course
                    lesson = Lesson(
                        lesson_number=current_lesson_num,
                        title=lesson_title or f"Lesson {current_lesson_num}",
                        lesson_link=lesson_link
                    )
                    course.lessons.append(lesson)
                    
                    if lesson_text:
                        # Create chunks for this lesson
                        chunks = self.chunk_text(lesson_text)
                        for chunk in chunks:
                            # Add lesson context & course title
                            chunk_with_context = f"Course {course_title} Lesson {current_lesson_num} content: {chunk}"
                            
                            course_chunk = CourseChunk(
                                content=chunk_with_context,
                                course_title=course.title,
                                lesson_number=current_lesson_num,
                                chunk_index=chunk_counter
                            )
                            course_chunks.append(course_chunk)
                            chunk_counter += 1

        for line in lines[metadata_end_index:]:
            line_strip = line.strip()
            
            # Check for lesson markers (e.g., "Lesson 1: Introduction")
            lesson_match = re.match(r'^Lesson\s+(\d+):\s*(.+)$', line_strip, re.IGNORECASE)
            
            if lesson_match:
                # Process previous lesson if it exists
                add_current_lesson()
                
                # Start new lesson
                current_lesson_num = int(lesson_match.group(1))
                lesson_title = lesson_match.group(2).strip()
                lesson_link = None
                lesson_content = []
            else:
                # Check for lesson link
                link_match = re.match(r'^Lesson Link:\s*(.+)$', line_strip, re.IGNORECASE)
                if link_match:
                    lesson_link = link_match.group(1).strip()
                elif line_strip or lesson_content: # Add non-empty lines, or empty lines if we already have content
                    lesson_content.append(line)
        
        # Process the last lesson
        add_current_lesson()
        
        # If no lessons found, treat entire content as one document
        if not course_chunks:
            remaining_content = '\n'.join(lines[metadata_end_index:]).strip()
            if remaining_content:
                chunks = self.chunk_text(remaining_content)
                for chunk in chunks:
                    course_chunk = CourseChunk(
                        content=chunk,
                        course_title=course.title,
                        chunk_index=chunk_counter
                    )
                    course_chunks.append(course_chunk)
                    chunk_counter += 1
        
        return course, course_chunks
