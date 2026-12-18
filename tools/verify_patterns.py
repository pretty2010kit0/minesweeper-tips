#!/usr/bin/env python3
"""枚举验证笔记中的“干净平墙”定式。

只依赖 Python 标准库。运行：
    python tools/verify_patterns.py

模型：一排数字 N1..NL 紧贴一面平墙，墙上恰有 W1..W(L+2) 共 L+2 个未知格，
数字 Ni 位于 W(i+1) 下方，只接触 W(i)、W(i+1)、W(i+2)。
其余相邻格都已翻开或为边界；因此每格只有“是雷(1) / 安全(0)”两种取值。

枚举所有满足线索的取值组合：
  * 每组合法布局里都是雷 → 必雷；
  * 每组合法布局里都安全 → 必安全；
  * 两种都有 → 局部信息不足以确定。
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from itertools import product


@dataclass(frozen=True)
class Case:
    name: str
    numbers: tuple[int, ...]
    expected: str
    layouts: int
    # 0 基下标 → 预先已知的取值；用来表示已经翻开的安全格或边界。
    fixed: tuple[tuple[int, int], ...] = ()


CASES = (
    Case("12 · 开放平墙", (1, 2), "S??M", 2),
    Case("21 · 开放平墙（镜像）", (2, 1), "M??S", 2),
    Case("121 · 开放平墙", (1, 2, 1), "SMSMS", 1),
    Case("1221 · 开放平墙", (1, 2, 2, 1), "SSMMSS", 1),
    Case("232 · 开放平墙", (2, 3, 2), "SMMMS", 1),
    Case("212 · 开放平墙", (2, 1, 2), "MSMSM", 1),
    Case("123 · 开放平墙", (1, 2, 3), "SSMMM", 1),
    Case("321 · 开放平墙（123 的镜像）", (3, 2, 1), "MMMSS", 1),
    Case("2112 · 开放平墙", (2, 1, 1, 2), "MMSSMM", 1),
    Case("1212 · 开放平墙", (1, 2, 1, 2), "SMSMSM", 1),
    Case("12221 · 开放平墙", (1, 2, 2, 2, 1), "S??M??S", 2),
    Case("2211 · 开放平墙", (2, 2, 1, 1), "?M??S?", 2),
    Case("11 · 开放平墙", (1, 1), "????", 3),
    Case("111 · 开放平墙", (1, 1, 1), "?????", 3),
    Case("222 · 开放平墙", (2, 2, 2), "?????", 3),
    Case("221 · 开放平墙", (2, 2, 1), "?M??S", 2),
    Case("11 · 左外侧 W1 已开", (1, 1), "S??S", 2, ((0, 0),)),
    Case("111 · 两端封口", (1, 1, 1), "SSMSS", 1, ((0, 0), (4, 0))),
    Case("221 · 两端封口", (2, 2, 1), "SMMSS", 1, ((0, 0), (4, 0))),
)


def layouts(case: Case) -> list[tuple[int, ...]]:
    cells = len(case.numbers) + 2
    fixed = dict(case.fixed)
    domains = [((fixed[i],) if i in fixed else (0, 1)) for i in range(cells)]
    answers: list[tuple[int, ...]] = []
    for wall in product(*domains):
        if all(sum(wall[i : i + 3]) == clue for i, clue in enumerate(case.numbers)):
            answers.append(wall)
    return answers


def forced(wall_answers: list[tuple[int, ...]]) -> str:
    status = []
    for column in zip(*wall_answers):
        status.append("M" if all(column) else "S" if not any(column) else "?")
    return "".join(status)


def main() -> int:
    verified: dict[str, list[tuple[int, ...]]] = {}
    failures: list[str] = []
    print("模型：干净平墙，W 从左向右编号；S=必安全，M=必雷，?=仍有两种可能\n")
    for case in CASES:
        answers = layouts(case)
        verified[case.name] = answers
        got = forced(answers) if answers else "无解"
        width = len(case.numbers) + 2
        anchor_note = ""
        if case.fixed:
            opened = "、".join(f"W{i + 1}=0" for i, _ in case.fixed)
            anchor_note = f"  [已知：{opened}]"
        ok = bool(answers) and got == case.expected and len(answers) == case.layouts
        print(
            f"{'通过' if ok else '失败'}  {case.name:<30} "
            f"W1..W{width}: {got:<8} 合法布局 {len(answers)}{anchor_note}"
        )
        if not ok:
            failures.append(case.name)
    # “??” 只表示没有单独被强制的格子；11 的 W1 与 W4 仍被约束为同态。
    assert all(w[0] == w[3] for w in verified["11 · 开放平墙"]), "11：W1 与 W4 应同态"
    print("\n附加检查：11（开放平墙）的所有布局均满足 W1 = W4（同雷或同安全）。")
    if failures:
        print(f"\n有 {len(failures)} 个案例与笔记不一致：{failures}", file=sys.stderr)
        return 1
    print(f"全部 {len(CASES)} 个案例通过。")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
