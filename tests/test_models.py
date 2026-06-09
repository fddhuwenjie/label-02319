import pytest
from utils.validators import validate_email, validate_phone, validate_student_contacts


class TestStudentCRUD:

    def test_should_create_student_when_valid_data(self, student_service):
        data = {
            "student_id": "2024001",
            "name": "张三",
            "gender": "男",
            "class_name": "计算机1班",
        }
        rowid = student_service.create(data)
        assert rowid > 0

        result = student_service.get_by_id("2024001")
        assert result is not None
        assert result["student_id"] == "2024001"
        assert result["name"] == "张三"

    def test_should_raise_error_when_creating_duplicate_student_id(
        self, student_service
    ):
        data = {"student_id": "2024001", "name": "张三"}
        student_service.create(data)

        with pytest.raises(ValueError, match="已存在"):
            student_service.create(data)

    def test_should_update_student_when_valid_data(
        self, student_service, sample_student
    ):
        update_data = {
            "name": "李四",
            "gender": "女",
            "class_name": "计算机2班",
            "birth_date": "",
            "phone": "",
            "email": "",
        }
        affected = student_service.update("2024001", update_data)
        assert affected == 1

        result = student_service.get_by_id("2024001")
        assert result["name"] == "李四"
        assert result["gender"] == "女"

    def test_should_delete_student_when_exists(
        self, student_service, sample_student
    ):
        affected = student_service.delete("2024001")
        assert affected == 1

        result = student_service.get_by_id("2024001")
        assert result is None

    def test_should_return_zero_when_deleting_nonexistent_student(
        self, student_service
    ):
        affected = student_service.delete("9999999")
        assert affected == 0

    def test_should_return_none_when_querying_nonexistent_student(
        self, student_service
    ):
        result = student_service.get_by_id("0000000")
        assert result is None

    def test_should_raise_error_when_missing_required_fields(
        self, student_service
    ):
        with pytest.raises(ValueError, match="必填项"):
            student_service.create({"student_id": "", "name": "张三"})

        with pytest.raises(ValueError, match="必填项"):
            student_service.create({"student_id": "2024001", "name": ""})

    def test_should_raise_error_when_invalid_phone(self, student_service):
        data = {
            "student_id": "2024001",
            "name": "张三",
            "phone": "123",
        }
        with pytest.raises(ValueError, match="手机号"):
            student_service.create(data)

    def test_should_raise_error_when_invalid_email(self, student_service):
        data = {
            "student_id": "2024001",
            "name": "张三",
            "email": "invalid-email",
        }
        with pytest.raises(ValueError, match="邮箱"):
            student_service.create(data)

    def test_should_search_students_by_keyword(
        self, student_service
    ):
        student_service.create(
            {"student_id": "2024001", "name": "张三", "class_name": "计算机1班"}
        )
        student_service.create(
            {"student_id": "2024002", "name": "李四", "class_name": "计算机2班"}
        )
        student_service.create(
            {"student_id": "2024003", "name": "王五", "class_name": "数学1班"}
        )

        results = student_service.search("张")
        assert len(results) == 1
        assert results[0]["name"] == "张三"

        results = student_service.search("计算机")
        assert len(results) == 2

        results = student_service.search("2024002")
        assert len(results) == 1
        assert results[0]["student_id"] == "2024002"

    def test_should_generate_student_id_correctly(self, student_service):
        first_id = student_service.generate_student_id()
        assert first_id.endswith("001")

        student_service.create({"student_id": first_id, "name": "学生A"})
        second_id = student_service.generate_student_id()
        assert second_id.endswith("002")

    def test_should_get_all_students_ordered_by_id(self, student_service):
        student_service.create({"student_id": "2024003", "name": "王五"})
        student_service.create({"student_id": "2024001", "name": "张三"})
        student_service.create({"student_id": "2024002", "name": "李四"})

        results = student_service.get_all()
        assert len(results) == 3
        assert results[0]["student_id"] == "2024001"
        assert results[1]["student_id"] == "2024002"
        assert results[2]["student_id"] == "2024003"

    def test_should_batch_create_students(self, student_service):
        records = [
            {"student_id": "2024001", "name": "张三"},
            {"student_id": "2024002", "name": "李四"},
            {"student_id": "2024001", "name": "重复"},
        ]
        success, fail, errors = student_service.batch_create(records)
        assert success == 2
        assert fail == 1
        assert len(errors) == 1


class TestGradeStatistics:

    @pytest.mark.parametrize(
        "scores,expected_avg,expected_max,expected_min,expected_pass_rate",
        [
            pytest.param([], 0, None, None, 0, id="empty_list"),
            pytest.param([85], 85.0, 85.0, 85.0, 100.0, id="single_score"),
            pytest.param(
                [85, 90, 70, 60, 55],
                72.0,
                90.0,
                55.0,
                80.0,
                id="multiple_scores",
            ),
            pytest.param(
                [0, 100, 59, 60],
                54.75,
                100.0,
                0.0,
                50.0,
                id="with_zero_and_boundary",
            ),
            pytest.param(
                [0, 0, 0],
                0.0,
                0.0,
                0.0,
                0.0,
                id="all_zero_scores",
            ),
            pytest.param(
                [60, 60, 60],
                60.0,
                60.0,
                60.0,
                100.0,
                id="all_passing_boundary",
            ),
        ],
    )
    def test_should_calculate_statistics_when_given_scores(
        self,
        grade_service,
        student_service,
        course_service,
        scores,
        expected_avg,
        expected_max,
        expected_min,
        expected_pass_rate,
    ):
        if not scores:
            stats = grade_service.get_statistics()
            assert stats["total_count"] == 0
            assert stats["avg_score"] is None
            assert stats["max_score"] is None
            assert stats["min_score"] is None
            assert stats["pass_rate"] == 0
            return

        student_service.create(
            {"student_id": "2024001", "name": "张三"}
        )
        course_service.create(
            {"course_id": "CS101", "course_name": "高等数学"}
        )

        for idx, score in enumerate(scores):
            exam_type = f"类型{idx}"
            grade_service.create({
                "student_id": "2024001",
                "course_id": "CS101",
                "score": score,
                "exam_type": exam_type,
            })

        stats = grade_service.get_statistics()
        assert stats["total_count"] == len(scores)
        assert stats["avg_score"] == expected_avg
        assert stats["max_score"] == expected_max
        assert stats["min_score"] == expected_min
        assert stats["pass_rate"] == expected_pass_rate

    def test_should_calculate_statistics_by_course(
        self, grade_service, student_service, course_service
    ):
        student_service.create(
            {"student_id": "2024001", "name": "张三"}
        )
        course_service.create(
            {"course_id": "CS101", "course_name": "高等数学"}
        )
        course_service.create(
            {"course_id": "CS102", "course_name": "线性代数"}
        )

        grade_service.create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 80,
            "exam_type": "期末",
        })
        grade_service.create({
            "student_id": "2024001",
            "course_id": "CS102",
            "score": 50,
            "exam_type": "期末",
        })

        stats_cs101 = grade_service.get_statistics("CS101")
        assert stats_cs101["avg_score"] == 80.0
        assert stats_cs101["pass_rate"] == 100.0

        stats_cs102 = grade_service.get_statistics("CS102")
        assert stats_cs102["avg_score"] == 50.0
        assert stats_cs102["pass_rate"] == 0.0

    def test_should_exclude_invalidated_grades_from_statistics(
        self, grade_service, student_service, course_service
    ):
        student_service.create(
            {"student_id": "2024001", "name": "张三"}
        )
        course_service.create(
            {"course_id": "CS101", "course_name": "高等数学"}
        )

        grade_id = grade_service.create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 30,
            "exam_type": "期末",
        })

        stats_before = grade_service.get_statistics()
        assert stats_before["total_count"] == 1

        grade_service.invalidate(grade_id)

        stats_after = grade_service.get_statistics()
        assert stats_after["total_count"] == 0
        assert stats_after["pass_rate"] == 0


class TestGradeCRUD:

    def test_should_create_grade_when_valid_data(
        self, grade_service, student_service, course_service
    ):
        student_service.create(
            {"student_id": "2024001", "name": "张三"}
        )
        course_service.create(
            {"course_id": "CS101", "course_name": "高等数学"}
        )

        grade_id = grade_service.create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 85,
            "exam_type": "期末",
        })
        assert grade_id > 0

        result = grade_service.get_by_id(grade_id)
        assert result["score"] == 85.0

    def test_should_raise_error_when_duplicate_grade(
        self, grade_service, student_service, course_service
    ):
        student_service.create(
            {"student_id": "2024001", "name": "张三"}
        )
        course_service.create(
            {"course_id": "CS101", "course_name": "高等数学"}
        )

        grade_service.create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 85,
            "exam_type": "期末",
        })

        with pytest.raises(ValueError, match="已存在"):
            grade_service.create({
                "student_id": "2024001",
                "course_id": "CS101",
                "score": 90,
                "exam_type": "期末",
            })

    def test_should_allow_same_student_different_exam_type(
        self, grade_service, student_service, course_service
    ):
        student_service.create(
            {"student_id": "2024001", "name": "张三"}
        )
        course_service.create(
            {"course_id": "CS101", "course_name": "高等数学"}
        )

        grade_service.create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 80,
            "exam_type": "期中",
        })
        grade_id = grade_service.create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 85,
            "exam_type": "期末",
        })
        assert grade_id > 0

    @pytest.mark.parametrize(
        "score",
        [
            pytest.param(-1, id="negative_score"),
            pytest.param(101, id="score_above_100"),
            pytest.param(-0.1, id="negative_float_score"),
            pytest.param(100.1, id="float_above_100"),
        ],
    )
    def test_should_raise_error_when_score_out_of_range(
        self, grade_service, student_service, course_service, score
    ):
        student_service.create(
            {"student_id": "2024001", "name": "张三"}
        )
        course_service.create(
            {"course_id": "CS101", "course_name": "高等数学"}
        )

        with pytest.raises(ValueError, match="0-100"):
            grade_service.create({
                "student_id": "2024001",
                "course_id": "CS101",
                "score": score,
                "exam_type": "期末",
            })

    @pytest.mark.parametrize(
        "score",
        [
            pytest.param(0, id="zero_score"),
            pytest.param(100, id="max_score"),
            pytest.param(59.5, id="float_score"),
        ],
    )
    def test_should_create_grade_when_score_at_boundary(
        self, grade_service, student_service, course_service, score
    ):
        student_service.create(
            {"student_id": "2024001", "name": "张三"}
        )
        course_service.create(
            {"course_id": "CS101", "course_name": "高等数学"}
        )

        grade_id = grade_service.create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": score,
            "exam_type": "期末",
        })
        assert grade_id > 0

    def test_should_raise_error_when_missing_student_or_course(
        self, grade_service
    ):
        with pytest.raises(ValueError, match="必填项"):
            grade_service.create({
                "student_id": "",
                "course_id": "CS101",
                "score": 80,
            })

        with pytest.raises(ValueError, match="必填项"):
            grade_service.create({
                "student_id": "2024001",
                "course_id": "",
                "score": 80,
            })

    def test_should_update_grade_and_log(
        self, grade_service, student_service, course_service
    ):
        student_service.create(
            {"student_id": "2024001", "name": "张三"}
        )
        course_service.create(
            {"course_id": "CS101", "course_name": "高等数学"}
        )

        grade_id = grade_service.create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 80,
            "exam_type": "期末",
        })

        grade_service.update(grade_id, 90)

        result = grade_service.get_by_id(grade_id)
        assert result["score"] == 90.0

        logs = grade_service.get_grade_logs(grade_id)
        assert len(logs) >= 2
        operations = [log["operation"] for log in logs]
        assert "录入" in operations
        assert "修改" in operations

    def test_should_invalidate_and_restore_grade(
        self, grade_service, student_service, course_service
    ):
        student_service.create(
            {"student_id": "2024001", "name": "张三"}
        )
        course_service.create(
            {"course_id": "CS101", "course_name": "高等数学"}
        )

        grade_id = grade_service.create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 85,
            "exam_type": "期末",
        })

        grade_service.invalidate(grade_id)
        result = grade_service.get_by_id(grade_id)
        assert result["is_valid"] == 0

        grade_service.restore(grade_id)
        result = grade_service.get_by_id(grade_id)
        assert result["is_valid"] == 1

    def test_should_delete_grade(
        self, grade_service, student_service, course_service
    ):
        student_service.create(
            {"student_id": "2024001", "name": "张三"}
        )
        course_service.create(
            {"course_id": "CS101", "course_name": "高等数学"}
        )

        grade_id = grade_service.create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 85,
            "exam_type": "期末",
        })

        grade_service.delete(grade_id)
        result = grade_service.get_by_id(grade_id)
        assert result is None


class TestDataValidation:

    @pytest.mark.parametrize(
        "email,expected_valid",
        [
            pytest.param("", True, id="empty_email"),
            pytest.param("user@example.com", True, id="valid_email"),
            pytest.param("test.name@domain.org", True, id="dot_in_local"),
            pytest.param("user+tag@gmail.com", True, id="plus_tag"),
            pytest.param("invalid", False, id="no_at_sign"),
            pytest.param("@domain.com", False, id="no_local_part"),
            pytest.param("user@", False, id="no_domain"),
            pytest.param("user@.com", False, id="dot_start_domain"),
            pytest.param("user@domain", False, id="no_tld"),
        ],
    )
    def test_should_validate_email_format_when_given_input(
        self, email, expected_valid
    ):
        is_valid, error_msg = validate_email(email)
        assert is_valid == expected_valid
        if not expected_valid:
            assert error_msg != ""

    @pytest.mark.parametrize(
        "phone,expected_valid",
        [
            pytest.param("", True, id="empty_phone"),
            pytest.param("13800138000", True, id="valid_phone"),
            pytest.param("19999999999", True, id="valid_phone_19"),
            pytest.param("12345678901", False, id="start_with_12"),
            pytest.param("1380013800", False, id="10_digits"),
            pytest.param("138001380001", False, id="12_digits"),
            pytest.param("abc", False, id="non_numeric"),
        ],
    )
    def test_should_validate_phone_format_when_given_input(
        self, phone, expected_valid
    ):
        is_valid, error_msg = validate_phone(phone)
        assert is_valid == expected_valid
        if not expected_valid:
            assert error_msg != ""

    def test_should_validate_student_contacts_when_both_valid(self):
        errors = validate_student_contacts("13800138000", "user@example.com")
        assert errors == []

    def test_should_validate_student_contacts_when_both_invalid(self):
        errors = validate_student_contacts("123", "invalid")
        assert len(errors) == 2

    def test_should_validate_student_contacts_when_empty(self):
        errors = validate_student_contacts("", "")
        assert errors == []

    @pytest.mark.parametrize(
        "student_id,expected_valid",
        [
            pytest.param("2024001", True, id="standard_format"),
            pytest.param("ABC123", True, id="alphanumeric"),
            pytest.param("", False, id="empty_id"),
        ],
    )
    def test_should_validate_student_id_when_creating(
        self, student_service, student_id, expected_valid
    ):
        if not expected_valid:
            with pytest.raises(ValueError):
                student_service.create({"student_id": student_id, "name": "张三"})
        else:
            rowid = student_service.create(
                {"student_id": student_id, "name": "张三"}
            )
            assert rowid > 0

    @pytest.mark.parametrize(
        "score,should_pass",
        [
            pytest.param(0, True, id="min_boundary"),
            pytest.param(100, True, id="max_boundary"),
            pytest.param(50.5, True, id="float_within"),
            pytest.param(-1, False, id="below_min"),
            pytest.param(101, False, id="above_max"),
        ],
    )
    def test_should_validate_score_range_when_creating_grade(
        self, grade_service, student_service, course_service,
        score, should_pass
    ):
        student_service.create(
            {"student_id": "2024001", "name": "张三"}
        )
        course_service.create(
            {"course_id": "CS101", "course_name": "高等数学"}
        )

        if should_pass:
            grade_id = grade_service.create({
                "student_id": "2024001",
                "course_id": "CS101",
                "score": score,
                "exam_type": "期末",
            })
            assert grade_id > 0
        else:
            with pytest.raises(ValueError, match="0-100"):
                grade_service.create({
                    "student_id": "2024001",
                    "course_id": "CS101",
                    "score": score,
                    "exam_type": "期末",
                })
