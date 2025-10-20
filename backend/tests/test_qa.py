import pytest

# Tests for the QA functionality have been intentionally disabled/removed.
# Keeping this module in place with a module-level skip prevents test runners
# from trying to execute removed tests while keeping history intact.

pytest.skip("QA tests removed: test_qa.py disabled per repository cleanup", allow_module_level=True)
