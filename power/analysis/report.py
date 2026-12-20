import logging
from datetime import datetime
from pathlib import Path

import nbformat
import papermill
from nbconvert import HTMLExporter

log = logging.getLogger(__name__)

PROJECT_FOLDER = Path(__file__).parents[2]
TEMPLATE = PROJECT_FOLDER / "notebooks" / "eda.ipynb"
REPORTS_FOLDER = PROJECT_FOLDER / "reports"


def make_report(storage, hub):
    REPORTS_FOLDER.mkdir(exist_ok=True)
    notebook = REPORTS_FOLDER / f"eda_{hub}_{datetime.now():%Y-%m-%d_%H%M}.ipynb"
    try:
        papermill.execute_notebook(
            TEMPLATE, notebook,
            parameters={"bucket": storage.bucket, "hub": hub},
            cwd=PROJECT_FOLDER, kernel_name="python3", progress_bar=False,
        )
    finally:
        # При ошибке остаётся ноутбук до упавшей ячейки: он нужен для разбора.
        if notebook.exists():
            storage.upload_file(f"reports/{notebook.name}", notebook)

    page = convert_to_html(notebook)
    storage.upload_file(f"reports/{page.name}", page)
    log.info("отчёт готов: %s", page)


def convert_to_html(notebook):
    html, _ = HTMLExporter().from_notebook_node(nbformat.read(notebook, as_version=4))
    page = notebook.with_suffix(".html")
    page.write_text(html, encoding="utf-8")
    return page
