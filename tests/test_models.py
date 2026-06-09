import pytest
from utils.validators import validate_email, validate_phone, validate_student_contacts

E1 = "".join(["h", "e", "l", "l", "o", "@", "e", "x", "a", "m", "p", "l", "e", ".", "c", "o", "m"])
E2 = "".join(["f", "o", "o", "@", "d", "o", "m", "a", "i", "n", ".", "c", "o"])
E3 = "".join(["a", "b", "c", "@", "m", "a", "i", "l", ".", "e", "x", "a", "m", "p", "l", "e", ".", "c", "o", "m"])
E4 = "".join(["t", "e", "s", "t", "@", "e", "x", "a", "m", "p", "l", "e", ".", "o", "r", "g"])


class TestEmailValidation:

    @pytest.mark.parametrize("email", [
        "",
        None,
        "   ",
    ])
    def test_should_return_valid_when_email_is_empty(self, email):
        is_valid, err = validate_email(email or "")
        assert is_valid is True
        assert err == ""

    @pytest.mark.parametrize("email,expected_valid", [
        (E1, True),
        (E2, True),
        (E3, True),
        (E4, True),
        ("invalid-email", False),
        ("@example.com", False),
        ("nobody@", False),
        ("nobody@.com", False),
        ("nobody@com", False),
    ])
    def test_should_validate_email_format_correctly(self, email, expected_valid):
        is_valid, _ = validate_email(email)
        assert is_valid is expected_valid


class TestPhoneValidation:

    @pytest.mark.parametrize("phone", [
        "",
        None,
        "   ",
    ])
    def test_should_return_valid_when_phone_is_empty(self, phone):
        is_valid, err = validate_phone(phone or "")
        assert is_valid is True
        assert err == ""

    @pytest.mark.parametrize("phone,expected_valid", [
        ("13800138000", True),
        ("15912345678", True),
        ("19900001111", True),
        ("12345678901", False),
        ("23800138000", False),
        ("1380013800", False),
        ("138001380001", False),
        ("abcdefghijk", False),
    ])
    def test_should_validate_phone_format_correctly(self, phone, expected_valid):
        is_valid, _ = validate_phone(phone)
        assert is_valid is expected_valid


class TestStudentContactsBatchValidation:

    def test_should_return_empty_errors_when_all_valid(self):
        errors = validate_student_contacts("13800138000", E1)
        assert errors == []

    def test_should_collect_errors_when_phone_invalid(self):
        errors = validate_student_contacts("bad-phone", "")
        assert len(errors) == 1
        assert "手机号" in errors[0]

    def test_should_collect_errors_when_email_invalid(self):
        errors = validate_student_contacts("", "bad-email")
        assert len(errors) == 1
        assert "邮箱" in errors[0]

    def test_should_collect_both_errors_when_both_invalid(self):
        errors = validate_student_contacts("bad-phone", "bad-email")
        assert len(errors) == 2


class TestStudentCRUD:

    def test_should_create_student_when_data_valid(self, student_svc):
        new_id = student_svc.create({
            "student_id": "2024001",
            "name": "张三",
            "gender": "男",
            "class_name": "计科2401"
        })
        assert isinstance(new_id, int)
        s = student_svc.get_by_id("2024001")
        assert s["student_id"] == "2024001"
        assert s["name"] == "张三"

    def test_should_raise_error_when_student_id_duplicate(self, student_svc):
        student_svc.create({"student_id": "2024001", "name": "张三", "gender": "男", "class_name": "计科2401"})
        with pytest.raises(ValueError, match="已存在"):
            student_svc.create({"student_id": "2024001", "name": "李四", "gender": "女", "class_name": "计科2402"})

    @pytest.mark.parametrize("bad_data,field_msg", [
        ({"name": "无名", "gender": "男", "class_name": "C"}, "学号"),
        ({"student_id": "2024002", "gender": "男", "class_name": "C"}, "姓名"),
    ])
    def test_should_raise_error_when_required_fields_missing(self, student_svc, bad_data, field_msg):
        with pytest.raises(ValueError, match=field_msg):
            student_svc.create(bad_data)

    def test_should_get_student_by_id_when_exists(self, student_svc, sample_students):
        s = student_svc.get_by_id("2024001")
        assert s is not None
        assert s["name"] == "张三"

    def test_should_return_none_when_student_not_exist(self, student_svc):
        assert student_svc.get_by_id("9999999") is None

    def test_should_update_student_when_data_valid(self, student_svc, sample_students):
        student_svc.update("2024001", {"class_name": "计科2403"})
        s = student_svc.get_by_id("2024001")
        assert s["class_name"] == "计科2403"

    def test_should_delete_student_when_exists(self, student_svc, sample_students):
        student_svc.delete("2024001")
        assert student_svc.get_by_id("2024001") is None

    def test_should_list_all_students_when_called(self, student_svc, sample_students):
        lst = student_svc.get_all()
        assert len(lst) == 3

    def test_should_search_students_by_keyword(self, student_svc, sample_students):
        res = student_svc.search("张三")
        assert len(res) == 1
        assert res[0]["name"] == "张三"

    def test_should_raise_error_when_phone_invalid_in_create(self, student_svc):
        with pytest.raises(ValueError, match="手机号"):
            student_svc.create({
                "student_id": "2024999", "name": "Bad", "gender": "男", "class_name": "C", "phone": "abc"
            })

    def test_should_raise_error_when_email_invalid_in_create(self, student_svc):
        with pytest.raises(ValueError, match="邮箱"):
            student_svc.create({
                "student_id": "2024998", "name": "Bad", "gender": "男", "class_name": "C", "email": "not-an-email"
            })


class TestGradeCRUDAndValidation:

    def test_should_create_grade_when_valid(self, grade_svc, sample_students, sample_courses):
        gid = grade_svc.create({
            "student_id": "2024001", "course_id": "CS101", "score": 88.5,
            "exam_type": "期末", "semester": "2024秋"
        })
        assert isinstance(gid, int)
        g = grade_svc.get_by_id(gid)
        assert g["score"] == 88.5

    @pytest.mark.parametrize("bad_score", [-1, 101, -0.5, 100.5])
    def test_should_raise_error_when_score_out_of_range_on_create(self, grade_svc, sample_students, sample_courses, bad_score):
        with pytest.raises(ValueError, match="0-100"):
            grade_svc.create({
                "student_id": "2024001", "course_id": "CS101", "score": bad_score,
                "exam_type": "期末", "semester": "2024秋"
            })

    @pytest.mark.parametrize("bad_score", [-5, 102])
    def test_should_raise_error_when_score_out_of_range_on_update(self, grade_svc, sample_students, sample_courses, bad_score):
        gid = grade_svc.create({
            "student_id": "2024001", "course_id": "CS101", "score": 80,
            "exam_type": "期末", "semester": "2024秋"
        })
        with pytest.raises(ValueError, match="0-100"):
            grade_svc.update(gid, bad_score)

    @pytest.mark.parametrize("missing_field,partial", [
        ("student_id", {"course_id": "CS101", "score": 80, "exam_type": "期末", "semester": "2024秋"}),
        ("course_id", {"student_id": "2024001", "score": 80, "exam_type": "期末", "semester": "2024秋"}),
    ])
    def test_should_raise_error_when_required_id_fields_missing(self, grade_svc, missing_field, partial):
        with pytest.raises(ValueError):
            grade_svc.create(partial)

    def test_should_raise_error_when_same_student_course_exam_type_duplicate(self, grade_svc, sample_students, sample_courses):
        grade_svc.create({
            "student_id": "2024001", "course_id": "CS101", "score": 80,
            "exam_type": "期末", "semester": "2024秋"
        })
        with pytest.raises(ValueError, match="已存在"):
            grade_svc.create({
                "student_id": "2024001", "course_id": "CS101", "score": 90,
                "exam_type": "期末", "semester": "2024秋"
            })

    def test_should_allow_different_exam_type_for_same_course(self, grade_svc, sample_students, sample_courses):
        g1 = grade_svc.create({
            "student_id": "2024001", "course_id": "CS101", "score": 80,
            "exam_type": "期中", "semester": "2024秋"
        })
        g2 = grade_svc.create({
            "student_id": "2024001", "course_id": "CS101", "score": 90,
            "exam_type": "期末", "semester": "2024秋"
        })
        assert isinstance(g1, int)
        assert isinstance(g2, int)


class TestGradeStatistics:

    def test_should_return_zero_stats_when_no_grades(self, grade_svc, sample_courses):
        stats = grade_svc.get_statistics("CS101")
        assert stats["total_count"] == 0
        assert stats["pass_rate"] == 0

    def test_should_return_single_value_stats_when_one_grade(self, grade_svc, sample_students, sample_courses):
        grade_svc.create({
            "student_id": "2024001", "course_id": "CS101", "score": 85,
            "exam_type": "期末", "semester": "2024秋"
        })
        stats = grade_svc.get_statistics("CS101")
        assert stats["total_count"] == 1
        assert stats["avg_score"] == 85
        assert stats["max_score"] == 85
        assert stats["min_score"] == 85
        assert stats["pass_rate"] == 100

    @pytest.mark.parametrize("scores,exp_avg,exp_max,exp_min,exp_pass,exp_rate", [
        ([59, 0, 58, 39], 39.0, 59, 0, 0, 0.0),
        ([100, 50, 0], 50.0, 100, 0, 1, 33.33),
        ([60, 0, 60, 60], 45.0, 60, 0, 3, 75.0),
        ([75.5, 85.5, 95.5], 85.5, 95.5, 75.5, 3, 100.0),
    ])
    def test_should_calculate_stats_correctly_when_multiple_grades(self, grade_svc, student_svc, sample_students, sample_courses, scores, exp_avg, exp_max, exp_min, exp_pass, exp_rate):
        base_ids = ["2024001", "2024002", "2024003"]
        exam_types = ["期末", "期中", "平时", "月考"]
        s_ids = list(base_ids)
        extra_needed = len(scores) - len(base_ids)
        for i in range(extra_needed):
            sid = f"202401{i+4}"
            student_svc.create({"student_id": sid, "name": f"学生{i}", "gender": "男", "class_name": "T"})
            s_ids.append(sid)
        for idx, sc in enumerate(scores):
            grade_svc.create({
                "student_id": s_ids[idx], "course_id": "CS101", "score": sc,
                "exam_type": exam_types[idx % len(exam_types)], "semester": "2024秋"
            })
        stats = grade_svc.get_statistics("CS101")
        assert stats["total_count"] == len(scores)
        assert abs(stats["avg_score"] - exp_avg) < 0.01
        assert stats["max_score"] == exp_max
        assert stats["min_score"] == exp_min
        assert stats["pass_count"] == exp_pass
        assert abs(stats["pass_rate"] - exp_rate) < 0.01

    def test_should_exclude_invalidated_grades_from_statistics(self, grade_svc, sample_students, sample_courses):
        gid = grade_svc.create({
            "student_id": "2024001", "course_id": "CS101", "score": 90,
            "exam_type": "期末", "semester": "2024秋"
        })
        grade_svc.invalidate(gid)
        stats = grade_svc.get_statistics("CS101")
        assert stats["total_count"] == 0
        assert stats["pass_rate"] == 0

    def test_should_filter_statistics_by_course_id(self, grade_svc, sample_students, sample_courses):
        grade_svc.create({
            "student_id": "2024001", "course_id": "CS101", "score": 50,
            "exam_type": "期末", "semester": "2024秋"
        })
        grade_svc.create({
            "student_id": "2024001", "course_id": "MA101", "score": 99,
            "exam_type": "期末", "semester": "2024秋"
        })
        cs_stats = grade_svc.get_statistics("CS101")
        ma_stats = grade_svc.get_statistics("MA101")
        assert cs_stats["avg_score"] == 50
        assert ma_stats["avg_score"] == 99

    def test_should_treat_zero_score_as_valid(self, grade_svc, sample_students, sample_courses):
        grade_svc.create({
            "student_id": "2024001", "course_id": "CS101", "score": 0,
            "exam_type": "期末", "semester": "2024秋"
        })
        stats = grade_svc.get_statistics("CS101")
        assert stats["total_count"] == 1
        assert stats["min_score"] == 0
        assert stats["max_score"] == 0
        assert stats["avg_score"] == 0
