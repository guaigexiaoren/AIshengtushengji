import tempfile
import unittest
from dataclasses import replace
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook

from yixin.collaboration.reports import (
    REPORT_DATE_CREATED,
    REPORT_DATE_PROJECT_COMPLETED,
    REPORT_DATE_TASK_COMPLETED,
    ReportTaskRow,
    aggregate_daily_projects,
    aggregate_report,
    export_report_excel,
)
from yixin.collaboration.types import (
    PROJECT_CANCELLED,
    PROJECT_COMPLETED,
    PROJECT_SKIPPED,
    TASK_APPROVED,
    TASK_AWAITING_ACCEPTANCE,
    TASK_CANCELLED,
    TASK_SKIPPED,
)


class CollaborationReportTests(unittest.TestCase):
    def test_production_time_falls_back_to_approval_time(self) -> None:
        start = datetime(2026, 1, 1, 9, 0, 0)
        row = ReportTaskRow(
            project_id=1,
            project_code="P001",
            project_scope="internal",
            project_name="春季",
            product_code="G001",
            project_status="completed",
            priority="normal",
            task_id=1,
            task_code="P001-0001",
            task_status=TASK_APPROVED,
            assignee_id=8,
            owner_name="运营A",
            assignee_name="制作A",
            model="model-a",
            garment_name="G001",
            model_name="M001",
            final_quantity=1,
            generated_image_count=1,
            attempt_count=1,
            successful_attempt_count=1,
            failed_attempt_count=0,
            generation_cost=Decimal("1.00"),
            project_created_at=start,
            claimed_at=start + timedelta(hours=1),
            work_started_at=start + timedelta(hours=1),
            submitted_at=None,
            approved_at=start + timedelta(hours=3),
        )
        report = aggregate_report([row])
        self.assertEqual(
            report.summary.average_production_seconds,
            2 * 60 * 60,
        )

    def test_summary_and_excel_export(self) -> None:
        start = datetime(2026, 1, 1, 9, 0, 0)
        rows = [
            ReportTaskRow(
                project_id=1,
                project_code="P001",
                project_scope="internal",
                project_name="春季",
                product_code="G001",
                project_status="completed",
                priority="high",
                task_id=1,
                task_code="P001-0001",
                task_status=TASK_APPROVED,
                assignee_id=8,
                owner_name="运营A",
                assignee_name="制作A",
                model="model-a",
                garment_name="G001",
                model_name="M001",
                final_quantity=2,
                generated_image_count=6,
                attempt_count=2,
                successful_attempt_count=1,
                failed_attempt_count=1,
                generation_cost=Decimal("6.00"),
                project_created_at=start,
                claimed_at=start + timedelta(hours=1),
                work_started_at=start + timedelta(hours=1),
                submitted_at=start + timedelta(hours=3),
                approved_at=start + timedelta(hours=4),
            ),
            ReportTaskRow(
                project_id=1,
                project_code="P001",
                project_scope="internal",
                project_name="春季",
                product_code="G002",
                project_status="awaiting_acceptance",
                priority="high",
                task_id=2,
                task_code="P001-0002",
                task_status=TASK_AWAITING_ACCEPTANCE,
                assignee_id=9,
                owner_name="运营A",
                assignee_name="制作B",
                model="model-a",
                garment_name="G002",
                model_name="M002",
                final_quantity=0,
                generated_image_count=3,
                attempt_count=1,
                successful_attempt_count=1,
                failed_attempt_count=0,
                generation_cost=Decimal("3.00"),
                project_created_at=start,
                claimed_at=start + timedelta(hours=2),
                work_started_at=start + timedelta(hours=2),
                submitted_at=start + timedelta(hours=5),
                approved_at=None,
            ),
        ]
        report = aggregate_report(rows)
        self.assertEqual(report.summary.project_count, 1)
        self.assertEqual(report.summary.task_count, 2)
        self.assertEqual(report.summary.approved_task_count, 1)
        self.assertEqual(report.summary.final_image_count, 2)
        self.assertEqual(report.summary.attempt_count, 3)
        self.assertEqual(report.summary.failed_attempt_count, 1)
        self.assertAlmostEqual(
            report.summary.generation_success_rate,
            2 / 3,
        )
        self.assertEqual(report.summary.total_cost, Decimal("9.00"))
        self.assertEqual(len(report.by_project), 1)
        self.assertEqual(len(report.by_user), 2)
        created_groups = aggregate_report(
            rows,
            date_basis=REPORT_DATE_CREATED,
        ).by_date
        self.assertEqual(created_groups[0].label, "2026-01-01")

        with tempfile.TemporaryDirectory() as temp:
            path = export_report_excel(report, Path(temp) / "report.xlsx")
            workbook = load_workbook(path, read_only=True)
            self.assertEqual(
                workbook.sheetnames,
                [
                    "汇总",
                    "任务明细",
                    "项目排行",
                    "每日项目明细",
                    "AI人员排行",
                    "供应商排行",
                    "每日趋势",
                ],
            )
            self.assertEqual(workbook["汇总"]["B2"].value, 1)
            workbook.close()

    def test_placeholder_exclusions_and_manual_ps(self) -> None:
        start = datetime(2026, 2, 1, 9, 0, 0)
        base = ReportTaskRow(
            project_id=1,
            project_code="P001",
            project_scope="internal",
            project_name="春季",
            product_code="G001",
            project_status=PROJECT_COMPLETED,
            priority="normal",
            task_id=1,
            task_code="P001-0001",
            task_status=TASK_APPROVED,
            assignee_id=8,
            owner_name="运营A",
            assignee_name="制作A",
            model="model-a",
            garment_name="G001",
            model_name="M001",
            final_quantity=1,
            generated_image_count=1,
            attempt_count=1,
            successful_attempt_count=1,
            failed_attempt_count=0,
            generation_cost=Decimal("1.00"),
            project_created_at=start - timedelta(hours=2),
            claimed_at=start - timedelta(hours=1),
            work_started_at=start - timedelta(hours=1),
            submitted_at=start,
            approved_at=start,
            project_completed_at=start,
        )
        rows = [
            replace(
                base,
                task_id=None,
                task_code="",
                task_status="",
                final_quantity=0,
                generated_image_count=0,
                attempt_count=0,
                successful_attempt_count=0,
                generation_cost=Decimal("0"),
                submitted_at=None,
                approved_at=None,
            ),
            replace(
                base,
                project_id=2,
                project_code="P002",
                task_id=2,
                task_code="P002-0001",
                final_quantity=3,
                generated_image_count=0,
                attempt_count=0,
                successful_attempt_count=0,
                generation_cost=Decimal("0"),
            ),
            replace(
                base,
                project_id=3,
                project_code="P003",
                task_id=3,
                task_code="P003-0001",
            ),
            replace(
                base,
                project_id=3,
                project_code="P003",
                task_id=4,
                task_code="P003-0002",
                task_status=TASK_CANCELLED,
            ),
            replace(
                base,
                project_id=4,
                project_code="P004",
                project_status=PROJECT_CANCELLED,
                task_id=5,
                task_status=TASK_CANCELLED,
            ),
            replace(
                base,
                project_id=5,
                project_code="P005",
                project_status=PROJECT_SKIPPED,
                task_id=6,
                task_status=TASK_SKIPPED,
            ),
        ]
        report = aggregate_report(
            rows,
            date_basis=REPORT_DATE_PROJECT_COMPLETED,
        )
        self.assertEqual(report.summary.project_count, 3)
        self.assertEqual(report.summary.task_count, 2)
        self.assertEqual(report.summary.approved_task_count, 2)
        self.assertEqual(report.summary.final_image_count, 4)
        self.assertEqual(report.summary.attempt_count, 1)
        self.assertEqual(report.excluded_task_count, 3)
        self.assertEqual(report.excluded_project_count, 2)
        self.assertEqual(
            {group.label for group in report.by_user},
            {"制作A"},
        )
        self.assertEqual(report.by_date[0].label, "2026-02-01")

        task_report = aggregate_report(
            rows,
            date_basis=REPORT_DATE_TASK_COMPLETED,
        )
        self.assertEqual(task_report.summary.task_count, 2)
        self.assertIn(
            "2026-02-01",
            {group.label for group in task_report.by_date},
        )

        with tempfile.TemporaryDirectory() as temp:
            path = export_report_excel(
                report,
                Path(temp) / "report.xlsx",
            )
            workbook = load_workbook(path, read_only=True)
            detail = workbook["任务明细"]
            headers = [
                cell.value for cell in next(detail.iter_rows(max_row=1))
            ]
            self.assertNotIn("验收通过时间", headers)
            values = [
                row[6].value
                for row in detail.iter_rows(min_row=2)
            ]
            self.assertIn("已完成", values)
            self.assertIn("已领取未配对", values)
            self.assertNotIn("approved", values)
            workbook.close()

    def test_daily_project_completion_rates(self) -> None:
        start = datetime(2026, 2, 1, 9, 0, 0)
        rows = [
            {
                "created_at": start,
                "status": PROJECT_COMPLETED,
                "project_name": "春季",
            },
            {
                "created_at": start,
                "status": "submitted",
                "project_name": "春季",
            },
            {
                "created_at": start,
                "status": PROJECT_SKIPPED,
                "project_name": "春季",
            },
            {
                "created_at": start,
                "status": PROJECT_CANCELLED,
                "project_name": "夏季",
            },
            {
                "created_at": start + timedelta(days=1),
                "status": PROJECT_COMPLETED,
                "project_name": "夏季",
            },
        ]
        groups = aggregate_daily_projects(rows)
        spring = next(
            group for group in groups if group.project_name == "春季"
        )
        self.assertEqual(spring.submitted, 3)
        self.assertEqual(spring.completed, 1)
        self.assertEqual(spring.skipped, 1)
        self.assertEqual(spring.cancelled, 0)
        self.assertEqual(spring.open_count, 1)
        self.assertAlmostEqual(spring.completion_rate, 0.5)
        cancelled = next(
            group
            for group in groups
            if group.cancelled == 1
        )
        self.assertEqual(cancelled.completion_rate, 0.0)
        self.assertEqual(groups[-1].completion_rate, 1.0)


if __name__ == "__main__":
    unittest.main()
