"""
============================================================
集成测试 - 数据库与完整流程测试
============================================================
测试内容：
  - 使用临时 SQLite 数据库
  - 完整业务流程：创建学生→录入成绩→查询统计→导出数据
  - 数据一致性验证
============================================================
"""

import os
import sys
import tempfile
import pytest
import csv

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from database.db_manager import DatabaseManager
from services.student_service import StudentService
from services.grade_service import GradeService
from services.course_service import CourseService
from services.log_service import LogService
from utils.export_utils import export_to_csv, import_from_csv, export_to_excel, import_from_excel


@pytest.fixture
def temp_db_path():
    """创建临时数据库文件路径 fixture"""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    yield db_path
    if os.path.exists(db_path):
        os.unlink(db_path)


@pytest.fixture
def db_manager(temp_db_path):
    """数据库管理器 fixture"""
    db = DatabaseManager(temp_db_path)
    db.initialize()
    return db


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
def log_service(db_manager):
    return LogService(db_manager)


@pytest.fixture
def temp_dir():
    """临时目录 fixture 用于导出文件"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


# ============================================================
# 完整业务流程集成测试
# ============================================================

class TestFullWorkflow:
    """完整业务流程集成测试类"""

    def test_should_complete_full_workflow_when_valid_data(
        self, student_service, course_service, grade_service, 
        log_service, temp_dir
    ):
        """测试：提供有效数据时应完成完整业务流程并保持数据一致性"""
        
        # ---------- 第1步：创建学生 ----------
        students_data = [
            {"student_id": "2024001", "name": "张三", "gender": "男", "class_name": "计算机1班", "phone": "13800138001", "email": "zhangsan@example.com"},
            {"student_id": "2024002", "name": "李四", "gender": "女", "class_name": "计算机1班", "phone": "13800138002", "email": "lisi@example.com"},
            {"student_id": "2024003", "name": "王五", "gender": "男", "class_name": "计算机1班", "phone": "13800138003", "email": "wangwu@example.com"},
        ]
        
        for student in students_data:
            student_service.create(student)
            log_service.log("学生管理", "增加", f"新增学生: {student['student_id']}")
        
        students = student_service.get_all()
        assert len(students) == 3
        
        # ---------- 第2步：创建课程 ----------
        courses_data = [
            {"course_id": "C001", "course_name": "高等数学", "credits": 4.0, "teacher": "张老师", "semester": "2024-2025-1"},
            {"course_id": "C002", "course_name": "Python程序设计", "credits": 3.0, "teacher": "李老师", "semester": "2024-2025-1"},
        ]
        
        for course in courses_data:
            course_service.create(course)
            log_service.log("课程管理", "增加", f"新增课程: {course['course_id']}")
        
        courses = course_service.get_all()
        assert len(courses) == 2
        
        # ---------- 第3步：录入成绩 ----------
        grades_data = [
            {"student_id": "2024001", "course_id": "C001", "score": 85, "exam_type": "期末"},
            {"student_id": "2024002", "course_id": "C001", "score": 92, "exam_type": "期末"},
            {"student_id": "2024003", "course_id": "C001", "score": 58, "exam_type": "期末"},
            {"student_id": "2024001", "course_id": "C002", "score": 78, "exam_type": "期末"},
            {"student_id": "2024002", "course_id": "C002", "score": 95, "exam_type": "期末"},
            {"student_id": "2024003", "course_id": "C002", "score": 45, "exam_type": "期末"},
        ]
        
        for grade in grades_data:
            grade_service.create(grade)
            log_service.log("成绩管理", "增加", f"录入成绩: {grade['student_id']}/{grade['course_id']}")
        
        grades = grade_service.get_all()
        assert len(grades) == 6
        
        # ---------- 第4步：查询统计验证 ----------
        stats = grade_service.get_statistics()
        assert stats["total_count"] == 6
        assert stats["avg_score"] == 75.5
        assert stats["max_score"] == 95
        assert stats["min_score"] == 45
        assert stats["pass_count"] == 4
        assert stats["pass_rate"] == 66.67
        
        math_stats = grade_service.get_statistics(course_id="C001")
        assert math_stats["total_count"] == 3
        assert math_stats["avg_score"] == 78.33
        assert math_stats["max_score"] == 92
        assert math_stats["min_score"] == 58
        assert math_stats["pass_count"] == 2
        assert math_stats["pass_rate"] == 66.67
        
        student_grades = grade_service.get_by_student("2024001")
        assert len(student_grades) == 2
        
        # ---------- 第5步：修改成绩并验证日志 ----------
        grade_to_update = grade_service.search("2024003 C001".split()[0])[0]
        old_score = grade_to_update["score"]
        
        grade_service.update(grade_to_update["id"], 61)
        
        updated_grade = grade_service.get_by_id(grade_to_update["id"])
        assert updated_grade["score"] == 61
        
        logs = grade_service.get_grade_logs(grade_to_update["id"])
        assert len(logs) >= 2
        
        change_logs = [log for log in logs if log["operation"] == "修改"]
        assert len(change_logs) >= 1
        assert change_logs[0]["old_score"] == old_score
        assert change_logs[0]["new_score"] == 61
        
        # ---------- 第6步：验证更新后的统计 ----------
        updated_stats = grade_service.get_statistics(course_id="C001")
        assert updated_stats["pass_count"] == 3
        assert updated_stats["pass_rate"] == 100.0
        
        # ---------- 第7步：导出数据 ----------
        csv_path = os.path.join(temp_dir, "students.csv")
        headers = ["student_id", "name", "gender", "class_name", "phone", "email"]
        names = ["学号", "姓名", "性别", "班级", "联系电话", "邮箱"]
        
        export_success = export_to_csv(students, headers, names, csv_path)
        assert export_success
        assert os.path.exists(csv_path)
        assert os.path.getsize(csv_path) > 0
        
        # ---------- 第8步：验证导出数据一致性 ----------
        imported = import_from_csv(csv_path, headers)
        assert len(imported) == 3
        
        for i, student in enumerate(students_data):
            assert imported[i]["student_id"] == student["student_id"]
            assert imported[i]["name"] == student["name"]
            assert imported[i]["gender"] == student["gender"]
            assert imported[i]["class_name"] == student["class_name"]
        
        # ---------- 第9步：导出 Excel 并验证 ----------
        excel_path = os.path.join(temp_dir, "grades.xlsx")
        grade_headers = ["student_id", "course_id", "score", "exam_type"]
        grade_names = ["学号", "课程号", "成绩", "考试类型"]
        
        grade_list = grade_service.get_all()
        excel_success = export_to_excel(grade_list, grade_headers, grade_names, excel_path, "成绩")
        assert excel_success
        assert os.path.exists(excel_path)
        assert os.path.getsize(excel_path) > 0
        
        imported_excel = import_from_excel(excel_path, grade_headers)
        assert len(imported_excel) == len(grade_list)
        
        # ---------- 第10步：验证系统日志 ----------
        system_logs = log_service.get_all()
        assert len(system_logs) >= 9
        
        student_logs = log_service.search(module="学生管理")
        assert len(student_logs) == 3
        
        grade_logs = log_service.search(module="成绩管理")
        assert len(grade_logs) >= 6

    def test_should_cascade_delete_when_student_deleted(
        self, student_service, course_service, grade_service
    ):
        """测试：删除学生时应级联删除关联的成绩"""
        
        student_service.create({"student_id": "S001", "name": "测试学生"})
        course_service.create({"course_id": "C001", "course_name": "测试课程", "credits": 3.0})
        grade_service.create({
            "student_id": "S001",
            "course_id": "C001",
            "score": 80,
            "exam_type": "期末"
        })
        
        assert len(grade_service.get_by_student("S001")) == 1
        
        student_service.delete("S001")
        
        assert student_service.get_by_id("S001") is None
        assert len(grade_service.get_by_student("S001")) == 0

    def test_should_maintain_transaction_consistency_when_error_occurs(
        self, student_service, db_manager
    ):
        """测试：发生错误时应保持事务一致性"""
        
        student_service.create({"student_id": "S001", "name": "学生1"})
        
        try:
            with db_manager.transaction() as conn:
                conn.execute("INSERT INTO students (student_id, name) VALUES (?, ?)", ("S002", "学生2"))
                conn.execute("INSERT INTO students (student_id, name) VALUES (?, ?)", ("S001", "重复"))
        except Exception:
            pass
        
        students = student_service.get_all()
        assert len(students) == 1
        assert student_service.get_by_id("S002") is None

    def test_should_batch_create_students_with_mixed_results(
        self, student_service
    ):
        """测试：批量创建学生时应正确统计成功和失败数量"""
        
        records = [
            {"student_id": "S001", "name": "学生1"},
            {"student_id": "S002", "name": "学生2"},
            {"student_id": "S001", "name": "重复学生"},
            {"student_id": "S003", "name": "学生3"},
            {"student_id": "", "name": "无学号"},
        ]
        
        success, fail, errors = student_service.batch_create(records)
        
        assert success == 3
        assert fail == 2
        assert len(errors) == 2
        
        students = student_service.get_all()
        assert len(students) == 3


# ============================================================
# 搜索功能集成测试
# ============================================================

class TestSearchFunctionality:
    """搜索功能集成测试类"""

    @pytest.fixture(autouse=True)
    def setup_test_data(self, student_service, course_service, grade_service):
        """预置测试数据"""
        student_service.create({"student_id": "2024001", "name": "张三", "class_name": "计算机1班"})
        student_service.create({"student_id": "2024002", "name": "李四", "class_name": "软件1班"})
        student_service.create({"student_id": "2024003", "name": "王五", "class_name": "计算机2班"})
        
        course_service.create({"course_id": "C001", "course_name": "高等数学", "credits": 4.0})
        course_service.create({"course_id": "C002", "course_name": "Python编程", "credits": 3.0})
        
        grade_service.create({"student_id": "2024001", "course_id": "C001", "score": 85, "exam_type": "期末"})
        grade_service.create({"student_id": "2024002", "course_id": "C001", "score": 90, "exam_type": "期末"})
        grade_service.create({"student_id": "2024001", "course_id": "C002", "score": 75, "exam_type": "期末"})

    def test_should_search_students_by_multiple_fields(self, student_service):
        """测试：应能按学号、姓名、班级等多个字段搜索学生"""
        results = student_service.search("2024001")
        assert len(results) == 1
        assert results[0]["name"] == "张三"
        
        results = student_service.search("张")
        assert len(results) == 1
        assert results[0]["student_id"] == "2024001"
        
        results = student_service.search("计算机")
        assert len(results) == 2

    def test_should_search_grades_by_student_and_course(self, grade_service):
        """测试：应能按学生和课程信息搜索成绩"""
        results = grade_service.search("张三")
        assert len(results) == 2
        
        results = grade_service.search("高等数学")
        assert len(results) == 2
        
        results = grade_service.search("C002")
        assert len(results) == 1
        assert results[0]["student_name"] == "张三"

    def test_should_return_empty_when_no_match(self, student_service, grade_service):
        """测试：无匹配时应返回空列表"""
        results = student_service.search("不存在的学生")
        assert len(results) == 0
        
        results = grade_service.search("不存在的课程")
        assert len(results) == 0


# ============================================================
# 数据导出导入集成测试
# ============================================================

class TestDataExportImport:
    """数据导出导入集成测试类"""

    @pytest.fixture(autouse=True)
    def setup_data(self, student_service):
        """预置测试数据"""
        self.student_svc = student_service
        self.test_data = [
            {"student_id": "S001", "name": "学生1", "gender": "男", "class_name": "班级1"},
            {"student_id": "S002", "name": "学生2", "gender": "女", "class_name": "班级2"},
            {"student_id": "S003", "name": "学生3", "gender": "男", "class_name": "班级1"},
        ]
        for student in self.test_data:
            student_service.create(student)

    def test_should_export_and_import_csv_consistently(self, temp_dir):
        """测试：CSV 导出和导入应保持数据一致性"""
        headers = ["student_id", "name", "gender", "class_name"]
        names = ["学号", "姓名", "性别", "班级"]
        
        filepath = os.path.join(temp_dir, "test.csv")
        data = self.student_svc.get_all()
        
        success = export_to_csv(data, headers, names, filepath)
        assert success
        assert os.path.exists(filepath)
        
        imported = import_from_csv(filepath, headers)
        assert len(imported) == len(data)
        
        for i, original in enumerate(data):
            assert imported[i]["student_id"] == original["student_id"]
            assert imported[i]["name"] == original["name"]
            assert imported[i]["gender"] == original["gender"]
            assert imported[i]["class_name"] == original["class_name"]

    def test_should_export_and_import_excel_consistently(self, temp_dir):
        """测试：Excel 导出和导入应保持数据一致性"""
        headers = ["student_id", "name", "gender", "class_name"]
        names = ["学号", "姓名", "性别", "班级"]
        
        filepath = os.path.join(temp_dir, "test.xlsx")
        data = self.student_svc.get_all()
        
        success = export_to_excel(data, headers, names, filepath, "学生")
        assert success
        assert os.path.exists(filepath)
        
        imported = import_from_excel(filepath, headers)
        assert len(imported) == len(data)
        
        for i, original in enumerate(data):
            assert imported[i]["student_id"] == original["student_id"]
            assert imported[i]["name"] == original["name"]
            assert imported[i]["gender"] == original["gender"]
            assert imported[i]["class_name"] == original["class_name"]

    def test_should_handle_empty_data_export(self, temp_dir):
        """测试：空数据导出时应正确处理"""
        empty_student_svc = StudentService(DatabaseManager(":memory:"))
        empty_student_svc.db.initialize()
        
        headers = ["student_id", "name"]
        names = ["学号", "姓名"]
        filepath = os.path.join(temp_dir, "empty.csv")
        
        success = export_to_csv([], headers, names, filepath)
        assert success
        assert os.path.exists(filepath)
