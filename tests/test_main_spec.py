import ast
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _extract_datas() -> list[tuple[str, str]]:
    tree = ast.parse((REPO_ROOT / "main.spec").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "datas":
                    return ast.literal_eval(node.value)
    raise AssertionError("datas not found in main.spec")


def test_main_spec_data_files_exist_in_repository():
    """Все datas из main.spec должны существовать в чистом клоне (нужно для CI-сборки)."""
    datas = _extract_datas()
    assert datas
    missing = [src for src, _ in datas if not (REPO_ROOT / src).exists()]
    assert missing == []
