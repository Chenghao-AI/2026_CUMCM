#!/usr/bin/env python3
"""数理建模脚本共享工具：CLI、路径、JSON、绘图、表达式与用户模块加载。"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence


def json_default(value: Any) -> Any:
    """把 NumPy/Path 等常见对象转换为可序列化值。"""
    if isinstance(value, Path):
        return str(value)
    if hasattr(value, "tolist"):
        return value.tolist()
    if hasattr(value, "item"):
        return value.item()
    if isinstance(value, set):
        return sorted(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def write_json(path: Path, data: Mapping[str, Any], *, overwrite: bool) -> None:
    """以 UTF-8 写出 JSON，并遵守覆盖策略。"""
    ensure_writable(path, overwrite=overwrite)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, default=json_default) + "\n",
        encoding="utf-8",
    )


def load_config(config_path: Path) -> dict[str, Any]:
    """读取 JSON 配置并检查顶层对象。"""
    try:
        data = json.loads(config_path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"配置不是有效 JSON：{config_path}（{exc}）") from exc
    if not isinstance(data, dict):
        raise TypeError("JSON 配置顶层必须是对象。")
    return data


def require_keys(config: Mapping[str, Any], *keys: str) -> None:
    """检查必需配置键。"""
    missing = [key for key in keys if key not in config]
    if missing:
        raise KeyError(f"缺少必需配置项：{', '.join(missing)}")


def resolve_path(config_path: Path, value: str | Path) -> Path:
    """把相对路径按配置文件所在目录解析。"""
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = config_path.parent / path
    return path.resolve()


def output_directory(config: Mapping[str, Any], config_path: Path) -> Path:
    """创建并返回输出目录。"""
    output = resolve_path(config_path, config.get("output_dir", "outputs"))
    output.mkdir(parents=True, exist_ok=True)
    return output


def ensure_writable(path: Path, *, overwrite: bool) -> None:
    """创建父目录；默认拒绝静默覆盖。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not overwrite:
        raise FileExistsError(f"输出已存在，若确认覆盖请设置 overwrite=true：{path}")


def configure_plotting() -> Any:
    """配置无界面、中文友好、论文风格的 Matplotlib。"""
    import matplotlib

    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt
    import seaborn as sns

    try:
        plt.style.use("seaborn-v0_8-paper")
    except OSError:
        plt.style.use("default")
    matplotlib.rcParams.update(
        {
            "font.sans-serif": [
                "Microsoft YaHei",
                "SimHei",
                "Noto Sans CJK SC",
                "DejaVu Sans",
            ],
            "axes.unicode_minus": False,
            "figure.dpi": 150,
            "savefig.dpi": 300,
            "axes.grid": True,
            "grid.alpha": 0.25,
        }
    )
    sns.set_palette("deep")
    return plt


def save_figure(fig: Any, path: Path, *, overwrite: bool, dpi: int = 300) -> None:
    """保存并关闭图像。"""
    ensure_writable(path, overwrite=overwrite)
    fig.savefig(path, dpi=max(300, int(dpi)), bbox_inches="tight")
    fig.clf()


def read_csv_with_fallback(path: Path, encoding: str | None = None, **kwargs: Any) -> tuple[Any, str]:
    """按有限编码列表读取 CSV，返回 DataFrame 与实际编码。"""
    import pandas as pd

    encodings = [encoding] if encoding else ["utf-8-sig", "utf-8", "gb18030"]
    last_error: Exception | None = None
    for candidate in encodings:
        try:
            return pd.read_csv(path, encoding=candidate, **kwargs), str(candidate)
        except UnicodeDecodeError as exc:
            last_error = exc
    raise UnicodeDecodeError(
        "unknown", b"", 0, 1, f"无法用 {encodings} 解码 {path}：{last_error}"
    )


def load_user_module(config_path: Path, module_value: str, *, name: str) -> Any:
    """加载用户明确指定的 Python 模型文件。"""
    module_path = resolve_path(config_path, module_value)
    if not module_path.is_file():
        raise FileNotFoundError(f"用户模型文件不存在：{module_path}")
    unique_name = f"math_modeling_{name}_{abs(hash(module_path))}"
    spec = importlib.util.spec_from_file_location(unique_name, module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"无法加载用户模型：{module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[unique_name] = module
    spec.loader.exec_module(module)
    return module


_ALLOWED_FUNCTIONS = {
    "sin",
    "cos",
    "tan",
    "asin",
    "acos",
    "atan",
    "sinh",
    "cosh",
    "tanh",
    "exp",
    "log",
    "sqrt",
    "Abs",
    "Min",
    "Max",
    "Piecewise",
}
_ALLOWED_CONSTANTS = {"pi", "E"}
_IDENTIFIER_RE = re.compile(r"(?<![0-9A-Za-z_])[A-Za-z_][A-Za-z0-9_]*")


def safe_sympy_expression(expression: str, variable_names: Sequence[str]) -> tuple[Any, list[Any]]:
    """在受限命名空间中解析数学表达式，拒绝属性访问和未知名称。"""
    import sympy as sp
    from sympy.parsing.sympy_parser import convert_xor, parse_expr, standard_transformations

    if not isinstance(expression, str) or not expression.strip():
        raise ValueError("数学表达式必须是非空字符串。")
    if "__" in expression or re.search(r"\.[A-Za-z_]", expression) or any(
        token in expression for token in ("[", "]", "{", "}", "'", '"')
    ):
        raise ValueError("表达式包含不允许的属性、索引或字符串语法。")

    names = set(_IDENTIFIER_RE.findall(expression))
    allowed_names = set(variable_names) | _ALLOWED_FUNCTIONS | _ALLOWED_CONSTANTS
    unknown = sorted(names - allowed_names)
    if unknown:
        raise ValueError(f"表达式包含未允许的名称：{', '.join(unknown)}")

    symbols = [sp.Symbol(name, real=True) for name in variable_names]
    local_dict: dict[str, Any] = dict(zip(variable_names, symbols))
    local_dict.update({name: getattr(sp, name) for name in _ALLOWED_FUNCTIONS})
    local_dict.update({"pi": sp.pi, "E": sp.E})
    global_dict = {
        "Symbol": sp.Symbol,
        "Integer": sp.Integer,
        "Float": sp.Float,
        "Rational": sp.Rational,
    }
    parsed = parse_expr(
        expression,
        local_dict=local_dict,
        global_dict=global_dict,
        transformations=standard_transformations + (convert_xor,),
        evaluate=True,
    )
    return parsed, symbols


def expression_function(expression: str, variable_names: Sequence[str]) -> tuple[Any, Callable[..., Any]]:
    """返回 SymPy 表达式及对应 NumPy 向量化函数。"""
    import sympy as sp

    parsed, symbols = safe_sympy_expression(expression, variable_names)
    return parsed, sp.lambdify(symbols, parsed, modules=["numpy"])


def run_cli(
    *,
    description: str,
    example_config: Mapping[str, Any],
    runner: Callable[[dict[str, Any], Path], Mapping[str, Any] | None],
) -> None:
    """统一处理配置执行与示例配置输出。"""
    parser = argparse.ArgumentParser(description=description)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--config", type=Path, help="JSON 配置文件路径")
    group.add_argument("--example-config", action="store_true", help="向标准输出打印示例 JSON")
    group.add_argument("--write-example", type=Path, help="把示例 JSON 写入指定文件")
    args = parser.parse_args()

    if args.example_config:
        print(json.dumps(example_config, ensure_ascii=False, indent=2))
        return
    if args.write_example is not None:
        target = args.write_example.resolve()
        ensure_writable(target, overwrite=False)
        target.write_text(
            json.dumps(example_config, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(target)
        return

    config_path = args.config.resolve()
    config = load_config(config_path)
    result = runner(config, config_path)
    if result is not None:
        print(json.dumps(result, ensure_ascii=False, indent=2, default=json_default))


def finite_or_none(value: float) -> float | None:
    """把非有限浮点数转为 JSON 友好的 None。"""
    return float(value) if math.isfinite(float(value)) else None
