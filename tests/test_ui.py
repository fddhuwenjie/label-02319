import os
import pytest
from PySide6.QtWidgets import QApplication, QTabWidget
from PySide6.QtCore import Qt

from database.db_manager import DatabaseManager
from services.student_service import StudentService
from services.course_service import CourseService
from services.grade_service import GradeService
from services.log_service import LogService
from ui.student_view import StudentView
from ui.grade_view import GradeView
from ui.themes.theme_manager import ThemeManager


@pytest.fixture
def app_with_db(qtbot, tmp_path):
    db_path = str(tmp_path / "gui_test.db")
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
    }

    if os.path.exists(db_path):
        os.remove(db_path)


@pytest.fixture
def student_view(qtbot, app_with_db):
    view = StudentView(
        app_with_db["student_svc"],
        app_with_db["log_svc"],
    )
    qtbot.addWidget(view)
    return view


@pytest.fixture
def grade_view(qtbot, app_with_db):
    view = GradeView(
        app_with_db["student_svc"],
        app_with_db["course_svc"],
        app_with_db["grade_svc"],
        app_with_db["log_svc"],
    )
    qtbot.addWidget(view)
    return view


@pytest.fixture
def theme_manager(qtbot):
    app = QApplication.instance()
    tm = ThemeManager(app)
    return tm


class TestStudentViewGUI:

    def test_should_show_empty_table_when_no_students(
        self, student_view
    ):
        assert student_view.table.rowCount() == 0
        assert "0" in student_view.count_label.text()

    def test_should_populate_table_when_students_exist(
        self, student_view, app_with_db
    ):
        app_with_db["student_svc"].create({
            "student_id": "2024001",
            "name": "张三",
            "gender": "男",
            "class_name": "计算机1班",
        })
        student_view.refresh_data()

        assert student_view.table.rowCount() == 1
        assert "1" in student_view.count_label.text()

        item = student_view.table.item(0, 0)
        assert item.text() == "2024001"
        item = student_view.table.item(0, 1)
        assert item.text() == "张三"

    def test_should_filter_table_when_searching(
        self, student_view, app_with_db
    ):
        app_with_db["student_svc"].create({
            "student_id": "2024001",
            "name": "张三",
            "class_name": "计算机1班",
        })
        app_with_db["student_svc"].create({
            "student_id": "2024002",
            "name": "李四",
            "class_name": "计算机2班",
        })
        student_view.refresh_data()

        student_view.search_input.setText("张")
        assert student_view.table.rowCount() == 1

        student_view.search_input.setText("")
        assert student_view.table.rowCount() == 2

    def test_should_open_student_dialog_when_adding(
        self, qtbot, student_view
    ):
        add_btn = None
        for child in student_view.findChildren(object):
            if hasattr(child, "text") and "新增学生" in child.text():
                add_btn = child
                break

        assert add_btn is not None

    def test_should_update_table_when_student_added_via_service(
        self, student_view, app_with_db
    ):
        app_with_db["student_svc"].create({
            "student_id": "2024001",
            "name": "张三",
        })
        student_view.refresh_data()

        assert student_view.table.rowCount() == 1

    def test_should_remove_row_when_student_deleted(
        self, student_view, app_with_db
    ):
        app_with_db["student_svc"].create({
            "student_id": "2024001",
            "name": "张三",
        })
        student_view.refresh_data()
        assert student_view.table.rowCount() == 1

        app_with_db["student_svc"].delete("2024001")
        student_view.refresh_data()
        assert student_view.table.rowCount() == 0


class TestGradeViewGUI:

    def test_should_show_empty_table_when_no_grades(
        self, grade_view
    ):
        assert grade_view.table.rowCount() == 0

    def test_should_populate_table_when_grades_exist(
        self, grade_view, app_with_db
    ):
        app_with_db["student_svc"].create({
            "student_id": "2024001",
            "name": "张三",
        })
        app_with_db["course_svc"].create({
            "course_id": "CS101",
            "course_name": "高等数学",
        })
        app_with_db["grade_svc"].create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 85,
            "exam_type": "期末",
        })
        grade_view.refresh_data()

        assert grade_view.table.rowCount() == 1

    def test_should_update_statistics_when_grades_exist(
        self, grade_view, app_with_db
    ):
        app_with_db["student_svc"].create({
            "student_id": "2024001",
            "name": "张三",
        })
        app_with_db["course_svc"].create({
            "course_id": "CS101",
            "course_name": "高等数学",
        })
        app_with_db["grade_svc"].create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 85,
            "exam_type": "期末",
        })
        grade_view.refresh_data()

        stats_text = grade_view.stats_label.text()
        assert "85" in stats_text
        assert "100" in stats_text

    def test_should_sort_table_when_header_clicked(
        self, grade_view, app_with_db
    ):
        app_with_db["student_svc"].create({
            "student_id": "2024001",
            "name": "张三",
        })
        app_with_db["student_svc"].create({
            "student_id": "2024002",
            "name": "李四",
        })
        app_with_db["course_svc"].create({
            "course_id": "CS101",
            "course_name": "高等数学",
        })
        app_with_db["grade_svc"].create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 85,
            "exam_type": "期末",
        })
        app_with_db["grade_svc"].create({
            "student_id": "2024002",
            "course_id": "CS101",
            "score": 60,
            "exam_type": "期末",
        })
        grade_view.refresh_data()

        assert grade_view.table.isSortingEnabled()

        score_col = 5
        grade_view.table.sortByColumn(score_col, Qt.AscendingOrder)

        first_score = grade_view.table.item(0, score_col)
        second_score = grade_view.table.item(1, score_col)
        assert float(first_score.text()) <= float(second_score.text())

    def test_should_filter_grades_when_searching(
        self, grade_view, app_with_db
    ):
        app_with_db["student_svc"].create({
            "student_id": "2024001",
            "name": "张三",
        })
        app_with_db["course_svc"].create({
            "course_id": "CS101",
            "course_name": "高等数学",
        })
        app_with_db["grade_svc"].create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 85,
            "exam_type": "期末",
        })
        grade_view.refresh_data()

        grade_view.search_input.setText("张")
        assert grade_view.table.rowCount() == 1

        grade_view.search_input.setText("不存在")
        assert grade_view.table.rowCount() == 0

        grade_view.search_input.setText("")
        assert grade_view.table.rowCount() == 1

    def test_should_show_invalidated_grade_with_different_style(
        self, grade_view, app_with_db
    ):
        app_with_db["student_svc"].create({
            "student_id": "2024001",
            "name": "张三",
        })
        app_with_db["course_svc"].create({
            "course_id": "CS101",
            "course_name": "高等数学",
        })
        grade_id = app_with_db["grade_svc"].create({
            "student_id": "2024001",
            "course_id": "CS101",
            "score": 85,
            "exam_type": "期末",
        })
        app_with_db["grade_svc"].invalidate(grade_id)
        grade_view.refresh_data()

        status_item = grade_view.table.item(0, 7)
        assert status_item.text() == "已作废"


class TestThemeSwitching:

    def test_should_apply_dark_theme_when_key_provided(
        self, theme_manager
    ):
        result = theme_manager.apply_theme("dark_cyber")
        assert result is True
        assert theme_manager.get_current_theme() == "dark_cyber"
        assert theme_manager.get_current_theme_name() == "深色科技"

    def test_should_apply_light_theme_when_key_provided(
        self, theme_manager
    ):
        result = theme_manager.apply_theme("light_clean")
        assert result is True
        assert theme_manager.get_current_theme() == "light_clean"
        assert theme_manager.get_current_theme_name() == "浅色清新"

    def test_should_return_false_when_applying_nonexistent_theme(
        self, theme_manager
    ):
        result = theme_manager.apply_theme("nonexistent_theme")
        assert result is False

    def test_should_toggle_between_themes(
        self, theme_manager
    ):
        theme_manager.apply_theme("dark_cyber")
        assert theme_manager.get_current_theme() == "dark_cyber"

        next_theme = theme_manager.toggle_theme()
        assert next_theme == "light_clean"
        assert theme_manager.get_current_theme() == "light_clean"

        next_theme = theme_manager.toggle_theme()
        assert next_theme == "dark_cyber"
        assert theme_manager.get_current_theme() == "dark_cyber"

    def test_should_list_available_themes(
        self, theme_manager
    ):
        themes = theme_manager.get_available_themes()
        assert "dark_cyber" in themes
        assert "light_clean" in themes
        assert len(themes) == 2
