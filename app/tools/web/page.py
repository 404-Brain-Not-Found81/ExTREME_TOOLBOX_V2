"""Native Qt tool factory; retains the existing application button contract."""
def WebToolPage(tool):
    if tool == 'calculator':
        from .calculator.page import CalculatorPage as Page
    elif tool == 'tableviewer':
        from .tableviewer.page import TableViewerPage as Page
    elif tool == 'shortprompts':
        from .shortprompts.page import ShortPromptsPage as Page
    elif tool == 'bookmark':
        from .bookmark.page import BookmarkPage as Page
    else:
        raise ValueError(f'Unbekanntes Werkzeug: {tool}')
    return Page()
