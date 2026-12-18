from app.ui.widgets.metal_button import MetalButton

def create_button(page):
    button = MetalButton('ORDNER HINZUFÜGEN', 'folder')
    button.clicked.connect(page.upload_folder)
    return button
