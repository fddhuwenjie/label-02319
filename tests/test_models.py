"""
============================================================
单元测试 - 模型与业务逻辑测试
============================================================
测试内容：
  - 学生 CRUD 操作（含唯一约束错误处理）
  - 成绩统计计算（参数化测试覆盖边界情况）
  - 数据校验逻辑（学号、分数、必填字段等）
============================================================
"""

import os
import sys
import tempfile
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from database.db_manager import DatabaseManager
from services.student_service import StudentService
from services.grade_service import GradeService
from services.course_service import CourseService
from utils.validators import validate_email, validate_phone, validate_student_contacts


@pytest.fixture
def temp_db():
    """创建临时 SQLite 数据库 fixture"""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    
    db_manager = DatabaseManager(db_path)
    db_manager.initialize()
    
    yield db_manager
    
    if os.path.exists(db_path):
        os.unlink(db_path)


@pytest.fixture
def student_service(temp_db):
    """学生服务 fixture"""
    return StudentService(temp_db)


@pytest.fixture
def grade_service(temp_db):
    """成绩服务 fixture"""
    return GradeService(temp_db)


@pytest.fixture
def course_service(temp_db):
    """课程服务 fixture"""
    return CourseService(temp_db)


# ============================================================
# 学生 CRUD 测试
# ============================================================

class TestStudentCRUD:
    """学生 CRUD 操作测试类"""

    def test_should_create_student_when_valid_data(self, student_service):
        """测试：提供有效数据时应成功创建学生"""
        data = {
            "student_id": "2024001",
            "name": "张三",
            "gender": "男",
            "class_name": "计算机1班",
            "phone": "13800138000",
            "email": "zhangsan@example.com"
        }
        
        result = student_service.create(data)
        
        assert result > 0
        student = student_service.get_by_id("2024001")
        assert student is not None
        assert student["name"] == "张三"
        assert student["student_id"] == "2024001"

    def test_should_raise_error_when_duplicate_student_id(self, student_service):
        """测试：学号重复时应抛出 ValueError"""
        data = {
            "student_id": "2024001",
            "name": "张三"
        }
        student_service.create(data)
        
        duplicate_data = {
            "student_id": "2024001",
            "name": "李四"
        }
        
        with pytest.raises(ValueError, match="已存在"):
            student_service.create(duplicate_data)

    def test_should_raise_error_when_missing_required_fields(self, student_service):
        """测试：缺少必填字段时应抛出 ValueError"""
        data_without_id = {"name": "张三"}
        with pytest.raises(ValueError, match="学号和姓名为必填项"):
            student_service.create(data_without_id)
        
        data_without_name = {"student_id": "2024001"}
        with pytest.raises(ValueError, match="学号和姓名为必填项"):
            student_service.create(data_without_name)

    def test_should_get_all_students_when_multiple_records(self, student_service):
        """测试：存在多条记录时应返回所有学生"""
        for i in range(3):
            student_service.create({
                "student_id": f"202400{i+1}",
                "name": f"学生{i+1}"
            })
        
        students = student_service.get_all()
        assert len(students) == 3
        assert students[0]["student_id"] == "2024001"

    def test_should_update_student_when_valid_data(self, student_service):
        """测试：提供有效数据时应成功更新学生信息"""
        student_service.create({
            "student_id": "2024001",
            "name": "张三",
            "class_name": "计算机1班"
        })
        
        update_data = {
            "name": "张三丰",
            "class_name": "计算机2班"
        }
        affected = student_service.update("2024001", update_data)
        
        assert affected == 1
        student = student_service.get_by_id("2024001")
        assert student["name"] == "张三丰"
        assert student["class_name"] == "计算机2班"

    def test_should_delete_student_when_exists(self, student_service):
        """测试：学生存在时应成功删除"""
        student_service.create({
            "student_id": "2024001",
            "name": "张三"
        })
        
        affected = student_service.delete("2024001")
        
        assert affected == 1
        assert student_service.get_by_id("2024001") is None

    def test_should_return_none_when_student_not_exists(self, student_service):
        """测试：学生不存在时应返回 None"""
        student = student_service.get_by_id("9999999")
        assert student is None

    def test_should_search_students_when_keyword_matches(self, student_service):
        """测试：关键词匹配时应返回搜索结果"""
        student_service.create({"student_id": "2024001", "name": "张三", "class_name": "计算机1班"})
        student_service.create({"student_id": "2024002", "name": "李四", "class_name": "软件1班"})
        student_service.create({"student_id": "2024003", "name": "王五", "class_name": "计算机2班"})
        
        results = student_service.search("计算机")
        assert len(results) == 2
        
        results = student_service.search("张三")
        assert len(results) == 1
        assert results[0]["name"] == "张三"


# ============================================================
# 成绩统计测试
# ============================================================

class TestGradeStatistics:
    """成绩统计计算测试类"""

    @pytest.fixture(autouse=True)
    def setup_data(self, student_service, course_service, grade_service):
        """预置学生和课程数据"""
        self.student_svc = student_service
        self.course_svc = course_service
        self.grade_svc = grade_service
        
        self.student_svc.create({"student_id": "S001", "name": "学生1"})
        self.student_svc.create({"student_id": "S002", "name": "学生2"})
        self.student_svc.create({"student_id": "S003", "name": "学生3"})
        self.student_svc.create({"student_id": "S004", "name": "学生4"})
        self.student_svc.create({"student_id": "S005", "name": "学生5"})
        
        self.course_svc.create({
            "course_id": "C001",
            "course_name": "测试课程",
            "credits": 3.0
        })

    @pytest.mark.parametrize("scores, expected_avg, expected_max, expected_min, expected_pass_rate, expected_total", [
        ([], 0, None, None, 0, 0),
        ([85], 85.0, 85.0, 85.0, 100.0, 1),
        ([60, 70, 80, 90, 100], 80.0, 100.0, 60.0, 100.0, 5),
        ([0, 50, 59, 60, 100], 53.8, 100.0, 0.0, 40.0, 5),
        ([0, 0, 0], 0.0, 0.0, 0.0, 0.0, 3),
        ([59, 59, 59], 59.0, 59.0, 59.0, 0.0, 3),
        ([95, 98, 100], 97.67, 100.0, 95.0, 100.0, 3),
    ])
    def test_should_calculate_statistics_correctly_when_given_scores(
        self, scores, expected_avg, expected_max, expected_min, 
        expected_pass_rate, expected_total
    ):
        """测试：给定分数列表时应正确计算统计数据（参数化覆盖边界情况）"""
        student_ids = ["S001", "S002", "S003", "S004", "S005"]
        
        for i, score in enumerate(scores):
            self.grade_svc.create({
                "student_id": student_ids[i],
                "course_id": "C001",
                "score": score,
                "exam_type": "期末"
            })
        
        stats = self.grade_svc.get_statistics(course_id="C001")
        
        assert stats["total_count"] == expected_total
        
        if expected_total > 0:
            assert stats["avg_score"] == expected_avg
            assert stats["max_score"] == expected_max
            assert stats["min_score"] == expected_min
            assert stats["pass_rate"] == expected_pass_rate
        else:
            assert stats["avg_score"] == 0 or stats["avg_score"] is None
            assert stats["max_score"] is None
            assert stats["min_score"] is None
            assert stats["pass_rate"] == 0

    def test_should_exclude_invalid_grades_when_calculating_statistics(self):
        """测试：计算统计时应排除作废的成绩"""
        self.grade_svc.create({
            "student_id": "S001",
            "course_id": "C001",
            "score": 100,
            "exam_type": "期末"
        })
        grade_id = self.grade_svc.create({
            "student_id": "S002",
            "course_id": "C001",
            "score": 50,
            "exam_type": "期末"
        })
        
        stats_before = self.grade_svc.get_statistics(course_id="C001")
        assert stats_before["total_count"] == 2
        assert stats_before["avg_score"] == 75.0
        
        self.grade_svc.invalidate(grade_id)
        
        stats_after = self.grade_svc.get_statistics(course_id="C001")
        assert stats_after["total_count"] == 1
        assert stats_after["avg_score"] == 100.0
        assert stats_after["pass_rate"] == 100.0


# ============================================================
# 成绩 CRUD 与约束测试
# ============================================================

class TestGradeCRUD:
    """成绩 CRUD 与约束测试类"""

    @pytest.fixture(autouse=True)
    def setup_data(self, student_service, course_service, grade_service):
        """预置数据"""
        self.student_svc = student_service
        self.course_svc = course_service
        self.grade_svc = grade_service
        
        self.student_svc.create({"student_id": "S001", "name": "学生1"})
        self.course_svc.create({"course_id": "C001", "course_name": "课程1", "credits": 3.0})

    def test_should_create_grade_when_valid_data(self):
        """测试：有效数据时应成功录入成绩"""
        data = {
            "student_id": "S001",
            "course_id": "C001",
            "score": 85.5,
            "exam_type": "期末"
        }
        
        grade_id = self.grade_svc.create(data)
        assert grade_id > 0
        
        grade = self.grade_svc.get_by_id(grade_id)
        assert grade is not None
        assert grade["score"] == 85.5
        assert grade["is_valid"] == 1

    def test_should_raise_error_when_duplicate_grade(self):
        """测试：一人一课一类型重复时应抛出 ValueError"""
        data = {
            "student_id": "S001",
            "course_id": "C001",
            "score": 85,
            "exam_type": "期末"
        }
        self.grade_svc.create(data)
        
        with pytest.raises(ValueError, match="已存在"):
            self.grade_svc.create(data)

    def test_should_raise_error_when_score_out_of_range(self):
        """测试：分数超出 0-100 范围时应抛出 ValueError"""
        with pytest.raises(ValueError, match="0-100"):
            self.grade_svc.create({
                "student_id": "S001",
                "course_id": "C001",
                "score": -1,
                "exam_type": "期末"
            })
        
        with pytest.raises(ValueError, match="0-100"):
            self.grade_svc.create({
                "student_id": "S001",
                "course_id": "C001",
                "score": 101,
                "exam_type": "期末"
            })

    def test_should_invalidate_and_restore_grade(self):
        """测试：应能作废和恢复成绩"""
        grade_id = self.grade_svc.create({
            "student_id": "S001",
            "course_id": "C001",
            "score": 85,
            "exam_type": "期末"
        })
        
        affected = self.grade_svc.invalidate(grade_id)
        assert affected == 1
        grade = self.grade_svc.get_by_id(grade_id)
        assert grade["is_valid"] == 0
        
        affected = self.grade_svc.restore(grade_id)
        assert affected == 1
        grade = self.grade_svc.get_by_id(grade_id)
        assert grade["is_valid"] == 1

    def test_should_update_grade_and_log_change(self):
        """测试：修改成绩时应更新分数并记录日志"""
        grade_id = self.grade_svc.create({
            "student_id": "S001",
            "course_id": "C001",
            "score": 80,
            "exam_type": "期末"
        })
        
        affected = self.grade_svc.update(grade_id, 90)
        assert affected == 1
        
        grade = self.grade_svc.get_by_id(grade_id)
        assert grade["score"] == 90
        
        logs = self.grade_svc.get_grade_logs(grade_id)
        assert len(logs) >= 2
        change_logs = [log for log in logs if log["operation"] == "修改"]
        assert len(change_logs) >= 1
        assert change_logs[0]["old_score"] == 80
        assert change_logs[0]["new_score"] == 90


# ============================================================
# 数据校验逻辑测试
# ============================================================

class TestValidators:
    """数据校验逻辑测试类"""

    # ---- 邮箱校验测试 ----
    
    @pytest.mark.parametrize("email, expected_valid", [
        ("user@example.com", True),
        ("user.name@example.com", True),
        ("user+tag@example.com", True),
        ("user123@example.co.uk", True),
        ("", True),
        ("   ", True),
        ("invalid-email", False),
        ("@example.com", False),
        ("user@", False),
        ("user@.com", False),
        ("user@example", False),
    ])
    def test_should_validate_email_correctly_when_given_various_inputs(self, email, expected_valid):
        """测试：给定各种邮箱输入时应正确校验（参数化）"""
        is_valid, _ = validate_email(email)
        assert is_valid == expected_valid

    def test_should_return_error_message_when_email_invalid(self):
        """测试：邮箱无效时应返回错误信息"""
        is_valid, error = validate_email("invalid")
        assert not is_valid
        assert len(error) > 0

    # ---- 手机号校验测试 ----
    
    @pytest.mark.parametrize("phone, expected_valid", [
        ("13800138000", True),
        ("15912345678", True),
        ("19900001111", True),
        ("", True),
        ("   ", True),
        ("12345678901", False),
        ("1380013800", False),
        ("138001380000", False),
        ("abcdefghijk", False),
        ("010-12345678", False),
    ])
    def test_should_validate_phone_correctly_when_given_various_inputs(self, phone, expected_valid):
        """测试：给定各种手机号输入时应正确校验（参数化）"""
        is_valid, _ = validate_phone(phone)
        assert is_valid == expected_valid

    def test_should_return_error_message_when_phone_invalid(self):
        """测试：手机号无效时应返回错误信息"""
        is_valid, error = validate_phone("123")
        assert not is_valid
        assert len(error) > 0

    # ---- 批量联系方式校验 ----
    
    def test_should_return_empty_errors_when_contacts_valid(self):
        """测试：联系方式有效时应返回空错误列表"""
        errors = validate_student_contacts(
            phone="13800138000",
            email="user@example.com"
        )
        assert len(errors) == 0

    def test_should_return_errors_when_contacts_invalid(self):
        """测试：联系方式无效时应返回错误列表"""
        errors = validate_student_contacts(
            phone="invalid-phone",
            email="invalid-email"
        )
        assert len(errors) == 2

    def test_should_accept_empty_contacts(self):
        """测试：空联系方式应通过校验（非必填）"""
        errors = validate_student_contacts(phone="", email="")
        assert len(errors) == 0


# ============================================================
# 学号生成测试
# ============================================================

class TestStudentIdGeneration:
    """学号自动生成测试类"""

    def test_should_generate_first_id_when_no_students(self, student_service):
        """测试：没有学生时应生成第一个学号"""
        new_id = student_service.generate_student_id()
        assert len(new_id) == 7
        assert new_id.endswith("001")

    def test_should_increment_id_when_students_exist(self, student_service):
        """测试：已有学生时应递增学号"""
        from datetime import datetime
        year = datetime.now().strftime("%Y")
        
        student_service.create({
            "student_id": f"{year}001",
            "name": "学生1"
        })
        
        new_id = student_service.generate_student_id()
        assert new_id == f"{year}002"

    def test_should_maintain_format_when_generating_multiple_ids(self, student_service):
        """测试：生成多个学号时应保持格式一致"""
        ids = []
        for i in range(5):
            sid = student_service.generate_student_id()
            student_service.create({"student_id": sid, "name": f"学生{i}"})
            ids.append(sid)
        
        assert len(ids) == 5
        for sid in ids:
            assert len(sid) == 7
            assert sid[:4].isdigit()
            assert sid[4:].isdigit()
