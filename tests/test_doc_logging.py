"""
Executes the samples of the logging page, each in a fresh interpreter.

A sample runs as a program of its own, app.py, in an empty folder. Its
environment holds the variables that the `export` lines above it in its section
set, and no other variable that chooses how ZeusDB logs.

Every line of the shown *Output* must appear, in order, in what the sample
writes to stdout and stderr. The test masks times, paths, and line numbers on
both sides before it compares the lines.
"""

import os
import re
import subprocess
import sys

import pytest

from test_doc_samples import DOCS, extract_blocks, indent, missing_output_line

PAGE = "vector_database/logging.md"

# The variables that choose how ZeusDB logs, besides the ones named ZEUSDB_*.
LOGGING_VARIABLES = {
    "CI",
    "DOCKER_CONTAINER",
    "ENVIRONMENT",
    "GITHUB_ACTIONS",
    "GITLAB_CI",
    "JPY_PARENT_PID",
    "JUPYTER_SERVER_ROOT",
    "KUBERNETES_SERVICE_HOST",
    "NO_COLOR",
    "PYTEST_CURRENT_TEST",
    "RUST_LOG",
}

EXPORT = re.compile(r"export (\w+)=(\S+)")

# Each part of a log record that moves between runs, systems, and releases,
# with the mask that replaces it.
MASKS = [
    (re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(\.\d+)?Z?"), "<time>"),
    (re.compile(r'("timestamp_epoch":|duration_ms"?[:=]"?)[\d.e+-]+'), r"\1<time>"),
    (re.compile(r'("filename":)"[^"]*"'), r"\1<path>"),
    (re.compile(r'("line(?:_number)?":)\d+'), r"\1<line>"),
]


def mask(text: str) -> str:
    """Replace each part that moves with its mask."""
    for pattern, replacement in MASKS:
        text = pattern.sub(replacement, text)
    return text


def exported_variables(text: str, lineno: int) -> dict:
    """Return the variables that the section of a sample exports above lineno."""
    variables = {}
    for line in text.splitlines()[: lineno - 1]:
        if line.startswith("## "):
            variables = {}
        elif match := EXPORT.match(line):
            variables[match[1]] = match[2]
    return variables


def run_sample(code: str, variables: dict, folder) -> subprocess.CompletedProcess:
    """Run a sample as app.py in the folder, with the variables set."""
    environment = {
        name: value
        for name, value in os.environ.items()
        if name not in LOGGING_VARIABLES and not name.startswith("ZEUSDB_")
    }
    (folder / "app.py").write_text(code, encoding="utf-8")
    return subprocess.run(
        [sys.executable, "app.py"],
        cwd=folder,
        env=environment | variables,
        capture_output=True,
        encoding="utf-8",
        timeout=120,
    )


def run_logging_page(text: str, folder) -> list:
    """Run each sample of a page; return (lineno, message) failures."""
    failures = []
    for lineno, code, expected in extract_blocks(text):
        sample_folder = folder / f"line-{lineno}"
        sample_folder.mkdir()
        result = run_sample(code, exported_variables(text, lineno), sample_folder)
        written = result.stdout + result.stderr
        if result.returncode != 0:
            failures.append((lineno, f"sample exited with {result.returncode}:\n{indent(written)}"))
            continue
        missing = missing_output_line(mask(expected or ""), mask(written))
        if missing is not None:
            failures.append((
                lineno,
                "documented log record not written:\n"
                f"  expected: {missing}\n"
                "  written:\n"
                f"{indent(mask(written))}",
            ))
    return failures


def test_logging_samples_write_the_records_the_page_shows(tmp_path):
    """Run every sample of the logging page; each must run and match the page."""
    text = (DOCS / PAGE).read_text(encoding="utf-8")
    blocks = extract_blocks(text)
    assert blocks, f"{PAGE} has no executable python fences"

    failures = run_logging_page(text, tmp_path)
    if failures:
        report = "\n".join(f"{PAGE}:{lineno}: {message}" for lineno, message in failures)
        pytest.fail(
            f"{PAGE}: {len(failures)} of {len(blocks)} samples failed\n{report}",
            pytrace=False,
        )


PROOF_PAGE = """\
# Proof page

## JSON

```bash
export ZEUSDB_LOG_FORMAT=json
```

```python
from zeusdb.logging_config import get_logger

get_logger("proof").warning("Batch refused", count=2)
```

*Output*
```json
{"level":"WARNING","logger":"zeusdb.vector.proof","message":"Batch refused",\
"module":"app","function":"<module>","line":99,\
"timestamp":"2000-01-01T00:00:00.000000Z","timestamp_epoch":0.5,"count":2}
```

## Readable text

```python
from zeusdb.logging_config import get_logger

get_logger("proof").warning("Batch refused")
```

*Output*
```text
2000-01-01 00:00:00 - zeusdb.vector.proof - WARNING - Batch accepted
```

## An exception

```python
raise RuntimeError("stopped")
```
"""


def test_a_wrong_log_record_is_reported(tmp_path):
    """A record passes where only a masked part differs, and fails otherwise.

    Three samples. The first shows other times and another line number, the
    second shows another message, and the third raises.
    """
    blocks = extract_blocks(PROOF_PAGE)
    assert len(blocks) == 3

    failures = run_logging_page(PROOF_PAGE, tmp_path)
    second, third = blocks[1][0], blocks[2][0]
    assert [lineno for lineno, _ in failures] == [second, third]

    messages = dict(failures)
    assert "expected: <time> - zeusdb.vector.proof - WARNING - Batch accepted" in messages[second]
    assert "<time> - zeusdb.vector.proof - WARNING - Batch refused" in messages[second]
    assert messages[third].startswith("sample exited with 1:")
    assert "RuntimeError: stopped" in messages[third]
