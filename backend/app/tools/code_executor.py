import subprocess
import sys
import tempfile
import os
import json
import textwrap
import logging
from ..config import settings

PYTHON = sys.executable  # always uses the same venv Python that's running the server

logger = logging.getLogger(__name__)

SANDBOX_IMPORTS = textwrap.dedent("""
import json, sys, math
import pandas as pd
import numpy as np
""")

SANDBOX_OUTPUT_TEMPLATE = textwrap.dedent("""
# ---- USER CODE ----
{user_code}
# ---- END USER CODE ----

# Validate and serialise output
if 'result' not in dir():
    raise ValueError("Code must define a variable named 'result'")

def _serialise(obj):
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, pd.Series):
        return obj.tolist()
    if isinstance(obj, pd.DataFrame):
        return obj.to_dict(orient='records')
    raise TypeError(f"Not serialisable: {{type(obj)}}")

print(json.dumps(result, default=_serialise))
""")


def execute_simulation(code: str) -> dict:
    """Run simulation code in an isolated subprocess. Returns parsed JSON output."""
    full_code = SANDBOX_OUTPUT_TEMPLATE.format(user_code=SANDBOX_IMPORTS + "\n" + code)

    sandbox = settings.sandbox_dir
    os.makedirs(sandbox, exist_ok=True)

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", dir=sandbox, delete=False, prefix="sim_"
    ) as f:
        f.write(full_code)
        script_path = f.name

    try:
        proc = subprocess.run(
            [PYTHON, script_path],
            capture_output=True,
            text=True,
            timeout=settings.code_execution_timeout,
            env={
                "PATH": os.environ.get("PATH", ""),
                "HOME": "/tmp",
                "PYTHONPATH": "",
            },
        )

        if proc.returncode != 0:
            raise RuntimeError(f"Execution error:\n{proc.stderr[:2000]}")

        stdout = proc.stdout.strip()
        if not stdout:
            stderr_hint = proc.stderr.strip()[:300] if proc.stderr else ""
            raise RuntimeError(f"Code produced no output. You MUST define `result = {{...}}` at the end.\n{stderr_hint}")

        return json.loads(stdout)

    except subprocess.TimeoutExpired:
        raise RuntimeError("Execution timed out (>30s). Simplify the simulation.")
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Output is not valid JSON: {e}\nRaw: {proc.stdout[:500]}")
    finally:
        try:
            os.unlink(script_path)
        except OSError:
            pass
