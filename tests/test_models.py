import pytest
from utils.validators import validate_email, validate_phone, validate_student_contacts


class TestEmailValidation:
    """邮箱格式校验测试"""

    @pytest.mark.parametrize("email,expected_valid,expected_msg", [
        ("user@example.com", True, ""),
        ("test.user+tag@domain.co.uk", True, ""),
        ("a@b.cn", True, ""),
        ("", True, ""),
        ("   ", True, ""),
        (None, True, ""),
        ("notanemail", False, "邮箱格式不正确（示例: user@example.com）"),
        ("@example.com", False, "邮箱格式不正确（示例: user@example.com）"),
        ("user@", False, "邮箱格式不正确（示例: user@example.com）"),
        ("user@.com", False, "邮箱格式不正确（示例: user@example.com）"),
        ("user example.com", False, "邮箱格式不正确（示例: user@example.com）"),
    ])
    def test_should_return_correct_result_when_validating_email(
        self, email, expected_valid, expected_msg
    ):
        valid, msg = validate_email(email)
        assert valid == expected_valid
        assert msg == expected_msg

    def test_should_return_invalid_when_email_too_long(self):
        long_email = "a" * 255 + "@example.com"
        valid, msg = validate_email(long_email)
        assert valid is False
        assert "过长" in msg


class TestPhoneValidation:
    """手机号格式校验测试"""

    @pytest.mark.parametrize("phone,expected_valid", [
        ("13800138000", True),
        ("15912345678", True),
        ("18888888888", True),
        ("17712345678", True),
        ("", True),
        ("   ", True),
        (None, True),
        ("12345678901", False),
        ("1380013800", False),
        ("138001380000", False),
        ("23800138000", False),
        ("1380013800a", False),
        (" 13800138000 ", True),
    ])
    def test_should_return_correct_result_when_validating_phone(
        self, phone, expected_valid
    ):
        valid, _ = validate_phone(phone)
        assert valid == expected_valid

    def test_should_return_error_message_when_phone_invalid(self):
        valid, msg = validate_phone("invalid")
        assert valid is False
        assert "手机号格式不正确" in msg


class TestStudentContactsValidation:
    """学生联系方式批量校验测试"""

    def test_should_return_empty_errors_when_all_valid(self):
        errors = validate_student_contacts("13800138000", "user@example.com")
        assert errors == []

    def test_should_return_phone_error_when_phone_invalid(self):
        errors = validate_student_contacts("invalid", "user@example.com")
        assert len(errors) == 1
        assert "手机号" in errors[0]

    def test_should_return_email_error_when_email_invalid(self):
        errors = validate_student_contacts("13800138000", "notanemail")
        assert len(errors) == 1
        assert "邮箱" in errors[0]

    def test_should_return_both_errors_when_both_invalid(self):
        errors = validate_student_contacts("invalid", "notanemail")
        assert len(errors) == 2


class TestStudentCRUD:
    """学生 CRUD 操作测试"""

    def test_should_create_student_when_data_valid(self, student_service):
        data = {
            "student_id": "2024001",
            "name": "张三",
            "gender": "男",
            "class_name": "计算机1班",
            "phone": "13800138000",
            "email": "zhangsan@example.com"
        }
        rowid = student_service.create(data)
        assert rowid > 0

        student = student_service.get_by_id("2024001")
        assert student is not None
        assert student["student_id"] == "2024001"
        assert student["name"] == "张三"
        assert student["gender"] == "男"

    def test_should_raise_error_when_student_id_duplicate(self, student_service):
        data = {"student_id": "2024001", "name": "张三"}
        student_service.create(data)

        duplicate_data = {"student_id": "2024001", "name": "李四"}
        with pytest.raises(ValueError, match="已存在"):
            student_service.create(duplicate_data)

    def test_should_raise_error_when_student_id_empty(self, student_service):
        with pytest.raises(ValueError, match="必填项"):
            student_service.create({"student_id": "", "name": "张三"})

    def test_should_raise_error_when_name_empty(self, student_service):
        with pytest.raises(ValueError, match="必填项"):
            student_service.create({"student_id": "2024001", "name": ""})

    def test_should_return_none_when_student_not_found(self, student_service):
        result = student_service.get_by_id("9999999")
        assert result is None

    def test_should_get_all_students_when_multiple_records(self, student_service):
        for i in range(3):
            student_service.create({
                "student_id": f"202400{i+1}",
                "name": f"学生{i+1}"
            })
        all_students = student_service.get_all()
        assert len(all_students) == 3

    def test_should_update_student_info_when_data_valid(self, student_service):
        student_service.create({
            "student_id": "2024001",
            "name": "张三",
            "gender": "男"
        })

        result = student_service.update("2024001", {
            "name": "张三丰",
            "gender": "男",
            "class_name": "计算机2班"
        })
        assert result == 1

        updated = student_service.get_by_id("2024001")
        assert updated["name"] == "张三丰"
        assert updated["class_name"] == "计算机2班"

    def test_should_delete_student_when_exists(self, student_service):
        student_service.create({"student_id": "2024001", "name": "张三"})

        result = student_service.delete("2024001")
        assert result == 1

        deleted = student_service.get_by_id("2024001")
        assert deleted is None

    def test_should_return_zero_when_delete_nonexistent_student(self, student_service):
        result = student_service.delete("9999999")
        assert result == 0

    def test_should_search_students_by_keyword(self, student_service):
        student_service.create({"student_id": "2024001", "name": "张三", "class_name": "计算机1班"})
        student_service.create({"student_id": "2024002", "name": "李四", "class_name": "软件1班"})
        student_service.create({"student_id": "2024003", "name": "王五", "class_name": "计算机2班"})

        results = student_service.search("张")
        assert len(results) == 1
        assert results[0]["name"] == "张三"

        results = student_service.search("计算机")
        assert len(results) == 2

    def test_should_generate_student_id(self, student_service):
        new_id = student_service.generate_student_id()
        assert len(new_id) == 7
        assert new_id.isdigit()

    def test_should_raise_error_when_phone_invalid_in_create(self, student_service):
        with pytest.raises(ValueError):
            student_service.create({
                "student_id": "2024001",
                "name": "张三",
                "phone": "invalid"
            })

    def test_should_raise_error_when_email_invalid_in_create(self, student_service):
        with pytest.raises(ValueError):
            student_service.create({
                "student_id": "2024001",
                "name": "张三",
                "email": "invalid"
            })


class TestScoreValidation:
    """分数范围校验测试"""

    def test_should_raise_error_when_score_negative(self, grade_service, student_service, course_service):
        student_service.create({"student_id": "2024001", "name": "张三"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})

        with pytest.raises(ValueError, match="0-100"):
            grade_service.create({
                "student_id": "2024001",
                "course_id": "CS001",
                "score": -1,
                "exam_type": "期末"
            })

    def test_should_raise_error_when_score_over_100(self, grade_service, student_service, course_service):
        student_service.create({"student_id": "2024001", "name": "张三"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})

        with pytest.raises(ValueError, match="0-100"):
            grade_service.create({
                "student_id": "2024001",
                "course_id": "CS001",
                "score": 101,
                "exam_type": "期末"
            })

    def test_should_allow_score_zero(self, grade_service, student_service, course_service):
        student_service.create({"student_id": "2024001", "name": "张三"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})

        grade_id = grade_service.create({
            "student_id": "2024001",
            "course_id": "CS001",
            "score": 0,
            "exam_type": "期末"
        })
        assert grade_id > 0

    def test_should_allow_score_hundred(self, grade_service, student_service, course_service):
        student_service.create({"student_id": "2024001", "name": "张三"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})

        grade_id = grade_service.create({
            "student_id": "2024001",
            "course_id": "CS001",
            "score": 100,
            "exam_type": "期末"
        })
        assert grade_id > 0


class TestGradeStatistics:
    """成绩统计测试"""

    def _setup_grades(self, grade_service, student_service, course_service, scores):
        student_service.create({"student_id": "2024001", "name": "张三"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})
        for i, score in enumerate(scores):
            sid = f"202400{i+1}"
            if i > 0:
                student_service.create({"student_id": sid, "name": f"学生{i+1}"})
            grade_service.create({
                "student_id": sid,
                "course_id": "CS001",
                "score": score,
                "exam_type": "期末"
            })

    @pytest.mark.parametrize("scores,expected_avg,expected_max,expected_min,expected_pass_rate", [
        ([], 0, None, None, 0),
        ([80], 80.0, 80.0, 80.0, 100.0),
        ([60, 70, 80, 90, 100], 80.0, 100.0, 60.0, 100.0),
        ([50, 59, 60, 95], 66.0, 95.0, 50.0, 50.0),
        ([0, 0, 0], 0.0, 0.0, 0.0, 0.0),
        ([100, 100, 100], 100.0, 100.0, 100.0, 100.0),
        ([59, 59, 60], 59.33, 60.0, 59.0, 33.33),
    ])
    def test_should_calculate_statistics_correctly_when_given_scores(
        self, grade_service, student_service, course_service,
        scores, expected_avg, expected_max, expected_min, expected_pass_rate
    ):
        if scores:
            self._setup_grades(grade_service, student_service, course_service, scores)

        stats = grade_service.get_statistics()

        if not scores:
            assert stats.get("total_count", 0) == 0
            assert stats.get("pass_rate", 0) == 0
        else:
            assert stats["total_count"] == len(scores)
            assert stats["avg_score"] == expected_avg
            assert stats["max_score"] == expected_max
            assert stats["min_score"] == expected_min
            assert abs(stats["pass_rate"] - expected_pass_rate) < 0.01

    def test_should_exclude_invalid_grades_when_calculating_statistics(
        self, grade_service, student_service, course_service
    ):
        student_service.create({"student_id": "2024001", "name": "张三"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})
        grade_id = grade_service.create({
            "student_id": "2024001",
            "course_id": "CS001",
            "score": 80,
            "exam_type": "期末"
        })

        stats_before = grade_service.get_statistics()
        assert stats_before["total_count"] == 1

        grade_service.invalidate(grade_id)

        stats_after = grade_service.get_statistics()
        assert stats_after["total_count"] == 0


class TestGradeCRUD:
    """成绩 CRUD 操作测试"""

    def test_should_create_grade_when_data_valid(self, grade_service, student_service, course_service):
        student_service.create({"student_id": "2024001", "name": "张三"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})

        grade_id = grade_service.create({
            "student_id": "2024001",
            "course_id": "CS001",
            "score": 85.5,
            "exam_type": "期末"
        })
        assert grade_id > 0

        grade = grade_service.get_by_id(grade_id)
        assert grade is not None
        assert grade["score"] == 85.5
        assert grade["is_valid"] == 1

    def test_should_raise_error_when_duplicate_grade(self, grade_service, student_service, course_service):
        student_service.create({"student_id": "2024001", "name": "张三"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})

        grade_service.create({
            "student_id": "2024001",
            "course_id": "CS001",
            "score": 80,
            "exam_type": "期末"
        })

        with pytest.raises(ValueError, match="已存在"):
            grade_service.create({
                "student_id": "2024001",
                "course_id": "CS001",
                "score": 90,
                "exam_type": "期末"
            })

    def test_should_allow_different_exam_types(self, grade_service, student_service, course_service):
        student_service.create({"student_id": "2024001", "name": "张三"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})

        g1 = grade_service.create({
            "student_id": "2024001", "course_id": "CS001",
            "score": 70, "exam_type": "期中"
        })
        g2 = grade_service.create({
            "student_id": "2024001", "course_id": "CS001",
            "score": 80, "exam_type": "期末"
        })
        assert g1 > 0 and g2 > 0

    def test_should_update_grade_score(self, grade_service, student_service, course_service):
        student_service.create({"student_id": "2024001", "name": "张三"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})
        grade_id = grade_service.create({
            "student_id": "2024001", "course_id": "CS001",
            "score": 70, "exam_type": "期末"
        })

        result = grade_service.update(grade_id, 90)
        assert result == 1

        updated = grade_service.get_by_id(grade_id)
        assert updated["score"] == 90

    def test_should_invalidate_and_restore_grade(self, grade_service, student_service, course_service):
        student_service.create({"student_id": "2024001", "name": "张三"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})
        grade_id = grade_service.create({
            "student_id": "2024001", "course_id": "CS001",
            "score": 80, "exam_type": "期末"
        })

        grade_service.invalidate(grade_id)
        invalidated = grade_service.get_by_id(grade_id)
        assert invalidated["is_valid"] == 0

        grade_service.restore(grade_id)
        restored = grade_service.get_by_id(grade_id)
        assert restored["is_valid"] == 1

    def test_should_delete_grade(self, grade_service, student_service, course_service):
        student_service.create({"student_id": "2024001", "name": "张三"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})
        grade_id = grade_service.create({
            "student_id": "2024001", "course_id": "CS001",
            "score": 80, "exam_type": "期末"
        })

        result = grade_service.delete(grade_id)
        assert result == 1

        deleted = grade_service.get_by_id(grade_id)
        assert deleted is None
