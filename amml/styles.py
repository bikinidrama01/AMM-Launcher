"""Visual constants — colors, fonts, sizes. Change here to rescale UI."""
from PyQt6.QtGui import QFontDatabase

# colors from tailwind spec
C_BG = "#151413"
C_PANEL = "#1b1b1d"
C_BORDER = "#29292b"
C_LABEL = "#926551"      # section labels (orange-brown)
C_ACCENT = "#bf846a"     # active/highlight
C_TEXT = "#e2e2e9"       # primary text
C_MUTED = "#6b6b70"      # muted text
C_TITLE_BIG = "#926551"  # project title in main panel

# fonts (replaced at runtime by ensure_fonts())
F_BODY = "Inter"
F_LABEL = "Space Grotesk"

# font sizes
FS_XS = 9
FS_SM = 12
FS_MD = 13
FS_LG = 14
FS_XL = 15
FS_TITLE = 21


def ensure_fonts():
    """Pick installed font families; fall back gracefully."""
    fams = set(QFontDatabase.families())
    body = F_BODY if F_BODY in fams else "Segoe UI"
    label = F_LABEL if F_LABEL in fams else body
    return body, label


def apply_resolved_fonts(body, label):
    """Update module-level F_BODY/F_LABEL after ensure_fonts() resolves them."""
    global F_BODY, F_LABEL
    F_BODY = body
    F_LABEL = label
