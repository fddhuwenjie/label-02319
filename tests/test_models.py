"""
============================================================
单元测试 - 业务模型与校验逻辑 (test_models.py)
============================================================
覆盖范围：
  1. 学生模型的增删改查（含唯一约束违反时的错误处理）
  2. 成绩统计计算（平均分/最高分/最低分/及格率）
     使用参数化测试覆盖空列表/单条/多条/含零分等边界
  3. 数据校验逻辑（学号格式、分数范围 0-100、必填字段）

约束：
  - 不 mock 数据库，但每个测试使用独立的临时 SQLite 文件（来自 conftest.py）
  - 所有测试函数命名遵循 test_should_<行为>_when_<条件> 格式
  - 边界情况使用 @pytest.mark.parametrize 参数化
============================================================
"""

import re

import pytest

from utils.validators import (
    validate_email,
    validate_phone,
    validate_student_contacts,
)


# ============================================================
# 一、学生模型 CRUD 测试
# ============================================================

class TestStudentCRUD:
    """学生模型的增删改查测试"""

    def test_should_create_student_when_data_is_valid(
        self, student_service, sample_student
    ):
        """合法数据应能成功创建学生记录"""
        rowid = student_service.create(sample_student)

        assert rowid > 0
        record = student_service.get_by_id(sample_student["student_id"])
        assert record is not None
        assert record["name"] == sample_student["name"]
        assert record["class_name"] == sample_student["class_name"]

    def test_should_return_all_students_when_get_all_called(
        self, student_service
    ):
        """get_all 应按学号升序返回所有学生"""
        student_service.create(
            {"student_id": "2024003", "name": "王五"}
        )
        student_service.create(
            {"student_id": "2024001", "name": "张三"}
        )
        student_service.create(
            {"student_id": "2024002", "name": "李四"}
        )

        records = student_service.get_all()

        assert len(records) == 3
        assert [r["student_id"] for r in records] == [
            "2024001", "2024002", "2024003"
        ]

    def test_should_return_none_when_student_not_exists(
        self, student_service
    ):
        """查询不存在的学号应返回 None"""
        assert student_service.get_by_id("9999999") is None

    def test_should_update_student_when_record_exists(
        self, student_service, sample_student
    ):
        """更新已存在的学生应使新值生效"""
        student_service.create(sample_student)

        affected = student_service.update(
            sample_student["student_id"],
            {
                "name": "张三丰",
                "gender": "男",
                "class_name": "武当一班",
                "birth_date": "2005-01-01",
                "phone": "13900139000",
                "email": "new@example.com",
            },
        )

        assert affected == 1
        record = student_service.get_by_id(sample_student["student_id"])
        assert record["name"] == "张三丰"
        assert record["class_name"] == "武当一班"

    def test_should_delete_student_when_record_exists(
        self, student_service, sample_student
    ):
        """删除已存在的学生应返回受影响行数 1"""
        student_service.create(sample_student)

        affected = student_service.delete(sample_student["student_id"])

        assert affected == 1
        assert student_service.get_by_id(sample_student["student_id"]) is None

    def test_should_return_zero_when_delete_nonexistent_student(
        self, student_service
    ):
        """删除不存在的学号应返回 0 而不抛异常"""
        affected = student_service.delete("not_exists")
        assert affected == 0

    def test_should_search_students_by_keyword(self, student_service):
        """search 应支持按学号/姓名/班级模糊匹配"""
        student_service.create(
            {"student_id": "2024001", "name": "张三", "class_name": "一班"}
        )
        student_service.create(
            {"student_id": "2024002", "name": "李四", "class_name": "二班"}
        )

        # 按姓名
        assert len(student_service.search("张")) == 1
        # 按班级
        assert len(student_service.search("二班")) == 1
        # 按学号
        assert len(student_service.search("2024")) == 2

    # ------------------------------------------------------------
    # 唯一约束违反时的错误处理
    # ------------------------------------------------------------

    def test_should_raise_value_error_when_student_id_duplicated(
        self, student_service, sample_student
    ):
        """创建重复学号应抛出 ValueError"""
        student_service.create(sample_student)

        with pytest.raises(ValueError, match="已存在"):
            student_service.create(sample_student)


# ============================================================
# 二、数据校验逻辑测试
# ============================================================

class TestDataValidation:
    """数据校验逻辑测试：学号格式、分数范围、必填字段"""

    # ------------------ 必填字段 ------------------

    @pytest.mark.parametrize(
        "data, expected_msg",
        [
            ({"student_id": "", "name": "张三"}, "必填"),
            ({"student_id": "2024001", "name": ""}, "必填"),
            ({"name": "张三"}, "必填"),
            ({"student_id": "2024001"}, "必填"),
        ],
    )
    def test_should_raise_value_error_when_required_field_missing(
        self, student_service, data, expected_msg
    ):
        """必填字段(学号/姓名)缺失或为空时应抛出 ValueError"""
        with pytest.raises(ValueError, match=expected_msg):
            student_service.create(data)

    # ------------------ 学号格式 ------------------

    def test_should_generate_student_id_with_year_prefix_when_no_records(
        self, student_service
    ):
        """无记录时，自动生成的学号应符合 YYYY001 格式"""
        new_id = student_service.generate_student_id()

        assert re.fullmatch(r"\d{4}001", new_id) is not None

    def test_should_increment_sequence_when_existing_ids_present(
        self, student_service
    ):
        """已有当年学号时，新学号序号应递增"""
        first_id = student_service.generate_student_id()
        student_service.create({"student_id": first_id, "name": "张三"})

        next_id = student_service.generate_student_id()
        # 学号格式 YYYY + 3 位数字
        assert re.fullmatch(r"\d{4}\d{3}", next_id) is not None
        assert int(next_id) == int(first_id) + 1

    @pytest.mark.parametrize(
        "phone, is_valid",
        [
            ("13800138000", True),    # 标准 11 位
            ("19912345678", True),    # 19 开头
            ("", True),               # 空值（非必填）
            ("123", False),           # 太短
            ("12800138000", False),   # 第二位 2，不合法
            ("1380013800", False),    # 10 位
            ("138001380000", False),  # 12 位
            ("abcdefghijk", False),   # 非数字
        ],
    )
    def test_should_validate_phone_format_correctly(self, phone, is_valid):
        """手机号格式校验应符合预期"""
        ok, _ = validate_phone(phone)
        assert ok is is_valid

    @pytest.mark.parametrize(
        "email, is_valid",
        [
            ("user@example.com", True),
            ("a.b+c@sub.example.cn", True),
            ("", True),                 # 空值（非必填）
            ("noatsign.com", False),
            ("user@", False),
            ("@example.com", False),
            ("user@domain", False),     # 缺少顶级域名
        ],
    )
    def test_should_validate_email_format_correctly(self, email, is_valid):
        """邮箱格式校验应符合预期"""
        ok, _ = validate_email(email)
        assert ok is is_valid

    def test_should_collect_all_errors_when_validate_contacts(self):
        """validate_student_contacts 应收集所有错误"""
        errors = validate_student_contacts(
            phone="bad_phone", email="bad_email"
        )
        assert len(errors) == 2

    def test_should_return_empty_when_contacts_all_valid(self):
        """合法的联系方式应返回空错误列表"""
        errors = validate_student_contacts(
            phone="13800138000", email="ok@example.com"
        )
        assert errors == []

    def test_should_raise_value_error_when_create_student_with_bad_phone(
        self, student_service
    ):
        """创建学生时手机号格式错误应抛 ValueError"""
        with pytest.raises(ValueError, match="手机号"):
            student_service.create({
                "student_id": "2024001",
                "name": "张三",
                "phone": "12345",
            })

    def test_should_raise_value_error_when_create_student_with_bad_email(
        self, student_service
    ):
        """创建学生时邮箱格式错误应抛 ValueError"""
        with pytest.raises(ValueError, match="邮箱"):
            student_service.create({
                "student_id": "2024001",
                "name": "张三",
                "email": "not-an-email",
            })

    # ------------------ 分数范围 (0-100) ------------------

    @pytest.mark.parametrize("score", [-1, -0.5, 100.1, 101, 200])
    def test_should_raise_value_error_when_score_out_of_range(
        self, populated_services, score
    ):
        """录入超出 0-100 范围的成绩应抛 ValueError"""
        _, _, grade_svc = populated_services
        # 删除一条已有成绩以便重新录入
        grade_svc.delete(1)

        with pytest.raises(ValueError, match="0-100"):
            grade_svc.create({
                "student_id": "2024001",
                "course_id": "C001",
                "score": score,
                "exam_type": "期末",
            })

    @pytest.mark.parametrize("score", [0, 0.0, 50, 59.9, 60, 100])
    def test_should_accept_score_when_in_valid_range(
        self, student_service, course_service, grade_service, score
    ):
        """合法范围 [0,100] 的分数应允许录入"""
        student_service.create({"student_id": "2024001", "name": "张三"})
        course_service.create({"course_id": "C001", "course_name": "数学"})

        grade_id = grade_service.create({
            "student_id": "2024001",
            "course_id": "C001",
            "score": score,
            "exam_type": "期末",
        })
        assert grade_id > 0

    def test_should_raise_value_error_when_grade_required_field_missing(
        self, grade_service
    ):
        """成绩录入缺少学号或课程号应抛 ValueError"""
        with pytest.raises(ValueError, match="必填"):
            grade_service.create({
                "student_id": "",
                "course_id": "C001",
                "score": 80,
            })

        with pytest.raises(ValueError, match="必填"):
            grade_service.create({
                "student_id": "2024001",
                "course_id": "",
                "score": 80,
            })

    def test_should_raise_value_error_when_grade_unique_violated(
        self, populated_services
    ):
        """同一学生+课程+考试类型重复录入应抛 ValueError"""
        _, _, grade_svc = populated_services

        with pytest.raises(ValueError, match="已存在"):
            grade_svc.create({
                "student_id": "2024001",
                "course_id": "C001",
                "score": 80,
                "exam_type": "期末",
            })


# ============================================================
# 三、成绩统计计算测试（参数化覆盖边界场景）
# ============================================================

class TestGradeStatistics:
    """成绩统计：平均分/最高分/最低分/及格率"""

    # ----------- 工具函数：往数据库批量录入成绩 -----------

    @staticmethod
    def _setup_scores(student_service, course_service, grade_service, scores):
        """根据分数列表录入成绩。每个分数对应一名独立学生，使其 unique 约束不冲突"""
        # 创建一门通用课程
        course_service.create({
            "course_id": "C999",
            "course_name": "测试课程",
        })
        # 为每个分数创建一名学生 + 一条成绩
        for idx, score in enumerate(scores, start=1):
            sid = f"2024{idx:03d}"
            student_service.create({"student_id": sid, "name": f"学生{idx}"})
            grade_service.create({
                "student_id": sid,
                "course_id": "C999",
                "score": float(score),
                "exam_type": "期末",
            })

    # ----------- 空列表场景 -----------

    def test_should_return_zero_stats_when_grades_empty(self, grade_service):
        """无任何成绩时，统计应返回零值且及格率为 0"""
        stats = grade_service.get_statistics()

        assert stats["total_count"] == 0
        # 平均/最高/最低在 SQLite 上对空集会返回 None
        assert stats["avg_score"] is None
        assert stats["max_score"] is None
        assert stats["min_score"] is None
        assert stats["pass_rate"] == 0

    # ----------- 参数化覆盖：单条/多条/含零分/全不及格 等 -----------

    @pytest.mark.parametrize(
        "scores, expected_avg, expected_max, expected_min, expected_pass_rate",
        [
            # 单条数据 - 及格
            ([85.0], 85.0, 85.0, 85.0, 100.0),
            # 单条数据 - 不及格
            ([30.0], 30.0, 30.0, 30.0, 0.0),
            # 多条全部及格
            ([60.0, 80.0, 100.0], 80.0, 100.0, 60.0, 100.0),
            # 多条全部不及格
            ([10.0, 30.0, 50.0], 30.0, 50.0, 10.0, 0.0),
            # 含零分
            ([0.0, 60.0, 90.0], 50.0, 90.0, 0.0, 66.67),
            # 满分与零分共存
            ([0.0, 100.0], 50.0, 100.0, 0.0, 50.0),
            # 60 分边界（>=60 算及格）
            ([59.0, 60.0, 61.0], 60.0, 61.0, 59.0, 66.67),
        ],
        ids=[
            "single_pass",
            "single_fail",
            "all_pass",
            "all_fail",
            "with_zero",
            "zero_and_full",
            "boundary_60",
        ],
    )
    def test_should_compute_statistics_correctly_when_scores_given(
        self,
        student_service,
        course_service,
        grade_service,
        scores,
        expected_avg,
        expected_max,
        expected_min,
        expected_pass_rate,
    ):
        """参数化校验各种分数列表下的统计正确性"""
        self._setup_scores(student_service, course_service, grade_service,
                           scores)

        stats = grade_service.get_statistics()

        assert stats["total_count"] == len(scores)
        assert stats["avg_score"] == pytest.approx(expected_avg, rel=1e-2)
        assert stats["max_score"] == pytest.approx(expected_max)
        assert stats["min_score"] == pytest.approx(expected_min)
        assert stats["pass_rate"] == pytest.approx(expected_pass_rate, rel=1e-2)

    def test_should_only_count_valid_grades_when_calculating_stats(
        self, populated_services
    ):
        """已作废的成绩不应计入统计"""
        _, _, grade_svc = populated_services
        # 作废第一条成绩 (id=1)
        grade_svc.invalidate(1)

        stats = grade_svc.get_statistics()
        # 原本 6 条，作废后参与统计的应为 5 条
        assert stats["total_count"] == 5

    def test_should_filter_statistics_by_course_id(self, populated_services):
        """指定 course_id 时统计应仅包含该课程"""
        _, _, grade_svc = populated_services

        stats_c001 = grade_svc.get_statistics(course_id="C001")
        stats_c002 = grade_svc.get_statistics(course_id="C002")

        assert stats_c001["total_count"] == 3
        assert stats_c002["total_count"] == 3
        # C001 成绩为 90/75/55，最高 90 最低 55
        assert stats_c001["max_score"] == 90
        assert stats_c001["min_score"] == 55
        # C002 成绩为 100/60/0
        assert stats_c002["max_score"] == 100
        assert stats_c002["min_score"] == 0
