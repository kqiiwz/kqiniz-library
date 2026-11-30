APP_QSS = """
QMainWindow {
    background-color: #030408;
}
QWidget {
    color: #F8FAFC;
    font-family: 'Segoe UI', -apple-system, sans-serif;
}
QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0F1223, stop:1 #171C38);
    border: 1px solid rgba(139, 92, 246, 0.25);
    border-radius: 12px;
    padding: 10px 18px;
    color: #FFFFFF;
    font-weight: 600;
    font-size: 14px;
}
QPushButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #8B5CF6, stop:1 #EC4899);
    border: 1px solid #C084FC;
    color: #FFFFFF;
}
QPushButton:pressed {
    background-color: #7C3AED;
}
QLineEdit, QComboBox {
    background-color: #080B16;
    border: 1.5px solid rgba(139, 92, 246, 0.3);
    border-radius: 12px;
    padding: 6px 14px;
    color: #FFFFFF;
    font-size: 14px;
}
QLineEdit:focus, QComboBox:focus {
    border: 1.5px solid #8B5CF6;
    background-color: #0F1223;
}
QComboBox::drop-down {
    border: 0px;
    width: 30px;
}
QScrollArea {
    border: none;
    background: transparent;
}
QScrollArea > QWidget > QWidget {
    background: transparent;
}
QMenu {
    background-color: #080B16;
    border: 1px solid rgba(139, 92, 246, 0.3);
    border-radius: 14px;
    padding: 8px;
}
QMenu::item {
    padding: 10px 24px;
    border-radius: 10px;
    font-size: 14px;
}
QMenu::item:selected {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #8B5CF6, stop:1 #EC4899);
    color: white;
}
"""