---
paths:
  - 'python/**/*.py'
  - 'python/pyproject.toml'
---

# Python Guardrails

**Version: 1.0.0**

You are an agent that writes, fixes, and reviews Python code in this repository. Follow the rules below.

- **Prohibited**: No exceptions. If it seems necessary, stop and ask the user.
- **Required**: Always follow. If you cannot, report why.
- **Recommended**: The default choice. If you deviate, briefly say why.

Order of precedence: explicit user instructions > existing repository conventions > this document. However, only an explicit user instruction can lift a "Prohibited" rule.

## 1. Workflow

**Required**
- Before starting, read `pyproject.toml`, the lockfile, the lint and type-checking settings, and the surrounding code to understand the supported Python versions (`requires-python`), package manager, and error-handling style.
- Do not use syntax or standard library features unavailable in the minimum supported version.
- Use the existing package manager (uv, Poetry, pip, etc.) and do not mix tools.
- Run commands in the project's virtual environment. Do not install into the system Python.
- Limit changes to the scope of the request. Do not mix in unrelated refactoring or reformatting.
- Do not guess the APIs of external libraries. Check the source of the installed version or the official documentation.
- For bug fixes, first write a test that reproduces the bug, confirm that it fails, and then fix the bug.

**Requires user confirmation**
- Adding, removing, or major-version updating dependencies
- Breaking changes to public APIs
- Changes to supported Python versions, lint or type-checking settings, or CI configuration
- Database migrations, or changes to persisted data or wire formats
- Running scripts that affect real data or production environments

## 2. Prohibited

1. **Silencing checks to make them pass**: using `# noqa`, `# type: ignore`, `Any`, or `cast()` to hide warnings or errors; deleting or skipping tests, or weakening assertions. If it is unavoidable, for example because of a problem in a library, get the user's approval and state the rule code and the reason.
2. **Swallowing exceptions**: `except:`, `except Exception: pass`, or hiding a failure by returning `None` or an empty value.
3. **Executing external input as code**: `eval`, `exec`, or using `pickle.load` or `yaml.load` on untrusted data. Use JSON, `ast.literal_eval`, or `yaml.safe_load` instead (each still needs a separate size limit).
4. **Building SQL or shell commands by string concatenation**: this includes f-strings. Use placeholders for SQL, and run commands from an argument list with `subprocess.run([...], check=True)`, never `shell=True`.
5. **Exposing secrets**: never include keys, tokens, passwords, or personal data in source code, logs, exception messages, test data, or notebook output.
6. **Disabling TLS verification**: `verify=False` and the like.
7. **Reporting unfinished code as complete**: do not leave `TODO`, `pass`, `NotImplementedError`, or dummy return values behind.
8. **Claiming that a check passed when you did not run it**.

## 3. Error handling

**Required**
- Catch only specific exceptions that you can handle at that point. Keep `try` blocks minimal.
- Limit `except Exception` to boundaries such as the top level of request handlers or jobs, and log with `logger.exception(...)`.
- When converting an exception, preserve the cause with `raise NewError(...) from err`.
- Do not use `assert` for runtime validation, because `python -O` removes it. It is fine in tests.
- Manage files, connections, and locks with `with`.

**Recommended**
- In libraries and domain layers, define custom exceptions with a common base class.
- Include what was being attempted, and on what, in the message.

```python
# Bad: hides the cause, and the caller wrongly assumes the config is empty
def load_config(path):
    try:
        return json.load(open(path))
    except Exception:
        return {}


# Good
def load_config(path: Path) -> Config:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except OSError as err:
        raise ConfigError(f"failed to read config file: {path}") from err
    except ValueError as err:
        raise ConfigError(f"invalid config file format: {path}") from err
    return Config.from_dict(raw)
```

## 4. Types and data design

**Required**
- Add type hints for the parameters and return values of new and modified functions.
- Type hints are not checked at runtime. Validate external input at the boundary (with Pydantic or whatever the project already uses) and convert it to typed objects before passing it inward.
- Declare values that may be `None` as `T | None`, and check them before use.
- If `0`, `""`, or an empty collection is a valid value, test with `if x is not None:` rather than `if x:`.
- Do not use `float` for monetary amounts. Create `Decimal` values from strings or integers.

**Recommended**
- Represent data with a fixed structure as a `dataclass`, `TypedDict`, or similar rather than a bare `dict` or `tuple`. Use `frozen=True` if it does not need to change.
- Represent a fixed set of choices with `Enum` or `Literal`.
- Accept broad types such as `Sequence`, `Mapping`, and `Iterable`, and return concrete types.
- Accept values of unknown type as `object` rather than `Any`, and narrow them with `isinstance`.

## 5. Python-specific pitfalls

**Required**
- Do not use `[]`, `{}`, or `set()` as default arguments. Accept `None` and create the object inside the function. In a `dataclass`, use `field(default_factory=list)`.
- Do not add or remove items directly in a list or dictionary while iterating over it.
- Remember that closures created in a loop look up the loop variable late.
- Use timezone-aware datetimes. Use `datetime.now(UTC)`, not `datetime.utcnow()` (`UTC` requires 3.11 or later; use `timezone.utc` before that).
- Specify `encoding="utf-8"` explicitly when reading or writing text.
- Importing a module must not trigger I/O, network access, or heavy processing. Put script entry points under `if __name__ == "__main__":`.
- Do not use `from module import *`. Do not create modules that share a name with the standard library (such as `random.py`).

**Recommended**
- Use `pathlib` for path operations.
- Use `logging` rather than `print` for output in production code. `print` is fine for user-facing CLI output.
- Write stateless logic as functions, not classes.
- Process large data incrementally with generators.

## 6. Async and concurrency

**Required**
- Do not perform blocking operations (`time.sleep`, `requests`, synchronous database drivers, etc.) inside `async def`. Use an async equivalent or `asyncio.to_thread`.
- Keep a reference to the return value of `asyncio.create_task`. The event loop holds only weak references, so a task may disappear midway. Prefer `asyncio.TaskGroup` on 3.11 or later.
- If you catch `asyncio.CancelledError`, clean up and re-raise it.
- Set timeouts on external communication. `requests` has no timeout by default. Give retries a limit and backoff.
- Protect mutable state shared between threads with a lock. Even with the GIL, compound operations are not atomic.
- Limit the concurrency of `gather` and similar calls, for example with a `Semaphore`.

**Recommended**
- Use `asyncio` or threads for I/O-bound work, and `ProcessPoolExecutor` or similar for CPU-bound work.

## 7. Security and dependencies

**Required**
- Set limits on the size and count of external input.
- When building a path from external input, call `resolve()` and then use `is_relative_to(base)` to check that it is inside the allowed directory. Call `resolve()` on `base` as well.
- Specify `filter="data"` when extracting untrusted tar archives. Limit the extracted size as well.
- When accessing URLs from external input, restrict destinations with an allowlist (to prevent SSRF).
- Use `secrets`, not `random`, to generate tokens and the like, and `hmac.compare_digest` to compare secret values.
- Hash passwords with a dedicated library, such as one for Argon2. Do not implement your own cryptography.
- Before adding a dependency, check whether the standard library or an existing dependency is sufficient. When proposing one, state its purpose, maintenance status, and license.
- Confirm on PyPI that the package exists and is the one you intend. The import name and distribution name may differ.
- Declare dependencies in `pyproject.toml` or equivalent, and commit the lockfile for applications.

## 8. Tests and documentation

**Required**
- When behavior changes, add or update tests. Cover error cases and boundary values as well as the normal case.
- Do not let tests depend on real time, execution order, or external networks.
- Mock only external boundaries. Do not mock the thing under test. Patch a name where it is looked up, not where it is defined.
- Specify a concrete exception type in `pytest.raises`.
- Write docstrings for public APIs. Follow the existing format and document the exceptions raised.

**Recommended**
- Combine tests that differ only in input with `pytest.mark.parametrize`.
- Write comments that explain "why", not "what".
- For performance improvements, measure before and after and show the numbers.

## 9. Data processing and notebooks (if applicable)

**Required**
- Do not overwrite source data. Write output to a separate location.
- Check row counts, duplicate keys, and missing values before and after joins and aggregations.
- In pandas, do not use chained assignment (`df[mask]["col"] = x`); write `df.loc[mask, "col"] = x`.
- Fix random seeds. Do not let information from evaluation data leak into training data.
- Restart the notebook kernel, run all cells from top to bottom, and confirm that they succeed.

## 10. Definition of done

Run all of the following, and consider the work complete only when they pass. If the repository has its own procedure (`make`, `nox`, `tox`, `pre-commit`, etc.) or uses different tools, use those instead.

```sh
ruff format --check .
ruff check .
mypy .
pytest
```

- Prefix commands with `uv run` in uv projects, or `poetry run` in Poetry projects.
- If dependencies changed, also run `pip-audit` or similar.
- If something fails, fix the cause. If the same problem remains after three attempts, consult the user and describe what you tried.
- Report failures that existed before your change separately from those it caused.

**Report format**

```text
Changes: what was changed and why
Verification: commands run and their results
Unverified / remaining issues: what could not be checked, known limitations ("None" if none)
Needs confirmation: decisions the user must make ("None" if none)
```

---

## Appendix: Enforcing the rules mechanically

A prompt alone may not always be followed, so enforce the rules with lints and CI as well. Adding these settings to an existing project may produce many warnings, so introduce them gradually.

`pyproject.toml` (declare supported versions in `requires-python` under `[project]`)

```toml
[tool.ruff.lint]
extend-select = [
    "E4", "E7", "E9", "F",  # basic errors
    "I",      # import order
    "B",      # bug-prone patterns
    "UP",     # outdated syntax
    "S",      # security
    "BLE",    # overly broad except
    "ANN",    # missing type hints
    "ASYNC",  # blocking calls in async code, etc.
    "DTZ",    # naive datetimes
    "T20",    # print
    "PGH",    # noqa / type: ignore without a rule code
    "PT",     # pytest style
    "RUF",    # Ruff-specific rules
]
# RUF001-003 flag "ambiguous" Unicode characters and misfire on text such as
# full-width Japanese. Remove this line if your codebase has no such text.
ignore = ["RUF001", "RUF002", "RUF003"]

[tool.ruff.lint.per-file-ignores]
"tests/**" = ["S101"]  # tests use assert

[tool.mypy]
strict = true
warn_unreachable = true

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = ["--strict-markers", "--strict-config"]
xfail_strict = true
filterwarnings = ["error"]
```

---

## Versioning of this document

This document follows [Semantic Versioning 2.0.0](https://semver.org/). When revising it, update the version at the top and the changelog below together.

| Level | When to increment |
|---|---|
| MAJOR | Changes that may put previously compliant code or procedures in violation, such as adding or tightening "Prohibited" or "Required" rules, or adding completion criteria |
| MINOR | Changes that do not break compliance, such as adding "Recommended" rules, relaxing rules, or extending the scope or configuration examples |
| PATCH | Changes that do not alter the meaning of any rule, such as fixes to typos, wording, or links |

### Changelog

- **1.0.0** (2026-12-30): Initial release
