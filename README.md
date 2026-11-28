# AI-Based Automatic Fashion Trend Detection System

This repository is the initial project scaffold. The modules are placeholders;
the collection, filtering, tagging, and trend analysis workflows have not been
implemented yet.

## Project structure

- `dataset/images/` — images used as input to the analysis pipeline.
- `dataset/posts.csv` — starter CSV for post metadata.
- `modules/collector.py` — future post and image collection module.
- `modules/relevance_filter.py` — future fashion relevance filtering module.
- `modules/attribute_tagger.py` — future AI-based fashion attribute tagging module.
- `modules/trend_counter.py` — future trend aggregation module.
- `database/` — reserved for the SQLite database.
- `models/` — reserved for model-related files or configuration.
- `app.py` — future Streamlit application entry point.

## Set up

From the project root in the VS Code terminal, create and activate a virtual
environment, then install the dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

In VS Code, select the Python interpreter in `.venv` using **Python: Select
Interpreter**. The first install of PyTorch and Transformers may take a while;
choose a PyTorch build appropriate to your machine if you need GPU support.
SQLite is included with Python's standard library and does not need a separate
package.

## Run and test the scaffold

The application is not implemented yet, so running Streamlit currently opens a
blank scaffold page:

```powershell
python -m streamlit run app.py
```

To check that the Python modules can be imported and the key libraries are
available, run this from the project root:

```powershell
python -c "import cv2, pandas, streamlit, torch, transformers; import modules.collector, modules.relevance_filter, modules.attribute_tagger, modules.trend_counter; print('Scaffold imports OK')"
```

No application behavior or automated test suite has been added at this stage.
