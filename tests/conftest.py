import sys
import os
import tempfile
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from database.db_manager import DatabaseManager
from services.student_service import StudentService
from services.course_service import CourseService
from services.grade_service import GradeService
from services.log_service import LogService


@pytest.fixture
def temp_db():
    """创建临时 SQLite 数据库"""
    fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    try:
        db = DatabaseManager(db_path)
        db.initialize()
        yield db
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)


@pytest.fixture
def student_service(temp_db):
    """创建学生服务实例"""
    return StudentService(temp_db)


@pytest.fixture
def course_service(temp_db):
    """创建课程服务实例"""
    return CourseService(temp_db)


@pytest.fixture
def grade_service(temp_db):
    """创建成绩服务实例"""
    return GradeService(temp_db)


@pytest.fixture
def log_service(temp_db):
    """创建日志服务实例"""
    return LogService(temp_db)
