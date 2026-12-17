"""The engine must stay pure Python: no web, database or service code (rule 10)."""

import ast
from pathlib import Path

FORBIDDEN = (
	"fastapi",
	"starlette",
	"uvicorn",
	"sqlmodel",
	"sqlalchemy",
	"httpx",
	"backend.app.api",
	"backend.app.db",
	"backend.app.services",
)
ENGINE = Path("backend/app/engine")


def imported_names(path):
	# every module name an engine file imports, read from its syntax tree and not from its text
	tree = ast.parse(path.read_text())
	names = []
	for node in ast.walk(tree):
		if isinstance(node, ast.Import):
			names += [alias.name for alias in node.names]
		elif isinstance(node, ast.ImportFrom) and node.module:
			names.append(node.module)

	return names


def test_no_engine_file_imports_web_database_or_service_code():
	problems = [
		f"{path.name} imports {name}"
		for path in sorted(ENGINE.glob("*.py"))
		for name in imported_names(path)
		if name.startswith(FORBIDDEN)
	]

	assert problems == []


def test_the_check_would_catch_a_forbidden_import(tmp_path):
	sample = tmp_path / "bad.py"
	sample.write_text("from fastapi import FastAPI\nimport backend.app.db.run_record\n")

	assert [name for name in imported_names(sample) if name.startswith(FORBIDDEN)] == [
		"fastapi",
		"backend.app.db.run_record",
	]
