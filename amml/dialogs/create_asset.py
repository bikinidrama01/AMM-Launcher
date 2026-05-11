from PyQt6.QtWidgets import QLineEdit

from .base import BaseFormDialog


class CreateAssetTypeDialog(BaseFormDialog):
    TITLE = "ADD ASSET TYPE"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.type_name = QLineEdit()
        self.type_name.setPlaceholderText("Asset type...")
        self._add_field_row("Asset Type", self.type_name)
        self._finish()

    def name(self):
        return self.type_name.text().strip()


class CreateAssetDialog(BaseFormDialog):
    TITLE = "CREATE NEW ASSET"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.asset_name = QLineEdit()
        self.asset_name.setPlaceholderText("Asset name...")
        self._add_field_row("Asset Name", self.asset_name)
        self._finish()

    def name(self):
        return self.asset_name.text().strip()
