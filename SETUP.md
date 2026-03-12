# Setup

This project includes a bootstrap script at `setup.py` that creates a Python virtual environment and prepares it for running tests.

## Requirements

- Python 3.10+ (recommended: Python 3.14 as used in this repo)

## macOS / Linux

1. Create the virtual environment:

```bash
python3 setup.py
```

2. Activate it:

```bash
source .venv/bin/activate
```

3. Run tests:

```bash
.venv/bin/python -m unittest discover -s test -p 'test_*.py' -v
```

## Windows (PowerShell)

1. Create the virtual environment:

```powershell
py setup.py
```

2. Activate it:

```powershell
.venv\Scripts\Activate.ps1
```

3. Run tests:

```powershell
.venv\Scripts\python.exe -m unittest discover -s test -p "test_*.py" -v
```

## Optional: Custom Virtual Environment Folder

You can pass a directory name to `setup.py`:

```bash
python3 setup.py .venv_custom
```

Then activate and run tests using that folder's Python executable.
