import os
import csv
import pytest
import sqlite3

from database.db_manager import DatabaseManager
from services.student_service import StudentService
from services.course_service import CourseService
from services.grade_service import GradeService
from utils.export_utils import export_to_csv, export_to_excel, import_from_csv


def _can_import_openpyxl():
    try:
        import openpyxl  # noqa: F401
        return True
    except ImportError:
        return False


class TestDatabaseIntegration:

    def test_should_persist_data_across_connections_when_committed(self, tmp_path):
        db_path = str(tmp_path / "persist.db")
        mgr1 = DatabaseManager(db_path)
        mgr1.initialize()
        svc = StudentService(mgr1)
        svc.create({"student_id": "2024001", "name": "持久化测试", "gender": "男"})

        mgr2 = DatabaseManager(db_path)
        svc2 = StudentService(mgr2)
        result = svc2.get_by_id("2024001")
        assert result is not None
        assert result["name"] == "持久化测试"

    def test_should_cascade_delete_grades_when_student_deleted(self, tmp_path):
        db_path = str(tmp_path / "cascade.db")
        mgr = DatabaseManager(db_path)
        mgr.initialize()
        s_svc = StudentService(mgr)
        c_svc = CourseService(mgr)
        g_svc = GradeService(mgr)

        s_svc.create({"student_id": "S001", "name": "级联删除测试", "gender": "男"})
        c_svc.create({"course_id": "C001", "course_name": "测试课程", "credits": 2.0})
        g_svc.create({"student_id": "S001", "course_id": "C001", "score": 85, "exam_type": "期末"})

        assert len(g_svc.get_all()) == 1
        s_svc.delete("S001")
        assert len(g_svc.get_all()) == 0

    def test_should_cascade_delete_grades_when_course_deleted(self, tmp_path):
        db_path = str(tmp_path / "cascade_course.db")
        mgr = DatabaseManager(db_path)
        mgr.initialize()
        s_svc = StudentService(mgr)
        c_svc = CourseService(mgr)
        g_svc = GradeService(mgr)

        s_svc.create({"student_id": "S001", "name": "课程删除测试", "gender": "男"})
        c_svc.create({"course_id": "C001", "course_name": "临时课程", "credits": 2.0})
        g_svc.create({"student_id": "S001", "course_id": "C001", "score": 70, "exam_type": "期末"})

        assert len(g_svc.get_all()) == 1
        c_svc.delete("C001")
        assert len(g_svc.get_all()) == 0


class TestFullWorkflow:

    def test_should_complete_full_workflow_create_student_add_grade_query_stats_export_csv(self, tmp_path):
        db_path = str(tmp_path / "workflow.db")
        mgr = DatabaseManager(db_path)
        mgr.initialize()
        student_svc = StudentService(mgr)
        course_svc = CourseService(mgr)
        grade_svc = GradeService(mgr)

        students_data = [
            {"student_id": "2024001", "name": "张三", "gender": "男", "class_name": "计科1班"},
            {"student_id": "2024002", "name": "李四", "gender": "女", "class_name": "计科1班"},
            {"student_id": "2024003", "name": "王五", "gender": "男", "class_name": "计科2班"},
            {"student_id": "2024004", "name": "赵六", "gender": "男", "class_name": "计科2班"},
        ]
        for s in students_data:
            student_svc.create(s)

        course_svc.create({"course_id": "CS101", "course_name": "计算机基础", "credits": 3.0})
        course_svc.create({"course_id": "MA101", "course_name": "高等数学", "credits": 4.0})

        grades_data = [
            {"student_id": "2024001", "course_id": "CS101", "score": 92, "exam_type": "期末"},
            {"student_id": "2024002", "course_id": "CS101", "score": 85, "exam_type": "期末"},
            {"student_id": "2024003", "course_id": "CS101", "score": 58, "exam_type": "期末"},
            {"student_id": "2024004", "course_id": "CS101", "score": 76, "exam_type": "期末"},
            {"student_id": "2024001", "course_id": "MA101", "score": 45, "exam_type": "期末"},
            {"student_id": "2024002", "course_id": "MA101", "score": 88, "exam_type": "期末"},
            {"student_id": "2024003", "course_id": "MA101", "score": 0, "exam_type": "期末"},
            {"student_id": "2024004", "course_id": "MA101", "score": 67, "exam_type": "期末"},
        ]
        for g in grades_data:
            grade_svc.create(g)

        all_students = student_svc.get_all()
        assert len(all_students) == 4
        all_grades = grade_svc.get_all()
        assert len(all_grades) == 8

        cs101_stats = grade_svc.get_statistics("CS101")
        assert cs101_stats["total_count"] == 4
        assert abs(cs101_stats["avg_score"] - 77.75) < 0.01
        assert cs101_stats["max_score"] == 92
        assert cs101_stats["min_score"] == 58
        assert cs101_stats["pass_count"] == 3
        assert abs(cs101_stats["pass_rate"] - 75.0) < 0.01

        ma101_stats = grade_svc.get_statistics("MA101")
        assert ma101_stats["total_count"] == 4
        assert abs(ma101_stats["avg_score"] - 50.0) < 0.01
        assert ma101_stats["max_score"] == 88
        assert ma101_stats["min_score"] == 0
        assert ma101_stats["pass_count"] == 2
        assert abs(ma101_stats["pass_rate"] - 50.0) < 0.01

        export_path = str(tmp_path / "students_export.csv")
        headers = ["student_id", "name", "gender", "class_name"]
        names = ["学号", "姓名", "性别", "班级"]
        success = export_to_csv(all_students, headers, names, export_path)
        assert success is True
        assert os.path.exists(export_path)

        with open(export_path, "r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            rows = list(reader)
        assert rows[0] == names
        assert len(rows) == 5
        ids_in_csv = [row[0] for row in rows[1:]]
        assert "2024001" in ids_in_csv
        assert "2024004" in ids_in_csv

        zs_grades = grade_svc.get_by_student("2024001")
        assert len(zs_grades) == 2
        course_ids = [g["course_id"] for g in zs_grades]
        assert "CS101" in course_ids
        assert "MA101" in course_ids

    def test_should_maintain_data_consistency_after_update_and_invalidate(self, tmp_path):
        db_path = str(tmp_path / "consistency.db")
        mgr = DatabaseManager(db_path)
        mgr.initialize()
        s_svc = StudentService(mgr)
        c_svc = CourseService(mgr)
        g_svc = GradeService(mgr)

        s_svc.create({"student_id": "S001", "name": "一致性测试"})
        c_svc.create({"course_id": "C001", "course_name": "数据一致性", "credits": 2})

        grade_id = g_svc.create({"student_id": "S001", "course_id": "C001", "score": 65, "exam_type": "期末"})

        g_svc.update(grade_id, 95)
        grade = g_svc.get_by_id(grade_id)
        assert grade["score"] == 95

        logs = g_svc.get_grade_logs(grade_id)
        assert len(logs) == 2
        operations = [log["operation"] for log in logs]
        assert "录入" in operations
        assert "修改" in operations

        g_svc.invalidate(grade_id)
        grade_after = g_svc.get_by_id(grade_id)
        assert grade_after["is_valid"] == 0

        stats = g_svc.get_statistics()
        assert stats["total_count"] == 0

        g_svc.restore(grade_id)
        grade_restored = g_svc.get_by_id(grade_id)
        assert grade_restored["is_valid"] == 1
        stats_after = g_svc.get_statistics()
        assert stats_after["total_count"] == 1

    @pytest.mark.skipif(
        not _can_import_openpyxl(),
        reason="openpyxl not installed"
    )
    def test_should_export_excel_successfully(self, tmp_path):
        db_path = str(tmp_path / "excel_roundtrip.db")
        mgr = DatabaseManager(db_path)
        mgr.initialize()
        student_svc = StudentService(mgr)

        students = [
            {"student_id": "2025001", "name": "Excel测试1", "gender": "男", "class_name": "A班"},
            {"student_id": "2025002", "name": "Excel测试2", "gender": "女", "class_name": "B班"},
        ]
        for s in students:
            student_svc.create(s)

        all_data = student_svc.get_all()
        export_path = str(tmp_path / "students.xlsx")
        headers = ["student_id", "name", "gender", "class_name"]
        names = ["学号", "姓名", "性别", "班级"]
        ok = export_to_excel(all_data, headers, names, export_path, "学生表")
        assert ok is True
        assert os.path.exists(export_path)


class TestTransactionAndForeignKeys:

    def test_should_enable_foreign_keys_by_default(self, tmp_db_path):
        mgr = DatabaseManager(tmp_db_path)
        mgr.initialize()
        conn = mgr.get_connection()
        try:
            row = conn.execute("PRAGMA foreign_keys").fetchone()
            assert row[0] == 1
        finally:
            conn.close()

    def test_should_use_wal_journal_mode(self, tmp_db_path):
        mgr = DatabaseManager(tmp_db_path)
        mgr.initialize()
        conn = mgr.get_connection()
        try:
            row = conn.execute("PRAGMA journal_mode").fetchone()
            assert row[0].lower() == "wal"
        finally:
            conn.close()

    def test_should_reject_insert_with_invalid_foreign_key_student(self, tmp_path):
        db_file = str(tmp_path / "fk_test.db")
        mgr = DatabaseManager(db_file)
        mgr.initialize()
        c_svc = CourseService(mgr)
        c_svc.create({"course_id": "C001", "course_name": "课程", "credits": 1})
        with pytest.raises(Exception):
            conn = mgr.get_connection()
            try:
                conn.execute(
                    "INSERT INTO grades (student_id, course_id, score, exam_type) VALUES (?, ?, ?, ?)",
                    ("不存在的学号", "C001", 80, "期末")
                )
                conn.commit()
            finally:
                conn.close()

    def test_should_create_all_tables_on_initialize(self, tmp_path):
        db_file = str(tmp_path / "tables_test.db")
        mgr = DatabaseManager(db_file)
        mgr.initialize()
        conn = mgr.get_connection()
        try:
            tables = [
                r[0] for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
                ).fetchall()
            ]
            for expected in ["students", "courses", "student_courses", "grades", "grade_logs", "system_logs"]:
                assert expected in tables, f"缺少表 {expected}"
        finally:
            conn.close()
