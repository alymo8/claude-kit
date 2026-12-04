# Slug helper Implementation Plan

- **Status:** draft
- **Date:** 2026-12-10

**Goal:** Add `slugify` and a slug CLI.

**Spec:** docs/superpowers/specs/2026-12-10-slug-design.md

## Coverage map

- Row 1, Row 2: Task 2. Row 3: Task 3. Scope `src/slug.py`: Tasks 1 to 3.

### Task 1: Package skeleton

**Files:**
- Create: `src/slug.py`
- Test: `tests/test_package.py`

**Depends on:** none

- [ ] **Step 1: Write the failing test** `tests/test_package.py::test_slug_module_exports_slugify`: `import src.slug` and `assert callable(src.slug.slugify)`.
- [ ] **Step 2: Run it.** Run: `pytest tests/test_package.py -v` → FAIL with `ModuleNotFoundError: No module named 'src.slug'`.
- [ ] **Step 3: Create `src/slug.py`** with `def slugify(text: str) -> str:` whose body is `raise NotImplementedError`.
- [ ] **Step 4: Run it.** Run: `pytest tests/test_package.py -v` → 1 passed.
- [ ] **Step 5: Commit** `src/slug.py` and `tests/test_package.py`: `git commit -m "Add the slug module skeleton"`.

### Task 2: slugify

**Files:**
- Modify: `src/slug.py`
- Test: `tests/test_slug.py`

**Depends on:** Task 1

- [ ] **Step 1: Write the failing tests** in `tests/test_slug.py`: `test_lowercases_and_dashes` asserts `slugify("Hello World") == "hello-world"`; `test_drops_punctuation` asserts `slugify("Hi, there!") == "hi-there"`.
- [ ] **Step 2: Run them.** Run: `pytest tests/test_slug.py -v` → 2 failed with `NotImplementedError`.
- [ ] **Step 3: Implement `slugify`**: `text.lower()`, then `re.sub(r"\s+", "-", ...)`, then `re.sub(r"[^a-z0-9-]", "", ...)`.
- [ ] **Step 4: Run them.** Run: `pytest tests/test_slug.py -v` → 2 passed.
- [ ] **Step 5: Commit** `src/slug.py` and `tests/test_slug.py`: `git commit -m "Implement slugify"`.

### Task 3: Slug CLI

**Files:**
- Modify: `src/slug.py`
- Test: `tests/test_cli.py`

**Depends on:** Task 2

- [ ] **Step 1: Write the failing test** `tests/test_cli.py::test_cli_prints_slug`: run `[sys.executable, "-m", "src.slug", "A", "B"]` with `subprocess.run(..., capture_output=True, text=True)` and assert `stdout == "a-b\n"`.
- [ ] **Step 2: Run it.** Run: `pytest tests/test_cli.py -v` → FAIL (`stdout` is empty).
- [ ] **Step 3: Add the entry point** to `src/slug.py`: under `if __name__ == "__main__":`, `print(slugify(" ".join(sys.argv[1:])))`.
- [ ] **Step 4: Run it.** Run: `pytest tests/test_cli.py -v` → 1 passed.
- [ ] **Step 5: Commit** `src/slug.py` and `tests/test_cli.py`: `git commit -m "Add the slug CLI"`.
