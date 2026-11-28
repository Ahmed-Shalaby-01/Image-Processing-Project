# Image Lab

Desktop image-editing app built with PySide6 and NumPy.

## Run

```
pip install -r requirements.txt
python main.py
```

## Structure

- `filters/`  image-processing functions (NumPy in, NumPy out, no UI code)
- `registry.py`  filters and their parameters
- `session.py`  edit state (original / saved / current)
- `ui/`  windows, widgets and style (`style.qss`)
- `main.py`  entry point