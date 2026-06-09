"""
============================================================
GUI 测试 - 主窗口、表单、表格交互 (test_ui.py)
============================================================
覆盖范围（pytest-qt qtbot）：
  1. 学生添加表单的输入与提交
  2. 成绩列表的排序点击
  3. 主题切换功能

约束：
  - 使用 pytest-qt 的 qtbot 模拟用户操作
  - 数据库使用 conftest 提供的临时 SQLite（真实非 mock）
  - 不依赖 pytest 之外的测试框架
============================================================
"""

import os
import sys

import pytest

# 在无显示器环境（CI/headless）下使用 offscreen 平台
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication, QDialog  # noqa: E402

from services.student_service import StudentService  # noqa: E402
from services.course_service import CourseService  # noqa: E402
from services.grade_service import GradeService  # noqa: E402
from services.log_service import LogService  # noqa: E402

from ui.dialogs.student_dialog import StudentDialog  # noqa: E402
from ui.student_view import StudentView  # noqa: E402
from ui.grade_view import GradeView  # noqa: E402
from ui.themes.theme_manager import ThemeManager  # noqa: E402


# ============================================================
# Fixtures
# ============================================================

@pytest.fixture
def services(db_manager):
    """构造一组 Service 实例供 UI 视图使用"""
    return {
        "student": StudentService(db_manager),
        "course": CourseService(db_manager),
        "grade": GradeService(db_manager),
        "log": LogService(db_manager),
    }


@pytest.fixture
def populated_db(services):
    """预置数据：3 名学生 + 1 门课程 + 3 条成绩"""
    services["student"].create({"student_id": "2024001", "name": "张三",
                                "class_name": "一班"})
    services["student"].create({"student_id": "2024002", "name": "李四",
                                "class_name": "一班"})
    services["student"].create({"student_id": "2024003", "name": "王五",
                                "class_name": "二班"})
    services["course"].create({"course_id": "C001", "course_name": "数学"})
    services["grade"].create({"student_id": "2024001", "course_id": "C001",
                              "score": 90, "exam_type": "期末"})
    services["grade"].create({"student_id": "2024002", "course_id": "C001",
                              "score": 50, "exam_type": "期末"})
    services["grade"].create({"student_id": "2024003", "course_id": "C001",
                              "score": 75, "exam_type": "期末"})
    return services


# ============================================================
# 一、学生表单 (StudentDialog) 输入与提交
# ============================================================

class TestStudentDialogInput:
    """StudentDialog 的输入与提交 GUI 行为"""

    def test_should_accept_dialog_when_valid_input_submitted(
        self, qtbot
    ):
        """填写合法表单 → 点击保存 → 对话框 accepted，返回正确数据"""
        dialog = StudentDialog(parent=None, title="新增学生")
        qtbot.addWidget(dialog)
        dialog.show()
        qtbot.waitExposed(dialog)

        # 模拟用户输入：先聚焦控件，再键入字符
        dialog.student_id_input.setFocus()
        qtbot.keyClicks(dialog.student_id_input, "2024100")
        dialog.name_input.setFocus()
        qtbot.keyClicks(dialog.name_input, "Test")
        dialog.class_input.setFocus()
        qtbot.keyClicks(dialog.class_input, "Class1")
        dialog.phone_input.setFocus()
        qtbot.keyClicks(dialog.phone_input, "13800138000")
        dialog.email_input.setFocus()
        qtbot.keyClicks(dialog.email_input, "test@example.com")

        # 触发保存逻辑
        dialog._on_save()

        assert dialog.result() == QDialog.Accepted
        data = dialog.get_data()
        assert data["student_id"] == "2024100"
        assert data["name"] == "Test"
        assert data["class_name"] == "Class1"
        assert data["phone"] == "13800138000"
        assert data["email"] == "test@example.com"

    def test_should_show_phone_error_when_invalid_phone_input(
        self, qtbot
    ):
        """非法手机号点击保存时应显示红色错误提示，且对话框未关闭"""
        dialog = StudentDialog(parent=None, title="新增学生")
        qtbot.addWidget(dialog)
        dialog.show()
        qtbot.waitExposed(dialog)

        dialog.student_id_input.setText("2024100")
        dialog.name_input.setText("Test")
        dialog.phone_input.setFocus()
        qtbot.keyClicks(dialog.phone_input, "12345")  # 非法

        dialog._on_save()

        # 对话框不应被 accepted
        assert dialog.result() != QDialog.Accepted
        assert dialog.phone_error_label.isVisible()
        assert "手机号" in dialog.phone_error_label.text()

    def test_should_show_email_error_when_invalid_email_input(
        self, qtbot
    ):
        """非法邮箱点击保存时应显示错误提示"""
        dialog = StudentDialog(parent=None, title="新增学生")
        qtbot.addWidget(dialog)
        dialog.show()
        qtbot.waitExposed(dialog)

        dialog.student_id_input.setText("2024100")
        dialog.name_input.setText("Test")
        dialog.email_input.setFocus()
        qtbot.keyClicks(dialog.email_input, "not-email")

        dialog._on_save()

        assert dialog.result() != QDialog.Accepted
        assert dialog.email_error_label.isVisible()
        assert "邮箱" in dialog.email_error_label.text()

    def test_should_not_accept_when_required_fields_empty(self, qtbot):
        """学号或姓名为空时点击保存应不通过"""
        dialog = StudentDialog(parent=None, title="新增学生")
        qtbot.addWidget(dialog)
        dialog.show()
        qtbot.waitExposed(dialog)

        # 全部为空
        dialog._on_save()
        assert dialog.result() != QDialog.Accepted

        # 仅有学号
        dialog.student_id_input.setText("2024100")
        dialog._on_save()
        assert dialog.result() != QDialog.Accepted

    def test_should_fill_id_when_auto_generate_clicked(self, qtbot):
        """点击自动生成按钮应填充学号输入框"""
        def fake_generator():
            return "2099001"

        dialog = StudentDialog(parent=None, title="新增学生",
                               auto_id_func=fake_generator)
        qtbot.addWidget(dialog)
        dialog.show()
        qtbot.waitExposed(dialog)

        qtbot.mouseClick(dialog.auto_id_btn, Qt.LeftButton)
        assert dialog.student_id_input.text() == "2099001"


# ============================================================
# 二、学生视图 (StudentView) 提交流程
# ============================================================

class TestStudentViewSubmission:
    """StudentView 的添加学生提交流程"""

    def test_should_add_student_to_table_when_form_submitted(
        self, qtbot, services, monkeypatch
    ):
        """通过 StudentView 触发新增 → 数据进入数据库 + 表格刷新"""
        view = StudentView(services["student"], services["log"])
        qtbot.addWidget(view)

        # mock 对话框 exec：直接填好数据并返回 Accepted
        def fake_exec(self_dialog):
            self_dialog.student_id_input.setText("2024999")
            self_dialog.name_input.setText("Q测试")
            self_dialog.class_input.setText("六班")
            return QDialog.Accepted

        monkeypatch.setattr(StudentDialog, "exec", fake_exec)

        # 也屏蔽 Toast 弹窗，避免干扰
        from ui.dialogs import toast as toast_mod
        monkeypatch.setattr(toast_mod.Toast, "show_message",
                            classmethod(lambda *a, **kw: None))

        before = view.table.rowCount()
        view._on_add()
        after = view.table.rowCount()

        assert after == before + 1
        # 数据库应已写入
        rec = services["student"].get_by_id("2024999")
        assert rec is not None and rec["name"] == "Q测试"

    def test_should_filter_table_when_search_text_changed(
        self, qtbot, services
    ):
        """在搜索框输入关键词后，表格应仅显示匹配记录"""
        services["student"].create({"student_id": "2024001", "name": "张三"})
        services["student"].create({"student_id": "2024002", "name": "李四"})

        view = StudentView(services["student"], services["log"])
        qtbot.addWidget(view)
        view.show()
        qtbot.waitExposed(view)

        assert view.table.rowCount() == 2

        # 直接调用 setText 触发 textChanged → refresh_data
        view.search_input.setText("张")
        qtbot.wait(50)

        assert view.table.rowCount() == 1
        assert view.table.item(0, 1).text() == "张三"


# ============================================================
# 三、成绩列表的排序点击
# ============================================================

class TestGradeViewSorting:
    """点击表头进行排序"""

    def _all_scores(self, view):
        """读取表格中 score 列的所有值"""
        # 找到 score 列索引
        col_idx = next(
            i for i, (k, _) in enumerate(view.COLUMNS) if k == "score"
        )
        scores = []
        for r in range(view.table.rowCount()):
            item = view.table.item(r, col_idx)
            if item and item.text():
                try:
                    scores.append(float(item.text()))
                except ValueError:
                    pass
        return scores

    def test_should_sort_scores_ascending_when_header_clicked_once(
        self, qtbot, populated_db
    ):
        """单击成绩列表头：分数升序"""
        view = GradeView(
            populated_db["student"],
            populated_db["course"],
            populated_db["grade"],
            populated_db["log"],
        )
        qtbot.addWidget(view)

        col_idx = next(
            i for i, (k, _) in enumerate(view.COLUMNS) if k == "score"
        )
        # 升序
        view.table.sortItems(col_idx, Qt.AscendingOrder)
        qtbot.wait(20)

        scores = self._all_scores(view)
        assert len(scores) == 3
        assert scores == sorted(scores)

    def test_should_sort_scores_descending_when_header_clicked_twice(
        self, qtbot, populated_db
    ):
        """再次点击：降序"""
        view = GradeView(
            populated_db["student"],
            populated_db["course"],
            populated_db["grade"],
            populated_db["log"],
        )
        qtbot.addWidget(view)

        col_idx = next(
            i for i, (k, _) in enumerate(view.COLUMNS) if k == "score"
        )
        view.table.sortItems(col_idx, Qt.DescendingOrder)
        qtbot.wait(20)

        scores = self._all_scores(view)
        assert len(scores) == 3
        assert scores == sorted(scores, reverse=True)

    def test_should_show_statistics_label_when_view_loaded(
        self, qtbot, populated_db
    ):
        """加载成绩视图时，底部统计标签应显示均/最高/最低/及格率"""
        view = GradeView(
            populated_db["student"],
            populated_db["course"],
            populated_db["grade"],
            populated_db["log"],
        )
        qtbot.addWidget(view)

        text = view.stats_label.text()
        assert "平均分" in text
        assert "最高" in text
        assert "最低" in text
        assert "及格率" in text


# ============================================================
# 四、主题切换功能
# ============================================================

class TestThemeSwitching:
    """ThemeManager 的换肤行为"""

    @pytest.fixture
    def app(self, qtbot):
        """提供 QApplication 实例"""
        instance = QApplication.instance() or QApplication(sys.argv)
        return instance

    def test_should_apply_dark_theme_when_dark_cyber_selected(self, app):
        """应用 dark_cyber 主题应成功且 stylesheet 非空"""
        manager = ThemeManager(app)
        ok = manager.apply_theme("dark_cyber")

        assert ok is True
        assert manager.get_current_theme() == "dark_cyber"
        assert manager.get_current_theme_name() == "深色科技"
        assert app.styleSheet() != ""

    def test_should_apply_light_theme_when_light_clean_selected(self, app):
        """应用 light_clean 主题应成功"""
        manager = ThemeManager(app)
        ok = manager.apply_theme("light_clean")

        assert ok is True
        assert manager.get_current_theme() == "light_clean"
        assert manager.get_current_theme_name() == "浅色清新"

    def test_should_return_false_when_unknown_theme_applied(self, app):
        """应用不存在的主题应返回 False 并不修改当前主题"""
        manager = ThemeManager(app)
        manager.apply_theme("dark_cyber")

        ok = manager.apply_theme("not_exists_theme")
        assert ok is False
        # 当前主题不应改变
        assert manager.get_current_theme() == "dark_cyber"

    def test_should_toggle_between_two_themes_when_toggle_called(self, app):
        """toggle_theme 应在两种主题之间循环切换"""
        manager = ThemeManager(app)
        manager.apply_theme("dark_cyber")

        next1 = manager.toggle_theme()
        assert next1 == "light_clean"
        assert manager.get_current_theme() == "light_clean"

        next2 = manager.toggle_theme()
        assert next2 == "dark_cyber"
        assert manager.get_current_theme() == "dark_cyber"

    def test_should_change_stylesheet_when_theme_switched(self, app):
        """切换主题后 stylesheet 内容应发生变化"""
        manager = ThemeManager(app)

        manager.apply_theme("dark_cyber")
        dark_qss = app.styleSheet()

        manager.apply_theme("light_clean")
        light_qss = app.styleSheet()

        assert dark_qss != light_qss
        assert len(dark_qss) > 0
        assert len(light_qss) > 0
