from app.ui.widgets.metal_button import MetalButton

def create_button(page):
    button = MetalButton('AUSGABEORDNER ÖFFNEN', 'folder')
    button.clicked.connect(page.open_output_folder)
    button.setProperty('imageAction', True)
    button.setMinimumHeight(46)
    return button
