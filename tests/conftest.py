import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from database.db_manager import DatabaseManager
from services.student_service import StudentService
from services.course_service import CourseService
from services.grade_service import GradeService


@pytest.fixture
def tmp_db_path(tmp_path):
    return str(tmp_path / "test_grade.db")


@pytest.fixture
def db_manager(tmp_db_path):
    manager = DatabaseManager(tmp_db_path)
    manager.initialize()
    return manager


@pytest.fixture
def student_svc(db_manager):
    return StudentService(db_manager)


@pytest.fixture
def course_svc(db_manager):
    return CourseService(db_manager)


@pytest.fixture
def grade_svc(db_manager):
    return GradeService(db_manager)


@pytest.fixture
def sample_students(student_svc):
    students = [
        {"student_id": "2024001", "name": "张三", "gender": "男", "class_name": "计科1班"},
        {"student_id": "2024002", "name": "李四", "gender": "女", "class_name": "计科1班"},
        {"student_id": "2024003", "name": "王五", "gender": "男", "class_name": "计科2班"},
    ]
    for s in students:
        student_svc.create(s)
    return students


@pytest.fixture
def sample_courses(course_svc):
    courses = [
        {"course_id": "CS101", "course_name": "计算机基础", "credits": 3.0, "teacher": "赵老师"},
        {"course_id": "MA101", "course_name": "高等数学", "credits": 4.0, "teacher": "钱老师"},
    ]
    for c in courses:
        course_svc.create(c)
    return courses
