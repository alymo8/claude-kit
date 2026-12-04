# Slug helper Implementation Plan

- **Status:** draft
- **Date:** 2026-12-10

**Goal:** Add `slugify` and a slug CLI.

**Spec:** docs/superpowers/specs/2026-12-10-slug-design.md

## Coverage map

- Rows 1 to 3: Task 1 (checks written and failing), Task 2 (rows 1, 2 pass), Task 3 (row 3 passes). Scope `src/slug.py`: Tasks 2, 3.

### Task 1: Write the spec's checks first

**Files:**
- Test: `tests/test_slug.py`
- Test: `tests/test_cli.py`

**Depends on:** none

- [ ] **Step 1: Write the checks** in `tests/test_slug.py`: `test_lowercases_and_dashes` asserts `slug.slugify("Hello World") == "hello-world"`; `test_drops_punctuation` asserts `slug.slugify("Hi, there!") == "hi-there"` (both `from src import slug` inside the test). In `tests/test_cli.py`: `test_cli_prints_slug` runs `[sys.executable, "-m", "src.slug", "A", "B"]` with `subprocess.run(..., capture_output=True, text=True)` and asserts `stdout == "a-b\n"`.
- [ ] **Step 2: Run them to show they fail.** Run: `pytest tests/test_slug.py tests/test_cli.py -v` → 3 failed: the two slug tests with `ImportError: cannot import name 'slug' from 'src'`, the CLI test with empty `stdout`.
- [ ] **Step 3: Commit** both test files: `git commit -m "Write the spec's checks first"`.

### Task 2: slugify

**Files:**
- Create: `src/slug.py`

**Depends on:** Task 1

- [ ] **Step 1: Implement `slugify(text: str) -> str`** in `src/slug.py`: `text.lower()`, then `re.sub(r"\s+", "-", ...)`, then `re.sub(r"[^a-z0-9-]", "", ...)`.
- [ ] **Step 2: Run rows 1 and 2.** Run: `pytest tests/test_slug.py -v` → 2 passed.
- [ ] **Step 3: Commit** `src/slug.py`: `git commit -m "Implement slugify"`.

### Task 3: Slug CLI

**Files:**
- Modify: `src/slug.py`

**Depends on:** Task 2

- [ ] **Step 1: Add the entry point** to `src/slug.py`: under `if __name__ == "__main__":`, `print(slugify(" ".join(sys.argv[1:])))`.
- [ ] **Step 2: Run row 3.** Run: `pytest tests/test_cli.py -v` → 1 passed.
- [ ] **Step 3: Commit** `src/slug.py`: `git commit -m "Add the slug CLI"`.
