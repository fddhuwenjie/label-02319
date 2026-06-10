import os
import tempfile
import pytest
from utils.export_utils import export_to_excel, export_to_csv, import_from_excel, import_from_csv


class TestStudentGradeWorkflow:
    """学生成绩管理完整流程集成测试"""

    def test_should_complete_full_workflow_when_all_steps_succeed(
        self, temp_db, student_service, course_service, grade_service, log_service
    ):
        """测试完整流程：创建学生→创建课程→录入成绩→查询统计→验证数据一致性"""

        # 1. 创建学生
        student_data = [
            {"student_id": "2024001", "name": "张三", "gender": "男", "class_name": "计算机1班"},
            {"student_id": "2024002", "name": "李四", "gender": "女", "class_name": "计算机1班"},
            {"student_id": "2024003", "name": "王五", "gender": "男", "class_name": "计算机2班"},
        ]
        for data in student_data:
            student_service.create(data)

        students = student_service.get_all()
        assert len(students) == 3

        # 2. 创建课程
        course_data = [
            {"course_id": "CS001", "course_name": "计算机基础", "credits": 3.0},
            {"course_id": "CS002", "course_name": "数据结构", "credits": 4.0},
        ]
        for data in course_data:
            course_service.create(data)

        courses = course_service.get_all()
        assert len(courses) == 2

        # 3. 录入成绩
        grade_data = [
            {"student_id": "2024001", "course_id": "CS001", "score": 85, "exam_type": "期末"},
            {"student_id": "2024001", "course_id": "CS002", "score": 92, "exam_type": "期末"},
            {"student_id": "2024002", "course_id": "CS001", "score": 78, "exam_type": "期末"},
            {"student_id": "2024002", "course_id": "CS002", "score": 55, "exam_type": "期末"},
            {"student_id": "2024003", "course_id": "CS001", "score": 95, "exam_type": "期末"},
        ]
        for data in grade_data:
            grade_service.create(data)

        all_grades = grade_service.get_all()
        assert len(all_grades) == 5

        # 4. 查询学生成绩
        student1_grades = grade_service.get_by_student("2024001")
        assert len(student1_grades) == 2
        scores = [g["score"] for g in student1_grades]
        assert 85 in scores
        assert 92 in scores

        # 5. 验证成绩统计
        stats = grade_service.get_statistics()
        assert stats["total_count"] == 5
        assert stats["avg_score"] == (85 + 92 + 78 + 55 + 95) / 5
        assert stats["max_score"] == 95
        assert stats["min_score"] == 55
        assert stats["pass_count"] == 4
        assert stats["pass_rate"] == 80.0

        # 6. 按课程统计
        cs001_stats = grade_service.get_statistics(course_id="CS001")
        assert cs001_stats["total_count"] == 3
        assert cs001_stats["avg_score"] == (85 + 78 + 95) / 3

        # 7. 更新成绩并验证修改日志
        grade_id = grade_service.search("2024001")[0]["id"]
        grade_service.update(grade_id, 90)

        logs = grade_service.get_grade_logs(grade_id)
        assert len(logs) >= 2
        operations = [log["operation"] for log in logs]
        assert "录入" in operations
        assert "修改" in operations

        # 8. 验证数据一致性
        updated_grade = grade_service.get_by_id(grade_id)
        assert updated_grade["score"] == 90

        # 9. 删除学生并验证级联删除
        student_service.delete("2024003")
        remaining_students = student_service.get_all()
        assert len(remaining_students) == 2

        remaining_grades = grade_service.get_all()
        assert len(remaining_grades) == 4

    def test_should_maintain_data_consistency_when_transaction_rolls_back(self, temp_db):
        """测试事务回滚时数据一致性"""
        from database.db_manager import DatabaseManager
        from services.student_service import StudentService

        db = temp_db
        student_svc = StudentService(db)

        student_svc.create({"student_id": "2024001", "name": "张三"})
        assert len(student_svc.get_all()) == 1

        try:
            with db.transaction() as conn:
                conn.execute("INSERT INTO students (student_id, name) VALUES (?, ?)",
                             ("2024002", "李四"))
                raise ValueError("模拟异常，触发回滚")
        except ValueError:
            pass

        students = student_svc.get_all()
        assert len(students) == 1
        assert students[0]["student_id"] == "2024001"

    def test_should_cascade_delete_grades_when_student_deleted(
        self, student_service, course_service, grade_service
    ):
        """测试删除学生时级联删除成绩"""
        student_service.create({"student_id": "2024001", "name": "张三"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})
        grade_service.create({
            "student_id": "2024001", "course_id": "CS001",
            "score": 80, "exam_type": "期末"
        })

        assert len(grade_service.get_all()) == 1

        student_service.delete("2024001")

        assert len(grade_service.get_all()) == 0
        assert len(student_service.get_all()) == 0

    def test_should_cascade_delete_grades_when_course_deleted(
        self, student_service, course_service, grade_service
    ):
        """测试删除课程时级联删除成绩"""
        student_service.create({"student_id": "2024001", "name": "张三"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})
        grade_service.create({
            "student_id": "2024001", "course_id": "CS001",
            "score": 80, "exam_type": "期末"
        })

        assert len(grade_service.get_all()) == 1

        course_service.delete("CS001")

        assert len(grade_service.get_all()) == 0
        assert len(course_service.get_all()) == 0


class TestExportImportWorkflow:
    """数据导出导入集成测试"""

    def test_should_export_and_import_students_correctly(self, student_service, temp_db):
        """测试学生数据的导出和导入，验证数据一致性"""
        original_students = [
            {"student_id": "2024001", "name": "张三", "gender": "男",
             "class_name": "计算机1班", "phone": "13800138000", "email": "zhangsan@example.com"},
            {"student_id": "2024002", "name": "李四", "gender": "女",
             "class_name": "软件1班", "phone": "13900139000", "email": "lisi@example.com"},
        ]
        for s in original_students:
            student_service.create(s)

        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
            csv_path = f.name

        try:
            headers = ["student_id", "name", "gender", "class_name", "phone", "email"]
            header_names = ["学号", "姓名", "性别", "班级", "电话", "邮箱"]
            data = student_service.get_all()

            result = export_to_csv(data, headers, header_names, csv_path)
            assert result is True
            assert os.path.exists(csv_path)

            imported = import_from_csv(csv_path, headers)
            assert len(imported) == 2
            assert imported[0]["student_id"] == "2024001"
            assert imported[0]["name"] == "张三"
            assert imported[1]["student_id"] == "2024002"
            assert imported[1]["name"] == "李四"
        finally:
            if os.path.exists(csv_path):
                os.unlink(csv_path)

    def test_should_export_grades_to_csv(self, student_service, course_service, grade_service):
        """测试成绩数据导出"""
        student_service.create({"student_id": "2024001", "name": "张三"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})
        grade_service.create({
            "student_id": "2024001", "course_id": "CS001",
            "score": 85, "exam_type": "期末"
        })

        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
            csv_path = f.name

        try:
            grades = grade_service.get_all()
            headers = ["student_id", "student_name", "course_id", "course_name", "score", "exam_type"]
            header_names = ["学号", "姓名", "课程号", "课程名", "成绩", "考试类型"]

            result = export_to_csv(grades, headers, header_names, csv_path)
            assert result is True

            imported = import_from_csv(csv_path, headers)
            assert len(imported) == 1
            assert imported[0]["student_id"] == "2024001"
            assert imported[0]["student_name"] == "张三"
            assert float(imported[0]["score"]) == 85.0
        finally:
            if os.path.exists(csv_path):
                os.unlink(csv_path)

    def test_should_export_and_import_with_excel(self, student_service):
        """测试 Excel 格式的导出导入"""
        try:
            import openpyxl
        except ImportError:
            pytest.skip("openpyxl not installed")

        student_service.create({
            "student_id": "2024001", "name": "张三",
            "gender": "男", "class_name": "计算机1班"
        })
        student_service.create({
            "student_id": "2024002", "name": "李四",
            "gender": "女", "class_name": "软件1班"
        })

        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            xlsx_path = f.name

        try:
            data = student_service.get_all()
            headers = ["student_id", "name", "gender", "class_name"]
            names = ["学号", "姓名", "性别", "班级"]

            result = export_to_excel(data, headers, names, xlsx_path, "学生信息")
            assert result is True
            assert os.path.exists(xlsx_path)

            imported = import_from_excel(xlsx_path, headers)
            assert len(imported) == 2
            assert imported[0]["student_id"] == "2024001"
            assert imported[1]["name"] == "李四"
        finally:
            if os.path.exists(xlsx_path):
                os.unlink(xlsx_path)


class TestBatchOperations:
    """批量操作集成测试"""

    def test_should_batch_create_students_with_mixed_results(self, student_service):
        """测试批量创建学生，包含成功和失败的情况"""
        records = [
            {"student_id": "2024001", "name": "张三"},
            {"student_id": "2024002", "name": "李四"},
            {"student_id": "2024001", "name": "重复学号"},
            {"student_id": "", "name": "无学号"},
            {"student_id": "2024003", "name": "王五", "phone": "invalid"},
        ]

        success, fail, errors = student_service.batch_create(records)

        assert success == 2
        assert fail == 3
        assert len(errors) == 3

        all_students = student_service.get_all()
        assert len(all_students) == 2

    def test_should_batch_create_grades_with_mixed_results(
        self, student_service, course_service, grade_service
    ):
        """测试批量录入成绩"""
        student_service.create({"student_id": "2024001", "name": "张三"})
        student_service.create({"student_id": "2024002", "name": "李四"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})

        records = [
            {"student_id": "2024001", "course_id": "CS001", "score": 80, "exam_type": "期末"},
            {"student_id": "2024002", "course_id": "CS001", "score": 90, "exam_type": "期末"},
            {"student_id": "2024001", "course_id": "CS001", "score": 85, "exam_type": "期末"},
            {"student_id": "2024001", "course_id": "CS001", "score": 150, "exam_type": "期中"},
        ]

        success, fail, errors = grade_service.batch_create(records)

        assert success == 2
        assert fail == 2
        assert len(errors) == 2
