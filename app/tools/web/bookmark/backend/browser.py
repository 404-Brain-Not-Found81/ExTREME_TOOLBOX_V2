import webbrowser


def open_interface(url):
    if not webbrowser.open_new_tab(url):
        print('Browser konnte nicht automatisch geöffnet werden. URL manuell öffnen.')
