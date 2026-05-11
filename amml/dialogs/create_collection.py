from PyQt6.QtWidgets import QLineEdit

from .base import BaseFormDialog


class CreateCollectionDialog(BaseFormDialog):
    TITLE = "CREATE NEW COLLECTION"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.coll_name = QLineEdit()
        self.coll_name.setPlaceholderText("Collection name...")
        self._add_field_row("Collection Name", self.coll_name)
        self._finish()

    def name(self):
        return self.coll_name.text().strip()
