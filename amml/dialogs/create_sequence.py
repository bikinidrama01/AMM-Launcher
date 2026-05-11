from PyQt6.QtWidgets import QLineEdit

from .base import BaseFormDialog


class CreateSequenceDialog(BaseFormDialog):
    TITLE = "CREATE NEW SEQUENCE"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.seq_name = QLineEdit()
        self.seq_name.setPlaceholderText("Sequence name...")
        self._add_field_row("Sequence Name", self.seq_name)
        self._finish()

    def name(self):
        return self.seq_name.text().strip()
