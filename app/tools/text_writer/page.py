"""TEXT WRITER beta: fixed toolbar, 75/25 workspace and native A4 editor."""
from PySide6.QtCore import QPoint, QRect, QSize, Qt, QSignalBlocker
from PySide6.QtGui import QFont, QPainter, QTextCharFormat, QTextFormat
from PySide6.QtWidgets import (QComboBox, QFontComboBox, QFrame, QGridLayout, QHBoxLayout,
                               QLabel, QMenu, QScrollArea, QSizePolicy, QToolButton, QVBoxLayout, QWidget)

from app.tools.web.widgets import NativePage, vector_icon
from app.ui.widgets.metal_button import MetalButton
from app.ui.widgets.tool_badge import paint_tool_badge
from .editor import PagedEditor
from .geometry import DEFAULT_FONT_SIZE, FONT_SIZES
from .paragraphs import ALIGNMENTS, LIST_STYLES, active_cursor, alignment_key, list_key
from .ruler import WritingRuler


class BetaBadge(QWidget):
    def __init__(self, text='BETA_VERSION'):
        super().__init__()
        self.text = text
        self.setFixedSize(114, 24)
        self.setAccessibleName(text)
        self.setToolTip(text)

    def paintEvent(self, event):
        painter = QPainter(self)
        paint_tool_badge(painter, QRect(0, 0, self.width(), self.height()), self.text, .5)
        painter.end()


class TextWriterPage(NativePage):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('TEXT WRITER – BETA_VERSION')
        outer = QVBoxLayout(self)
        badges = QWidget()
        badge_row = QHBoxLayout(badges)
        badge_row.setContentsMargins(0, 0, 0, 0)
        badge_row.setSpacing(6)
        self.list_badge = BetaBadge('LISTENMODUS')
        self.list_badge.hide()
        badge_row.addWidget(self.list_badge)
        badge_row.addWidget(BetaBadge())
        self.heading(outer, 'TEXT WRITER', 'Texteditor · A4 · Schriftformatierung', 'text', badges)
        workspace = QGridLayout()
        workspace.setContentsMargins(0, 0, 0, 0)
        workspace.setHorizontalSpacing(8)
        workspace.setColumnStretch(0, 3)
        workspace.setColumnStretch(1, 1)
        outer.addLayout(workspace, 1)

        left = QWidget()
        left.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(6)
        workspace.addWidget(left, 0, 0)
        self.editor = PagedEditor()
        self._item = self.editor.item
        self._list_style = 'decimal'
        left_layout.addWidget(self._toolbar())
        self.ruler = WritingRuler(self.editor)
        left_layout.addWidget(self.ruler)
        left_layout.addWidget(self.editor, 1)

        right = QWidget()
        right.setObjectName('nativeHeader')
        right.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        right.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(4, 8, 4, 8)
        placeholder = QToolButton()
        placeholder.setText('IN\nARBEIT')
        placeholder.setAccessibleName('IN ARBEIT')
        placeholder.setToolTip('IN ARBEIT – weitere Werkzeuge folgen')
        placeholder.setIcon(vector_icon('settings', 18))
        placeholder.setIconSize(QSize(18, 18))
        placeholder.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        placeholder.setFixedSize(50, 50)
        placeholder.setEnabled(False)
        placeholder.setStyleSheet('QToolButton { padding:0; font-size:9px; color:#b5a4a4; }')
        right_layout.addWidget(placeholder, 0, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        right_layout.addStretch(1)
        workspace.addWidget(right, 0, 1)
        self._item.format_changed.connect(self._sync_toolbar)
        self._sync_toolbar()

    def _toolbar(self):
        panel = QWidget()
        panel.setObjectName('nativeHeader')
        panel.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        grid = QGridLayout(panel)
        grid.setContentsMargins(6, 6, 6, 6)
        grid.setHorizontalSpacing(5)
        grid.setVerticalSpacing(4)
        self.font_box = QFontComboBox()
        self.font_box.setFontFilters(QFontComboBox.FontFilter.AllFonts)
        self.font_box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.font_box.setMinimumContentsLength(8)
        self.font_box.setMinimumWidth(110)
        self.font_box.setMaximumWidth(180)
        self.font_box.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.font_box.setAccessibleName('SCHRIFTARTEN')
        self.font_box.setToolTip('Systemschriftarten mit Schriftvorschau')
        self.font_box.activated.connect(self._font_selected)
        self.size_box = QComboBox()
        self.size_box.setAccessibleName('SCHRIFTGRÖSSE')
        self.size_box.setToolTip('Schriftgröße in Pixeln (5–50)')
        self.size_box.setFixedWidth(110)
        for size in FONT_SIZES:
            self.size_box.addItem(f'{size} px', size)
        self.size_box.activated.connect(self._size_selected)
        grid.addWidget(QLabel('SCHRIFTARTEN'), 0, 0)
        grid.addWidget(QLabel('SCHRIFTGRÖSSE'), 0, 1)
        grid.addWidget(self.font_box, 1, 0)
        grid.addWidget(self.size_box, 1, 1)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(3, 1)
        styles = QHBoxLayout()
        styles.setSpacing(5)
        self.format_buttons = {}
        for key, name, icon in (('bold', 'FETTSCHRIFT', 'writer_bold'),
                                ('italic', 'KURSIV', 'writer_italic'),
                                ('underline', 'UNTERSTREICHEN', 'writer_underline'),
                                ('strike', 'DURCHGESTRICHEN', 'writer_strike')):
            button = MetalButton(name, icon, compact=True)
            button.setProperty('choice', True)
            button.setCheckable(True)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setFixedSize(36, 36)
            button.setToolTip(name)
            button.clicked.connect(lambda checked, k=key: self._toggle(k, checked))
            self.format_buttons[key] = button
            styles.addWidget(button)
        self.align_button = self._symbol_button('AUSRICHTEN', 'writer_align_left')
        self.align_button.clicked.connect(self._alignment_menu)
        self.align_button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.align_button.customContextMenuRequested.connect(lambda _: self._alignment_menu())
        styles.addWidget(self.align_button)
        self.list_button = self._symbol_button('LISTENERSTELLUNG', 'writer_list_decimal')
        self.list_button.clicked.connect(self._create_list)
        self.list_button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.list_button.customContextMenuRequested.connect(self._list_menu)
        styles.addWidget(self.list_button)
        # Both selectors and all six format buttons share one control row.
        grid.addLayout(styles, 1, 2, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        # Keep the row at very small widths without clipping its controls.
        scroll = QScrollArea(self)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        scroll.setWidget(panel)
        panel.ensurePolished()
        grid.activate()
        panel.setMinimumSize(panel.minimumSizeHint())
        scroll.setFixedHeight(panel.sizeHint().height() + scroll.horizontalScrollBar().sizeHint().height())
        return scroll

    def _symbol_button(self, label, icon):
        button = MetalButton(label, icon, compact=True)
        button.setProperty('choice', True)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.setFixedSize(36, 36)
        return button

    def _alignment_menu(self, _checked=False):
        menu = QMenu(self.align_button)
        current = alignment_key(self._item.textCursor())
        for key, name, _ in ALIGNMENTS:
            action = menu.addAction(vector_icon('writer_align_' + key), name)
            action.setCheckable(True)
            action.setChecked(key == current)
            action.setData(key)
        action = menu.exec(self.align_button.mapToGlobal(QPoint(0, self.align_button.height())))
        self.editor.focus_editor()
        if action is not None:
            self._item.align(action.data())

    def _create_list(self, _checked=False):
        self.editor.focus_editor()
        self._item.create_list(self._list_style)

    def _list_menu(self, pos):
        menu = QMenu(self.list_button)
        for key, name, _ in LIST_STYLES:
            action = menu.addAction(vector_icon('writer_list_' + key), name)
            action.setCheckable(True)
            action.setChecked(key == self._list_style)
            action.setData(key)
        menu.addSeparator()
        end = menu.addAction('Listenmodus beenden')
        end.setEnabled(active_cursor(self._item.textCursor()).currentList() is not None)
        action = menu.exec(self.list_button.mapToGlobal(pos))
        self.editor.focus_editor()
        if action is None:
            return
        if action == end:
            self._item.stop_list()
        else:
            self._list_style = action.data()
            self._item.select_list_style(self._list_style)

    @staticmethod
    def _set_symbol(button, icon, tooltip):
        if button.icon_name != icon:
            button.icon_name = icon
            button.update()
        if button.toolTip() != tooltip:
            button.setToolTip(tooltip)
            button.setAccessibleName(tooltip)

    def _apply(self, fmt):
        self.editor.focus_editor()
        self._item.merge_format(fmt)

    def _font_selected(self, _index):
        fmt = QTextCharFormat()
        fmt.setFontFamilies([self.font_box.currentFont().family()])
        self._apply(fmt)

    def _size_selected(self, index):
        size = self.size_box.itemData(index)
        if size not in FONT_SIZES:
            return
        fmt = QTextCharFormat()
        fmt.setProperty(QTextFormat.Property.FontPixelSize, size)
        self._apply(fmt)

    def _toggle(self, key, checked):
        fmt = QTextCharFormat()
        if key == 'bold':
            fmt.setFontWeight((QFont.Weight.Bold if checked else QFont.Weight.Normal).value)
        elif key == 'italic':
            fmt.setFontItalic(checked)
        elif key == 'underline':
            fmt.setFontUnderline(checked)
        elif key == 'strike':
            fmt.setFontStrikeOut(checked)
        else:
            return
        self._apply(fmt)

    def _sync_toolbar(self):
        cursor = self._item.textCursor()
        align = alignment_key(cursor)
        align_name = next(name for key, name, _ in ALIGNMENTS if key == align)
        self._set_symbol(self.align_button, 'writer_align_' + align, 'AUSRICHTEN – ' + align_name)
        current = active_cursor(cursor).currentList()
        active_style = list_key(current)
        if active_style is not None:
            self._list_style = active_style
        style_name = next(name for key, name, _ in LIST_STYLES if key == self._list_style)
        self._set_symbol(self.list_button, 'writer_list_' + self._list_style,
                         'LISTENERSTELLUNG – ' + style_name + ' · Rechtsklick: Auswahl / Beenden')
        if self.list_badge.isHidden() == (current is not None):
            self.list_badge.setVisible(current is not None)
        fmt = cursor.charFormat()
        font = fmt.font().resolve(self._item.document().defaultFont())
        size = font.pixelSize()
        if size <= 0:
            size = round(font.pointSizeF() * 96 / 72) if font.pointSizeF() > 0 else DEFAULT_FONT_SIZE
        # Synchronize only changes and block signals: no repeated formatting,
        # reflow or font-list construction on each keystroke.
        if self.font_box.currentFont().family() != font.family():
            with QSignalBlocker(self.font_box):
                self.font_box.setCurrentFont(QFont(font.family()))
        index = self.size_box.findData(size)
        if self.size_box.currentIndex() != index:
            with QSignalBlocker(self.size_box):
                self.size_box.setCurrentIndex(index)
        states = {'bold': font.bold(), 'italic': font.italic(),
                  'underline': font.underline(), 'strike': font.strikeOut()}
        for key, checked in states.items():
            button = self.format_buttons[key]
            if button.isChecked() != checked:
                with QSignalBlocker(button):
                    button.setChecked(checked)

    def showEvent(self, event):
        super().showEvent(event)
        self.editor.focus_editor()
