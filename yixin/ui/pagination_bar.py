from __future__ import annotations

from PySide6.QtCore import QSignalBlocker, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QWidget,
)

from ..paging import DEFAULT_PAGE_SIZE, PAGE_SIZE_OPTIONS


class PaginationBar(QWidget):
    page_requested = Signal(int)
    page_size_changed = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.page = 1
        self.total_pages = 1
        self.page_size = DEFAULT_PAGE_SIZE
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(4)
        self.summary = QLabel("共 0 条")
        self.summary.setStyleSheet("color:#60708a;")
        self.first_button = QPushButton("首页")
        self.previous_button = QPushButton("上一页")
        self.page_label = QLabel("第 1 / 1 页")
        self.next_button = QPushButton("下一页")
        self.last_button = QPushButton("末页")
        self.page_size_combo = QComboBox()
        for size in PAGE_SIZE_OPTIONS:
            self.page_size_combo.addItem(f"{size} 条/页", size)
        index = self.page_size_combo.findData(DEFAULT_PAGE_SIZE)
        if index >= 0:
            self.page_size_combo.setCurrentIndex(index)
        layout.addWidget(self.summary)
        layout.addStretch(1)
        layout.addWidget(self.page_size_combo)
        for button in (
            self.first_button,
            self.previous_button,
        ):
            button.setFixedWidth(64)
            layout.addWidget(button)
        layout.addWidget(self.page_label)
        for button in (
            self.next_button,
            self.last_button,
        ):
            button.setFixedWidth(64)
            layout.addWidget(button)
        self.first_button.clicked.connect(lambda: self._request(1))
        self.previous_button.clicked.connect(
            lambda: self._request(self.page - 1)
        )
        self.next_button.clicked.connect(
            lambda: self._request(self.page + 1)
        )
        self.last_button.clicked.connect(
            lambda: self._request(self.total_pages)
        )
        self.page_size_combo.currentIndexChanged.connect(
            self._page_size_selected
        )
        self.set_result(0, 1, DEFAULT_PAGE_SIZE)

    def set_result(
        self,
        total: int,
        page: int,
        page_size: int,
    ) -> None:
        self.page = max(1, int(page))
        self.page_size = max(1, int(page_size))
        index = self.page_size_combo.findData(self.page_size)
        if index >= 0 and index != self.page_size_combo.currentIndex():
            blocker = QSignalBlocker(self.page_size_combo)
            self.page_size_combo.setCurrentIndex(index)
            del blocker
        total_pages = max(
            1,
            (max(0, total) + self.page_size - 1) // self.page_size,
        )
        if self.page > total_pages:
            self.page = total_pages
        self.total_pages = total_pages
        self.summary.setText(
            f"共 {max(0, total)} 条 · 每页 {self.page_size} 条"
        )
        self.page_label.setText(
            f"第 {self.page} / {self.total_pages} 页"
        )
        self.first_button.setEnabled(self.page > 1)
        self.previous_button.setEnabled(self.page > 1)
        self.next_button.setEnabled(self.page < self.total_pages)
        self.last_button.setEnabled(self.page < self.total_pages)

    def _page_size_selected(self, _index: int) -> None:
        size = self.page_size_combo.currentData()
        if not isinstance(size, int) or size == self.page_size:
            return
        self.page_size = size
        self.page = 1
        self.page_size_changed.emit(size)

    def _request(self, page: int) -> None:
        page = max(1, min(page, self.total_pages))
        if page != self.page:
            self.page_requested.emit(page)
