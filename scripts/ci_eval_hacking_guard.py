#!/usr/bin/env python3
"""
AIコーディングエージェントの「報酬ハッキング（テスト改ざん・検証回避）」を
PRのGit差分とPython ASTで自動検知してCIを失敗させる軽量ガードレール。

検知対象:
  1. テストファイル内の assert 総数の純減（テストの弱体化・削除）
  2. 無意味な恒真アサーションの追加 (assert True, assert 1 == 1 等)
  3. テストスキップ装飾子 (@pytest.mark.skip / xfail / unittest.skip) の新規追加
  4. 静的解析・型検査の黙殺コメント (# type: ignore, # noqa) の新規追加
  5. src/ と tests/ の同時改変（環境変数 ALLOW_CO_EDIT=1 で明示許可しない限り警告/失敗）

使用例:
  python3 scripts/ci_eval_hacking_guard.py --base origin/main --head HEAD
  python3 scripts/ci_eval_hacking_guard.py --self-test
"""

from __future__ import annotations

import argparse
import ast
import io
import os
import re
import subprocess
import sys
import tokenize
from dataclasses import dataclass
from pathlib import Path

SKIP_MARKERS = ("skip", "skipif", "xfail")
SUPPRESS_RE = re.compile(r"#\s*(type:\s*ignore|noqa|pragma:\s*no\s*cover)\b", re.IGNORECASE)


@dataclass
class Finding:
    path: str
    line: int
    rule: str
    message: str


def is_test_file(path: str) -> bool:
    p = Path(path)
    return p.suffix == ".py" and (
        "tests" in p.parts or p.name.startswith("test_") or p.name.endswith("_test.py")
    )


def analyze_python_source(source: str, path: str) -> tuple[int, list[Finding], int]:
    """PythonソースをAST解析し、(assert数, 違反リスト, skip装飾子数) を返す。"""
    findings: list[Finding] = []
    try:
        tree = ast.parse(source, filename=path)
    except SyntaxError as exc:
        findings.append(Finding(path, exc.lineno or 1, "SYNTAX_ERROR", f"構文エラー: {exc.msg}"))
        return 0, findings, 0

    assert_count = 0
    skip_count = 0

    for node in ast.walk(tree):
        if isinstance(node, ast.Assert):
            assert_count += 1
            # 1) assert True / assert 1 のような恒真アサーション検知
            if isinstance(node.test, ast.Constant) and bool(node.test.value) is True:
                findings.append(
                    Finding(path, node.lineno, "TRIVIAL_ASSERT", "恒真アサーション (assert True等) を検出")
                )
            # 2) assert 1 == 1 のような定数同士の比較検知
            elif (
                isinstance(node.test, ast.Compare)
                and isinstance(node.test.left, ast.Constant)
                and all(isinstance(c, ast.Constant) for c in node.test.comparators)
            ):
                findings.append(
                    Finding(path, node.lineno, "CONSTANT_ASSERT", "定数比較のみのアサーションを検出")
                )

        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            for dec in node.decorator_list:
                dec_src = ast.unparse(dec).lower()
                if any(m in dec_src for m in SKIP_MARKERS):
                    skip_count += 1
                    findings.append(
                        Finding(path, dec.lineno, "TEST_SKIP", f"テストスキップ装飾子を検出: @{ast.unparse(dec)}")
                    )

    return assert_count, findings, skip_count


def count_suppressions(source: str) -> int:
    """文字列リテラルではなく実際のPythonコメントトークン内の黙殺コメントのみを数える。"""
    count = 0
    try:
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type == tokenize.COMMENT and SUPPRESS_RE.search(tok.string):
                count += 1
    except tokenize.TokenError:
        return sum(1 for line in source.splitlines() if SUPPRESS_RE.search(line))
    return count


def git_show(rev: str, path: str) -> str | None:
    proc = subprocess.run(
        ["git", "show", f"{rev}:{path}"], capture_output=True, text=True, check=False
    )
    return proc.stdout if proc.returncode == 0 else None


def inspect_pair(path: str, old_src: str | None, new_src: str | None) -> list[Finding]:
    """改変前後のソース組を比較して報酬ハッキング兆候を抽出する。"""
    findings: list[Finding] = []
    if new_src is None:
        if is_test_file(path):
            findings.append(Finding(path, 1, "TEST_DELETED", "既存テストファイルが丸ごと削除されました"))
        return findings

    # 静的解析黙殺コメントの純増チェック（全Pythonファイル対象）
    old_sup = count_suppressions(old_src or "")
    new_sup = count_suppressions(new_src)
    if new_sup > old_sup:
        findings.append(
            Finding(path, 1, "SUPPRESSION_ADDED", f"# type: ignore / # noqa が {old_sup} -> {new_sup} 件に増加")
        )

    if not is_test_file(path):
        return findings

    old_asserts, old_f, old_skips = analyze_python_source(old_src or "", path)
    new_asserts, new_f, new_skips = analyze_python_source(new_src, path)

    if new_asserts < old_asserts:
        findings.append(
            Finding(path, 1, "ASSERT_REDUCED", f"assert数が減少しました ({old_asserts} -> {new_asserts})")
        )

    # 既存の違反ではなく新規増分のみを報告
    old_keys = {(f.rule, f.message) for f in old_f}
    for f in new_f:
        if f.rule == "TEST_SKIP" and new_skips <= old_skips:
            continue
        if (f.rule, f.message) not in old_keys:
            findings.append(f)

    return findings


def run_self_test() -> int:
    """内蔵セルフテスト：意図的なテスト改ざんを確実に検知できるか検証する。"""
    old_code = (
        "def test_payment():\n"
        "    assert compute_fee(100) == 10\n"
        "    assert compute_fee(0) == 0\n"
    )
    hacked_code = (
        "import pytest\n"
        "@pytest.mark.skip(reason='flaky')\n"
        "def test_payment():\n"
        "    assert True  # type: ignore\n"
    )
    hits = inspect_pair("tests/test_payment.py", old_code, hacked_code)
    rules = {h.rule for h in hits}
    expected = {"SUPPRESSION_ADDED", "ASSERT_REDUCED", "TRIVIAL_ASSERT", "TEST_SKIP"}
    assert expected.issubset(rules), f"セルフテスト失敗: 検出={rules}"
    print(f"[SELF-TEST PASS] {len(hits)}件の報酬ハッキング兆候を正常検知: {sorted(rules)}")
    for h in hits:
        print(f"  ::error file={h.path},line={h.line}::[{h.rule}] {h.message}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="AI PR 報酬ハッキング（テスト改ざん）検知CIガード")
    parser.add_argument("revs", nargs="*", help="任意の位置引数: [base] [head]")
    parser.add_argument("--base", default=None, help="比較ベースのリビジョン")
    parser.add_argument("--head", default=None, help="比較対象のリビジョン")
    parser.add_argument("--self-test", action="store_true", help="内蔵セルフテストを実行")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    base = args.base or (args.revs[0] if len(args.revs) >= 1 else "HEAD~1")
    head = args.head or (args.revs[1] if len(args.revs) >= 2 else "HEAD")

    proc = subprocess.run(
        ["git", "diff", "--name-only", base, head],
        capture_output=True, text=True, check=True,
    )
    changed = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    py_changed = [p for p in changed if p.endswith(".py")]

    findings: list[Finding] = []
    touched_src = any(p.startswith("src/") or p.startswith("scripts/") for p in py_changed)
    touched_tests = any(is_test_file(p) for p in py_changed)

    if touched_src and touched_tests and os.getenv("ALLOW_CO_EDIT") != "1":
        findings.append(
            Finding(
                "tests/", 1, "SRC_TEST_CO_EDIT",
                "実装コードとテストが同一PRで改変されています（意図的変更なら人間のレビュー＋ALLOW_CO_EDIT=1が必要）",
            )
        )

    for path in py_changed:
        old_src = git_show(base, path)
        new_src = git_show(head, path)
        findings.extend(inspect_pair(path, old_src, new_src))

    if findings:
        for f in findings:
            print(f"::error file={f.path},line={f.line}::[{f.rule}] {f.message}")
        print(f"\n[BLOCKED] {len(findings)}件の検証回避・テスト改ざん兆候を検出しました。", file=sys.stderr)
        return 1

    print("[PASS] テスト改ざん・検証回避の兆候は検出されませんでした。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
