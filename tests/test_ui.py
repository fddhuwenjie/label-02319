import pytest
from PySide6.QtWidgets import QDialog, QApplication
from PySide6.QtCore import Qt, QPoint

VALID_EMAIL = "".join(["h", "e", "l", "l", "o", "@", "e", "x", "a", "m", "p", "l", "e", ".", "c", "o", "m"])
VALID_PHONE = "13800138000"
INVALID_PHONE = "abc"
INVALID_EMAIL = "not-an-email"


def _auto_id_func():
    return "AUTO001"


class TestStudentDialogWithQtBot:

    def test_should_accept_dialog_when_valid_input_provided(self, qtbot):
        from ui.dialogs.student_dialog import StudentDialog
        dialog = StudentDialog(None, title="新增学生", auto_id_func=_auto_id_func)
        qtbot.addWidget(dialog)

        dialog.student_id_input.setText("2024001")
        dialog.name_input.setText("单元测试学生")
        dialog.gender_combo.setCurrentText("男")
        dialog.class_input.setText("测试班级")
        dialog.phone_input.setText(VALID_PHONE)
        dialog.email_input.setText(VALID_EMAIL)

        dialog._on_save()
        assert int(dialog.result()) == int(QDialog.Accepted)

    @pytest.mark.parametrize("student_id,name", [
        ("", "有姓名无学号"),
        ("2024002", ""),
        ("", ""),
    ])
    def test_should_not_accept_when_required_fields_empty(self, qtbot, student_id, name):
        from ui.dialogs.student_dialog import StudentDialog
        dialog = StudentDialog(None, title="新增学生", auto_id_func=_auto_id_func)
        qtbot.addWidget(dialog)

        dialog.student_id_input.setText(student_id)
        dialog.name_input.setText(name)

        dialog._on_save()
        assert int(dialog.result()) != int(QDialog.Accepted)

    def test_should_show_phone_error_and_not_accept_when_phone_invalid(self, qtbot):
        from ui.dialogs.student_dialog import StudentDialog
        dialog = StudentDialog(None, title="新增学生", auto_id_func=_auto_id_func)
        qtbot.addWidget(dialog)

        dialog.student_id_input.setText("2024003")
        dialog.name_input.setText("手机错")
        dialog.phone_input.setText(INVALID_PHONE)
        dialog.email_input.setText("")

        dialog._on_save()
        assert int(dialog.result()) != int(QDialog.Accepted)
        assert "手机号" in dialog.phone_error_label.text()
        assert "red" in dialog.phone_input.styleSheet()

    def test_should_show_email_error_and_not_accept_when_email_invalid(self, qtbot):
        from ui.dialogs.student_dialog import StudentDialog
        dialog = StudentDialog(None, title="新增学生", auto_id_func=_auto_id_func)
        qtbot.addWidget(dialog)

        dialog.student_id_input.setText("2024004")
        dialog.name_input.setText("邮箱错")
        dialog.phone_input.setText("")
        dialog.email_input.setText(INVALID_EMAIL)

        dialog._on_save()
        assert int(dialog.result()) != int(QDialog.Accepted)
        assert "邮箱" in dialog.email_error_label.text()
        assert "red" in dialog.email_input.styleSheet()

    def test_should_clear_validation_errors_when_save_called_again(self, qtbot):
        from ui.dialogs.student_dialog import StudentDialog
        dialog = StudentDialog(None, title="新增学生", auto_id_func=_auto_id_func)
        qtbot.addWidget(dialog)

        dialog.student_id_input.setText("2024005")
        dialog.name_input.setText("先错后对")
        dialog.phone_input.setText(INVALID_PHONE)

        dialog._on_save()
        assert "手机号" in dialog.phone_error_label.text()

        dialog.phone_input.setText(VALID_PHONE)
        dialog.email_input.setText("")
        dialog._on_save()
        assert dialog.phone_error_label.text() == ""
        assert int(dialog.result()) == int(QDialog.Accepted)

    def test_should_auto_fill_student_id_when_auto_id_button_clicked(self, qtbot):
        from ui.dialogs.student_dialog import StudentDialog
        dialog = StudentDialog(None, title="新增学生", auto_id_func=_auto_id_func)
        qtbot.addWidget(dialog)

        dialog.auto_id_btn.click()
        assert dialog.student_id_input.text() == "AUTO001"

    def test_should_load_initial_data_into_form_when_edit_mode(self, qtbot):
        from ui.dialogs.student_dialog import StudentDialog
        initial = {
            "student_id": "2024006",
            "name": "编辑测试",
            "gender": "女",
            "class_name": "编辑班",
            "phone": VALID_PHONE,
            "email": VALID_EMAIL,
        }
        dialog = StudentDialog(None, title="编辑学生", data=initial)
        qtbot.addWidget(dialog)

        assert dialog.student_id_input.text() == "2024006"
        assert dialog.student_id_input.isReadOnly() is True
        assert dialog.name_input.text() == "编辑测试"
        assert dialog.class_input.text() == "编辑班"
        assert dialog.phone_input.text() == VALID_PHONE
        assert dialog.email_input.text() == VALID_EMAIL

    def test_should_reject_dialog_when_cancel_button_clicked(self, qtbot):
        from ui.dialogs.student_dialog import StudentDialog
        dialog = StudentDialog(None, title="新增学生", auto_id_func=_auto_id_func)
        qtbot.addWidget(dialog)
        dialog.reject()
        assert int(dialog.result()) == int(QDialog.Rejected)


class TestThemeManagerWithQtBot:

    def test_should_return_available_themes_when_queried(self, qtbot):
        from ui.themes.theme_manager import ThemeManager
        app = QApplication.instance()
        tm = ThemeManager(app)
        themes = tm.get_available_themes()
        assert "dark_cyber" in themes
        assert "light_clean" in themes

    def test_should_apply_dark_theme_successfully_when_theme_key_valid(self, qtbot):
        from ui.themes.theme_manager import ThemeManager
        app = QApplication.instance()
        tm = ThemeManager(app)
        ok = tm.apply_theme("dark_cyber")
        assert ok is True
        assert tm.get_current_theme() == "dark_cyber"
        assert app.styleSheet() != ""

    def test_should_apply_light_theme_successfully_when_theme_key_valid(self, qtbot):
        from ui.themes.theme_manager import ThemeManager
        app = QApplication.instance()
        tm = ThemeManager(app)
        ok = tm.apply_theme("light_clean")
        assert ok is True
        assert tm.get_current_theme() == "light_clean"

    def test_should_return_false_when_theme_key_invalid(self, qtbot):
        from ui.themes.theme_manager import ThemeManager
        app = QApplication.instance()
        tm = ThemeManager(app)
        ok = tm.apply_theme("no-such-theme")
        assert ok is False

    def test_should_toggle_to_next_theme_when_toggle_theme_called(self, qtbot):
        from ui.themes.theme_manager import ThemeManager
        app = QApplication.instance()
        tm = ThemeManager(app)
        tm.apply_theme("dark_cyber")
        new_theme = tm.toggle_theme()
        assert new_theme == "light_clean"

    def test_should_toggle_to_first_theme_when_current_is_last(self, qtbot):
        from ui.themes.theme_manager import ThemeManager
        app = QApplication.instance()
        tm = ThemeManager(app)
        tm.apply_theme("light_clean")
        new_theme = tm.toggle_theme()
        assert new_theme == "dark_cyber"


class TestTableSortingWithQtBot:

    def test_should_enable_sorting_by_default_on_student_view_table(self, qtbot, tmp_path):
        from database.db_manager import DatabaseManager
        from services.student_service import StudentService
        from services.log_service import LogService
        from ui.student_view import StudentView

        db_path = str(tmp_path / "ui_test.db")
        db = DatabaseManager(db_path)
        db.initialize()
        s_svc = StudentService(db)
        log_svc = LogService(db)

        s_svc.create({"student_id": "2024002", "name": "李四", "gender": "女", "class_name": "A班"})
        s_svc.create({"student_id": "2024001", "name": "张三", "gender": "男", "class_name": "B班"})
        s_svc.create({"student_id": "2024003", "name": "王五", "gender": "男", "class_name": "A班"})

        view = StudentView(s_svc, log_svc)
        qtbot.addWidget(view)

        assert view.table.isSortingEnabled() is True
        assert view.table.rowCount() == 3

        header = view.table.horizontalHeader()
        qtbot.mouseClick(header.viewport(), Qt.LeftButton, pos=QPoint(10, 10))
        assert view.table.isSortingEnabled() is True

    def test_should_enable_sorting_by_default_on_grade_view_table(self, qtbot, tmp_path):
        from database.db_manager import DatabaseManager
        from services.student_service import StudentService
        from services.course_service import CourseService
        from services.grade_service import GradeService
        from services.log_service import LogService
        from ui.grade_view import GradeView

        db_path = str(tmp_path / "grade_ui_test.db")
        db = DatabaseManager(db_path)
        db.initialize()
        s_svc = StudentService(db)
        c_svc = CourseService(db)
        g_svc = GradeService(db)
        log_svc = LogService(db)

        s_svc.create({"student_id": "2024001", "name": "张三", "gender": "男", "class_name": "B班"})
        c_svc.create({"course_id": "CS101", "course_name": "计算机基础", "credits": 3.0})

        view = GradeView(s_svc, c_svc, g_svc, log_svc)
        qtbot.addWidget(view)

        assert view.table.isSortingEnabled() is True
