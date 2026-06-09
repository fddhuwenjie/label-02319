import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from database.db_manager import DatabaseManager
from services.student_service import StudentService
from services.course_service import CourseService
from services.grade_service import GradeService
from services.log_service import LogService


@pytest.fixture
def db_manager(tmp_path):
    db_path = str(tmp_path / "test.db")
    db = DatabaseManager(db_path)
    db.initialize()
    yield db
    if os.path.exists(db_path):
        os.remove(db_path)


@pytest.fixture
def student_service(db_manager):
    return StudentService(db_manager)


@pytest.fixture
def course_service(db_manager):
    return CourseService(db_manager)


@pytest.fixture
def grade_service(db_manager):
    return GradeService(db_manager)


@pytest.fixture
def sample_student(student_service):
    data = {
        "student_id": "2024001",
        "name": "张三",
        "gender": "男",
        "class_name": "计算机1班",
        "birth_date": "2005-01-15",
        "phone": "13800138001",
        "email": "zhangsan@example.com",
    }
    student_service.create(data)
    return data


@pytest.fixture
def sample_course(course_service):
    data = {
        "course_id": "CS101",
        "course_name": "高等数学",
        "credits": 4.0,
        "teacher": "李老师",
        "semester": "2024春",
    }
    course_service.create(data)
    return data
