import os
import csv
import pytest
from database.db_manager import DatabaseManager
from services.student_service import StudentService
from services.course_service import CourseService
from services.grade_service import GradeService
from services.log_service import LogService
from utils.export_utils import export_to_csv, export_to_excel


@pytest.fixture
def integrated_system(tmp_path):
    db_path = str(tmp_path / "integration_test.db")
    db = DatabaseManager(db_path)
    db.initialize()

    student_svc = StudentService(db)
    course_svc = CourseService(db)
    grade_svc = GradeService(db)
    log_svc = LogService(db)

    yield {
        "db": db,
        "db_path": db_path,
        "student_svc": student_svc,
        "course_svc": course_svc,
        "grade_svc": grade_svc,
        "log_svc": log_svc,
        "tmp_path": tmp_path,
    }

    if os.path.exists(db_path):
        os.remove(db_path)


class TestFullWorkflow:

    def test_should_complete_create_student_to_export_workflow(
        self, integrated_system
    ):
        student_svc = integrated_system["student_svc"]
        course_svc = integrated_system["course_svc"]
        grade_svc = integrated_system["grade_svc"]
        log_svc = integrated_system["log_svc"]

        student_svc.create({
            "student_id": "2024001",
            "name": "张三",
            "gender": "男",
            "class_name": "计算机1班",
            "phone": "13800138001",
            "email": "zhangsan@example.com",
        })
        student_svc.create({
            "student_id": "2024002",
            "name": "李四",
            "gender": "女",
            "class_name": "计算机1班",
        })
        student_svc.create({
            "student_id": "2024003",
            "name": "王五",
            "gender": "男",
            "class_name": "计算机2班",
        })

        all_students = student_svc.get_all()
        assert len(all_students) == 3

        course_svc.create({
            "course_id": "CS101",
            "course_name": "高等数学",
            "credits": 4.0,
            "teacher": "李老师",
        })
        course_svc.create({
            "course_id": "CS102",
            "course_name": "线性代数",
            "credits": 3.0,
            "teacher": "王老师",
        })

        all_courses = course_svc.get_all()
        assert len(all_courses) == 2

        grade_svc.create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 85,
            "exam_type": "期末",
        })
        grade_svc.create({
            "student_id": "2024002",
            "course_id": "CS101",
            "score": 92,
            "exam_type": "期末",
        })
        grade_svc.create({
            "student_id": "2024003",
            "course_id": "CS101",
            "score": 45,
            "exam_type": "期末",
        })
        grade_svc.create({
            "student_id": "2024001",
            "course_id": "CS102",
            "score": 78,
            "exam_type": "期末",
        })
        grade_svc.create({
            "student_id": "2024002",
            "course_id": "CS102",
            "score": 60,
            "exam_type": "期末",
        })

        all_grades = grade_svc.get_all()
        assert len(all_grades) == 5

        stats = grade_svc.get_statistics()
        assert stats["total_count"] == 5
        assert stats["avg_score"] == 72.0
        assert stats["max_score"] == 92.0
        assert stats["min_score"] == 45.0
        assert stats["pass_rate"] == 80.0

        cs101_stats = grade_svc.get_statistics("CS101")
        assert cs101_stats["total_count"] == 3
        assert cs101_stats["avg_score"] == 74.0
        assert cs101_stats["pass_rate"] == pytest.approx(66.67, rel=0.01)

        student_grades = grade_svc.get_by_student("2024001")
        assert len(student_grades) == 2

        csv_path = str(integrated_system["tmp_path"] / "students.csv")
        headers = ["student_id", "name", "gender", "class_name"]
        names = ["学号", "姓名", "性别", "班级"]
        data = student_svc.get_all()
        result = export_to_csv(data, headers, names, csv_path)
        assert result is True
        assert os.path.exists(csv_path)

        with open(csv_path, "r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            rows = list(reader)
        assert len(rows) == 4
        assert rows[0] == names

        grade_csv_path = str(integrated_system["tmp_path"] / "grades.csv")
        grade_headers = ["student_id", "course_id", "score", "exam_type"]
        grade_names = ["学号", "课程号", "成绩", "考试类型"]
        grade_data = grade_svc.get_all()
        result = export_to_csv(grade_data, grade_headers, grade_names, grade_csv_path)
        assert result is True
        assert os.path.exists(grade_csv_path)

        log_svc.log("学生管理", "增加", "新增学生: 2024001 - 张三")
        log_svc.log("成绩管理", "增加", "录入成绩: 2024001/CS101/期末 = 85分")

        logs = log_svc.get_all()
        assert len(logs) >= 2

    def test_should_maintain_data_consistency_when_cascading_delete(
        self, integrated_system
    ):
        student_svc = integrated_system["student_svc"]
        course_svc = integrated_system["course_svc"]
        grade_svc = integrated_system["grade_svc"]

        student_svc.create({
            "student_id": "2024001",
            "name": "张三",
        })
        course_svc.create({
            "course_id": "CS101",
            "course_name": "高等数学",
        })
        grade_svc.create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 85,
            "exam_type": "期末",
        })

        assert len(grade_svc.get_all()) == 1

        student_svc.delete("2024001")

        assert student_svc.get_by_id("2024001") is None
        assert len(grade_svc.get_all()) == 0

    def test_should_maintain_data_consistency_when_deleting_course(
        self, integrated_system
    ):
        student_svc = integrated_system["student_svc"]
        course_svc = integrated_system["course_svc"]
        grade_svc = integrated_system["grade_svc"]

        student_svc.create({
            "student_id": "2024001",
            "name": "张三",
        })
        course_svc.create({
            "course_id": "CS101",
            "course_name": "高等数学",
        })
        grade_svc.create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 85,
            "exam_type": "期末",
        })

        course_svc.delete("CS101")

        assert course_svc.get_by_id("CS101") is None
        assert len(grade_svc.get_all()) == 0
        assert student_svc.get_by_id("2024001") is not None

    def test_should_rollback_transaction_when_error_occurs(
        self, integrated_system
    ):
        db = integrated_system["db"]

        student_svc = StudentService(db)
        student_svc.create({"student_id": "2024001", "name": "张三"})

        try:
            with db.transaction() as conn:
                conn.execute(
                    "INSERT INTO students (student_id, name) VALUES (?, ?)",
                    ("2024002", "李四"),
                )
                conn.execute(
                    "INSERT INTO students (student_id, name) VALUES (?, ?)",
                    ("2024001", "重复"),
                )
        except Exception:
            pass

        all_students = student_svc.get_all()
        student_ids = [s["student_id"] for s in all_students]
        assert "2024002" not in student_ids

    def test_should_preserve_grade_logs_after_modification(
        self, integrated_system
    ):
        student_svc = integrated_system["student_svc"]
        course_svc = integrated_system["course_svc"]
        grade_svc = integrated_system["grade_svc"]

        student_svc.create({
            "student_id": "2024001",
            "name": "张三",
        })
        course_svc.create({
            "course_id": "CS101",
            "course_name": "高等数学",
        })

        grade_id = grade_svc.create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 80,
            "exam_type": "期末",
        })

        grade_svc.update(grade_id, 90)
        grade_svc.update(grade_id, 95)

        logs = grade_svc.get_grade_logs(grade_id)
        assert len(logs) == 3

        operations = [log["operation"] for log in logs]
        assert "录入" in operations
        assert "修改" in operations

        modify_logs = [log for log in logs if log["operation"] == "修改"]
        assert len(modify_logs) == 2

    def test_should_export_and_verify_data_integrity(
        self, integrated_system
    ):
        student_svc = integrated_system["student_svc"]
        course_svc = integrated_system["course_svc"]
        grade_svc = integrated_system["grade_svc"]

        student_svc.create({
            "student_id": "2024001",
            "name": "张三",
            "gender": "男",
            "class_name": "计算机1班",
        })
        course_svc.create({
            "course_id": "CS101",
            "course_name": "高等数学",
        })
        grade_svc.create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 85,
            "exam_type": "期末",
        })

        csv_path = str(integrated_system["tmp_path"] / "export.csv")
        headers = ["student_id", "name", "gender", "class_name"]
        names = ["学号", "姓名", "性别", "班级"]
        data = student_svc.get_all()
        export_to_csv(data, headers, names, csv_path)

        with open(csv_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == 1
        assert rows[0]["学号"] == "2024001"
        assert rows[0]["姓名"] == "张三"
        assert rows[0]["性别"] == "男"
        assert rows[0]["班级"] == "计算机1班"

    def test_should_handle_enrollment_workflow(
        self, integrated_system
    ):
        student_svc = integrated_system["student_svc"]
        course_svc = integrated_system["course_svc"]

        student_svc.create({
            "student_id": "2024001",
            "name": "张三",
        })
        student_svc.create({
            "student_id": "2024002",
            "name": "李四",
        })
        course_svc.create({
            "course_id": "CS101",
            "course_name": "高等数学",
        })

        course_svc.enroll_student("2024001", "CS101")
        course_svc.enroll_student("2024002", "CS101")

        enrolled = course_svc.get_enrolled_students("CS101")
        assert len(enrolled) == 2

        student_courses = course_svc.get_student_courses("2024001")
        assert len(student_courses) == 1
        assert student_courses[0]["course_id"] == "CS101"

        with pytest.raises(ValueError, match="已选修"):
            course_svc.enroll_student("2024001", "CS101")

        course_svc.unenroll_student("2024001", "CS101")
        enrolled = course_svc.get_enrolled_students("CS101")
        assert len(enrolled) == 1

    def test_should_invalidate_and_restore_affects_statistics(
        self, integrated_system
    ):
        student_svc = integrated_system["student_svc"]
        course_svc = integrated_system["course_svc"]
        grade_svc = integrated_system["grade_svc"]

        student_svc.create({
            "student_id": "2024001",
            "name": "张三",
        })
        course_svc.create({
            "course_id": "CS101",
            "course_name": "高等数学",
        })

        grade_id_1 = grade_svc.create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 85,
            "exam_type": "期末",
        })
        grade_id_2 = grade_svc.create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 55,
            "exam_type": "期中",
        })

        stats = grade_svc.get_statistics()
        assert stats["total_count"] == 2
        assert stats["avg_score"] == 70.0
        assert stats["pass_rate"] == 50.0

        grade_svc.invalidate(grade_id_2)

        stats = grade_svc.get_statistics()
        assert stats["total_count"] == 1
        assert stats["avg_score"] == 85.0
        assert stats["pass_rate"] == 100.0

        grade_svc.restore(grade_id_2)

        stats = grade_svc.get_statistics()
        assert stats["total_count"] == 2
        assert stats["avg_score"] == 70.0
