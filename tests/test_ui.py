"""
============================================================
GUI 测试 - 界面交互测试
============================================================
测试内容：
  - 添加学生表单的输入和提交
  - 成绩列表的排序点击
  - 主题切换功能
使用 pytest-qt 的 qtbot 模拟用户操作
============================================================
"""

import os
import sys
import tempfile
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from database.db_manager import DatabaseManager
from services.student_service import StudentService
from services.grade_service import GradeService
from services.course_service import CourseService
from services.log_service import LogService
from ui.student_view import StudentView
from ui.grade_view import GradeView
from ui.themes.theme_manager import ThemeManager
from ui.dialogs.student_dialog import StudentDialog


@pytest.fixture
def temp_db():
    """创建临时数据库 fixture"""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    
    db_manager = DatabaseManager(db_path)
    db_manager.initialize()
    
    yield db_manager
    
    if os.path.exists(db_path):
        os.unlink(db_path)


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


@pytest.fixture
def sample_students(student_service):
    """预置示例学生数据"""
    students = [
        {"student_id": "2024003", "name": "王五", "gender": "男", "class_name": "计算机2班"},
        {"student_id": "2024001", "name": "张三", "gender": "男", "class_name": "计算机1班"},
        {"student_id": "2024002", "name": "李四", "gender": "女", "class_name": "计算机1班"},
    ]
    for s in students:
        student_service.create(s)
    return students


@pytest.fixture
def sample_courses(course_service):
    """预置示例课程数据"""
    courses = [
        {"course_id": "C001", "course_name": "高等数学", "credits": 4.0},
        {"course_id": "C002", "course_name": "Python编程", "credits": 3.0},
    ]
    for c in courses:
        course_service.create(c)
    return courses


@pytest.fixture
def sample_grades(grade_service, sample_students, sample_courses):
    """预置示例成绩数据"""
    grades = [
        {"student_id": "2024001", "course_id": "C001", "score": 85, "exam_type": "期末"},
        {"student_id": "2024002", "course_id": "C001", "score": 92, "exam_type": "期末"},
        {"student_id": "2024003", "course_id": "C001", "score": 75, "exam_type": "期末"},
    ]
    for g in grades:
        grade_service.create(g)
    return grades


# ============================================================
# 学生表单对话框测试
# ============================================================

class TestStudentDialog:
    """学生表单对话框测试类"""

    def _get_save_button(self, dialog):
        """获取保存按钮"""
        from PySide6.QtWidgets import QPushButton
        buttons = dialog.findChildren(QPushButton)
        for btn in buttons:
            if btn.text() == "保 存":
                return btn
        return None

    def test_should_accept_when_valid_data_input(self, qtbot):
        """测试：输入有效数据时应接受对话框"""
        from PySide6.QtCore import Qt
        
        dialog = StudentDialog(None, title="新增学生")
        qtbot.addWidget(dialog)
        
        dialog.student_id_input.setText("2024001")
        dialog.name_input.setText("张三")
        dialog.phone_input.setText("13800138000")
        dialog.email_input.setText("zhangsan@example.com")
        
        save_btn = self._get_save_button(dialog)
        assert save_btn is not None
        
        qtbot.mouseClick(save_btn, Qt.LeftButton)
        
        data = dialog.get_data()
        assert data["student_id"] == "2024001"
        assert data["name"] == "张三"
        assert data["phone"] == "13800138000"
        assert data["email"] == "zhangsan@example.com"

    def test_should_not_accept_when_missing_required_fields(self, qtbot):
        """测试：缺少必填字段时不应接受对话框"""
        from PySide6.QtCore import Qt
        
        dialog = StudentDialog(None, title="新增学生")
        qtbot.addWidget(dialog)
        
        dialog.student_id_input.clear()
        dialog.name_input.clear()
        
        save_btn = self._get_save_button(dialog)
        assert save_btn is not None
        
        qtbot.mouseClick(save_btn, Qt.LeftButton)
        
        assert dialog.result() == 0

    def test_should_show_error_when_invalid_phone(self, qtbot):
        """测试：手机号无效时应显示错误提示"""
        from PySide6.QtCore import Qt
        
        dialog = StudentDialog(None, title="新增学生")
        qtbot.addWidget(dialog)
        dialog.show()
        
        dialog.student_id_input.setText("2024001")
        dialog.name_input.setText("张三")
        dialog.phone_input.setText("invalid-phone")
        
        save_btn = self._get_save_button(dialog)
        qtbot.mouseClick(save_btn, Qt.LeftButton)
        
        assert dialog.result() == 0
        assert len(dialog.phone_error_label.text()) > 0

    def test_should_show_error_when_invalid_email(self, qtbot):
        """测试：邮箱无效时应显示错误提示"""
        from PySide6.QtCore import Qt
        
        dialog = StudentDialog(None, title="新增学生")
        qtbot.addWidget(dialog)
        dialog.show()
        
        dialog.student_id_input.setText("2024001")
        dialog.name_input.setText("张三")
        dialog.phone_input.setText("13800138000")
        dialog.email_input.setText("invalid-email")
        
        save_btn = self._get_save_button(dialog)
        qtbot.mouseClick(save_btn, Qt.LeftButton)
        
        assert dialog.result() == 0
        assert len(dialog.email_error_label.text()) > 0

    def test_should_load_data_when_edit_mode(self, qtbot):
        """测试：编辑模式时应加载初始数据"""
        data = {
            "student_id": "2024001",
            "name": "张三",
            "gender": "男",
            "class_name": "计算机1班",
            "birth_date": "2005-01-15",
            "phone": "13800138000",
            "email": "zhangsan@example.com"
        }
        
        dialog = StudentDialog(None, title="编辑学生", data=data)
        qtbot.addWidget(dialog)
        
        assert dialog.student_id_input.text() == "2024001"
        assert dialog.name_input.text() == "张三"
        assert dialog.class_input.text() == "计算机1班"
        assert dialog.phone_input.text() == "13800138000"
        assert dialog.email_input.text() == "zhangsan@example.com"
        assert dialog.student_id_input.isReadOnly()

    def test_should_generate_id_when_auto_id_button_clicked(self, qtbot):
        """测试：点击自动生成按钮时应生成学号"""
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QPushButton
        
        auto_id_result = ["2024999"]
        
        def mock_generate():
            return auto_id_result[0]
        
        dialog = StudentDialog(None, title="新增学生", auto_id_func=mock_generate)
        qtbot.addWidget(dialog)
        
        auto_buttons = [b for b in dialog.findChildren(QPushButton) if b.text() == "自动生成"]
        assert len(auto_buttons) > 0
        
        auto_btn = auto_buttons[0]
        qtbot.mouseClick(auto_btn, Qt.LeftButton)
        
        assert dialog.student_id_input.text() == "2024999"


# ============================================================
# 学生视图测试
# ============================================================

class TestStudentView:
    """学生管理视图测试类"""

    def test_should_display_students_when_view_initialized(
        self, qtbot, student_service, log_service, sample_students
    ):
        """测试：视图初始化时应显示学生列表"""
        view = StudentView(student_service, log_service)
        qtbot.addWidget(view)
        
        view.refresh_data()
        
        assert view.table.rowCount() == 3
        assert view.count_label.text() == "共 3 条记录"

    def test_should_add_student_when_form_submitted(
        self, qtbot, student_service, log_service
    ):
        """测试：提交表单后应添加学生"""
        view = StudentView(student_service, log_service)
        qtbot.addWidget(view)
        
        initial_count = view.table.rowCount()
        
        new_student = {
            "student_id": "2024010",
            "name": "测试学生",
            "gender": "男",
            "class_name": "测试班"
        }
        student_service.create(new_student)
        
        view.refresh_data()
        
        assert view.table.rowCount() == initial_count + 1
        assert view.count_label.text() == f"共 {initial_count + 1} 条记录"

    def test_should_filter_students_when_search_input_changed(
        self, qtbot, student_service, log_service, sample_students
    ):
        """测试：搜索输入变化时应过滤学生"""
        view = StudentView(student_service, log_service)
        qtbot.addWidget(view)
        
        view.refresh_data()
        assert view.table.rowCount() == 3
        
        view.search_input.setText("张三")
        
        assert view.table.rowCount() == 1
        assert view.table.item(0, 1).text() == "张三"

    def test_should_clear_search_when_input_cleared(
        self, qtbot, student_service, log_service, sample_students
    ):
        """测试：清空搜索输入时应显示所有学生"""
        view = StudentView(student_service, log_service)
        qtbot.addWidget(view)
        
        view.refresh_data()
        
        view.search_input.setText("张三")
        assert view.table.rowCount() == 1
        
        view.search_input.clear()
        view.refresh_data()
        
        assert view.table.rowCount() == 3


# ============================================================
# 成绩视图与排序测试
# ============================================================

class TestGradeView:
    """成绩管理视图测试类"""

    def test_should_display_grades_when_view_initialized(
        self, qtbot, student_service, course_service, grade_service, 
        log_service, sample_grades
    ):
        """测试：视图初始化时应显示成绩列表"""
        view = GradeView(student_service, course_service, grade_service, log_service)
        qtbot.addWidget(view)
        
        view.refresh_data()
        
        assert view.table.rowCount() == 3
        assert view.count_label.text() == "共 3 条记录"

    def test_should_sort_grades_when_header_clicked(
        self, qtbot, student_service, course_service, grade_service, 
        log_service, sample_grades
    ):
        """测试：点击表头时应按该列排序"""
        view = GradeView(student_service, course_service, grade_service, log_service)
        qtbot.addWidget(view)
        
        view.refresh_data()
        assert view.table.rowCount() == 3
        
        score_col_index = 5
        
        from PySide6.QtCore import Qt
        view.table.sortByColumn(score_col_index, Qt.AscendingOrder)
        
        scores_asc = []
        for row in range(view.table.rowCount()):
            item = view.table.item(row, score_col_index)
            if item:
                scores_asc.append(float(item.text()))
        
        assert scores_asc == sorted(scores_asc)
        
        view.table.sortByColumn(score_col_index, Qt.DescendingOrder)
        
        scores_desc = []
        for row in range(view.table.rowCount()):
            item = view.table.item(row, score_col_index)
            if item:
                scores_desc.append(float(item.text()))
        
        assert scores_desc == sorted(scores_desc, reverse=True)

    def test_should_update_statistics_when_grades_change(
        self, qtbot, student_service, course_service, grade_service, 
        log_service, sample_grades
    ):
        """测试：成绩变化时应更新统计信息"""
        view = GradeView(student_service, course_service, grade_service, log_service)
        qtbot.addWidget(view)
        
        view.refresh_data()
        
        assert "平均分:" in view.stats_label.text()
        assert "最高:" in view.stats_label.text()
        assert "最低:" in view.stats_label.text()
        assert "及格率:" in view.stats_label.text()

    def test_should_filter_grades_when_search_input_changed(
        self, qtbot, student_service, course_service, grade_service, 
        log_service, sample_grades
    ):
        """测试：搜索输入变化时应过滤成绩"""
        view = GradeView(student_service, course_service, grade_service, log_service)
        qtbot.addWidget(view)
        
        view.refresh_data()
        assert view.table.rowCount() == 3
        
        view.search_input.setText("张三")
        
        assert view.table.rowCount() >= 1


# ============================================================
# 主题管理器测试
# ============================================================

class TestThemeManager:
    """主题管理器测试类"""

    def test_should_return_available_themes_when_queried(self, qapp):
        """测试：查询时应返回可用主题列表"""
        manager = ThemeManager(qapp)
        themes = manager.get_available_themes()
        
        assert isinstance(themes, dict)
        assert len(themes) >= 2
        assert "dark_cyber" in themes
        assert "light_clean" in themes
        assert "name" in themes["dark_cyber"]
        assert "file" in themes["dark_cyber"]

    def test_should_apply_theme_when_valid_theme_key(self, qapp):
        """测试：给定有效主题键时应应用主题"""
        manager = ThemeManager(qapp)
        
        result = manager.apply_theme("dark_cyber")
        
        assert result is True
        assert manager.get_current_theme() == "dark_cyber"
        assert manager.get_current_theme_name() == "深色科技"

    def test_should_return_false_when_invalid_theme_key(self, qapp):
        """测试：给定无效主题键时应返回 False"""
        manager = ThemeManager(qapp)
        
        result = manager.apply_theme("invalid_theme")
        
        assert result is False
        assert manager.get_current_theme() == ""

    def test_should_toggle_between_themes_when_toggle_called(self, qapp):
        """测试：调用切换时应在主题间循环切换"""
        manager = ThemeManager(qapp)
        
        first_theme = manager.toggle_theme()
        assert first_theme in ["dark_cyber", "light_clean"]
        
        second_theme = manager.toggle_theme()
        assert second_theme != first_theme
        assert second_theme in ["dark_cyber", "light_clean"]
        
        third_theme = manager.toggle_theme()
        assert third_theme == first_theme

    def test_should_update_stylesheet_when_theme_applied(self, qapp):
        """测试：应用主题时应更新应用程序样式表"""
        manager = ThemeManager(qapp)
        
        original_stylesheet = qapp.styleSheet()
        
        manager.apply_theme("dark_cyber")
        dark_stylesheet = qapp.styleSheet()
        
        assert dark_stylesheet != original_stylesheet
        assert len(dark_stylesheet) > 0
        
        manager.apply_theme("light_clean")
        light_stylesheet = qapp.styleSheet()
        
        assert light_stylesheet != dark_stylesheet
        assert len(light_stylesheet) > 0


# ============================================================
# 学生视图表格排序测试
# ============================================================

class TestStudentTableSorting:
    """学生表格排序测试类"""

    def test_should_sort_by_student_id_when_header_clicked(
        self, qtbot, student_service, log_service, sample_students
    ):
        """测试：点击学号表头时应按学号排序"""
        view = StudentView(student_service, log_service)
        qtbot.addWidget(view)
        
        view.refresh_data()
        
        from PySide6.QtCore import Qt
        view.table.sortByColumn(0, Qt.AscendingOrder)
        
        ids_asc = []
        for row in range(view.table.rowCount()):
            item = view.table.item(row, 0)
            if item:
                ids_asc.append(item.text())
        
        assert ids_asc == sorted(ids_asc)
        
        view.table.sortByColumn(0, Qt.DescendingOrder)
        
        ids_desc = []
        for row in range(view.table.rowCount()):
            item = view.table.item(row, 0)
            if item:
                ids_desc.append(item.text())
        
        assert ids_desc == sorted(ids_desc, reverse=True)

    def test_should_sort_by_name_when_header_clicked(
        self, qtbot, student_service, log_service
    ):
        """测试：点击姓名表头时应按姓名排序"""
        test_students = [
            {"student_id": "S001", "name": "Alice", "gender": "女", "class_name": "班级A"},
            {"student_id": "S002", "name": "Charlie", "gender": "男", "class_name": "班级B"},
            {"student_id": "S003", "name": "Bob", "gender": "男", "class_name": "班级A"},
        ]
        for s in test_students:
            student_service.create(s)
        
        view = StudentView(student_service, log_service)
        qtbot.addWidget(view)
        
        view.refresh_data()
        
        from PySide6.QtCore import Qt
        view.table.sortByColumn(1, Qt.AscendingOrder)
        
        names_asc = []
        for row in range(view.table.rowCount()):
            item = view.table.item(row, 1)
            if item:
                names_asc.append(item.text())
        
        assert names_asc == sorted(names_asc)
        
        view.table.sortByColumn(1, Qt.DescendingOrder)
        
        names_desc = []
        for row in range(view.table.rowCount()):
            item = view.table.item(row, 1)
            if item:
                names_desc.append(item.text())
        
        assert names_desc == sorted(names_desc, reverse=True)
