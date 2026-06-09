"""
============================================================
pytest 全局 fixtures 与配置
============================================================
职责：
  - 将 backend 目录加入 sys.path，使测试能够导入业务模块
  - 提供临时 SQLite 数据库 fixture（每个测试函数独立）
  - 提供已初始化的 DatabaseManager 与各 Service 实例 fixture
  - 提供共享样例数据 fixture（学生 / 课程 / 成绩）
============================================================
"""

import os
import sys
import tempfile
import shutil

import pytest

# ---- 1. 将 backend/ 加入 sys.path，使测试可直接 import ----
TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(TESTS_DIR)
BACKEND_DIR = os.path.join(PROJECT_ROOT, "backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

# 此处导入必须在 sys.path 设置之后
from database.db_manager import DatabaseManager  # noqa: E402
from services.student_service import StudentService  # noqa: E402
from services.course_service import CourseService  # noqa: E402
from services.grade_service import GradeService  # noqa: E402
from services.log_service import LogService  # noqa: E402


# ============================================================
# 临时数据库相关 fixture
# ============================================================

@pytest.fixture
def tmp_db_path(tmp_path):
    """
    每个测试函数提供一个独立的临时 SQLite 数据库文件路径
    使用 pytest 内置 tmp_path，测试结束后自动清理
    """
    db_file = tmp_path / "test_student_grade.db"
    return str(db_file)


@pytest.fixture
def db_manager(tmp_db_path):
    """
    已初始化好表结构的真实 SQLite 数据库管理器
    严禁 mock；每次测试使用全新的临时数据库文件
    """
    manager = DatabaseManager(tmp_db_path)
    manager.initialize()
    return manager


@pytest.fixture
def student_service(db_manager):
    """学生服务实例 fixture"""
    return StudentService(db_manager)


@pytest.fixture
def course_service(db_manager):
    """课程服务实例 fixture"""
    return CourseService(db_manager)


@pytest.fixture
def grade_service(db_manager):
    """成绩服务实例 fixture"""
    return GradeService(db_manager)


@pytest.fixture
def log_service(db_manager):
    """日志服务实例 fixture"""
    return LogService(db_manager)


# ============================================================
# 样例数据 fixture
# ============================================================

@pytest.fixture
def sample_student():
    """单个合法学生数据"""
    return {
        "student_id": "2024001",
        "name": "张三",
        "gender": "男",
        "class_name": "计算机一班",
        "birth_date": "2005-01-01",
        "phone": "13800138000",
        "email": "zhangsan@example.com",
    }


@pytest.fixture
def sample_course():
    """单个合法课程数据"""
    return {
        "course_id": "C001",
        "course_name": "高等数学",
        "credits": 4.0,
        "teacher": "李教授",
        "semester": "2024-1",
    }


@pytest.fixture
def populated_services(student_service, course_service, grade_service):
    """
    预置一组完整测试数据：3 名学生 + 2 门课程 + 6 条成绩
    返回 (student_svc, course_svc, grade_svc) 三元组
    """
    students = [
        {"student_id": "2024001", "name": "张三", "gender": "男",
         "class_name": "计算机一班"},
        {"student_id": "2024002", "name": "李四", "gender": "女",
         "class_name": "计算机一班"},
        {"student_id": "2024003", "name": "王五", "gender": "男",
         "class_name": "计算机二班"},
    ]
    for stu in students:
        student_service.create(stu)

    courses = [
        {"course_id": "C001", "course_name": "高等数学", "credits": 4.0,
         "teacher": "李教授"},
        {"course_id": "C002", "course_name": "线性代数", "credits": 3.0,
         "teacher": "王教授"},
    ]
    for crs in courses:
        course_service.create(crs)

    # 录入成绩：覆盖及格、不及格、满分等场景
    grades = [
        {"student_id": "2024001", "course_id": "C001", "score": 90,
         "exam_type": "期末"},
        {"student_id": "2024002", "course_id": "C001", "score": 75,
         "exam_type": "期末"},
        {"student_id": "2024003", "course_id": "C001", "score": 55,
         "exam_type": "期末"},
        {"student_id": "2024001", "course_id": "C002", "score": 100,
         "exam_type": "期末"},
        {"student_id": "2024002", "course_id": "C002", "score": 60,
         "exam_type": "期末"},
        {"student_id": "2024003", "course_id": "C002", "score": 0,
         "exam_type": "期末"},
    ]
    for g in grades:
        grade_service.create(g)

    return student_service, course_service, grade_service
