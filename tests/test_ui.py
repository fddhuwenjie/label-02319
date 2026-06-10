import sys
import os
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QPushButton
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from database.db_manager import DatabaseManager
from services.student_service import StudentService
from services.course_service import CourseService
from services.grade_service import GradeService
from services.log_service import LogService
from ui.student_view import StudentView
from ui.grade_view import GradeView
from ui.themes.theme_manager import ThemeManager
from ui.dialogs.student_dialog import StudentDialog


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    yield app


@pytest.fixture
def temp_db(tmp_path):
    db_path = str(tmp_path / "test.db")
    db = DatabaseManager(db_path)
    db.initialize()
    yield db


@pytest.fixture
def student_service(temp_db):
    return StudentService(temp_db)


@pytest.fixture
def course_service(temp_db):
    return CourseService(temp_db)


@pytest.fixture
def grade_service(temp_db):
    return GradeService(temp_db)


@pytest.fixture
def log_service(temp_db):
    return LogService(temp_db)


def _find_button(widget, text):
    for btn in widget.findChildren(QPushButton):
        if btn.text() == text:
            return btn
    return None


class TestStudentDialog:
    """学生表单对话框测试"""

    def test_should_generate_student_id_when_auto_id_button_clicked(self, qapp, qtbot):
        generated_id = "2024999"
        dialog = StudentDialog(
            None, title="新增学生",
            auto_id_func=lambda: generated_id
        )
        qtbot.addWidget(dialog)

        qtbot.mouseClick(dialog.auto_id_btn, Qt.LeftButton)

        assert dialog.student_id_input.text() == generated_id

    def test_should_show_phone_error_when_invalid_phone(self, qapp, qtbot):
        dialog = StudentDialog(
            None, title="新增学生",
            auto_id_func=lambda: "2024001"
        )
        qtbot.addWidget(dialog)
        dialog.show()
        QTest.qWait(50)

        dialog.student_id_input.setText("2024001")
        dialog.name_input.setText("张三")
        dialog.phone_input.setText("invalid")

        save_btn = _find_button(dialog, "保 存")
        assert save_btn is not None

        qtbot.mouseClick(save_btn, Qt.LeftButton)

        assert dialog.phone_error_label.text() != ""
        assert "手机号" in dialog.phone_error_label.text()

    def test_should_show_email_error_when_invalid_email(self, qapp, qtbot):
        dialog = StudentDialog(
            None, title="新增学生",
            auto_id_func=lambda: "2024001"
        )
        qtbot.addWidget(dialog)
        dialog.show()
        QTest.qWait(50)

        dialog.student_id_input.setText("2024001")
        dialog.name_input.setText("张三")
        dialog.email_input.setText("notanemail")

        save_btn = _find_button(dialog, "保 存")
        assert save_btn is not None

        qtbot.mouseClick(save_btn, Qt.LeftButton)

        assert dialog.email_error_label.text() != ""
        assert "邮箱" in dialog.email_error_label.text()

    def test_should_not_accept_when_student_id_empty(self, qapp, qtbot):
        dialog = StudentDialog(
            None, title="新增学生",
            auto_id_func=lambda: ""
        )
        qtbot.addWidget(dialog)

        dialog.name_input.setText("张三")

        accepted = False

        def on_accepted():
            nonlocal accepted
            accepted = True

        dialog.accepted.connect(on_accepted)

        save_btn = _find_button(dialog, "保 存")
        if save_btn:
            qtbot.mouseClick(save_btn, Qt.LeftButton)

        assert accepted is False

    def test_should_not_accept_when_name_empty(self, qapp, qtbot):
        dialog = StudentDialog(
            None, title="新增学生",
            auto_id_func=lambda: "2024001"
        )
        qtbot.addWidget(dialog)

        dialog.student_id_input.setText("2024001")
        dialog.name_input.setText("")

        accepted = False

        def on_accepted():
            nonlocal accepted
            accepted = True

        dialog.accepted.connect(on_accepted)

        save_btn = _find_button(dialog, "保 存")
        if save_btn:
            qtbot.mouseClick(save_btn, Qt.LeftButton)

        assert accepted is False

    def test_should_load_data_when_edit_mode(self, qapp, qtbot):
        data = {
            "student_id": "2024001",
            "name": "张三",
            "gender": "男",
            "class_name": "计算机1班",
            "birth_date": "2005-06-15",
            "phone": "13800138000",
            "email": "zhangsan@example.com"
        }
        dialog = StudentDialog(None, title="编辑学生", data=data)
        qtbot.addWidget(dialog)

        assert dialog.student_id_input.text() == "2024001"
        assert dialog.name_input.text() == "张三"
        assert dialog.gender_combo.currentText() == "男"
        assert dialog.class_input.text() == "计算机1班"
        assert dialog.phone_input.text() == "13800138000"
        assert dialog.email_input.text() == "zhangsan@example.com"
        assert dialog.student_id_input.isReadOnly() is True

    def test_should_return_form_data_when_get_data_called(self, qapp, qtbot):
        dialog = StudentDialog(
            None, title="新增学生",
            auto_id_func=lambda: "2024001"
        )
        qtbot.addWidget(dialog)

        dialog.student_id_input.setText("2024001")
        dialog.name_input.setText("李四")
        dialog.gender_combo.setCurrentText("女")
        dialog.class_input.setText("软件1班")

        data = dialog.get_data()

        assert data["student_id"] == "2024001"
        assert data["name"] == "李四"
        assert data["gender"] == "女"
        assert data["class_name"] == "软件1班"

    def test_should_accept_dialog_when_valid_data_submitted(self, qapp, qtbot):
        dialog = StudentDialog(
            None, title="新增学生",
            auto_id_func=lambda: "2024001"
        )
        qtbot.addWidget(dialog)

        dialog.student_id_input.setText("2024001")
        dialog.name_input.setText("张三")
        dialog.phone_input.setText("13800138000")
        dialog.email_input.setText("test@example.com")

        save_btn = _find_button(dialog, "保 存")
        assert save_btn is not None

        with qtbot.waitSignal(dialog.accepted, timeout=1000):
            qtbot.mouseClick(save_btn, Qt.LeftButton)


class TestStudentView:
    """学生管理视图测试"""

    def test_should_display_students_in_table_when_data_loaded(
        self, qapp, qtbot, student_service, log_service
    ):
        student_service.create({"student_id": "2024001", "name": "张三"})
        student_service.create({"student_id": "2024002", "name": "李四"})

        view = StudentView(student_service, log_service)
        qtbot.addWidget(view)

        assert view.table.rowCount() == 2
        assert "共 2 条记录" in view.count_label.text()

    def test_should_search_students_when_keyword_entered(
        self, qapp, qtbot, student_service, log_service
    ):
        view = StudentView(student_service, log_service)
        qtbot.addWidget(view)

        student_service.create({"student_id": "2024001", "name": "张三"})
        student_service.create({"student_id": "2024002", "name": "李四"})
        student_service.create({"student_id": "2024003", "name": "王五"})
        view.refresh_data()

        assert view.table.rowCount() == 3

        view.search_input.setText("张")
        QTest.qWait(50)
        view.refresh_data()

        assert view.table.rowCount() == 1

    def test_should_sort_table_when_header_clicked(
        self, qapp, qtbot, student_service, log_service
    ):
        view = StudentView(student_service, log_service)
        qtbot.addWidget(view)

        student_service.create({"student_id": "2024003", "name": "王五"})
        student_service.create({"student_id": "2024001", "name": "张三"})
        student_service.create({"student_id": "2024002", "name": "李四"})
        view.refresh_data()

        header = view.table.horizontalHeader()
        header.sectionClicked.emit(0)
        QTest.qWait(100)

        assert view.table.rowCount() == 3

        first_item = view.table.item(0, 0)
        assert first_item is not None
        assert first_item.text() == "2024001"


class TestGradeView:
    """成绩管理视图测试"""

    def test_should_display_grades_in_table_when_data_loaded(
        self, qapp, qtbot, student_service, course_service, grade_service, log_service
    ):
        student_service.create({"student_id": "2024001", "name": "张三"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})
        grade_service.create({
            "student_id": "2024001", "course_id": "CS001",
            "score": 85, "exam_type": "期末"
        })

        view = GradeView(student_service, course_service, grade_service, log_service)
        qtbot.addWidget(view)

        assert view.table.rowCount() == 1
        assert "共 1 条记录" in view.count_label.text()

    def test_should_sort_grades_when_score_header_clicked(
        self, qapp, qtbot, student_service, course_service, grade_service, log_service
    ):
        student_service.create({"student_id": "2024001", "name": "张三"})
        student_service.create({"student_id": "2024002", "name": "李四"})
        student_service.create({"student_id": "2024003", "name": "王五"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})

        grade_service.create({
            "student_id": "2024001", "course_id": "CS001",
            "score": 85, "exam_type": "期末"
        })
        grade_service.create({
            "student_id": "2024002", "course_id": "CS001",
            "score": 95, "exam_type": "期末"
        })
        grade_service.create({
            "student_id": "2024003", "course_id": "CS001",
            "score": 70, "exam_type": "期末"
        })

        view = GradeView(student_service, course_service, grade_service, log_service)
        qtbot.addWidget(view)

        assert view.table.rowCount() == 3

        score_col = -1
        for i, (key, _) in enumerate(view.COLUMNS):
            if key == "score":
                score_col = i
                break
        assert score_col >= 0

        header = view.table.horizontalHeader()
        header.sectionClicked.emit(score_col)
        QTest.qWait(100)

        first_score_item = view.table.item(0, score_col)
        assert first_score_item is not None

    def test_should_show_statistics_when_grades_exist(
        self, qapp, qtbot, student_service, course_service, grade_service, log_service
    ):
        student_service.create({"student_id": "2024001", "name": "张三"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})
        grade_service.create({
            "student_id": "2024001", "course_id": "CS001",
            "score": 80, "exam_type": "期末"
        })

        view = GradeView(student_service, course_service, grade_service, log_service)
        qtbot.addWidget(view)

        assert "平均分" in view.stats_label.text()
        assert "80" in view.stats_label.text()

    def test_should_search_grades_when_keyword_entered(
        self, qapp, qtbot, student_service, course_service, grade_service, log_service
    ):
        student_service.create({"student_id": "2024001", "name": "张三"})
        student_service.create({"student_id": "2024002", "name": "李四"})
        course_service.create({"course_id": "CS001", "course_name": "计算机基础"})
        grade_service.create({
            "student_id": "2024001", "course_id": "CS001",
            "score": 80, "exam_type": "期末"
        })
        grade_service.create({
            "student_id": "2024002", "course_id": "CS001",
            "score": 90, "exam_type": "期末"
        })

        view = GradeView(student_service, course_service, grade_service, log_service)
        qtbot.addWidget(view)

        assert view.table.rowCount() == 2

        view.search_input.setText("张")
        QTest.qWait(50)
        view.refresh_data()

        assert view.table.rowCount() == 1


class TestThemeManager:
    """主题管理器测试"""

    def test_should_return_available_themes(self, qapp):
        theme_manager = ThemeManager(qapp)
        themes = theme_manager.get_available_themes()

        assert isinstance(themes, dict)
        assert "dark_cyber" in themes
        assert "light_clean" in themes
        assert "name" in themes["dark_cyber"]
        assert "file" in themes["dark_cyber"]

    def test_should_return_current_theme(self, qapp):
        theme_manager = ThemeManager(qapp)

        assert theme_manager.get_current_theme() == ""
        assert theme_manager.get_current_theme_name() == "未知"

    def test_should_apply_theme_when_valid_theme_key(self, qapp):
        theme_manager = ThemeManager(qapp)

        result = theme_manager.apply_theme("dark_cyber")

        assert result is True
        assert theme_manager.get_current_theme() == "dark_cyber"
        assert theme_manager.get_current_theme_name() == "深色科技"

    def test_should_return_false_when_invalid_theme_key(self, qapp):
        theme_manager = ThemeManager(qapp)

        result = theme_manager.apply_theme("invalid_theme")

        assert result is False
        assert theme_manager.get_current_theme() == ""

    def test_should_toggle_theme_between_two_themes(self, qapp):
        theme_manager = ThemeManager(qapp)

        first_theme = theme_manager.toggle_theme()
        second_theme = theme_manager.toggle_theme()

        assert first_theme in ["dark_cyber", "light_clean"]
        assert second_theme in ["dark_cyber", "light_clean"]
        assert first_theme != second_theme

    def test_should_cycle_back_after_two_toggles(self, qapp):
        theme_manager = ThemeManager(qapp)

        theme_manager.apply_theme("dark_cyber")
        assert theme_manager.get_current_theme() == "dark_cyber"

        theme_manager.toggle_theme()
        assert theme_manager.get_current_theme() == "light_clean"

        theme_manager.toggle_theme()
        assert theme_manager.get_current_theme() == "dark_cyber"
