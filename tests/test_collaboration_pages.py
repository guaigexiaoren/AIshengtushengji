import importlib.util
import hashlib
import tempfile
import unittest
from dataclasses import replace
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from tests.qt_test_support import flush_qt_deletes

HAS_PYSIDE = importlib.util.find_spec("PySide6") is not None

if HAS_PYSIDE:
    from PIL import Image
    from PySide6.QtCore import QItemSelectionModel, QPoint, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import (
        QApplication,
        QDialog,
        QGraphicsView,
        QLabel,
        QMessageBox,
        QPushButton,
    )

    from yixin.api import NanoBananaClient
    from yixin.constants import BUILTIN_PROMPT_TEMPLATES, DEFAULT_MODEL
    from yixin.collaboration.folders import current_date_folder
    from yixin.collaboration.pending_results import save_pending_manifest
    from yixin.collaboration.reports import aggregate_report
    from yixin.collaboration.reports import ReportTaskRow
    from yixin.collaboration.reports import (
        REPORT_DATE_CREATED,
        REPORT_DATE_PROJECT_COMPLETED,
        REPORT_DATE_TASK_COMPLETED,
    )
    from yixin.collaboration.shared_paths import SharedPathResolver
    from yixin.collaboration.types import (
        ATTEMPT_QUEUED,
        ATTEMPT_SUCCEEDED,
        ROLE_ADMIN,
        ROLE_AI,
        ROLE_OPERATIONS,
        ApiProvider,
        AuthUser,
        GenerationAttempt,
        GenerationResult,
        OperationAccountCandidate,
        OperationAccountSyncResult,
        ProjectAssetInput,
        ProjectRecord,
        ProjectTask,
        SplitGenerationItem,
    )
    from yixin.constants import (
        PROTOCOL_OPENAI_CHAT_IMAGE,
        PROTOCOL_OPENAI_IMAGES,
        TASK_SUCCESS,
    )
    from yixin.database import Database
    from yixin.library import LibraryService
    from yixin.models import ImageRequest
    from yixin.paging import PageResult
    from yixin.paths import AppPaths
    from yixin.security import SecretStore
    from yixin.storage import FileStore
    from yixin.time_utils import utc_naive_to_local
    from yixin.ui.admin_page import (
        AddUserDialog,
        AdminPage,
        ApiProviderDialog,
        EditUserDialog,
    )
    from yixin.ui.collaboration_login import LoginDialog
    from yixin.ui.components import FilterBar
    from yixin.ui.dialogs import SettingsDialog
    from yixin.ui.main_window import MainWindow, TopNavigation
    from yixin.ui.pagination_bar import PaginationBar
    from yixin.ui.reports_page import ReportsPage
    from yixin.ui.submission_list_page import SubmissionListPage
    from yixin.ui.unified_history_page import (
        UnifiedHistoryPage,
    )
    from yixin.ui.image_preview import (
        DualImagePreview,
        ImageZoomView,
        ImagePreviewPane,
    )
    from yixin.ui.task_assignment_page import TaskAssignmentPage
    from yixin.ui.ai_generation_page import AIGenerationPage
    from yixin.ui.task_create_page import (
        CheckableHeaderView,
        TaskCreatePage,
    )
    from yixin.ui.theme import APP_STYLESHEET
    from yixin.worker import TaskWorker
    from tests.helpers import png_bytes




class FakeCentralRepository:
    def __init__(self) -> None:
        self.created_drafts = []
        self.generation_requests = []
        self.source_updates = []
        self.project_attempt_history = []
        self.project_attempt_operators = []
        self.attempt_results = {}
        self.tasks_by_id = {}
        self.user_updates = []
        self.skip_requests = []
        self.skip_task_requests = []
        self.skip_project_requests = []
        self.project_urgent_updates = []
        self.queued_attempts = []
        self.project_attempts = []
        self.review_requests = []
        self.submission_requests = []
        self.replaced_results = []
        self.confirmed_results = []
        self.report_result = None
        self.report_assignees = []
        self.submission_projects = []
        self.listing_confirmations = []
        self.generation_projects = []
        self.project_assets_by_id = {}
        self.project_splits = []
        self.skipped_projects = []
        self.project_metadata_updates = []
        self.cancelled_projects = []
        self.projects_by_id = {}
        self.project_tasks_by_id = {}

    def replace_attempt_result(self, attempt_id, result_id, _actor, **kwargs):
        self.replaced_results.append((attempt_id, result_id, kwargs))

    def confirm_pending_result(self, attempt_id, _actor, **kwargs):
        self.confirmed_results.append((attempt_id, kwargs))

    def create_project(self, _actor, draft):
        self.created_drafts.append(draft)
        return 99

    def update_subtask_sources(self, task_id, actor, **kwargs):
        self.source_updates.append((task_id, actor, kwargs))

    def find_tasks_by_products(
        self,
        _owner_id,
        _source_date,
        product_codes,
        **_kwargs,
    ):
        return {code: [] for code in product_codes}

    def update_project(self, *_args):
        pass

    def get_project(self, project_id):
        return self.projects_by_id.get(int(project_id))

    def update_project_metadata(
        self,
        project_id,
        actor,
        *,
        task_type=None,
        note=None,
    ):
        self.project_metadata_updates.append(
            (project_id, actor, task_type, note)
        )

    def cancel_project(self, project_id, actor):
        self.cancelled_projects.append((project_id, actor))

    def remaining_urgent_quota_for_owner(self, _owner_id, _day):
        return 3

    def list_projects(self, **_kwargs):
        return []

    def list_submission_projects_page(self, _actor, _query, page):
        projects = list(self.submission_projects)
        return PageResult(
            projects,
            len(projects),
            page.page,
            page.page_size,
        )

    def list_ai_generation_projects_page(self, _actor, _query, page):
        projects = list(self.generation_projects)
        return PageResult(
            projects,
            len(projects),
            page.page,
            page.page_size,
        )

    def list_project_assets(self, project_id):
        return tuple(
            self.project_assets_by_id.get(int(project_id), ())
        )

    def split_project_and_queue_generations(
        self,
        project_id,
        actor,
        *,
        pairs,
    ):
        self.project_splits.append(
            (project_id, actor, list(pairs))
        )
        return []

    def skip_project(self, project_id, actor, reason=""):
        self.skipped_projects.append((project_id, actor, reason))
        return 0

    def confirm_project_listing(self, project_id, actor, listing_url):
        self.listing_confirmations.append(
            (project_id, actor, listing_url)
        )
        return ""

    def list_exception_projects(self, _cutoff, **_kwargs):
        return self.list_projects()

    def list_exception_tasks(self, project_id, _cutoff):
        return self.list_project_tasks(project_id)

    def list_accessible_projects(self, _actor):
        return (("internal", "春季项目"),)

    def list_shared_projects(self):
        return {
            "internal": ("春季项目", "夏季项目"),
            "external": ("客户A",),
        }

    def user_menu_permissions(self, _user_id):
        return (
            "new_task",
            "assign_tasks",
            "ai_generate",
        )

    def user_project_access(self, _user_id):
        return (("internal", "春季项目"),)

    def remaining_urgent_quota(self, _actor, _day):
        return 3

    def set_project_urgent(self, project_id, actor, urgent):
        self.project_urgent_updates.append((project_id, actor, urgent))

    def list_project_tasks(self, project_id):
        return list(self.project_tasks_by_id.get(int(project_id), []))

    def list_board_tasks(self, _actor, **_kwargs):
        return []

    def list_assignment_projects(self, _actor, **_kwargs):
        return []

    def list_assignment_project_counts(self, _actor):
        return []

    def list_ai_generation_tasks(self, _actor, **_kwargs):
        return []

    def claim_projects(self, _project_ids, _actor):
        return ()

    def split_and_queue_generations(self, _task_id, _actor, **_kwargs):
        return []

    def mark_task_skipped(self, task_id, actor):
        self.skip_task_requests.append((task_id, actor))

    def skip_project_tasks(self, project_id, actor):
        self.skip_project_requests.append((project_id, actor))
        return 1

    def list_attempts(self, _task_id):
        return []

    def list_project_attempts(self, _project_id):
        return list(self.project_attempts)

    def list_queued_attempts(self, _operator_id):
        return list(self.queued_attempts)

    def list_results(self, _task_id):
        return []

    def get_task(self, task_id):
        return self.tasks_by_id.get(task_id)

    def list_project_attempt_operators(self, _actor):
        if self.project_attempt_operators:
            return list(self.project_attempt_operators)
        options = {}
        for row in self.project_attempt_history:
            operator_id = row.get("operator_id")
            if operator_id is None:
                continue
            options.setdefault(
                int(operator_id),
                str(row.get("operator_name") or ""),
            )
        return [
            {"operator_id": operator_id, "operator_name": name}
            for operator_id, name in options.items()
        ]

    def list_project_attempt_history(self, _actor, **_kwargs):
        return list(self.project_attempt_history)

    def list_attempt_results(self, attempt_id):
        return list(self.attempt_results.get(attempt_id, []))

    def list_users(self, role=None):
        return []

    def list_report_assignees(self, _actor):
        return self.report_assignees

    def update_user(self, actor, user_id, **kwargs):
        self.user_updates.append((actor, user_id, kwargs))

    def create_user(self, actor, *args, **kwargs):
        self.user_updates.append((actor, None, {"create": args, **kwargs}))
        return AuthUser(
            999,
            args[0],
            args[1],
            args[2],
        )

    def set_user_active(self, actor, user_id, active):
        self.user_updates.append(
            (actor, user_id, {"active": active})
        )

    def reset_password(self, actor, user_id, password):
        self.user_updates.append(
            (actor, user_id, {"password": password})
        )

    def delete_user(self, actor, user_id):
        self.user_updates.append(
            (actor, user_id, {"delete": True})
        )

    def preview_operation_accounts(self, _actor):
        return (
            OperationAccountCandidate(
                "YY01",
                "春季项目",
                (("internal", "春季项目"),),
            ),
        )

    def sync_operation_accounts_from_shared(self, _actor):
        return OperationAccountSyncResult(("YY01",), (), ())

    def skip_remaining_subtasks(self, project_id, actor, *, reason):
        self.skip_requests.append((project_id, actor, reason))
        return 3

    def submit_for_acceptance(self, task_id, actor, **kwargs):
        self.submission_requests.append((task_id, actor, kwargs))

    def review_task(self, task_id, actor, *, approved, reason=""):
        self.review_requests.append(
            (task_id, actor, approved, reason)
        )

    def api_key_statuses(self):
        return {}

    def api_key_statuses_by_provider(self):
        return {}

    def list_report_project_options(self, _actor):
        return [("internal", "春季项目")]

    def report(self, _actor, _report_filter):
        return self.report_result

    def api_key_status(self, _user_id, _provider_id):
        return None

    def list_api_providers(self, **_kwargs):
        return []

    def list_provider_models(self, _provider_id, **_kwargs):
        return []

    def list_provider_routes(self, _model, **_kwargs):
        return []

    def project_progress_counts(self, project_ids):
        return {int(project_id): (0, 0) for project_id in project_ids}

    def cancel_queued_generation_attempt(self, _attempt_id, _actor):
        return None

    def list_model_prices(self):
        return {}

    def list_templates(self, _actor):
        return []

    def get_shared_setting(self, _key):
        return None

    def get_account_policy(self, _user_id):
        return {
            "urgent_quota_per_day": 3,
            "max_generation_concurrency": 2,
        }

    def load_actor_api_key(self, _actor, **_kwargs):
        return None

    def current_model_price(self, _model):
        return Decimal("1.25")

    def test_connection(self):
        return {"db": "test", "version": "8.4"}

    def claim_and_queue_generation(self, task_id, actor, **kwargs):
        self.generation_requests.append((task_id, actor, kwargs))
        return GenerationAttempt(
            id=7,
            task_id=task_id,
            attempt_no=1,
            operator_id=actor.id,
            model=kwargs["model"],
            prompt_text=kwargs["prompt"],
            aspect_ratio=kwargs["aspect_ratio"],
            resolution=kwargs["resolution"],
            n=kwargs["n"],
            status=ATTEMPT_QUEUED,
            source_revision=1,
            unit_price=kwargs["unit_price"],
            generated_image_count=0,
            operator_name=actor.display_name,
            created_at=datetime.now(),
        )

    def queue_generation_attempt(self, task_id, actor, **kwargs):
        self.generation_requests.append((task_id, actor, kwargs))
        return GenerationAttempt(
            id=8,
            task_id=task_id,
            attempt_no=2,
            operator_id=actor.id,
            model=kwargs["model"],
            prompt_text=kwargs["prompt"],
            aspect_ratio=kwargs["aspect_ratio"],
            resolution=kwargs["resolution"],
            n=kwargs["n"],
            status=ATTEMPT_QUEUED,
            source_revision=1,
            unit_price=kwargs["unit_price"],
            generated_image_count=0,
            created_at=datetime.now(),
        )


def make_project(
    status: str = "in_progress",
) -> ProjectRecord:
    now = datetime.now()
    return ProjectRecord(
        id=1,
        project_code="春季项目-123-001",
        name="123",
        deadline=now + timedelta(days=1),
        priority="normal",
        brand_platform="",
        category="",
        note="重点检查领口",
        status=status,
        owner_id=3,
        owner_name="运营小林",
        project_relative_root="内部项目/春季项目/1.2/123",
        pairing_mode="all",
        created_at=now,
        updated_at=now,
        task_count=1,
        product_code="123",
        source_date=date(2026, 1, 2),
        project_scope="internal",
        project_name="春季项目",
    )


def make_task(status: str) -> ProjectTask:
    now = datetime.now()
    first_garment_hash = hashlib.sha256(
        png_bytes((255, 0, 0), (20, 20))
    ).hexdigest()
    second_garment_hash = hashlib.sha256(
        png_bytes((0, 128, 0), (20, 20))
    ).hexdigest()
    model_hash = hashlib.sha256(
        png_bytes((0, 0, 255), (20, 20))
    ).hexdigest()
    garments = (
        ProjectAssetInput(
            "garment",
            "衣服图/衣服1.png",
            "衣服1.png",
            first_garment_hash,
            "image/png",
            20,
            20,
        ),
        ProjectAssetInput(
            "garment",
            "衣服图/衣服2.png",
            "衣服2.png",
            second_garment_hash,
            "image/png",
            20,
            20,
        ),
    )
    return ProjectTask(
        id=11,
        task_code="春季项目-123-001-001",
        project_id=1,
        project_code="春季项目-123-001",
        project_name="123",
        project_relative_root="内部项目/春季项目/1.2/123",
        garment_asset_id=2,
        garment_path=garments[0].relative_path,
        garment_name=garments[0].original_name,
        garment_hash=first_garment_hash,
        model_asset_id=1,
        model_path="模特图/模特1.png",
        model_name="模特1.png",
        model_hash=model_hash,
        status=status,
        assignee_id=4,
        assignee_name="AI制作Amy",
        prompt_text="保留模特姿势，替换为图一服装",
        model="gemini-3.1-flash-image",
        aspect_ratio="3:4",
        resolution="2K",
        n=1,
        final_quantity=1,
        owner_id=3,
        created_at=now,
        source_date=date(2026, 1, 2),
        product_code="123",
        garment_assets=garments,
        project_scope="internal",
        access_project_name="春季项目",
        project_is_urgent=False,
    )


def write_task_images(root: Path) -> None:
    product = root / "内部项目" / "春季项目" / "1.2" / "123"
    (product / "衣服图").mkdir(parents=True)
    (product / "模特图").mkdir(parents=True)
    Image.new("RGB", (20, 20), "red").save(product / "衣服图" / "衣服1.png")
    Image.new("RGB", (20, 20), "green").save(product / "衣服图" / "衣服2.png")
    Image.new("RGB", (20, 20), "blue").save(product / "模特图" / "模特1.png")


@unittest.skipUnless(HAS_PYSIDE, "PySide6 未安装")
class CollaborationPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.repository = FakeCentralRepository()
        self.actor = AuthUser(1, "admin", "春季项目", ROLE_ADMIN)
        self.resolver = SharedPathResolver(self.root)

    def tearDown(self) -> None:
        flush_qt_deletes(self.app)
        self.temp.cleanup()

    @classmethod
    def tearDownClass(cls) -> None:
        flush_qt_deletes(cls.app)

    def test_new_pages_build_with_empty_database(self) -> None:
        create = TaskCreatePage(
            self.repository,
            self.resolver,
            self.actor,
        )
        records = SubmissionListPage(
            self.repository,
            self.resolver,
            self.actor,
            "records",
        )
        admin = AdminPage(self.repository, self.actor)
        self.assertIsNone(create.findChild(QLabel, "PageTitle"))
        self.assertEqual(create.product_table.rowCount(), 0)
        self.assertEqual(records.project_table.rowCount(), 0)
        self.assertEqual(admin.user_table.rowCount(), 0)
        for page in (create, records, admin):
            page.deleteLater()

    def test_pagination_bar_defaults_and_page_size_switch(self) -> None:
        bar = PaginationBar()
        self.assertEqual(bar.page_size, 25)
        self.assertEqual(
            [
                bar.page_size_combo.itemData(index)
                for index in range(bar.page_size_combo.count())
            ],
            [25, 50, 75, 100],
        )
        changes: list[int] = []
        bar.page_size_changed.connect(changes.append)
        bar.set_result(120, 3, 50)
        self.assertEqual(bar.page_size, 50)
        self.assertEqual(bar.page_size_combo.currentData(), 50)
        self.assertEqual(changes, [])
        bar.page_size_combo.setCurrentIndex(
            bar.page_size_combo.findData(75)
        )
        self.assertEqual(changes, [75])
        self.assertEqual(bar.page_size, 75)
        self.assertEqual(bar.page, 1)
        bar.deleteLater()

    def test_ai_submit_removes_pair_controls_and_enlarges_assets(self) -> None:
        page = TaskCreatePage(
            self.repository,
            self.resolver,
            self.actor,
            auto_load=False,
        )
        self.assertFalse(hasattr(page, "mode_combo"))
        self.assertFalse(hasattr(page, "pair_preview"))
        self.assertEqual(page.garment_list.iconSize().width(), 128)
        self.assertGreaterEqual(page.garment_list.minimumHeight(), 240)
        page.deleteLater()

    def test_submission_records_show_projects_and_ai_preview(self) -> None:
        project = replace(
            make_project("completed"),
            task_count=0,
            approved_count=0,
        )
        ai_dir = self.root / project.project_relative_root / "AI成品"
        ai_dir.mkdir(parents=True)
        for name in ("a.png", "b.png"):
            Image.new("RGB", (20, 20), (30, 40, 50)).save(
                ai_dir / name
            )
        self.repository.submission_projects = [project]
        page = SubmissionListPage(
            self.repository,
            self.resolver,
            self.actor,
            "records",
        )
        self.assertEqual(page.project_table.rowCount(), 1)
        self.assertTrue(page.project_table.isColumnHidden(12))
        self.assertEqual(
            page.project_table.item(0, 2).text(),
            "普通",
        )
        self.assertEqual(
            page.project_table.item(0, 6).text(),
            "未拆分",
        )
        self.assertFalse(hasattr(page, "task_table"))
        self.assertFalse(hasattr(page, "dual_preview"))
        self.assertTrue(hasattr(page, "ai_preview"))
        self.assertEqual(page.ai_preview.list_widget.count(), 2)
        self.assertTrue(page.listing_button.isEnabled())
        self.assertEqual(
            page.listing_button.objectName(),
            "PrimaryButton",
        )
        self.assertFalse(page.listing_button.isHidden())
        self.assertFalse(hasattr(page, "urgent_button"))
        self.assertFalse(hasattr(page, "review_actions"))
        page.deleteLater()

    def test_buyer_show_project_does_not_need_listing(self) -> None:
        project = replace(
            make_project("completed"),
            task_type="buyer_show",
        )
        self.repository.submission_projects = [project]
        page = SubmissionListPage(
            self.repository,
            self.resolver,
            self.actor,
            "records",
        )
        self.assertEqual(
            page.project_table.item(0, 8).text(),
            "无需上架",
        )
        self.assertEqual(
            page._info_labels["listing_status"].text(),
            "无需上架",
        )
        self.assertTrue(page.listing_button.isHidden())
        page.deleteLater()

    def test_submission_listing_button_requires_completed_project(
        self,
    ) -> None:
        project = make_project("in_progress")
        self.repository.submission_projects = [project]
        page = SubmissionListPage(
            self.repository,
            self.resolver,
            self.actor,
            "records",
        )
        self.assertFalse(page.listing_button.isEnabled())
        page.deleteLater()

    def test_submission_confirm_listing_uses_dialog_and_repository(
        self,
    ) -> None:
        project = make_project("completed")
        self.repository.submission_projects = [project]

        class FakeDialog:
            def __init__(self, _url, _parent):
                pass

            def exec(self):
                return QDialog.DialogCode.Accepted

            def listing_url(self):
                return "https://shop.example.com/item/123456789"

        page = SubmissionListPage(
            self.repository,
            self.resolver,
            self.actor,
            "records",
        )
        with patch(
            "yixin.ui.submission_list_page.ListingConfirmDialog",
            FakeDialog,
        ):
            page._confirm_listing()
        self.assertEqual(len(self.repository.listing_confirmations), 1)
        self.assertEqual(
            self.repository.listing_confirmations[0][0],
            project.id,
        )
        page.deleteLater()

    def test_submission_manage_buttons_respect_claim_and_role(self) -> None:
        submitted = replace(
            make_project("submitted"),
            assignee_id=None,
            assignee_names="",
            approved_count=0,
            awaiting_count=0,
        )
        claimed = replace(
            submitted,
            assignee_id=4,
            assignee_names="AI小周",
        )
        completed = replace(make_project("completed"))

        def build(project, actor=None):
            self.repository.submission_projects = [project]
            return SubmissionListPage(
                self.repository,
                self.resolver,
                actor or self.actor,
                "records",
            )

        page = build(submitted)
        self.assertTrue(page.edit_button.isEnabled())
        self.assertTrue(page.edit_assets_button.isEnabled())
        self.assertTrue(page.cancel_task_button.isEnabled())
        page.deleteLater()

        page = build(claimed)
        self.assertTrue(page.edit_button.isEnabled())
        self.assertFalse(page.edit_assets_button.isEnabled())
        self.assertTrue(page.cancel_task_button.isEnabled())
        page.deleteLater()

        page = build(completed)
        self.assertFalse(page.edit_button.isEnabled())
        self.assertFalse(page.edit_assets_button.isEnabled())
        self.assertFalse(page.cancel_task_button.isEnabled())
        page.deleteLater()

        owner = AuthUser(3, "op", "运营小林", ROLE_OPERATIONS)
        page = build(claimed, owner)
        self.assertFalse(page.cancel_task_button.isEnabled())
        self.assertIn("管理员", page.cancel_task_button.toolTip())
        page.deleteLater()

        other = replace(submitted, owner_id=99)
        page = build(other, owner)
        self.assertFalse(page.edit_button.isEnabled())
        page.deleteLater()

    def test_submission_edit_and_cancel_actions(self) -> None:
        project = replace(
            make_project("submitted"),
            assignee_id=None,
            assignee_names="",
            approved_count=0,
            awaiting_count=0,
            owner_id=self.actor.id,
            task_type="normal",
            note="旧备注",
            is_urgent=False,
        )
        self.repository.submission_projects = [project]
        page = SubmissionListPage(
            self.repository,
            self.resolver,
            self.actor,
            "records",
        )
        changed: list[int] = []
        assets: list[object] = []
        page.projects_changed.connect(lambda: changed.append(1))
        page.edit_assets_requested.connect(assets.append)

        class FakeEditDialog:
            def __init__(self, **_kwargs):
                pass

            def exec(self):
                return QDialog.DialogCode.Accepted

            def task_type(self):
                return "buyer_show"

            def note(self):
                return "新备注"

            def is_urgent(self):
                return False

        with patch(
            "yixin.ui.submission_list_page.ProjectEditDialog",
            FakeEditDialog,
        ):
            page._edit_project_info()
        self.assertEqual(
            self.repository.project_metadata_updates,
            [(project.id, self.actor, "buyer_show", "新备注")],
        )
        self.assertEqual(changed, [1])

        page._request_edit_assets()
        self.assertEqual([item.id for item in assets], [project.id])

        with patch(
            "yixin.ui.submission_list_page.QMessageBox.question",
            return_value=QMessageBox.StandardButton.Yes,
        ):
            page._cancel_project()
        self.assertEqual(
            self.repository.cancelled_projects,
            [(project.id, self.actor)],
        )
        self.assertEqual(changed, [1, 1])
        page.deleteLater()

    def test_task_create_prepare_project_edit_prefills_target(self) -> None:
        write_task_images(self.root)
        project = replace(
            make_project("submitted"),
            assignee_id=None,
            assignee_names="",
            approved_count=0,
            awaiting_count=0,
            task_type="buyer_show",
            note="原备注",
            is_urgent=True,
        )
        self.repository.projects_by_id[project.id] = project
        page = TaskCreatePage(
            self.repository,
            self.resolver,
            self.actor,
            auto_load=False,
        )
        page.prepare_project_edit(project)
        self.assertEqual(
            page.project_combo.currentData(),
            ("internal", "春季项目"),
        )
        self.assertTrue(page.account_path.text().endswith("1.2"))
        self.assertEqual(page.current_state.product_code, "123")
        self.assertEqual(page.current_state.task_type, "buyer_show")
        self.assertEqual(page.current_state.note, "原备注")
        self.assertTrue(page.current_state.is_urgent)
        self.assertEqual(
            page.current_state.existing_tasks[0].id,
            project.id,
        )
        page.deleteLater()

        self.repository.projects_by_id[project.id] = replace(
            project,
            assignee_id=4,
        )
        second = TaskCreatePage(
            self.repository,
            self.resolver,
            self.actor,
            auto_load=False,
        )
        with self.assertRaises(ValueError):
            second.prepare_project_edit(project)
        second.deleteLater()

    def _project_assets_for(self, task):
        return task.garment_assets + (
            ProjectAssetInput(
                "model",
                task.model_path,
                task.model_name,
                task.model_hash,
                "image/png",
                20,
                20,
            ),
        )

    def test_assignment_page_multi_select_and_claim(self) -> None:
        write_task_images(self.root)
        project = make_project()
        task = replace(make_task("available"), assignee_id=None)
        self.repository.list_assignment_projects = (
            lambda _actor, **_kwargs: [project]
        )
        self.repository.project_assets_by_id[project.id] = (
            self._project_assets_for(task)
        )
        requested: list[list[int]] = []

        def claim(project_ids, _actor):
            requested.append(list(project_ids))
            return tuple(project_ids)

        self.repository.claim_projects = claim
        page = TaskAssignmentPage(
            self.repository,
            self.resolver,
            self.actor,
            auto_load=False,
        )
        page.refresh()
        self.assertEqual(page.project_table.rowCount(), 1)
        self.assertEqual(
            page.garment_preview.list_widget.count(),
            len(task.garment_assets),
        )
        self.assertEqual(page.model_preview.list_widget.count(), 1)
        page.project_table.selectRow(0)
        with patch(
            "yixin.ui.task_assignment_page.QMessageBox.information"
        ):
            page._claim_selected()
        self.assertEqual(requested, [[project.id]])
        page.deleteLater()

    def test_assignment_page_keeps_multi_selection_after_rerender(
        self,
    ) -> None:
        first = make_project()
        second = replace(
            first,
            id=2,
            project_code="春季项目-123-002",
            product_code="456",
            name="456",
        )
        page = TaskAssignmentPage(
            self.repository,
            self.resolver,
            self.actor,
            auto_load=False,
        )
        result = PageResult([first, second], 2, 1, 50)
        page._render_projects(result)
        selection = page.project_table.selectionModel()
        selection.select(
            page.project_table.model().index(1, 0),
            QItemSelectionModel.SelectionFlag.Select
            | QItemSelectionModel.SelectionFlag.Rows,
        )
        page._selection_changed()
        self.assertEqual(sorted(page._selected_project_ids()), [1, 2])
        page._render_projects(result)
        self.assertEqual(sorted(page._selected_project_ids()), [1, 2])
        self.assertEqual(page.claim_button.text(), "领取所选（2）")
        page.deleteLater()

    def test_assignment_page_async_pages_projects_and_assets(self) -> None:
        write_task_images(self.root)
        project = make_project()
        task = replace(make_task("available"), assignee_id=None)
        queries = []
        self.repository.list_assignment_projects_page = (
            lambda _actor, query, page: (
                queries.append((query, page))
                or PageResult(
                    [project],
                    1,
                    page.page,
                    page.page_size,
                )
            )
        )
        self.repository.list_assignment_project_counts = (
            lambda _actor: [("春季项目", 1)]
        )
        self.repository.project_assets_by_id[project.id] = (
            self._project_assets_for(task)
        )
        page = TaskAssignmentPage(
            self.repository,
            self.resolver,
            self.actor,
            auto_load=False,
            async_mode=True,
        )
        page.refresh()
        loaded = False
        for _ in range(100):
            self.app.processEvents()
            loaded = (
                page.project_table.rowCount() == 1
                and page.model_preview.list_widget.count() == 1
            )
            if loaded:
                break
            QTest.qWait(10)
        self.assertTrue(loaded)
        self.assertEqual(
            page.project_table.horizontalHeaderItem(2).text(),
            "类型",
        )
        self.assertEqual(page.project_table.item(0, 2).text(), "普通")
        self.assertIn("共 1 条", page.project_pagination.summary.text())
        self.assertEqual(
            page.project_filter.currentText(),
            "全部项目（1）",
        )
        self.assertGreaterEqual(
            page.project_filter.findData("春季项目"),
            0,
        )
        self.assertFalse(hasattr(page, "task_pagination"))
        page.urgent_filter.setCurrentIndex(
            page.urgent_filter.findData(True)
        )
        page._request_projects()
        for _ in range(100):
            self.app.processEvents()
            if len(queries) >= 2:
                break
            QTest.qWait(10)
        self.assertIs(queries[-1][0].is_urgent, True)
        self.assertEqual(queries[-1][1].page_size, 25)
        page.project_pagination.page_size_combo.setCurrentIndex(
            page.project_pagination.page_size_combo.findData(50)
        )
        for _ in range(100):
            self.app.processEvents()
            if queries[-1][1].page_size == 50:
                break
            QTest.qWait(10)
        self.assertEqual(queries[-1][1].page, 1)
        self.assertEqual(queries[-1][1].page_size, 50)
        page.deleteLater()

    def test_ai_generation_page_loads_project_and_toggles_skip(self) -> None:
        write_task_images(self.root)
        project = replace(make_project("in_progress"), is_urgent=True)
        task = replace(make_task("claimed"), prompt_text="")
        self.repository.generation_projects = [project]
        self.repository.project_assets_by_id[project.id] = (
            self._project_assets_for(task)
        )
        self.repository.list_queued_attempts = lambda _actor_id: []
        key_store = type(
            "KeyStore",
            (),
            {"load": staticmethod(lambda: "sk-test-123456")},
        )()
        paths = AppPaths(self.root / "ai-page-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        file_store = FileStore(paths)
        client = NanoBananaClient(lambda: "sk-test-123456")
        worker = TaskWorker(database, client, file_store)
        page = AIGenerationPage(
            self.repository,
            self.resolver,
            AuthUser(4, "ai_amy", "AI Amy", "ai"),
            client,
            key_store,
            database,
            file_store,
            LibraryService(database, file_store, paths),
            worker,
            key_store,
            auto_load=False,
        )
        page.refresh()
        self.assertEqual(page.task_selector.count(), 2)
        selector_text = page.task_selector.itemText(1)
        self.assertIn("【加急】", selector_text)
        self.assertIn("普通", selector_text)
        self.assertIn("123", selector_text)
        self.assertIn("春季项目", selector_text)
        tooltip = page.task_selector.itemData(
            1,
            Qt.ItemDataRole.ToolTipRole,
        )
        self.assertIn("任务编码", tooltip)
        self.assertIn("运营", tooltip)
        unstarted = replace(project, task_count=0, approved_count=0)
        self.assertIn(
            "未拆分",
            page._project_selector_label(unstarted),
        )
        self.assertIn("未拆分", page._project_progress_text(unstarted))
        self.assertIn("加急款", page.task_status_label.text())
        self.assertEqual(len(page.garment_assets), 2)
        self.assertEqual(len(page.person_assets), 1)
        self.assertEqual(len(page.pairs), 1)
        self.assertTrue(page.count_spin.isHidden())
        self.assertIn("备注", page.note_label.text())
        self.assertIn("fff4d6", page.note_label.styleSheet())
        base_prompt = next(
            prompt
            for name, prompt in BUILTIN_PROMPT_TEMPLATES
            if "基础服装替换" in name
        )
        self.assertEqual(page.prompt_edit.toPlainText(), base_prompt)
        self.assertEqual(
            page.template_combo.currentData()["name"],
            "内置·基础服装替换",
        )
        original_hashes = tuple(
            image.content_hash for image in page.garment_assets
        )
        with patch.object(
            QMessageBox,
            "question",
            return_value=QMessageBox.StandardButton.Yes,
        ):
            page._clear_role("garment")
        self.assertEqual(page.garment_assets, [])
        self.assertTrue(page.restore_all_button.isEnabled())
        page.restore_all_button.click()
        self.assertEqual(len(page.garment_assets), 2)
        self.assertEqual(
            tuple(image.content_hash for image in page.garment_assets),
            original_hashes,
        )
        self.assertIsNotNone(page.provider_combo)
        self.assertNotEqual(
            page.template_combo.parentWidget(),
            page.prompt_edit.parentWidget(),
        )
        self.assertFalse(hasattr(page, "skip_task_button"))
        self.assertTrue(page.skip_project_button.isVisibleTo(page))
        self.assertTrue(page.skip_project_button.isEnabled())
        button_texts = {
            button.text() for button in page.findChildren(QPushButton)
        }
        self.assertNotIn("上传PS成品", button_texts)
        self.assertNotIn("提交验收", button_texts)
        self.assertNotIn("验收通过", button_texts)
        page.prompt_edit.setPlainText("自定义提示词")
        page._project_changed(project)
        self.assertEqual(page.prompt_edit.toPlainText(), "自定义提示词")
        page._clear_generation_editor()
        self.assertEqual(page.prompt_edit.toPlainText(), "自定义提示词")
        page.deleteLater()

    def test_ai_generation_default_template_falls_back_when_deleted(
        self,
    ) -> None:
        write_task_images(self.root)
        task = make_task("claimed")
        project = make_project("in_progress")
        self.repository.generation_projects = [project]
        self.repository.project_assets_by_id[project.id] = (
            self._project_assets_for(task)
        )
        self.repository.list_queued_attempts = lambda _actor_id: []
        key_store = type(
            "KeyStore",
            (),
            {"load": staticmethod(lambda: "sk-test-123456")},
        )()
        paths = AppPaths(self.root / "ai-default-template-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        file_store = FileStore(paths)
        client = NanoBananaClient(lambda: "sk-test-123456")
        page = AIGenerationPage(
            self.repository,
            self.resolver,
            AuthUser(4, "ai_amy", "AI Amy", "ai"),
            client,
            key_store,
            database,
            file_store,
            LibraryService(database, file_store, paths),
            TaskWorker(database, client, file_store),
            key_store,
            auto_load=False,
        )
        template = next(
            item
            for item in database.list_templates()
            if "基础服装替换" in item["name"]
        )
        database.delete_template(int(template["id"]))
        with (
            patch.object(QMessageBox, "warning"),
            patch.object(QMessageBox, "information"),
        ):
            page.refresh()
        base_prompt = next(
            prompt
            for name, prompt in BUILTIN_PROMPT_TEMPLATES
            if "基础服装替换" in name
        )
        self.assertEqual(page.prompt_edit.toPlainText(), base_prompt)
        current = page.template_combo.currentData()
        self.assertNotEqual(
            str((current or {}).get("name") or ""),
            "内置·多图换装",
        )
        page.deleteLater()

    def test_ai_generation_skips_whole_project(self) -> None:
        write_task_images(self.root)
        task = make_task("claimed")
        project = make_project("in_progress")
        self.repository.generation_projects = [project]
        self.repository.project_assets_by_id[project.id] = (
            self._project_assets_for(task)
        )
        self.repository.list_queued_attempts = lambda _actor_id: []
        key_store = type(
            "KeyStore",
            (),
            {"load": staticmethod(lambda: "sk-test-123456")},
        )()
        paths = AppPaths(self.root / "ai-skip-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        file_store = FileStore(paths)
        client = NanoBananaClient(lambda: "sk-test-123456")
        actor = AuthUser(4, "ai_amy", "AI Amy", "ai")
        page = AIGenerationPage(
            self.repository,
            self.resolver,
            actor,
            client,
            key_store,
            database,
            file_store,
            LibraryService(database, file_store, paths),
            TaskWorker(database, client, file_store),
            key_store,
            auto_load=False,
        )
        emitted: list[int] = []
        page.tasks_skipped.connect(emitted.append)
        page.refresh()
        with (
            patch.object(
                QMessageBox,
                "question",
                return_value=QMessageBox.StandardButton.Yes,
            ),
            patch.object(QMessageBox, "warning"),
            patch.object(QMessageBox, "information"),
        ):
            page.skip_project_button.click()
        self.assertEqual(
            self.repository.skipped_projects,
            [(project.id, actor, "")],
        )
        self.assertEqual(emitted, [0])
        page.deleteLater()

    def test_ai_generation_removes_multiple_selected_assets(self) -> None:
        write_task_images(self.root)
        task = make_task("claimed")
        project = make_project("in_progress")
        self.repository.generation_projects = [project]
        self.repository.project_assets_by_id[project.id] = (
            self._project_assets_for(task)
        )
        self.repository.list_queued_attempts = lambda _actor_id: []
        key_store = type(
            "KeyStore",
            (),
            {"load": staticmethod(lambda: "sk-test-123456")},
        )()
        paths = AppPaths(self.root / "ai-multi-remove-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        file_store = FileStore(paths)
        client = NanoBananaClient(lambda: "sk-test-123456")
        page = AIGenerationPage(
            self.repository,
            self.resolver,
            AuthUser(4, "ai_amy", "AI Amy", "ai"),
            client,
            key_store,
            database,
            file_store,
            LibraryService(database, file_store, paths),
            TaskWorker(database, client, file_store),
            key_store,
            auto_load=False,
        )
        page.refresh()
        asset_list = page._asset_list_for("garment")
        self.assertEqual(asset_list.count(), 2)
        asset_list.clearSelection()
        asset_list.item(0).setSelected(True)
        asset_list.item(1).setSelected(True)
        with (
            patch.object(
                QMessageBox,
                "question",
                return_value=QMessageBox.StandardButton.Yes,
            ),
            patch.object(QMessageBox, "warning"),
            patch.object(QMessageBox, "information"),
        ):
            page._remove_selected("garment")
        self.assertEqual(page.garment_assets, [])
        self.assertEqual(page.pairs, [])
        page.deleteLater()

    def test_ai_generation_page_async_searches_first_hundred_tasks(
        self,
    ) -> None:
        write_task_images(self.root)
        task = make_task("claimed")
        project = make_project("in_progress")
        self.repository.project_assets_by_id[project.id] = (
            self._project_assets_for(task)
        )
        queries = []
        self.repository.list_ai_generation_projects_page = (
            lambda _actor, query, page: (
                queries.append((query, page))
                or PageResult(
                    [project],
                    1,
                    page.page,
                    page.page_size,
                )
            )
        )
        paths = AppPaths(self.root / "ai-async-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        file_store = FileStore(paths)
        client = NanoBananaClient(lambda: "test-key")
        page = AIGenerationPage(
            self.repository,
            self.resolver,
            self.actor,
            client,
            SecretStore(paths.api_key_file),
            database,
            file_store,
            LibraryService(database, file_store, paths),
            TaskWorker(database, client, file_store),
            SecretStore(paths.api_key_file),
            auto_load=False,
            async_mode=True,
        )
        page.refresh()
        for _ in range(100):
            self.app.processEvents()
            if page.task_selector.count() == 2:
                break
            QTest.qWait(10)
        self.assertEqual(page.task_selector.count(), 2)
        self.assertEqual(queries[0][1].page_size, 10000)
        page.task_search_edit.setText("春季项目")
        for _ in range(100):
            self.app.processEvents()
            if len(queries) >= 2:
                break
            QTest.qWait(10)
        self.assertEqual(queries[-1][0].keyword, "春季项目")
        page._dispose_query_runner()
        page.deleteLater()

    def test_ai_generation_page_splits_project_pairs_into_child_tasks(
        self,
    ) -> None:
        write_task_images(self.root)
        task = make_task("claimed")
        project = replace(
            make_project("in_progress"),
            approved_count=2,
            task_count=5,
        )
        self.repository.generation_projects = [project]
        self.repository.project_assets_by_id[project.id] = (
            self._project_assets_for(task)
        )
        self.repository.list_queued_attempts = lambda _actor_id: []
        self.repository.list_api_providers = lambda **_kwargs: [
            ApiProvider(
                id=3,
                provider_code="a6api",
                display_name="A6API",
                base_url="https://api.a6api.vip/v1",
                default_protocol=PROTOCOL_OPENAI_IMAGES,
                enabled=True,
                priority=30,
            )
        ]
        captured: list[tuple] = []

        def split(project_id, actor, *, pairs):
            captured.append((project_id, actor.id, tuple(pairs)))
            return ()

        self.repository.split_project_and_queue_generations = split
        key_store = type(
            "KeyStore",
            (),
            {"load": staticmethod(lambda: "sk-test-123456")},
        )()
        paths = AppPaths(self.root / "ai-split-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        file_store = FileStore(paths)
        client = NanoBananaClient(lambda: "sk-test-123456")
        page = AIGenerationPage(
            self.repository,
            self.resolver,
            AuthUser(4, "ai_amy", "AI Amy", "ai"),
            client,
            key_store,
            database,
            file_store,
            LibraryService(database, file_store, paths),
            TaskWorker(database, client, file_store),
            key_store,
            auto_load=False,
        )
        page.refresh()
        self.assertEqual(page.provider_combo.count(), 2)
        self.assertIn("子任务 2/5", page.task_selector.itemText(1))
        with (
            patch.object(
                QMessageBox,
                "question",
                return_value=QMessageBox.StandardButton.Yes,
            ),
            patch.object(QMessageBox, "warning"),
            patch.object(QMessageBox, "information"),
        ):
            page._asset_list_for("garment").setCurrentRow(0)
            page._remove_selected("garment")
            page._auto_match()
            self.assertEqual(len(page.garment_assets), 1)
            page.provider_combo.setCurrentIndex(1)
            page._enqueue_all()
        self.assertEqual(len(captured), 1)
        self.assertEqual(captured[0][0], project.id)
        specs = captured[0][2]
        self.assertEqual(len(specs), 1)
        self.assertEqual(len(specs[0].garment_hashes), 1)
        self.assertEqual(
            specs[0].person_hash,
            page.person_assets[0].content_hash,
        )
        self.assertFalse(specs[0].skipped)
        self.assertEqual(
            specs[0].requested_provider_code,
            "a6api",
        )
        page.deleteLater()

    def test_ai_generation_submits_cropped_local_asset(self) -> None:
        write_task_images(self.root)
        task = make_task("claimed")
        project = make_project("in_progress")
        self.repository.generation_projects = [project]
        self.repository.project_assets_by_id[project.id] = (
            self._project_assets_for(task)
        )
        self.repository.list_queued_attempts = lambda _actor_id: []
        captured: list[tuple] = []

        def split(project_id, actor, *, pairs):
            del actor
            captured.append((project_id, tuple(pairs)))
            return ()

        self.repository.split_project_and_queue_generations = split
        key_store = type(
            "KeyStore",
            (),
            {"load": staticmethod(lambda: "sk-test-123456")},
        )()
        paths = AppPaths(self.root / "ai-crop-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        file_store = FileStore(paths)
        client = NanoBananaClient(lambda: "sk-test-123456")
        page = AIGenerationPage(
            self.repository,
            self.resolver,
            AuthUser(4, "ai_amy", "AI Amy", "ai"),
            client,
            key_store,
            database,
            file_store,
            LibraryService(database, file_store, paths),
            TaskWorker(database, client, file_store),
            key_store,
            auto_load=False,
        )
        page.refresh()
        cropped = file_store.save_cropped_reference(
            page.garment_assets[0],
            (0, 0, 10, 10),
        )
        with (
            patch.object(
                QMessageBox,
                "question",
                return_value=QMessageBox.StandardButton.Yes,
            ),
            patch.object(QMessageBox, "warning") as warning,
            patch.object(QMessageBox, "information"),
        ):
            page.garment_assets[0] = cropped
            page._auto_match()
            page._enqueue_all()
        self.assertFalse(
            any(
                "素材已修改" in str(call)
                for call in warning.call_args_list
            )
        )
        self.assertEqual(len(captured), 1)
        garment_hashes = captured[0][1][0].garment_hashes
        self.assertIn(cropped.content_hash, garment_hashes)
        page.deleteLater()

    def test_cropped_asset_is_written_to_attempt_snapshot(self) -> None:
        from yixin.collaboration.local_sources import LocalTaskSourceStore

        write_task_images(self.root)
        task = make_task("claimed")
        project = make_project("in_progress")
        self.repository.generation_projects = [project]
        self.repository.project_assets_by_id[project.id] = (
            self._project_assets_for(task)
        )
        self.repository.list_queued_attempts = lambda _actor_id: []
        child = replace(
            task,
            id=901,
            task_code="春季项目-123-001-901",
        )
        self.repository.tasks_by_id[child.id] = child

        def split(_project_id, _actor, *, pairs):
            del pairs
            return (
                SplitGenerationItem(
                    task_id=child.id,
                    task_code=child.task_code,
                    attempt_id=555,
                    skipped=False,
                    pair_index=0,
                ),
            )

        self.repository.split_project_and_queue_generations = split
        key_store = type(
            "KeyStore",
            (),
            {"load": staticmethod(lambda: "sk-test-123456")},
        )()
        paths = AppPaths(self.root / "ai-crop-snapshot-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        file_store = FileStore(paths)
        client = NanoBananaClient(lambda: "sk-test-123456")
        page = AIGenerationPage(
            self.repository,
            self.resolver,
            AuthUser(4, "ai_amy", "AI Amy", "ai"),
            client,
            key_store,
            database,
            file_store,
            LibraryService(database, file_store, paths),
            TaskWorker(database, client, file_store),
            key_store,
            auto_load=False,
        )
        page.refresh()
        cropped = file_store.save_cropped_reference(
            page.garment_assets[0],
            (0, 0, 10, 10),
        )
        with (
            patch.object(
                QMessageBox,
                "question",
                return_value=QMessageBox.StandardButton.Yes,
            ),
            patch.object(QMessageBox, "warning"),
            patch.object(QMessageBox, "information"),
        ):
            page.garment_assets[0] = cropped
            page._auto_match()
            page._enqueue_all()
        snapshot = LocalTaskSourceStore.read_attempt_snapshot(
            paths.root / "local_sources",
            4,
            child,
            555,
        )
        self.assertIsNotNone(snapshot)
        self.assertIn(
            cropped.content_hash,
            {image.content_hash for image in snapshot},
        )
        page.deleteLater()

    def test_switching_away_from_project_keeps_cropped_asset(self) -> None:
        from yixin.collaboration.local_sources import ProjectGarmentStore

        write_task_images(self.root)
        task = make_task("claimed")
        project = make_project("in_progress")
        self.repository.generation_projects = [project]
        self.repository.project_assets_by_id[project.id] = (
            self._project_assets_for(task)
        )
        self.repository.list_queued_attempts = lambda _actor_id: []
        key_store = type(
            "KeyStore",
            (),
            {"load": staticmethod(lambda: "sk-test-123456")},
        )()
        paths = AppPaths(self.root / "ai-clear-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        file_store = FileStore(paths)
        client = NanoBananaClient(lambda: "sk-test-123456")
        page = AIGenerationPage(
            self.repository,
            self.resolver,
            AuthUser(4, "ai_amy", "AI Amy", "ai"),
            client,
            key_store,
            database,
            file_store,
            LibraryService(database, file_store, paths),
            TaskWorker(database, client, file_store),
            key_store,
            auto_load=False,
        )
        page.refresh()
        cropped = file_store.save_cropped_reference(
            page.garment_assets[0],
            (0, 0, 10, 10),
        )
        page.garment_assets[0] = cropped
        with (
            patch.object(QMessageBox, "warning"),
            patch.object(QMessageBox, "information"),
        ):
            page.task_selector.setCurrentIndex(0)
        store = ProjectGarmentStore(
            paths.root / "local_sources",
            4,
            project.id,
        )
        cached = store.load_all(project.source_revision)
        self.assertIsNotNone(cached)
        self.assertIn(
            cropped.content_hash,
            {image.content_hash for image in cached[0]},
        )
        page.deleteLater()

    def test_history_retry_uses_child_assets_and_keeps_project_cache(
        self,
    ) -> None:
        from yixin.collaboration.local_sources import ProjectGarmentStore

        write_task_images(self.root)
        product = self.root / "内部项目" / "春季项目" / "1.2" / "123"
        red = product / "衣服图" / "红色1.png"
        green = product / "衣服图" / "绿色1.png"
        Image.new("RGB", (20, 20), "red").save(red)
        Image.new("RGB", (20, 20), "green").save(green)
        red_hash = hashlib.sha256(red.read_bytes()).hexdigest()
        green_hash = hashlib.sha256(green.read_bytes()).hexdigest()
        base_task = make_task("claimed")
        project = make_project("in_progress")
        assets = (
            ProjectAssetInput(
                "garment",
                "衣服图/红色1.png",
                "红色1.png",
                red_hash,
                "image/png",
                20,
                20,
            ),
            ProjectAssetInput(
                "garment",
                "衣服图/绿色1.png",
                "绿色1.png",
                green_hash,
                "image/png",
                20,
                20,
            ),
            ProjectAssetInput(
                "model",
                base_task.model_path,
                base_task.model_name,
                base_task.model_hash,
                "image/png",
                20,
                20,
            ),
        )
        self.repository.generation_projects = [project]
        self.repository.project_assets_by_id[project.id] = assets
        self.repository.list_queued_attempts = lambda _actor_id: []
        key_store = type(
            "KeyStore",
            (),
            {"load": staticmethod(lambda: "sk-test-123456")},
        )()
        paths = AppPaths(self.root / "ai-retry-sources-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        file_store = FileStore(paths)
        client = NanoBananaClient(lambda: "sk-test-123456")
        page = AIGenerationPage(
            self.repository,
            self.resolver,
            AuthUser(4, "ai_amy", "AI Amy", "ai"),
            client,
            key_store,
            database,
            file_store,
            LibraryService(database, file_store, paths),
            TaskWorker(database, client, file_store),
            key_store,
            auto_load=False,
        )
        page.refresh()
        self.assertEqual(len(page.pairs), 2)
        page._persist_current_sources()
        child = replace(
            base_task,
            id=902,
            task_code="春季项目-123-001-902",
            garment_assets=(assets[0],),
        )
        self.repository.tasks_by_id[child.id] = child
        page._generation_tasks_by_id[child.id] = child
        page.force_direct_retry_task_id = child.id
        with (
            patch.object(QMessageBox, "warning"),
            patch.object(QMessageBox, "information"),
        ):
            page._retry_task_changed(child.id)
        self.assertEqual(len(page.pairs), 1)
        retry_hashes = {
            image.content_hash
            for group in page.pairs
            for role, image in zip(group.roles, group.references)
            if role == "garment"
        }
        self.assertEqual(retry_hashes, {red_hash})
        # 重试期间的编辑只写子任务本机素材，不能覆盖主任务级缓存。
        page._persist_current_sources()
        store = ProjectGarmentStore(
            paths.root / "local_sources",
            4,
            project.id,
        )
        cached = store.load_all(project.source_revision)
        self.assertIsNotNone(cached)
        self.assertEqual(len(cached[0]), 2)
        self.assertEqual(len(cached[1]), 1)
        page.deleteLater()

    def test_ai_generation_page_retries_failed_child_without_split(self) -> None:
        write_task_images(self.root)
        task = replace(
            make_task("claimed"),
            id=21,
            task_code="春季项目-123-001-003",
            parent_task_id=11,
        )
        self.repository.list_ai_generation_tasks = (
            lambda _actor, **_kwargs: [task]
        )
        self.repository.list_queued_attempts = lambda _actor_id: []
        key_store = type(
            "KeyStore",
            (),
            {"load": staticmethod(lambda: "sk-test-123456")},
        )()
        paths = AppPaths(self.root / "ai-retry-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        file_store = FileStore(paths)
        client = NanoBananaClient(lambda: "sk-test-123456")
        page = AIGenerationPage(
            self.repository,
            self.resolver,
            AuthUser(4, "ai_amy", "AI Amy", "ai"),
            client,
            key_store,
            database,
            file_store,
            LibraryService(database, file_store, paths),
            TaskWorker(database, client, file_store),
            key_store,
            auto_load=False,
        )
        page.refresh()
        page._generation_tasks_by_id[task.id] = task
        page.force_direct_retry_task_id = task.id
        page._retry_task_changed(task.id)
        # 子任务已有提示词时不能被默认模板覆盖。
        self.assertEqual(page.prompt_edit.toPlainText(), task.prompt_text)
        with (
            patch.object(QMessageBox, "warning"),
            patch.object(QMessageBox, "information"),
        ):
            page._enqueue_all()
        self.assertEqual(len(self.repository.generation_requests), 1)
        task_id, _actor, _kwargs = self.repository.generation_requests[0]
        self.assertEqual(task_id, task.id)
        page.deleteLater()

    def test_ai_generation_page_prepares_completed_history_retry(self) -> None:
        write_task_images(self.root)
        task = replace(
            make_task("approved"),
            id=31,
            task_code="春季项目-123-001-005",
            parent_task_id=11,
        )
        attempt = GenerationAttempt(
            id=41,
            task_id=task.id,
            attempt_no=3,
            operator_id=4,
            model="gemini-3.1-flash-image",
            prompt_text="历史重试提示词",
            aspect_ratio="4:3",
            resolution="1K",
            n=2,
            status=ATTEMPT_SUCCEEDED,
            source_revision=1,
            unit_price=Decimal("1.00"),
            generated_image_count=1,
            provider_name="A6API",
            requested_provider_code="a6api",
            requested_provider_name="A6API",
            created_at=datetime.now(),
        )
        self.repository.tasks_by_id[task.id] = task
        self.repository.list_attempts = lambda _task_id: [attempt]
        self.repository.list_ai_generation_tasks = (
            lambda _actor, **_kwargs: []
        )
        self.repository.list_queued_attempts = lambda _actor_id: []
        self.repository.list_api_providers = lambda **_kwargs: [
            ApiProvider(
                id=3,
                provider_code="a6api",
                display_name="A6API",
                base_url="https://api.a6api.vip/v1",
                default_protocol=PROTOCOL_OPENAI_IMAGES,
                enabled=True,
                priority=30,
            )
        ]
        paths = AppPaths(self.root / "history-retry-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        store = FileStore(paths)
        client = NanoBananaClient(lambda: "test-key")
        key_store = type(
            "KeyStore",
            (),
            {"load": staticmethod(lambda: "sk-test-123456")},
        )()
        page = AIGenerationPage(
            self.repository,
            self.resolver,
            AuthUser(4, "ai_amy", "AI Amy", "ai"),
            client,
            key_store,
            database,
            store,
            LibraryService(database, store, paths),
            TaskWorker(database, client, store),
            key_store,
            auto_load=False,
        )
        page.refresh()
        page.prepare_history_retry(task.id, attempt.id)
        self.assertEqual(page.current_task.id, task.id)
        self.assertEqual(
            page.prompt_edit.toPlainText(),
            "历史重试提示词",
        )
        self.assertEqual(page.provider_combo.currentData(), "a6api")
        self.assertEqual(page.count_spin.value(), 1)
        self.assertTrue(page.count_spin.isHidden())
        page._enqueue_all()
        self.assertEqual(len(self.repository.generation_requests), 1)
        _task_id, _actor, kwargs = self.repository.generation_requests[0]
        self.assertTrue(kwargs["allow_reopen"])
        self.assertEqual(kwargs["requested_provider_code"], "a6api")
        page.deleteLater()

    def test_ai_generation_retry_discards_unconfirmed_pending_result(
        self,
    ) -> None:
        write_task_images(self.root)
        task = replace(
            make_task("awaiting_acceptance"),
            id=32,
            task_code="春季项目-123-001-006",
            parent_task_id=11,
        )
        attempt = GenerationAttempt(
            id=42,
            task_id=task.id,
            attempt_no=1,
            operator_id=4,
            model="gemini-3.1-flash-image",
            prompt_text="不满意的结果",
            aspect_ratio="3:4",
            resolution="2K",
            n=1,
            status=ATTEMPT_SUCCEEDED,
            source_revision=1,
            unit_price=Decimal("1.00"),
            generated_image_count=1,
            created_at=datetime.now(),
        )
        self.repository.tasks_by_id[task.id] = task
        self.repository.list_attempts = lambda _task_id: [attempt]
        self.repository.list_ai_generation_tasks = (
            lambda _actor, **_kwargs: []
        )
        self.repository.list_queued_attempts = lambda _actor_id: []
        paths = AppPaths(self.root / "retry-pending-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        store = FileStore(paths)
        client = NanoBananaClient(lambda: "test-key")
        key_store = type(
            "KeyStore",
            (),
            {"load": staticmethod(lambda: "sk-test-123456")},
        )()
        pending_file = paths.temp / "pending_results" / "42" / "result.png"
        pending_file.parent.mkdir(parents=True)
        pending_file.write_bytes(png_bytes((10, 20, 30), (20, 20)))
        save_pending_manifest(
            paths.temp,
            attempt_id=attempt.id,
            task_id=task.id,
            project_relative_root=task.project_relative_root,
            task_code=task.task_code,
            attempt_no=1,
            items=[
                {
                    "filename": pending_file.name,
                    "result_index": 0,
                    "content_hash": "abc",
                    "mime": "image/png",
                    "width": 20,
                    "height": 20,
                }
            ],
        )
        page = AIGenerationPage(
            self.repository,
            self.resolver,
            AuthUser(4, "ai_amy", "AI Amy", "ai"),
            client,
            key_store,
            database,
            store,
            LibraryService(database, store, paths),
            TaskWorker(database, client, store),
            key_store,
            auto_load=False,
        )
        page.refresh()
        page.prepare_history_retry(task.id, attempt.id)
        with (
            patch.object(
                QMessageBox,
                "question",
                return_value=QMessageBox.StandardButton.Yes,
            ) as question,
            patch.object(QMessageBox, "warning"),
            patch.object(QMessageBox, "information"),
        ):
            page._enqueue_all()
        self.assertTrue(question.called)
        self.assertEqual(len(self.repository.generation_requests), 1)
        _task_id, _actor, kwargs = self.repository.generation_requests[0]
        self.assertTrue(kwargs["allow_reopen"])
        self.assertFalse(pending_file.exists())
        page.deleteLater()

    def test_unified_history_references_follow_attempt_snapshot(self) -> None:
        from yixin.collaboration.local_sources import LocalTaskSourceStore

        write_task_images(self.root)
        task = make_task("approved")
        self.repository.tasks_by_id[task.id] = task
        paths = AppPaths(self.root / "history-snapshot-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        store = FileStore(paths)
        client = NanoBananaClient(lambda: "test-key")
        page = UnifiedHistoryPage(
            database,
            LibraryService(database, store, paths),
            TaskWorker(database, client, store),
            self.repository,
            self.resolver,
            self.actor,
        )
        record = page._project_record(
            {
                "id": 41,
                "task_id": task.id,
                "status": "succeeded",
                "created_at": datetime.now(),
                "project_code": task.project_code,
                "task_code": task.task_code,
                "product_code": task.product_code,
                "project_name": task.project_name,
                "access_project_name": "春季项目",
                "operator_name": "AI制作Amy",
                "model": "gemini-3.1-flash-image",
                "provider_name": "A6API",
                "prompt_text": "历史参考图",
                "result_count": 1,
            }
        )
        local_store = LocalTaskSourceStore(
            paths.root / "local_sources",
            self.actor.id,
            task,
            self.resolver,
        )
        extra_garment = self.root / "额外衣服.png"
        Image.new("RGB", (20, 20), "yellow").save(extra_garment)
        local_store.add_paths("garment", [extra_garment])
        extra_model = self.root / "新模特.png"
        Image.new("RGB", (20, 20), "purple").save(extra_model)
        local_store.add_paths("model", [extra_model])
        local_store.save_attempt_snapshot(record.attempt_id)

        assets, model_reference_path, _meta = page._load_record_data(record)
        references = [asset for asset in assets if asset.is_reference]
        self.assertEqual(len(references), 4)
        self.assertIn(
            hashlib.sha256(extra_garment.read_bytes()).hexdigest(),
            {
                asset.payload.content_hash
                for asset in references
            },
        )
        self.assertEqual(
            model_reference_path.resolve(),
            references[-1].path.resolve(),
        )
        self.assertEqual(
            hashlib.sha256(extra_model.read_bytes()).hexdigest(),
            references[-1].payload.content_hash,
        )
        page.deleteLater()

    def test_login_has_no_database_settings(self) -> None:
        login = LoginDialog(self.repository)
        texts = [button.text() for button in login.findChildren(QPushButton)]
        self.assertFalse(any("数据库设置" in text for text in texts))
        login.deleteLater()

    def test_login_wrong_password_enter_keeps_dialog_open(self) -> None:
        class Repository:
            def authenticate_user(self, _username, _password):
                raise PermissionError("账号或密码不正确")

        login = LoginDialog(Repository())
        login.username.setText("operator")
        login.password.setText("wrong-password")
        login.show()
        self.app.processEvents()
        login.password.setFocus()
        with patch(
            "yixin.ui.collaboration_login.QMessageBox.warning"
        ) as warning:
            QTest.keyClick(login.password, Qt.Key.Key_Return)
            self.app.processEvents()
        warning.assert_called_once()
        self.assertTrue(login.isVisible())
        self.assertEqual(login.result(), 0)
        self.assertEqual(login.password.text(), "")
        login.close()
        login.deleteLater()

    def test_ai_settings_have_no_api_key_input(self) -> None:
        paths = AppPaths(self.root / "settings-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        dialog = SettingsDialog(database)
        self.assertFalse(hasattr(dialog, "key_edit"))
        self.assertFalse(hasattr(dialog, "clear_button"))
        dialog.deleteLater()

    def test_top_navigation_uses_flat_single_row_menu(self) -> None:
        labels = [
            "任务提交",
            "提交记录",
            "待分配",
            "AI生图",
            "普通创作",
            "批量换装",
            "历史记录",
            "作品库",
            "经营报告",
            "管理控制台",
        ]
        nav = TopNavigation(
            labels,
            display_name="这是一个很长很长的管理员账号名称",
            role_label="管理员",
            settings_visible=True,
        )
        nav.resize(1180, 60)
        nav.setStyleSheet(APP_STYLESHEET)
        nav.show()
        self.app.processEvents()
        self.assertEqual(
            [button.text() for button in nav._buttons],
            labels,
        )
        self.assertFalse(hasattr(nav, "secondary_nav"))
        self.assertLessEqual(nav.sizeHint().width(), 1180)
        self.assertTrue(all(button.isVisible() for button in nav._buttons))
        nav.setCurrentRow(0)
        self.assertTrue(nav._buttons[0].isChecked())
        self.assertFalse(any(button.isChecked() for button in nav._buttons[1:]))
        nav.close()
        nav.deleteLater()

    def test_filter_bar_wraps_without_squeezing_controls(self) -> None:
        filter_bar = FilterBar()
        buttons = [QPushButton(f"筛选 {index}") for index in range(8)]
        for button in buttons:
            button.setFixedSize(100, 32)
            filter_bar.layout.addWidget(button)
        filter_bar.resize(380, 120)
        filter_bar.show()
        self.app.processEvents()
        self.assertGreater(
            len({button.geometry().y() for button in buttons}),
            1,
        )
        self.assertTrue(
            all(button.width() >= button.minimumSizeHint().width()
                for button in buttons)
        )
        filter_bar.resize(1200, 80)
        self.app.processEvents()
        self.assertEqual(
            len({button.geometry().y() for button in buttons}),
            1,
        )
        filter_bar.close()
        filter_bar.deleteLater()

    def test_new_task_default_directory_and_custom_date_detection(self) -> None:
        page = TaskCreatePage(
            self.repository,
            self.resolver,
            self.actor,
        )
        expected_suffix = f"{date.today().month}.{date.today().day}"
        expected_root = (
            self.root / "内部项目" / "春季项目" / expected_suffix
        ).resolve()
        self.assertEqual(
            Path(page.account_path.text()).resolve(),
            expected_root,
        )
        self.assertTrue(page.account_path.text().endswith(expected_suffix))
        project_root = self.root / "内部项目" / "春季项目"
        custom = project_root / "2026.12.26"
        custom.mkdir(parents=True)
        page.account_path.setText(str(custom))
        page.refresh()
        self.assertEqual(
            page.account_directory.source_date,
            date(2026, 12, 26),
        )
        fallback = project_root / "临时目录"
        fallback.mkdir(parents=True)
        page.account_path.setText(str(fallback))
        page.refresh()
        self.assertEqual(page.account_directory.source_date, date.today())
        self.assertFalse(page.account_directory.date_recognized)
        page.deleteLater()

    def test_product_header_selects_only_eligible_rows(self) -> None:
        date_folder = current_date_folder(
            self.root / "内部项目" / "春季项目"
        )
        for code in (
            "DV263q25445p80723",
            "DV262q10001p80724",
            "DV263q99999p80725",
        ):
            product = date_folder.path / code
            (product / "衣服图").mkdir(parents=True)
            (product / "模特图").mkdir(parents=True)
            Image.new("RGB", (20, 20), "red").save(
                product / "衣服图" / "衣服1.png"
            )
            Image.new("RGB", (20, 20), "blue").save(
                product / "模特图" / "模特1.png"
            )
        invalid = date_folder.path / "DV264q25445p80724"
        (invalid / "衣服图").mkdir(parents=True)
        (invalid / "模特图").mkdir()
        Image.new("RGB", (20, 20), "red").save(
            invalid / "衣服图" / "衣服1.png"
        )
        self.repository.find_tasks_by_products = (
            lambda _actor, _date, codes, **_kwargs: {
                code: ([object()] if code == "DV263q99999p" else [])
                for code in codes
            }
        )
        page = TaskCreatePage(
            self.repository,
            self.resolver,
            self.actor,
        )
        header = page.product_table.horizontalHeader()
        self.assertIsInstance(header, CheckableHeaderView)
        self.assertFalse(hasattr(page, "select_new_button"))
        self.assertEqual(
            page.product_table.horizontalHeaderItem(0).text(),
            "状态",
        )
        self.assertEqual(
            page.product_table.horizontalHeaderItem(1).text(),
            "",
        )
        self.assertFalse(page.product_table.verticalHeader().isVisible())
        self.assertEqual(page.product_table.columnWidth(1), 42)
        states = {
            page.product_table.item(row, 2).text():
            page.product_table.item(row, 1)
            for row in range(page.product_table.rowCount())
        }
        self.assertTrue(
            states["DV263q25445p"].flags()
            & Qt.ItemFlag.ItemIsUserCheckable
        )
        self.assertFalse(
            states["DV263q99999p"].flags()
            & Qt.ItemFlag.ItemIsUserCheckable
        )
        self.assertTrue(
            states["DV264q25445p"].flags()
            & Qt.ItemFlag.ItemIsUserCheckable
        )
        self.assertEqual(header.check_state(), Qt.CheckState.Checked)
        states["DV263q25445p"].setCheckState(Qt.CheckState.Unchecked)
        self.assertEqual(
            header.check_state(),
            Qt.CheckState.PartiallyChecked,
        )
        page._set_all_eligible(Qt.CheckState.Unchecked)
        self.assertEqual(
            header.check_state(),
            Qt.CheckState.Unchecked,
        )
        page._set_all_eligible(Qt.CheckState.Checked)
        self.assertEqual(header.check_state(), Qt.CheckState.Checked)
        QTest.mouseClick(
            header.viewport(),
            Qt.MouseButton.LeftButton,
            pos=QPoint(
                header.sectionViewportPosition(1) + 12,
                header.height() // 2,
            ),
        )
        self.assertEqual(
            header.check_state(),
            Qt.CheckState.Unchecked,
        )
        self.assertEqual(page._selected_keys(), [])
        page.deleteLater()

    def test_duplicate_style_color_keeps_every_folder_row(self) -> None:
        date_folder = current_date_folder(
            self.root / "内部项目" / "春季项目"
        )
        for code in ("DV263q25445p80723", "DV263q25445p80724"):
            product = date_folder.path / code
            (product / "衣服图").mkdir(parents=True)
            (product / "模特图").mkdir(parents=True)
            Image.new("RGB", (20, 20), "red").save(
                product / "衣服图" / "衣服1.png"
            )
            Image.new("RGB", (20, 20), "blue").save(
                product / "模特图" / "模特1.png"
            )
        page = TaskCreatePage(
            self.repository,
            self.resolver,
            self.actor,
        )
        self.assertEqual(page.product_table.rowCount(), 2)
        for row in range(2):
            self.assertEqual(
                page.product_table.item(row, 2).text(),
                "DV263q25445p",
            )
            self.assertFalse(
                page.product_table.item(row, 1).flags()
                & Qt.ItemFlag.ItemIsUserCheckable
            )
            self.assertIn(
                "多个目录对应同一货号",
                page.product_table.item(row, 0).toolTip(),
            )
        page.deleteLater()

    def test_external_project_allows_missing_model_folder(self) -> None:
        self.repository.list_accessible_projects = (
            lambda _actor: (("external", "客户A"),)
        )
        date_folder = current_date_folder(
            self.root / "外部项目" / "客户A"
        )
        product = date_folder.path / "客户货号"
        (product / "衣服图").mkdir(parents=True)
        Image.new("RGB", (20, 20), "red").save(
            product / "衣服图" / "衣服1.png"
        )
        page = TaskCreatePage(
            self.repository,
            self.resolver,
            self.actor,
        )
        # 没有模特图目录时仍允许提交，只是不会生成子任务。
        self.assertEqual(page.product_table.rowCount(), 1)
        self.assertEqual(
            page.product_table.item(0, 0).text(),
            "可创建",
        )
        self.assertTrue(
            page.product_table.item(0, 1).flags()
            & Qt.ItemFlag.ItemIsUserCheckable
        )
        page.deleteLater()

    def test_product_folder_accepts_directory_aliases(self) -> None:
        date_folder = current_date_folder(
            self.root / "内部项目" / "春季项目"
        )
        product = date_folder.path / "DV263q25445p80723"
        (product / "衣服").mkdir(parents=True)
        (product / "model").mkdir(parents=True)
        Image.new("RGB", (20, 20), "red").save(
            product / "衣服" / "衣服1.png"
        )
        Image.new("RGB", (20, 20), "blue").save(
            product / "model" / "模特1.png"
        )
        page = TaskCreatePage(
            self.repository,
            self.resolver,
            self.actor,
        )
        self.assertEqual(page.product_table.rowCount(), 1)
        self.assertEqual(
            page.product_table.item(0, 2).text(),
            "DV263q25445p",
        )
        self.assertTrue(
            page.product_table.item(0, 1).flags()
            & Qt.ItemFlag.ItemIsUserCheckable
        )
        self.assertEqual(page.product_table.item(0, 3).text(), "1")
        self.assertEqual(page.product_table.item(0, 4).text(), "1")
        page.deleteLater()

    def test_backup_subfolder_images_are_ignored(self) -> None:
        date_folder = current_date_folder(
            self.root / "内部项目" / "春季项目"
        )
        product = date_folder.path / "DV263q25445p80723"
        (product / "衣服图").mkdir(parents=True)
        (product / "模特图").mkdir(parents=True)
        (product / "衣服图" / "备份").mkdir()
        Image.new("RGB", (20, 20), "red").save(
            product / "衣服图" / "衣服1.png"
        )
        Image.new("RGB", (20, 20), "green").save(
            product / "衣服图" / "备份" / "旧图.png"
        )
        Image.new("RGB", (20, 20), "blue").save(
            product / "模特图" / "模特1.png"
        )
        page = TaskCreatePage(
            self.repository,
            self.resolver,
            self.actor,
        )
        self.assertEqual(page.product_table.rowCount(), 1)
        self.assertEqual(page.product_table.item(0, 3).text(), "1")
        page.deleteLater()

    def test_task_type_and_note_follow_each_product(self) -> None:
        date_folder = current_date_folder(
            self.root / "内部项目" / "春季项目"
        )
        for code in ("DV263q25445p80723", "DV262q10001p80724"):
            product = date_folder.path / code
            (product / "衣服图").mkdir(parents=True)
            (product / "模特图").mkdir(parents=True)
            Image.new("RGB", (20, 20), "red").save(
                product / "衣服图" / "衣服1.png"
            )
            Image.new("RGB", (20, 20), "blue").save(
                product / "模特图" / "模特1.png"
            )
        page = TaskCreatePage(
            self.repository,
            self.resolver,
            self.actor,
        )
        self.assertEqual(page.product_table.rowCount(), 2)
        rows = {
            page.product_table.item(row, 2).text(): row
            for row in range(2)
        }
        first_row = rows["DV263q25445p"]
        second_row = rows["DV262q10001p"]

        page.product_table.selectRow(first_row)
        page.task_type_combo.setCurrentIndex(
            page.task_type_combo.findData("buyer_show")
        )
        page.note_edit.setText("第一个货号备注")
        page.urgent_checkbox.setChecked(True)

        page.product_table.selectRow(second_row)
        self.assertEqual(page.task_type_combo.currentData(), "normal")
        self.assertEqual(page.note_edit.text(), "")
        self.assertFalse(page.urgent_checkbox.isChecked())
        page.note_edit.setText("第二个货号备注")

        page.product_table.selectRow(first_row)
        self.assertEqual(
            page.task_type_combo.currentData(),
            "buyer_show",
        )
        self.assertEqual(page.note_edit.text(), "第一个货号备注")
        self.assertTrue(page.urgent_checkbox.isChecked())
        page.deleteLater()

    def test_product_code_with_suffix_is_submitted_as_base_code(
        self,
    ) -> None:
        date_folder = current_date_folder(
            self.root / "内部项目" / "春季项目"
        )
        product = date_folder.path / "DV263q25445p80723-备注"
        (product / "衣服图").mkdir(parents=True)
        (product / "模特图").mkdir(parents=True)
        Image.new("RGB", (20, 20), "red").save(
            product / "衣服图" / "衣服1.png"
        )
        Image.new("RGB", (20, 20), "blue").save(
            product / "模特图" / "模特1.png"
        )
        page = TaskCreatePage(
            self.repository,
            self.resolver,
            self.actor,
        )
        self.assertEqual(
            page.product_table.item(0, 2).text(),
            "DV263q25445p",
        )
        page.product_table.selectRow(0)
        page.product_table.item(0, 1).setCheckState(
            page.product_table.item(0, 1).checkState()
        )
        with (
            patch(
                "yixin.ui.task_create_page.QMessageBox.question",
                return_value=QMessageBox.StandardButton.Yes,
            ),
            patch("yixin.ui.task_create_page.QMessageBox.information"),
        ):
            page._create_selected()
        self.assertEqual(len(self.repository.created_drafts), 1)
        self.assertEqual(
            self.repository.created_drafts[0].product_code,
            "DV263q25445p",
        )
        self.assertEqual(
            self.repository.created_drafts[0].task_type,
            "normal",
        )
        page.task_type_combo.setCurrentIndex(
            page.task_type_combo.findData("buyer_show")
        )
        with (
            patch(
                "yixin.ui.task_create_page.QMessageBox.question",
                return_value=QMessageBox.StandardButton.Yes,
            ),
            patch("yixin.ui.task_create_page.QMessageBox.information"),
        ):
            page._create_selected()
        self.assertEqual(
            self.repository.created_drafts[-1].task_type,
            "buyer_show",
        )
        page.deleteLater()

    def test_submits_product_without_model_images(self) -> None:
        date_folder = current_date_folder(
            self.root / "内部项目" / "春季项目"
        )
        product = date_folder.path / "DV263q25445p80723"
        (product / "衣服图").mkdir(parents=True)
        (product / "模特图").mkdir(parents=True)
        Image.new("RGB", (20, 20), "red").save(
            product / "衣服图" / "衣服1.png"
        )
        page = TaskCreatePage(
            self.repository,
            self.resolver,
            self.actor,
        )
        self.assertEqual(page.product_table.item(0, 0).text(), "可创建")
        page.product_table.selectRow(0)
        page.product_table.item(0, 1).setCheckState(
            page.product_table.item(0, 1).checkState()
        )
        with (
            patch(
                "yixin.ui.task_create_page.QMessageBox.question",
                return_value=QMessageBox.StandardButton.Yes,
            ),
            patch("yixin.ui.task_create_page.QMessageBox.information"),
            patch("yixin.ui.task_create_page.QMessageBox.warning"),
        ):
            page._create_selected()
        self.assertEqual(len(self.repository.created_drafts), 1)
        draft = self.repository.created_drafts[0]
        self.assertEqual(
            [asset.role for asset in draft.assets],
            ["garment"],
        )
        self.assertEqual(draft.pairs, ())
        page.deleteLater()

    def test_choose_directory_switches_to_selected_project(self) -> None:
        self.repository.list_accessible_projects = (
            lambda _actor: (
                ("internal", "春季项目"),
                ("internal", "夏季项目"),
            )
        )
        summer = current_date_folder(
            self.root / "内部项目" / "夏季项目"
        )
        summer.path.mkdir(parents=True)
        with patch(
            "yixin.ui.task_create_page.QMessageBox.warning"
        ) as warning:
            page = TaskCreatePage(
                self.repository,
                self.resolver,
                self.actor,
            )
            self.assertEqual(
                page.project_combo.currentData(),
                ("internal", "春季项目"),
            )
            with patch(
                "yixin.ui.task_create_page.QFileDialog.getExistingDirectory",
                return_value=str(summer.path),
            ):
                page._choose_directory()
        warning.assert_not_called()
        self.assertEqual(
            page.project_combo.currentData(),
            ("internal", "夏季项目"),
        )
        self.assertEqual(
            Path(page.account_path.text()),
            summer.path.resolve(),
        )
        self.assertIsNotNone(page.account_directory)
        page.deleteLater()

    def test_task_create_drag_folder_and_main_task_quota(self) -> None:
        date_folder = current_date_folder(
            self.root / "内部项目" / "春季项目"
        )
        product = date_folder.path / "DV263q25445p80723"
        (product / "衣服图").mkdir(parents=True)
        (product / "模特图").mkdir(parents=True)
        Image.new("RGB", (20, 20), "red").save(
            product / "衣服图" / "衣服1.png"
        )
        Image.new("RGB", (20, 20), "blue").save(
            product / "模特图" / "模特1.png"
        )
        incoming = self.root / "拖入素材"
        incoming.mkdir()
        Image.new("RGB", (20, 20), "green").save(
            incoming / "衣服2.png"
        )
        page = TaskCreatePage(
            self.repository,
            self.resolver,
            self.actor,
        )
        page.product_table.selectRow(0)
        page._handle_image_drop("garment", [incoming])
        self.assertEqual(len(page.current_state.garments), 2)
        self.assertTrue(
            (product / "衣服图" / "衣服2.png").is_file()
        )
        page.urgent_checkbox.setChecked(True)
        self.repository.remaining_urgent_quota = (
            lambda _actor, _day: 0
        )
        with patch(
            "yixin.ui.task_create_page.QMessageBox.warning"
        ) as warning:
            page._create_selected()
        warning.assert_called_once()
        self.assertEqual(self.repository.created_drafts, [])
        page.deleteLater()

    def test_admin_user_table_shows_masked_api_key_and_policies(self) -> None:
        ai_user = AuthUser(
            8,
            "ai_amy",
            "AI制作Amy",
            "ai",
            urgent_quota_per_day=4,
            max_generation_concurrency=3,
        )
        self.repository.list_users = lambda role=None: [ai_user]
        self.repository.api_key_statuses = lambda: {
            8: {
                "key_suffix": "9X2A",
                "updated_at": datetime.now(),
            }
        }
        page = AdminPage(self.repository, self.actor)
        self.assertEqual(page.user_table.rowCount(), 1)
        self.assertIn("9X2A", page.user_table.item(0, 5).text())
        self.assertEqual(page.user_table.item(0, 7).text(), "4")
        self.assertEqual(page.user_table.item(0, 8).text(), "3")
        page.deleteLater()

    def test_admin_can_edit_account_fields_and_permissions(self) -> None:
        ai_user = AuthUser(
            8,
            "ai_amy",
            "AI制作Amy",
            "ai",
            urgent_quota_per_day=4,
            max_generation_concurrency=3,
        )
        self.repository.list_users = lambda role=None: [ai_user]
        page = AdminPage(self.repository, self.actor)
        page.user_table.selectRow(0)
        dialog = EditUserDialog(
            ai_user,
            self.repository.user_menu_permissions(ai_user.id),
            self.repository.user_project_access(ai_user.id),
            self.repository.list_shared_projects(),
        )
        dialog.username.setText("ai_amy_new")
        dialog.display_name.setText("AI制作Amy新")
        dialog.role.setCurrentIndex(dialog.role.findData("admin"))
        dialog.active.setChecked(True)
        dialog.urgent_quota.setValue(6)
        dialog.max_concurrency.setValue(5)
        with (
            patch(
                "yixin.ui.admin_page.EditUserDialog",
                return_value=dialog,
            ),
            patch.object(
                dialog,
                "exec",
                return_value=QDialog.DialogCode.Accepted,
            ),
        ):
            page._edit_user()
        self.assertEqual(len(self.repository.user_updates), 1)
        update = self.repository.user_updates[0][2]
        self.assertEqual(update["username"], "ai_amy_new")
        self.assertEqual(update["display_name"], "AI制作Amy新")
        self.assertEqual(update["role"], "admin")
        self.assertEqual(update["urgent_quota_per_day"], 6)
        self.assertEqual(update["max_generation_concurrency"], 5)
        self.assertIn("menu_permissions", update)
        self.assertIn("project_access", update)
        page.deleteLater()

    def test_admin_can_add_user_with_selected_permissions(self) -> None:
        self.repository.list_shared_projects = lambda: {
            "internal": ("春季项目",),
            "external": (),
        }
        page = AdminPage(self.repository, self.actor, auto_load=False)
        dialog = AddUserDialog(
            self.repository.list_shared_projects(),
            page,
        )
        dialog.username.setText("operator_new")
        dialog.display_name.setText("运营新账号")
        dialog.role.setCurrentIndex(
            dialog.role.findData(ROLE_OPERATIONS)
        )
        dialog.password.setText("123456")
        dialog.permissions.project_checks[
            ("internal", "春季项目")
        ].setChecked(True)
        with (
            patch(
                "yixin.ui.admin_page.AddUserDialog",
                return_value=dialog,
            ),
            patch.object(
                dialog,
                "exec",
                return_value=QDialog.DialogCode.Accepted,
            ),
        ):
            page._add_user()
        self.assertEqual(len(self.repository.user_updates), 1)
        payload = self.repository.user_updates[0][2]
        self.assertEqual(
            payload["create"],
            ("operator_new", "运营新账号", ROLE_OPERATIONS, "123456"),
        )
        self.assertEqual(
            set(payload["menu_permissions"]),
            {"new_task", "submission_history"},
        )
        self.assertEqual(
            payload["project_access"],
            (("internal", "春季项目"),),
        )
        page.deleteLater()
        dialog.deleteLater()
        flush_qt_deletes()

    def test_admin_can_delete_selected_account(self) -> None:
        ai_user = AuthUser(
            8,
            "ai_amy",
            "AI制作Amy",
            "ai",
        )
        self.repository.list_users = lambda role=None: [ai_user]
        page = AdminPage(self.repository, self.actor)
        page.user_table.selectRow(0)
        self.assertEqual(
            page.delete_user_button.objectName(),
            "DangerButton",
        )
        with (
            patch(
                "yixin.ui.admin_page.QMessageBox.warning",
                return_value=QMessageBox.StandardButton.Yes,
            ),
            patch.object(page, "_refresh_users"),
        ):
            page._delete_user()
        self.assertEqual(
            self.repository.user_updates[-1],
            (self.actor, 8, {"delete": True}),
        )
        page.deleteLater()

    def test_admin_can_sync_operation_accounts_from_shared(self) -> None:
        page = AdminPage(self.repository, self.actor)
        with (
            patch(
                "yixin.ui.admin_page.QMessageBox.question",
                return_value=QMessageBox.StandardButton.Yes,
            ),
            patch(
                "yixin.ui.admin_page.QMessageBox.information"
            ) as information,
            patch.object(page, "_refresh_users"),
        ):
            page._sync_operation_accounts()
        information.assert_called_once()
        self.assertIn(
            "新建 1 个",
            information.call_args.args[2],
        )
        page.deleteLater()

    def test_reports_page_uses_valid_generation_metrics(self) -> None:
        now = datetime.now()
        row = ReportTaskRow(
            project_id=1,
            project_code="P001",
            project_scope="internal",
            project_name="春季项目",
            product_code="G001",
            project_status="completed",
            priority="normal",
            task_id=1,
            task_code="P001-001",
            task_status="approved",
            assignee_id=8,
            owner_name="运营A",
            assignee_name="制作A",
            model="model-a",
            garment_name="衣服",
            model_name="模特",
            final_quantity=2,
            generated_image_count=4,
            attempt_count=2,
            successful_attempt_count=1,
            failed_attempt_count=1,
            generation_cost=Decimal("4.00"),
            project_created_at=now - timedelta(hours=3),
            claimed_at=now - timedelta(hours=2),
            work_started_at=now - timedelta(hours=2),
            submitted_at=now,
            approved_at=now,
            provider_name="A6API",
        )
        report = aggregate_report([row])
        self.repository.report_result = report
        self.repository.report_assignees = [
            AuthUser(8, "ai01", "制作A", ROLE_AI)
        ]
        page = ReportsPage(
            self.repository,
            self.actor,
            auto_load=False,
        )
        self.assertEqual(page.date_basis.count(), 3)
        self.assertEqual(
            [
                page.date_basis.itemData(index)
                for index in range(page.date_basis.count())
            ],
            [
                REPORT_DATE_PROJECT_COMPLETED,
                REPORT_DATE_TASK_COMPLETED,
                REPORT_DATE_CREATED,
            ],
        )
        page._refresh_options()
        self.assertEqual(
            page.user_filter.itemText(1),
            "制作A · AI 制作",
        )
        page._render_report(report)
        self.assertEqual(
            page.metric_cards["completed_tasks"].value_label.text(),
            "1 个",
        )
        self.assertEqual(
            page.metric_cards["project_completion"].value_label.text(),
            "—",
        )
        self.assertEqual(
            page.metric_cards["final_images"].value_label.text(),
            "2 张",
        )
        self.assertEqual(
            page.metric_cards["generation_success"].value_label.text(),
            "50.0%",
        )
        self.assertEqual(
            page.metric_cards["failed_attempts"].value_label.text(),
            "1 次",
        )
        all_text = " ".join(
            label.text()
            for label in page.findChildren(QLabel)
            if label.text()
        )
        self.assertNotIn("返工", all_text)
        self.assertNotIn("PS成品", all_text)
        page.deleteLater()

    def test_admin_api_platform_tab_lists_provider_routes(self) -> None:
        provider = ApiProvider(
            id=3,
            provider_code="a6api",
            display_name="A6API",
            base_url="https://api.a6api.vip/v1",
            default_protocol=PROTOCOL_OPENAI_IMAGES,
            enabled=True,
            priority=30,
        )
        self.repository.list_api_providers = lambda **_kwargs: [provider]
        self.repository.list_provider_models = (
            lambda *_args, **_kwargs: [{"logical_model": "model"}]
        )
        page = AdminPage(self.repository, self.actor)
        self.assertEqual(page.provider_table.rowCount(), 1)
        self.assertEqual(page.provider_table.item(0, 0).text(), "A6API")
        self.assertEqual(page.provider_table.item(0, 5).text(), "1 个")
        page.deleteLater()

    def test_admin_api_provider_dialog_edits_model_mappings(self) -> None:
        provider = ApiProvider(
            id=2,
            provider_code="88api",
            display_name="88API",
            base_url="https://api.88api.ai/v1",
            default_protocol=PROTOCOL_OPENAI_CHAT_IMAGE,
            enabled=True,
            priority=20,
        )
        dialog = ApiProviderDialog(
            self.repository,
            self.actor,
            provider,
            [],
        )
        self.assertEqual(dialog.model_table.rowCount(), 3)
        self.assertEqual(
            dialog.model_table.cellWidget(0, 2).currentData(),
            PROTOCOL_OPENAI_CHAT_IMAGE,
        )
        self.assertIn(
            "gemini-nano-banana-2.1",
            dialog.model_table.cellWidget(0, 1).text(),
        )
        dialog.deleteLater()


    def test_account_dialog_enforces_role_menu_ceiling(self) -> None:
        operator = AuthUser(
            9,
            "operator_9",
            "运营九组",
            ROLE_OPERATIONS,
        )
        dialog = EditUserDialog(
            operator,
            ("new_task",),
            (("internal", "春季项目"),),
            self.repository.list_shared_projects(),
        )
        self.assertFalse(
            dialog.permissions.menu_checks["assign_tasks"].isEnabled()
        )
        self.assertFalse(
            dialog.permissions.menu_checks["ai_generate"].isEnabled()
        )
        self.assertFalse(
            dialog.permissions.menu_checks["admin"].isEnabled()
        )
        self.assertTrue(
            dialog.permissions.project_checks[
                ("internal", "春季项目")
            ].isChecked()
        )
        dialog.deleteLater()
        add_dialog = AddUserDialog(self.repository.list_shared_projects())
        self.assertFalse(
            add_dialog.permissions.menu_checks[
                "assign_tasks"
            ].isEnabled()
        )
        self.assertFalse(
            add_dialog.permissions.menu_checks["admin"].isEnabled()
        )
        add_dialog.deleteLater()

    def test_auto_scan_builds_one_subtask_per_model(self) -> None:
        date_folder = current_date_folder(
            self.root / "内部项目" / "春季项目"
        )
        product = date_folder.path / "DV262q10001p80724"
        garment = product / "衣服图"
        model = product / "模特图"
        garment.mkdir(parents=True)
        model.mkdir()
        for index in range(3):
            Image.new("RGB", (20, 20), "red").save(
                garment / f"衣服{index + 1}.png"
            )
        for index in range(2):
            Image.new("RGB", (20, 20), "blue").save(
                model / f"模特{index + 1}.png"
            )
        page = TaskCreatePage(
            self.repository,
            self.resolver,
            self.actor,
        )
        self.assertEqual(page.product_table.rowCount(), 1)
        page.product_table.selectRow(0)
        page.product_table.item(0, 1).setCheckState(
            page.product_table.item(0, 1).checkState()
        )
        with (
            patch(
                "yixin.ui.task_create_page.QMessageBox.question",
                return_value=QMessageBox.StandardButton.Yes,
            ),
            patch("yixin.ui.task_create_page.QMessageBox.information"),
        ):
            page._create_selected()
        self.assertEqual(len(self.repository.created_drafts), 1)
        draft = self.repository.created_drafts[0]
        self.assertEqual(draft.product_code, "DV262q10001p")
        self.assertEqual(draft.project_code, "")
        self.assertEqual(draft.pairs, ())
        self.assertEqual(
            len([a for a in draft.assets if a.role == "model"]),
            2,
        )
        page.deleteLater()


    def test_operations_main_window_has_new_task_navigation(self) -> None:
        paths = AppPaths(self.root / "data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        file_store = FileStore(paths)
        actor = AuthUser(3, "operator", "运营小林", ROLE_OPERATIONS)
        client = NanoBananaClient(lambda: None)
        window = MainWindow(
            paths=paths,
            database=database,
            file_store=file_store,
            library_service=LibraryService(database, file_store, paths),
            secret_store=SecretStore(paths.api_key_file),
            worker=TaskWorker(database, client, file_store),
            client=client,
            repository=self.repository,
            resolver=self.resolver,
            actor=actor,
        )
        labels = [
            window.nav_list.item(index).text()
            for index in range(window.nav_list.count())
        ]
        self.assertFalse(
            any(
                "任务候选图保留" in label.text()
                for label in window.findChildren(QLabel)
            )
        )
        self.assertEqual(
            labels,
            ["任务提交", "提交记录"],
        )
        with patch.object(window.new_task_page, "refresh") as refresh:
            window.show()
            self.app.processEvents()
            QTest.qWait(20)
            refresh.assert_called_once_with()
        window.close()
        window.deleteLater()

    def test_empty_menu_permissions_stay_empty(self) -> None:
        paths = AppPaths(self.root / "empty-menu-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        file_store = FileStore(paths)
        client = NanoBananaClient(lambda: None)
        actor = AuthUser(
            3,
            "operator",
            "运营小林",
            ROLE_OPERATIONS,
            menu_permissions=(),
        )
        window = MainWindow(
            paths=paths,
            database=database,
            file_store=file_store,
            library_service=LibraryService(database, file_store, paths),
            secret_store=SecretStore(paths.api_key_file),
            worker=TaskWorker(database, client, file_store),
            client=client,
            repository=self.repository,
            resolver=self.resolver,
            actor=actor,
            lazy_pages=True,
        )
        labels = [
            window.nav_list.item(index).text()
            for index in range(window.nav_list.count())
        ]
        self.assertEqual(labels, ["无可用菜单"])
        window.close()
        window.deleteLater()

    def test_ai_user_can_submit_tasks(self) -> None:
        page = TaskCreatePage(
            self.repository,
            self.resolver,
            AuthUser(
                4,
                "ai_amy",
                "AI制作Amy",
                "ai",
            ),
            auto_load=False,
        )
        self.assertTrue(page.create_button.isEnabled())
        page.deleteLater()

    def test_main_window_creates_pages_only_when_first_visited(self) -> None:
        paths = AppPaths(self.root / "lazy-window-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        file_store = FileStore(paths)
        client = NanoBananaClient(lambda: None)
        window = MainWindow(
            paths=paths,
            database=database,
            file_store=file_store,
            library_service=LibraryService(database, file_store, paths),
            secret_store=SecretStore(paths.api_key_file),
            worker=TaskWorker(database, client, file_store),
            client=client,
            repository=self.repository,
            resolver=self.resolver,
            actor=self.actor,
            lazy_pages=True,
        )
        self.assertTrue(hasattr(window, "new_task_page"))
        self.assertFalse(hasattr(window, "create_page"))
        self.assertFalse(hasattr(window, "history_page"))
        create_index = next(
            index
            for index in range(window.nav_list.count())
            if window.nav_list.item(index).text() == "普通创作"
        )
        window.nav_list.setCurrentRow(create_index)
        self.app.processEvents()
        self.assertTrue(hasattr(window, "create_page"))
        self.assertIs(
            window.stack.currentWidget(),
            window.create_page,
        )
        self.assertFalse(hasattr(window, "history_page"))
        window.close()
        window.deleteLater()

    def test_lazy_main_window_uses_cache_until_page_is_dirty(self) -> None:
        paths = AppPaths(self.root / "lazy-cache-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        file_store = FileStore(paths)
        client = NanoBananaClient(lambda: None)
        window = MainWindow(
            paths=paths,
            database=database,
            file_store=file_store,
            library_service=LibraryService(database, file_store, paths),
            secret_store=SecretStore(paths.api_key_file),
            worker=TaskWorker(database, client, file_store),
            client=client,
            repository=self.repository,
            resolver=self.resolver,
            actor=self.actor,
            lazy_pages=True,
        )
        window.show()
        self.app.processEvents()
        QTest.qWait(20)
        initial_index = next(
            index
            for index in range(window.nav_list.count())
            if window.nav_list.item(index).text() == "任务提交"
        )
        create_index = next(
            index
            for index in range(window.nav_list.count())
            if window.nav_list.item(index).text() == "普通创作"
        )
        with patch.object(window.new_task_page, "refresh") as refresh:
            window.nav_list.setCurrentRow(create_index)
            self.app.processEvents()
            window.nav_list.setCurrentRow(initial_index)
            self.app.processEvents()
            refresh.assert_not_called()
            window._mark_pages_dirty("任务提交")
            window.nav_list.setCurrentRow(create_index)
            window.nav_list.setCurrentRow(initial_index)
            self.app.processEvents()
            refresh.assert_called_once_with()
        window.close()
        window.deleteLater()

    def test_admin_main_window_opens_reports_as_first_level_page(
        self,
    ) -> None:
        paths = AppPaths(self.root / "reports-window-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        file_store = FileStore(paths)
        client = NanoBananaClient(lambda: None)
        window = MainWindow(
            paths=paths,
            database=database,
            file_store=file_store,
            library_service=LibraryService(database, file_store, paths),
            secret_store=SecretStore(paths.api_key_file),
            worker=TaskWorker(database, client, file_store),
            client=client,
            repository=self.repository,
            resolver=self.resolver,
            actor=self.actor,
            lazy_pages=True,
        )
        labels = [
            window.nav_list.item(index).text()
            for index in range(window.nav_list.count())
        ]
        self.assertIn("经营报告", labels)
        report_index = labels.index("经营报告")
        window.nav_list.setCurrentRow(report_index)
        self.app.processEvents()
        self.assertTrue(hasattr(window, "reports_page"))
        self.assertIs(window.stack.currentWidget(), window.reports_page)
        window.close()
        window.deleteLater()

    def test_submission_page_uses_async_paged_repository_queries(
        self,
    ) -> None:
        project = make_project()
        project_queries = []
        self.repository.list_submission_projects_page = (
            lambda _actor, query, page: (
                project_queries.append((query, page))
                or PageResult([project], 125, page.page, page.page_size)
            )
        )
        page = SubmissionListPage(
            self.repository,
            self.resolver,
            self.actor,
            "records",
            auto_load=False,
            async_mode=True,
        )
        page.refresh()
        for _ in range(100):
            self.app.processEvents()
            if page.project_table.rowCount():
                break
            QTest.qWait(10)
        self.assertEqual(page.project_table.rowCount(), 1)
        self.assertEqual(project_queries[0][1].page_size, 25)
        self.assertEqual(page.project_pagination.page_size, 25)
        self.assertIn("共 125 条", page.project_pagination.summary.text())
        page.project_pagination.next_button.click()
        for _ in range(100):
            self.app.processEvents()
            if len(project_queries) >= 2:
                break
            QTest.qWait(10)
        self.assertEqual(project_queries[-1][1].page, 2)
        for combo, value in (
            (page.status_combo, "completed"),
            (page.listing_combo, "listed"),
            (page.type_combo, "buyer_show"),
            (page.range_combo, "7d"),
        ):
            combo.blockSignals(True)
            combo.setCurrentIndex(combo.findData(value))
            combo.blockSignals(False)
        page._async_filter_requested()
        for _ in range(100):
            self.app.processEvents()
            if len(project_queries) >= 3:
                break
            QTest.qWait(10)
        query = project_queries[-1][0]
        self.assertEqual(query.statuses, ("completed",))
        self.assertEqual(query.listing_status, "listed")
        self.assertEqual(query.task_type, "buyer_show")
        self.assertEqual(
            query.start_date,
            date.today() - timedelta(days=6),
        )
        page.project_pagination.page_size_combo.setCurrentIndex(
            page.project_pagination.page_size_combo.findData(75)
        )
        for _ in range(100):
            self.app.processEvents()
            if project_queries[-1][1].page_size == 75:
                break
            QTest.qWait(10)
        self.assertEqual(project_queries[-1][1].page, 1)
        self.assertEqual(project_queries[-1][1].page_size, 75)
        page.deleteLater()

    def test_submission_page_ignores_stale_async_response(self) -> None:
        import time

        project = make_project()
        calls = []

        def load_projects(_actor, query, page):
            calls.append(query.keyword)
            if query.keyword == "旧":
                time.sleep(0.08)
                project_code = "旧任务"
            else:
                project_code = "新任务"
            return PageResult(
                [replace(project, project_code=project_code)],
                1,
                page.page,
                page.page_size,
            )

        self.repository.list_submission_projects_page = load_projects
        page = SubmissionListPage(
            self.repository,
            self.resolver,
            self.actor,
            "records",
            auto_load=False,
            async_mode=True,
        )
        page.search_edit.setText("旧")
        page._request_project_page()
        page.search_edit.setText("新")
        page._request_project_page()
        for _ in range(100):
            self.app.processEvents()
            if page.project_table.rowCount() == 1:
                break
            QTest.qWait(10)
        QTest.qWait(120)
        self.app.processEvents()
        self.assertEqual(
            page.project_table.item(0, 0).text(),
            "新任务",
        )
        self.assertEqual(set(calls), {"旧", "新"})
        page.deleteLater()

    def test_ai_main_window_uses_flat_navigation(self) -> None:
        paths = AppPaths(self.root / "ai-window-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        file_store = FileStore(paths)
        actor = AuthUser(
            4,
            "ai_amy",
            "AI制作Amy",
            "ai",
            menu_permissions=(
                "new_task",
                "assign_tasks",
                "ai_generate",
                "create",
                "batch",
                "history",
                "library",
            ),
        )
        client = NanoBananaClient(lambda: None)
        window = MainWindow(
            paths=paths,
            database=database,
            file_store=file_store,
            library_service=LibraryService(database, file_store, paths),
            secret_store=SecretStore(paths.api_key_file),
            worker=TaskWorker(database, client, file_store),
            client=client,
            repository=self.repository,
            resolver=self.resolver,
            actor=actor,
        )
        labels = [
            window.nav_list.item(index).text()
            for index in range(window.nav_list.count())
        ]
        self.assertEqual(
            labels,
            [
                "任务提交",
                "待分配",
                "AI生图",
                "普通创作",
                "批量换装",
                "历史记录",
                "作品库",
            ],
        )
        for button in window.nav_list._buttons:
            self.assertFalse(button.property("submenu"))
        window.close()
        window.deleteLater()

    def test_project_retry_requires_ai_generation_menu(self) -> None:
        paths = AppPaths(self.root / "retry-permission-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        file_store = FileStore(paths)
        actor = AuthUser(
            4,
            "ai_amy",
            "AI制作Amy",
            "ai",
            menu_permissions=(
                "new_task",
                "history",
            ),
        )
        client = NanoBananaClient(lambda: None)
        window = MainWindow(
            paths=paths,
            database=database,
            file_store=file_store,
            library_service=LibraryService(database, file_store, paths),
            secret_store=SecretStore(paths.api_key_file),
            worker=TaskWorker(database, client, file_store),
            client=client,
            repository=self.repository,
            resolver=self.resolver,
            actor=actor,
        )
        with patch(
            "yixin.ui.main_window.QMessageBox.warning"
        ) as warning:
            window._open_project_retry(11, 41)
        warning.assert_called_once()
        self.assertNotEqual(
            window.stack.currentWidget(),
            window.ai_generation_page,
        )
        window.close()
        window.deleteLater()















    def test_unified_history_merges_project_and_ordinary_records(self) -> None:
        write_task_images(self.root)
        task = make_task("approved")
        product_root = self.root / task.project_relative_root
        result_path = product_root / "AI成品" / "result.png"
        result_path.parent.mkdir(parents=True)
        Image.new("RGB", (30, 40), "orange").save(result_path)
        thumbnail_path = product_root / "AI成品" / "thumb_result.png"
        Image.new("RGB", (10, 10), "orange").save(thumbnail_path)
        result = GenerationResult(
            id=30,
            attempt_id=40,
            result_index=0,
            relative_path=result_path.relative_to(product_root).as_posix(),
            thumbnail_relative_path=thumbnail_path.relative_to(
                product_root
            ).as_posix(),
            content_hash="b" * 64,
            mime="image/png",
            width=30,
            height=40,
            is_final=True,
        )
        self.repository.tasks_by_id[task.id] = task
        self.repository.attempt_results[40] = [result]
        self.repository.project_attempt_history = [
            {
                "id": 40,
                "task_id": task.id,
                "attempt_no": 1,
                "project_code": task.project_code,
                "task_code": task.task_code,
                "product_code": task.product_code,
                "project_name": task.project_name,
                "access_project_name": "春季项目",
                "operator_name": "AI制作Amy",
                "model": "gemini-3.1-flash-image",
                "provider_name": "A6API",
                "requested_provider_code": "a6api",
                "requested_provider_name": "A6API",
                "status": "succeeded",
                "prompt_text": "项目历史提示词",
                "aspect_ratio": "3:4",
                "resolution": "2K",
                "n": 1,
                "created_at": datetime.now(),
                "result_count": 1,
            }
        ]
        self.repository.list_attempts = lambda _task_id: [
            GenerationAttempt(
                id=40,
                task_id=task.id,
                attempt_no=1,
                operator_id=4,
                model="gemini-3.1-flash-image",
                prompt_text="项目历史提示词",
                aspect_ratio="3:4",
                resolution="2K",
                n=1,
                status=ATTEMPT_SUCCEEDED,
                source_revision=1,
                unit_price=Decimal("1.00"),
                generated_image_count=1,
                provider_code="a6api",
                provider_name="A6API",
                requested_provider_code="a6api",
                requested_provider_name="A6API",
                created_at=datetime.now(),
            )
        ]
        paths = AppPaths(self.root / "unified-history-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        store = FileStore(paths)
        database.create_task(
            ImageRequest(
                model="gemini-3.1-flash-image",
                prompt="普通创作历史",
                n=1,
                aspect_ratio="3:4",
                resolution="2K",
                mode="text",
            )
        )
        claimed = database.claim_next_queued()
        database.transition_task(int(claimed["id"]), TASK_SUCCESS)
        library = LibraryService(database, store, paths)
        client = NanoBananaClient(lambda: "test-key")
        page = UnifiedHistoryPage(
            database,
            library,
            TaskWorker(database, client, store),
            self.repository,
            self.resolver,
            self.actor,
        )
        self.assertFalse(hasattr(page, "tabs"))
        self.assertEqual(page.table.rowCount(), 2)
        self.assertEqual(
            {
                page.table.item(row, 0).text()
                for row in range(page.table.rowCount())
            },
            {"项目", "普通"},
        )
        page.type_filter.setCurrentIndex(
            page.type_filter.findData("ordinary")
        )
        self.assertEqual(page.table.rowCount(), 1)
        self.assertEqual(page.table.item(0, 0).text(), "普通")
        page.type_filter.setCurrentIndex(0)
        page.status_filter.setCurrentIndex(
            page.status_filter.findData(ATTEMPT_SUCCEEDED)
        )
        self.assertEqual(page.table.rowCount(), 2)
        page.status_filter.setCurrentIndex(0)
        page.project_filter.setCurrentIndex(
            page.project_filter.findData("春季项目")
        )
        self.assertEqual(page.table.rowCount(), 2)
        self.assertIn(
            "项目",
            {
                page.table.item(row, 0).text()
                for row in range(page.table.rowCount())
            },
        )
        page.table.selectRow(
            next(
                row
                for row in range(page.table.rowCount())
                if page.table.item(row, 0).text() == "项目"
            )
        )
        self.assertEqual(
            page.dual_preview.result_pane.list_widget.count(),
            1,
        )
        self.assertEqual(
            page.dual_preview.reference_pane.list_widget.count(),
            3,
        )
        self.assertEqual(
            page.dual_preview.result_pane.list_widget.currentRow(),
            0,
        )
        self.assertEqual(
            page.dual_preview.reference_pane.list_widget.currentRow(),
            2,
        )
        self.assertEqual(
            page.dual_preview.reference_pane.list_widget.item(2).text(),
            "模特",
        )
        self.assertEqual(
            page.preview.current_path,
            result_path.resolve(),
        )
        reference_strip = page.dual_preview.reference_pane.list_widget
        reference_strip.itemClicked.emit(reference_strip.item(2))
        self.app.processEvents()
        result_strip = page.dual_preview.result_pane.list_widget
        result_strip.itemClicked.emit(result_strip.item(0))
        self.app.processEvents()
        emitted: list[tuple[int, int]] = []
        page.project_retry_requested.connect(
            lambda task_id, attempt_id: emitted.append(
                (task_id, attempt_id)
            )
        )
        page._retry_current()
        self.assertEqual(emitted, [(task.id, 40)])
        with patch(
            "yixin.ui.unified_history_page.show_saved_path"
        ):
            page._save_library()
        self.assertEqual(len(database.list_works()), 1)
        result_pane = page.dual_preview.result_pane
        reference_pane = page.dual_preview.reference_pane
        self.assertIsInstance(
            result_pane.preview,
            ImageZoomView,
        )
        self.assertFalse(hasattr(result_pane, "_zoom_dialog"))
        reference_strip.setCurrentRow(0)
        reference_strip.setCurrentRow(1)
        self.app.processEvents()
        self.assertEqual(
            reference_pane.preview.current_path,
            reference_pane.items[1][1],
        )
        manual_record = page._project_record(
            {
                "id": 99,
                "task_id": task.id,
                "status": "succeeded",
                "created_at": datetime.now(),
                "project_code": task.project_code,
                "task_code": task.task_code,
                "product_code": task.product_code,
                "project_name": task.project_name,
                "access_project_name": "春季项目",
                "operator_name": "AI制作Amy",
                "model": "gemini-3.1-flash-image",
                "provider_name": "A6API",
                "prompt_text": "PS",
                "result_count": 1,
                "manual_result_count": 1,
            }
        )
        self.assertEqual(manual_record.status, "manual_ps")
        self.assertEqual(manual_record.status_label, "PS成品")
        page.deleteLater()

    def test_unified_history_cancels_only_queued_project_attempt(self) -> None:
        task = make_task("claimed")
        self.repository.tasks_by_id[task.id] = task
        self.repository.project_attempt_history = [
            {
                "id": 50,
                "task_id": task.id,
                "attempt_no": 1,
                "project_code": task.project_code,
                "task_code": task.task_code,
                "product_code": task.product_code,
                "access_project_name": "春季项目",
                "operator_name": "AI制作Amy",
                "model": "gemini-3.1-flash-image",
                "status": ATTEMPT_QUEUED,
                "prompt_text": "排队任务",
                "created_at": datetime.now(),
                "result_count": 0,
            }
        ]
        cancelled: list[int] = []
        self.repository.cancel_queued_generation_attempt = (
            lambda attempt_id, _actor: cancelled.append(attempt_id)
        )
        paths = AppPaths(self.root / "history-cancel-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        store = FileStore(paths)
        client = NanoBananaClient(lambda: "test-key")
        page = UnifiedHistoryPage(
            database,
            LibraryService(database, store, paths),
            TaskWorker(database, client, store),
            self.repository,
            self.resolver,
            self.actor,
        )
        emitted: list[int] = []
        page.project_attempt_cancelled.connect(emitted.append)
        self.assertTrue(page.cancel_button.isEnabled())
        page._cancel_current()
        self.assertEqual(cancelled, [50])
        self.assertEqual(emitted, [50])
        page.deleteLater()

    def test_unified_history_async_page_and_detail_loading(self) -> None:
        write_task_images(self.root)
        task = make_task("approved")
        product_root = self.root / task.project_relative_root
        result_path = product_root / "AI成品" / "async-result.png"
        result_path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (40, 50), "orange").save(result_path)
        result = GenerationResult(
            id=70,
            attempt_id=80,
            result_index=0,
            relative_path=result_path.relative_to(product_root).as_posix(),
            thumbnail_relative_path=result_path.relative_to(
                product_root
            ).as_posix(),
            content_hash="d" * 64,
            mime="image/png",
            width=40,
            height=50,
            is_final=True,
        )
        row = {
            "id": 80,
            "task_id": task.id,
            "assignee_id": task.assignee_id,
            "attempt_no": 1,
            "project_code": task.project_code,
            "task_code": task.task_code,
            "product_code": task.product_code,
            "project_name": task.project_name,
            "access_project_name": "春季项目",
            "operator_name": "AI制作Amy",
            "model": task.model,
            "provider_name": "A6API",
            "status": ATTEMPT_SUCCEEDED,
            "prompt_text": "异步历史详情",
            "aspect_ratio": "3:4",
            "resolution": "2K",
            "n": 1,
            "created_at": datetime.now(),
            "result_count": 1,
        }
        self.repository.tasks_by_id[task.id] = task
        self.repository.attempt_results[80] = [result]
        project_pages = []
        local_pages = []
        self.repository.list_project_attempt_history_page = (
            lambda _actor, _query, page: (
                project_pages.append(page)
                or PageResult(
                    [row],
                    1,
                    page.page,
                    page.page_size,
                )
            )
        )
        self.repository.list_access_project_names = (
            lambda _actor: ["春季项目"]
        )
        paths = AppPaths(self.root / "async-history-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        database.list_tasks_page = (
            lambda _query, page: (
                local_pages.append(page)
                or PageResult(
                    [],
                    0,
                    page.page,
                    page.page_size,
                )
            )
        )
        store = FileStore(paths)
        client = NanoBananaClient(lambda: "test-key")
        page = UnifiedHistoryPage(
            database,
            LibraryService(database, store, paths),
            TaskWorker(database, client, store),
            self.repository,
            self.resolver,
            self.actor,
            auto_load=False,
            async_mode=True,
        )
        page.refresh()
        loaded = False
        for _ in range(150):
            self.app.processEvents()
            loaded = (
                page.table.rowCount() == 1
                and page.dual_preview.result_pane.list_widget.count() == 1
            )
            if loaded:
                break
            QTest.qWait(10)
        self.assertTrue(loaded)
        self.assertIn("共 1 条", page.pagination.summary.text())
        self.assertEqual(
            page.project_filter.findData("春季项目") >= 0,
            True,
        )
        self.assertEqual(project_pages[-1].page_size, 25)
        page.pagination.page_size_combo.setCurrentIndex(
            page.pagination.page_size_combo.findData(50)
        )
        for _ in range(100):
            self.app.processEvents()
            if (
                project_pages[-1].page_size == 50
                and local_pages
                and local_pages[-1].page_size == 50
            ):
                break
            QTest.qWait(10)
        self.assertEqual(project_pages[-1].page, 1)
        self.assertEqual(project_pages[-1].page_size, 50)
        self.assertEqual(local_pages[-1].page_size, 50)
        page._sort_requested(8)
        for _ in range(100):
            self.app.processEvents()
            if project_pages[-1].sort_field == "finished_at":
                break
            QTest.qWait(10)
        self.assertEqual(project_pages[-1].sort_field, "finished_at")
        self.assertEqual(project_pages[-1].page_size, 50)
        page.deleteLater()

    def test_unified_history_shows_finished_time_column(self) -> None:
        paths = AppPaths(self.root / "history-finished-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        store = FileStore(paths)
        client = NanoBananaClient(lambda: "test-key")
        page = UnifiedHistoryPage(
            database,
            LibraryService(database, store, paths),
            TaskWorker(database, client, store),
            self.repository,
            self.resolver,
            self.actor,
            auto_load=False,
        )
        headers = [
            page.table.horizontalHeaderItem(index).text()
            for index in range(page.table.columnCount())
        ]
        self.assertEqual(page.table.columnCount(), 10)
        self.assertEqual(
            headers[7:],
            ["创建时间", "完成时间", "结果数"],
        )
        finished = datetime(2026, 12, 2, 3, 30)
        project = page._project_record(
            {
                "id": 90,
                "task_id": 12,
                "status": ATTEMPT_SUCCEEDED,
                "created_at": finished - timedelta(minutes=5),
                "finished_at": finished,
                "project_code": "TT-001",
                "task_code": "TT-001-01",
                "product_code": "DG253q191022p",
                "access_project_name": "TT",
                "operator_name": "AI Amy",
                "operator_id": 4,
                "model": "gemini-3-pro-image",
                "provider_name": "88API",
                "prompt_text": "提示词",
                "result_count": 1,
            }
        )
        ordinary = page._ordinary_record(
            {
                "id": 7,
                "status": "failed",
                "mode": "dress_up",
                "model": "gemini-3-pro-image",
                "created_at": finished.isoformat(),
                "finished_at": None,
                "prompt": "普通创作",
                "result_count": 0,
            }
        )
        self.assertEqual(
            project.finished_at,
            utc_naive_to_local(finished),
        )
        page.table.blockSignals(True)
        page._render_history_page([project, ordinary], 2)
        page.table.blockSignals(False)
        self.assertEqual(
            page.table.item(0, 8).text(),
            utc_naive_to_local(finished).strftime("%Y-%m-%d %H:%M"),
        )
        self.assertEqual(page.table.item(1, 8).text(), "—")
        self.assertEqual(page.table.item(0, 9).text(), "1")
        page.deleteLater()

    def test_unified_history_filters_by_operator_and_hides_for_ai(
        self,
    ) -> None:
        now = datetime.now()
        common = {
            "project_code": "春季项目-123-001",
            "task_code": "春季项目-123-001-001",
            "product_code": "DV263q25445p",
            "project_name": "DV263q25445p",
            "access_project_name": "春季项目",
            "model": "gemini-3.1-flash-image",
            "provider_name": "A6API",
            "status": ATTEMPT_SUCCEEDED,
            "prompt_text": "历史提示词",
            "aspect_ratio": "3:4",
            "resolution": "2K",
            "n": 1,
            "created_at": now,
            "result_count": 1,
        }
        rows = [
            {
                **common,
                "id": 40,
                "task_id": 11,
                "attempt_no": 1,
                "operator_id": 4,
                "operator_name": "AI制作Amy",
            },
            {
                **common,
                "id": 41,
                "task_id": 12,
                "attempt_no": 1,
                "operator_id": 5,
                "operator_name": "AI制作Bob",
            },
        ]
        self.repository.project_attempt_history = rows

        paths = AppPaths(self.root / "operator-filter-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        store = FileStore(paths)
        database.create_task(
            ImageRequest(
                model="gemini-3.1-flash-image",
                prompt="普通创作不应出现在个人筛选里",
                n=1,
                aspect_ratio="3:4",
                resolution="2K",
                mode="text",
            )
        )
        claimed = database.claim_next_queued()
        database.transition_task(int(claimed["id"]), TASK_SUCCESS)
        page = UnifiedHistoryPage(
            database,
            LibraryService(database, store, paths),
            TaskWorker(
                database,
                NanoBananaClient(lambda: "test-key"),
                store,
            ),
            self.repository,
            self.resolver,
            self.actor,
        )
        self.assertFalse(page.operator_filter.isHidden())
        self.assertEqual(page.operator_filter.count(), 3)
        self.assertEqual(page.table.rowCount(), 3)

        calls: list[int] = []
        original = self.repository.list_project_attempt_history
        self.repository.list_project_attempt_history = (
            lambda *args, **kwargs: (
                calls.append(1) or original(*args, **kwargs)
            )
        )
        amy_index = page.operator_filter.findData(4)
        page.operator_filter.setCurrentIndex(amy_index)
        self.assertEqual(page.table.rowCount(), 1)
        self.assertEqual(page.table.item(0, 0).text(), "项目")
        self.assertEqual(page.table.item(0, 4).text(), "AI制作Amy")

        page.operator_filter.setCurrentIndex(0)
        self.assertEqual(page.table.rowCount(), 3)
        self.assertEqual(calls, [])
        page.deleteLater()

        ai_actor = AuthUser(9, "ai01", "AI小周", ROLE_AI)
        ai_page = UnifiedHistoryPage(
            database,
            LibraryService(database, store, paths),
            TaskWorker(
                database,
                NanoBananaClient(lambda: "test-key"),
                store,
            ),
            self.repository,
            self.resolver,
            ai_actor,
        )
        self.assertTrue(ai_page.operator_filter.isHidden())
        self.assertEqual(ai_page.operator_filter.count(), 1)
        ai_page.deleteLater()

    def test_unified_history_async_operator_filter(self) -> None:
        now = datetime.now()
        rows = [
            {
                "id": 40,
                "task_id": 11,
                "attempt_no": 1,
                "project_code": "春季项目-123-001",
                "task_code": "春季项目-123-001-001",
                "product_code": "DV263q25445p",
                "project_name": "DV263q25445p",
                "access_project_name": "春季项目",
                "operator_id": 4,
                "operator_name": "AI制作Amy",
                "model": "gemini-3.1-flash-image",
                "provider_name": "A6API",
                "status": ATTEMPT_SUCCEEDED,
                "prompt_text": "历史提示词",
                "aspect_ratio": "3:4",
                "resolution": "2K",
                "n": 1,
                "created_at": now,
                "result_count": 1,
            },
            {
                "id": 41,
                "task_id": 12,
                "attempt_no": 1,
                "project_code": "春季项目-123-002",
                "task_code": "春季项目-123-002-001",
                "product_code": "DV271a10233p",
                "project_name": "DV271a10233p",
                "access_project_name": "春季项目",
                "operator_id": 5,
                "operator_name": "AI制作Bob",
                "model": "gemini-3.1-flash-image",
                "provider_name": "A6API",
                "status": ATTEMPT_SUCCEEDED,
                "prompt_text": "历史提示词",
                "aspect_ratio": "3:4",
                "resolution": "2K",
                "n": 1,
                "created_at": now,
                "result_count": 1,
            },
        ]
        self.repository.project_attempt_operators = [
            {"operator_id": 4, "operator_name": "AI制作Amy"},
            {"operator_id": 5, "operator_name": "AI制作Bob"},
        ]
        captured: dict[str, int | None] = {}
        local_calls: list[int] = []

        def page_query(_actor, query, page):
            captured["operator_id"] = query.operator_id
            items = [
                row
                for row in rows
                if query.operator_id is None
                or row["operator_id"] == query.operator_id
            ]
            return PageResult(
                items,
                len(items),
                page.page,
                page.page_size,
            )

        self.repository.list_project_attempt_history_page = page_query
        self.repository.list_access_project_names = (
            lambda _actor: ["春季项目"]
        )
        paths = AppPaths(self.root / "async-operator-filter-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()

        def local_page(_query, page):
            local_calls.append(1)
            return PageResult([], 0, page.page, page.page_size)

        database.list_tasks_page = local_page
        store = FileStore(paths)
        page = UnifiedHistoryPage(
            database,
            LibraryService(database, store, paths),
            TaskWorker(
                database,
                NanoBananaClient(lambda: "test-key"),
                store,
            ),
            self.repository,
            self.resolver,
            self.actor,
            auto_load=False,
            async_mode=True,
        )
        page.refresh()
        for _ in range(150):
            self.app.processEvents()
            if (
                page.table.rowCount() == 2
                and page.operator_filter.count() == 3
            ):
                break
            QTest.qWait(10)
        self.assertEqual(page.table.rowCount(), 2)
        local_before = len(local_calls)

        page.operator_filter.setCurrentIndex(
            page.operator_filter.findData(4)
        )
        for _ in range(150):
            self.app.processEvents()
            if page.table.rowCount() == 1:
                break
            QTest.qWait(10)
        self.assertEqual(captured["operator_id"], 4)
        self.assertEqual(page.table.rowCount(), 1)
        self.assertEqual(page.table.item(0, 4).text(), "AI制作Amy")
        self.assertEqual(len(local_calls), local_before)
        self.assertIn("共 1 条", page.pagination.summary.text())
        page.deleteLater()

    def test_history_confirms_pending_generation_result(self) -> None:
        write_task_images(self.root)
        task = make_task("approved")
        row = {
            "id": 82,
            "task_id": task.id,
            "assignee_id": task.assignee_id,
            "attempt_no": 1,
            "project_code": task.project_code,
            "task_code": task.task_code,
            "product_code": task.product_code,
            "project_name": task.project_name,
            "access_project_name": "春季项目",
            "operator_name": "AI制作Amy",
            "model": task.model,
            "provider_name": "A6API",
            "status": ATTEMPT_SUCCEEDED,
            "prompt_text": "待确认结果",
            "aspect_ratio": "3:4",
            "resolution": "2K",
            "n": 1,
            "created_at": datetime.now(),
            "result_count": 0,
        }
        self.repository.tasks_by_id[task.id] = task
        self.repository.attempt_results[82] = []
        self.repository.list_project_attempt_history = (
            lambda _actor, **_kwargs: [row]
        )
        self.repository.list_access_project_names = (
            lambda _actor: ["春季项目"]
        )
        paths = AppPaths(self.root / "history-pending-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        store = FileStore(paths)
        pending_dir = paths.temp / "pending_results" / "82"
        pending_dir.mkdir(parents=True)
        pending_image = pending_dir / "00_abcdef123456.png"
        Image.new("RGB", (30, 40), "red").save(pending_image)
        save_pending_manifest(
            paths.temp,
            attempt_id=82,
            task_id=task.id,
            project_relative_root=task.project_relative_root,
            task_code=task.task_code,
            attempt_no=1,
            items=[
                {
                    "result_index": 0,
                    "filename": pending_image.name,
                    "content_hash": "f" * 64,
                    "mime": "image/png",
                    "width": 30,
                    "height": 40,
                }
            ],
        )
        page = UnifiedHistoryPage(
            database,
            LibraryService(database, store, paths),
            TaskWorker(database, NanoBananaClient(lambda: "test-key"), store),
            self.repository,
            self.resolver,
            self.actor,
        )
        page.table.selectRow(0)
        self.app.processEvents()
        pending_assets = [
            asset
            for asset in page.current_assets
            if getattr(asset, "label", "") == "待确认"
        ]
        self.assertEqual(len(pending_assets), 1)
        self.assertTrue(page.confirm_button.isEnabled())
        with patch(
            "yixin.ui.unified_history_page.QMessageBox.information"
        ):
            page._confirm_selected_result()
        self.assertEqual(len(self.repository.confirmed_results), 1)
        attempt_id, kwargs = self.repository.confirmed_results[0]
        self.assertEqual(attempt_id, 82)
        self.assertEqual(kwargs["result_index"], 0)
        saved = self.resolver.resolve_project_path(
            task.project_relative_root,
            kwargs["relative_path"],
        )
        self.assertTrue(saved.is_file())
        self.assertFalse(pending_image.exists())
        page.deleteLater()

    def test_history_confirm_saves_ordinary_result_to_folder(self) -> None:
        from yixin.settings import LOCAL_SAVE_FIXED
        from yixin.ui.widgets import TaskImageAsset

        paths = AppPaths(self.root / "history-save-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        store = FileStore(paths)
        database.create_tasks(
            [
                ImageRequest(
                    model="gemini-3.1-flash-image",
                    prompt="批量换装结果",
                    n=1,
                    aspect_ratio="3:4",
                    resolution="2K",
                    mode="text",
                )
            ]
        )
        claimed = database.claim_next_queued()
        task_id = int(claimed["id"])
        image = store.store_generated(
            task_id,
            png_bytes((10, 60, 90), (20, 20)),
            0,
        )
        thumbnail = store.create_thumbnail(image.path)
        result_id = database.add_task_result(
            task_id,
            0,
            image,
            thumbnail_path=thumbnail,
            remote_url=None,
        )
        database.transition_task(task_id, TASK_SUCCESS)
        page = UnifiedHistoryPage(
            database,
            LibraryService(database, store, paths),
            TaskWorker(
                database,
                NanoBananaClient(lambda: "test-key"),
                store,
            ),
            self.repository,
            self.resolver,
            self.actor,
            auto_load=False,
        )
        task = database.get_task(task_id)
        page.current_record = page._ordinary_record(task)
        page.current_selected_asset = TaskImageAsset(
            role="result",
            position=0,
            label="结果 1",
            path=image.path,
            thumbnail_path=thumbnail,
            payload={"id": result_id, "path": image.path},
        )
        page._update_confirm_state()
        self.assertTrue(page.confirm_button.isEnabled())
        target = self.root / "saved-results"
        target.mkdir()
        page.app_settings.set_local_save_mode(LOCAL_SAVE_FIXED)
        page.app_settings.set_fixed_folder(target)
        with patch(
            "yixin.ui.unified_history_page.show_saved_toast"
        ) as toast:
            page._confirm_selected_result()
        self.assertTrue(toast.called)
        self.assertEqual(len(list(target.iterdir())), 1)
        page.deleteLater()

    def test_ai_generation_inherits_settings_within_project(self) -> None:
        write_task_images(self.root)
        task = make_task("claimed")
        first = make_project("in_progress")
        second = replace(
            make_project("in_progress"),
            id=2,
            project_code="春季项目-456-001",
        )
        self.repository.project_assets_by_id[first.id] = (
            self._project_assets_for(task)
        )
        self.repository.project_assets_by_id[second.id] = (
            self._project_assets_for(task)
        )
        self.repository.generation_projects = [first]
        self.repository.list_queued_attempts = lambda _actor_id: []
        key_store = type(
            "KeyStore",
            (),
            {"load": staticmethod(lambda: "sk-test-123456")},
        )()
        paths = AppPaths(self.root / "ai-inherit-data")
        paths.ensure()
        database = Database(paths.database)
        database.initialize()
        file_store = FileStore(paths)
        client = NanoBananaClient(lambda: "sk-test-123456")
        worker = TaskWorker(database, client, file_store)
        page = AIGenerationPage(
            self.repository,
            self.resolver,
            AuthUser(4, "ai_amy", "AI Amy", "ai"),
            client,
            key_store,
            database,
            file_store,
            LibraryService(database, file_store, paths),
            worker,
            key_store,
            auto_load=False,
        )
        page.refresh()
        page.task_selector.setCurrentIndex(1)
        page.prompt_edit.setPlainText("沿用设置")
        page.aspect_combo.setCurrentIndex(
            page.aspect_combo.findData("16:9")
        )
        page._render_generation_projects([first, second])
        page.task_selector.setCurrentIndex(2)
        base_prompt = next(
            prompt
            for name, prompt in BUILTIN_PROMPT_TEMPLATES
            if "基础服装替换" in name
        )
        self.assertEqual(page.prompt_edit.toPlainText(), base_prompt)
        self.assertEqual(page.aspect_combo.currentData(), "3:4")
        page.task_selector.setCurrentIndex(1)
        self.assertEqual(page.prompt_edit.toPlainText(), "沿用设置")
        self.assertEqual(page.aspect_combo.currentData(), "16:9")
        page.deleteLater()

    def test_generation_worker_pending_dir_is_not_doubled(self) -> None:
        from yixin.collaboration.worker import ProjectGenerationWorker

        worker = ProjectGenerationWorker(
            repository=None,
            client=None,
            resolver=self.resolver,
            task=make_task("claimed"),
            actor=self.actor,
            prompt="提示词",
            model=DEFAULT_MODEL,
            aspect_ratio="3:4",
            resolution="2K",
            n=1,
            pending_root=self.root / "temp",
        )
        self.assertEqual(
            worker._pending_attempt_dir(7),
            self.root / "temp" / "pending_results" / "7",
        )

    def test_image_zoom_view_supports_pan_and_zoom(self) -> None:
        first_path = self.root / "compare-left.png"
        second_path = self.root / "compare-right.png"
        Image.new("RGB", (320, 240), "purple").save(first_path)
        Image.new("RGB", (280, 320), "orange").save(second_path)
        view = ImageZoomView()
        view.set_image(first_path, "单图")
        self.assertEqual(
            view.view.dragMode(),
            QGraphicsView.DragMode.ScrollHandDrag,
        )
        self.assertEqual(view.current_path, first_path)
        self.assertFalse(hasattr(view, "swap_button"))
        self.assertFalse(hasattr(view, "exit_compare_button"))
        view.set_zoom(0.01)
        self.assertEqual(view._scale, 0.1)
        view.set_zoom(8)
        self.assertEqual(view._scale, 4.0)
        view.fit_to_window()
        self.assertGreater(view._scale, 0)
        view.set_image(second_path, "替换图")
        self.assertEqual(view.current_path, second_path)
        view.deleteLater()

    def test_image_preview_always_replaces_original_image(self) -> None:
        paths = []
        for index, color in enumerate(("red", "green", "blue"), start=1):
            path = self.root / f"pair-{index}.png"
            Image.new("RGB", (80, 100), color).save(path)
            paths.append(path)
        pane = ImagePreviewPane("result", "结果图")
        pane.set_images(
            [
                (path, f"结果 {index}", index)
                for index, path in enumerate(paths, start=1)
            ],
            default_row=0,
        )
        self.assertEqual(pane.preview.current_path, paths[0])
        pane.list_widget.itemClicked.emit(pane.list_widget.item(1))
        self.assertEqual(pane.preview.current_path, paths[1])
        pane.list_widget.itemClicked.emit(pane.list_widget.item(2))
        self.assertEqual(pane.preview.current_path, paths[2])
        pane.deleteLater()

    def test_dual_preview_shared_toolbar_controls_active_side(self) -> None:
        root = self.root / "dual-toolbar"
        root.mkdir()
        results = []
        references = []
        for index, color in enumerate(("red", "orange"), start=1):
            path = root / f"result-{index}.png"
            Image.new("RGB", (100, 140), color).save(path)
            results.append((path, f"结果 {index}", index))
        for index, color in enumerate(("blue", "green"), start=1):
            path = root / f"reference-{index}.png"
            Image.new("RGB", (100, 140), color).save(path)
            references.append(
                (path, "模特" if index == 2 else f"参考 {index}", index)
            )
        widget = DualImagePreview()
        widget.set_assets(
            results,
            references,
            default_reference_row=1,
        )
        QTest.qWait(30)
        self.app.processEvents()
        self.assertEqual(widget.active_role, "result")
        self.assertEqual(
            widget.result_pane.preview.current_path,
            results[0][0],
        )
        self.assertEqual(
            widget.reference_pane.preview.current_path,
            references[1][0],
        )

        widget.result_pane.preview.set_zoom(2.0)
        result_scale = widget.result_pane.preview.scale
        self.assertGreater(result_scale, 1.0)
        widget.reference_pane.list_widget.itemClicked.emit(
            widget.reference_pane.list_widget.item(0)
        )
        QTest.qWait(30)
        self.app.processEvents()
        self.assertEqual(widget.active_role, "reference")
        self.assertEqual(widget.active_label.text(), "当前：参考图")
        reference_before = widget.reference_pane.preview.scale
        widget.zoom_in_button.click()
        self.app.processEvents()
        self.assertGreater(
            widget.reference_pane.preview.scale,
            reference_before,
        )
        self.assertEqual(
            widget.result_pane.preview.scale,
            result_scale,
        )

        reference_path = widget.reference_pane.preview.current_path
        widget.result_pane.list_widget.itemClicked.emit(
            widget.result_pane.list_widget.item(1)
        )
        self.assertEqual(widget.active_role, "result")
        self.assertEqual(
            widget.result_pane.preview.current_path,
            results[1][0],
        )
        self.assertEqual(
            widget.reference_pane.preview.current_path,
            reference_path,
        )

        empty = DualImagePreview()
        empty.set_assets(results, [])
        empty.set_active_role("reference")
        self.assertEqual(empty.active_role, "result")
        widget.deleteLater()
        empty.deleteLater()


if __name__ == "__main__":
    unittest.main()
