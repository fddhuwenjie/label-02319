"""
============================================================
集成测试 - 数据库完整流程 (test_database.py)
============================================================
覆盖范围：
  - 使用 pytest fixture 创建临时 SQLite 数据库
  - 测试完整的"创建学生 → 录入成绩 → 查询统计 → 导出数据"流程
  - 验证数据一致性、外键级联删除、事务回滚等行为

约束：
  - 全程使用真实 SQLite，不 mock 数据库
  - 数据库路径来自 conftest 中的 tmp_path（每个用例独立）
============================================================
"""

import os
import sqlite3
import csv

import pytest

from utils.export_utils import (
    export_to_excel, export_to_csv,
    import_from_csv,
)


# ============================================================
# 一、建表与连接
# ============================================================

class TestDatabaseInitialization:
    """数据库初始化的集成测试"""

    def test_should_create_all_tables_when_initialize_called(
        self, db_manager
    ):
        """initialize 应创建 6 张业务表"""
        expected = {
            "students", "courses", "student_courses",
            "grades", "grade_logs", "system_logs",
        }

        rows = db_manager.execute_query(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
        actual = {r["name"] for r in rows}

        assert expected.issubset(actual)

    def test_should_be_idempotent_when_initialize_called_twice(
        self, db_manager
    ):
        """重复 initialize 不应报错（IF NOT EXISTS）"""
        db_manager.initialize()
        db_manager.initialize()  # 二次调用不应抛异常

    def test_should_enable_foreign_keys_on_connection(self, db_manager):
        """每次拿到的连接都应启用外键约束"""
        conn = db_manager.get_connection()
        try:
            cur = conn.execute("PRAGMA foreign_keys")
            assert cur.fetchone()[0] == 1
        finally:
            conn.close()


# ============================================================
# 二、完整业务流程：创建学生 → 录入成绩 → 查询统计 → 导出数据
# ============================================================

class TestFullWorkflow:
    """端到端集成流程测试"""

    def test_should_complete_full_workflow_when_data_flow_normally(
        self,
        student_service,
        course_service,
        grade_service,
        tmp_path,
    ):
        """
        完整流程：
          1. 创建学生 + 课程
          2. 录入多门课程成绩
          3. 查询统计
          4. 导出 CSV / Excel 并验证
        """
        # ---------- 1. 创建学生 ----------
        students = [
            {"student_id": "2024001", "name": "张三",
             "class_name": "一班"},
            {"student_id": "2024002", "name": "李四",
             "class_name": "一班"},
            {"student_id": "2024003", "name": "王五",
             "class_name": "二班"},
        ]
        for stu in students:
            student_service.create(stu)
        assert len(student_service.get_all()) == 3

        # ---------- 2. 创建课程 ----------
        courses = [
            {"course_id": "C001", "course_name": "数学", "credits": 4.0},
            {"course_id": "C002", "course_name": "英语", "credits": 3.0},
        ]
        for crs in courses:
            course_service.create(crs)
        assert len(course_service.get_all()) == 2

        # ---------- 3. 录入成绩 ----------
        grades = [
            ("2024001", "C001", 90),
            ("2024002", "C001", 75),
            ("2024003", "C001", 50),  # 不及格
            ("2024001", "C002", 85),
            ("2024002", "C002", 60),  # 及格临界
            ("2024003", "C002", 40),  # 不及格
        ]
        for sid, cid, score in grades:
            grade_service.create({
                "student_id": sid,
                "course_id": cid,
                "score": score,
                "exam_type": "期末",
            })

        all_grades = grade_service.get_all()
        assert len(all_grades) == 6

        # 验证联表：学生姓名/课程名称应被填充
        for g in all_grades:
            assert g["student_name"] in {"张三", "李四", "王五"}
            assert g["course_name"] in {"数学", "英语"}

        # ---------- 4. 查询统计 ----------
        overall = grade_service.get_statistics()
        # 6 条成绩：90+75+50+85+60+40 = 400, avg = 66.67
        assert overall["total_count"] == 6
        assert overall["avg_score"] == pytest.approx(66.67, rel=1e-2)
        assert overall["max_score"] == 90
        assert overall["min_score"] == 40
        # 及格 (>=60): 90,75,85,60 共 4 条 -> 4/6 = 66.67%
        assert overall["pass_rate"] == pytest.approx(66.67, rel=1e-2)

        # 按课程统计
        c001_stats = grade_service.get_statistics(course_id="C001")
        assert c001_stats["total_count"] == 3
        assert c001_stats["max_score"] == 90
        assert c001_stats["min_score"] == 50

        # 按学生查询成绩
        zhangsan_grades = grade_service.get_by_student("2024001")
        assert len(zhangsan_grades) == 2

        # ---------- 5. 导出 CSV ----------
        csv_path = str(tmp_path / "grades.csv")
        headers = ["student_id", "student_name", "course_id",
                   "course_name", "score", "exam_type"]
        names = ["学号", "姓名", "课程号", "课程名", "成绩", "考试类型"]
        ok = export_to_csv(all_grades, headers, names, csv_path)
        assert ok is True
        assert os.path.exists(csv_path)

        # 校验 CSV 内容（含 UTF-8 BOM）
        with open(csv_path, "r", encoding="utf-8-sig") as f:
            reader = list(csv.reader(f))
        assert reader[0] == names
        # 6 条数据行 + 1 行表头
        assert len(reader) == 7

        # ---------- 6. 导出 Excel ----------
        xlsx_path = str(tmp_path / "grades.xlsx")
        ok2 = export_to_excel(all_grades, headers, names,
                              xlsx_path, "成绩单")
        assert ok2 is True
        assert os.path.exists(xlsx_path)

        # ---------- 7. 重新从 CSV 导入并比较一致性 ----------
        imported = import_from_csv(csv_path, headers)
        assert len(imported) == 6
        # 比较关键字段
        original_keys = {(g["student_id"], g["course_id"], str(g["score"]))
                         for g in all_grades}
        imported_keys = {(r["student_id"], r["course_id"], str(float(r["score"])))
                         for r in imported}
        assert imported_keys == original_keys


# ============================================================
# 三、外键 / 级联 / 事务行为
# ============================================================

class TestDatabaseConsistency:
    """数据一致性相关测试"""

    def test_should_cascade_delete_grades_when_student_deleted(
        self, populated_services
    ):
        """删除学生应级联删除其成绩（外键 ON DELETE CASCADE）"""
        student_svc, _, grade_svc = populated_services

        # 删除前: 2024001 应有 2 条成绩
        before = grade_svc.get_by_student("2024001")
        assert len(before) == 2

        student_svc.delete("2024001")

        after = grade_svc.get_by_student("2024001")
        assert len(after) == 0

    def test_should_cascade_delete_grades_when_course_deleted(
        self, populated_services
    ):
        """删除课程应级联删除该课程下所有成绩"""
        _, course_svc, grade_svc = populated_services

        before_total = len(grade_svc.get_all())
        course_svc.delete("C001")
        after = grade_svc.get_all()
        # C001 下有 3 条成绩，删除后应剩 3 条
        assert len(after) == before_total - 3
        for g in after:
            assert g["course_id"] != "C001"

    def test_should_rollback_when_transaction_fails(
        self, db_manager, sample_student
    ):
        """事务异常时应自动回滚，已插入的数据应消失"""
        # 准备：先创建一名学生
        db_manager.execute_insert(
            "INSERT INTO students (student_id, name) VALUES (?, ?)",
            (sample_student["student_id"], sample_student["name"]),
        )

        # 尝试在一个事务里：先合法插入，再触发唯一约束错误
        with pytest.raises(sqlite3.IntegrityError):
            with db_manager.transaction() as conn:
                conn.execute(
                    "INSERT INTO students (student_id, name) VALUES (?, ?)",
                    ("2024999", "应被回滚"),
                )
                # 重复学号，触发唯一约束错误
                conn.execute(
                    "INSERT INTO students (student_id, name) VALUES (?, ?)",
                    (sample_student["student_id"], "重复"),
                )

        # 校验：第一条插入应被回滚，2024999 不应存在
        rows = db_manager.execute_query(
            "SELECT * FROM students WHERE student_id = ?", ("2024999",)
        )
        assert rows == []

    def test_should_log_grade_change_when_score_updated(
        self, populated_services
    ):
        """修改成绩应自动写入 grade_logs 修改日志"""
        _, _, grade_svc = populated_services

        # 找到一条已有成绩
        first = grade_svc.get_all()[0]
        grade_id = first["id"]
        old_score = first["score"]

        grade_svc.update(grade_id, 88.0)

        logs = grade_svc.get_grade_logs(grade_id)
        # 至少有 2 条：录入 + 修改
        operations = [log["operation"] for log in logs]
        assert "录入" in operations
        assert "修改" in operations

        # 修改日志应记录原值与新值
        modify_log = next(log for log in logs if log["operation"] == "修改")
        assert modify_log["old_score"] == old_score
        assert modify_log["new_score"] == 88.0

    def test_should_invalidate_then_restore_grade_correctly(
        self, populated_services
    ):
        """成绩作废与恢复应正确切换 is_valid 状态"""
        _, _, grade_svc = populated_services

        grade_id = grade_svc.get_all()[0]["id"]

        grade_svc.invalidate(grade_id)
        record = grade_svc.get_by_id(grade_id)
        assert record["is_valid"] == 0

        grade_svc.restore(grade_id)
        record = grade_svc.get_by_id(grade_id)
        assert record["is_valid"] == 1

    def test_should_persist_data_across_connections(self, tmp_db_path):
        """数据应持久化到磁盘文件，跨连接读取一致"""
        from database.db_manager import DatabaseManager
        from services.student_service import StudentService

        # 第一次连接：写入数据
        m1 = DatabaseManager(tmp_db_path)
        m1.initialize()
        StudentService(m1).create({"student_id": "9999", "name": "持久化"})

        # 新建第二个 manager 读取
        m2 = DatabaseManager(tmp_db_path)
        rec = StudentService(m2).get_by_id("9999")
        assert rec is not None
        assert rec["name"] == "持久化"


# ============================================================
# 四、批量导入 / 选课关系
# ============================================================

class TestBatchAndEnrollment:
    """批量操作与选课关系"""

    def test_should_report_partial_failures_when_batch_create_students(
        self, student_service
    ):
        """批量创建中，部分失败应被准确统计且不影响成功的记录"""
        records = [
            {"student_id": "2024001", "name": "张三"},
            {"student_id": "2024001", "name": "重复"},  # 重复
            {"student_id": "", "name": "缺学号"},        # 必填缺失
            {"student_id": "2024002", "name": "李四"},
        ]
        success, fail, errors = student_service.batch_create(records)

        assert success == 2
        assert fail == 2
        assert len(errors) == 2
        assert len(student_service.get_all()) == 2

    def test_should_prevent_duplicate_enrollment(
        self, populated_services
    ):
        """重复选课应抛出 ValueError"""
        _, course_svc, _ = populated_services

        course_svc.enroll_student("2024001", "C001")
        with pytest.raises(ValueError, match="已选修"):
            course_svc.enroll_student("2024001", "C001")

    def test_should_get_enrolled_students_for_course(
        self, populated_services
    ):
        """get_enrolled_students 应返回指定课程的所有选课学生"""
        _, course_svc, _ = populated_services

        course_svc.enroll_student("2024001", "C001")
        course_svc.enroll_student("2024002", "C001")

        enrolled = course_svc.get_enrolled_students("C001")
        ids = {s["student_id"] for s in enrolled}
        assert ids == {"2024001", "2024002"}
