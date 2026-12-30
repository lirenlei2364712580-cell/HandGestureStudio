"""基于计算机视觉的实时手势识别与交互系统 —— 统一程序入口。

用法速查
--------
::

    python main.py                      # 等同 run：启动实时识别
    python main.py run                  # 实时识别（摄像头 + 窗口）
    python main.py run --no-window --max-frames 100    # 无界面跑 100 帧（自动化验证）
    python main.py run --source synthetic              # 无摄像头演示（合成手势）

    python main.py collect --subject user01            # 采集手势数据
    python main.py train                               # 训练模型（含多算法比较与评估报告）
    python main.py evaluate --report                   # 在测试集上评估并出报告

    python main.py synthesize                          # 生成合成数据（验证流水线）
    python main.py devices                             # 列出可用摄像头
    python main.py status                              # 环境 / 数据 / 模型状态
    python main.py clean --apply                       # 清洗数据集

设计说明
--------
本文件只做三件事：解析命令行参数、初始化日志、把请求分发给
``src/app/commands.py`` 中的实现。业务逻辑全部在各模块内，符合
「不允许将全部代码集中在一个 Python 文件」的要求。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# 允许从任意工作目录启动：把项目根目录加入模块搜索路径
_PROJECT_ROOT = Path(__file__).resolve().parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from src.app import commands  # noqa: E402  - 必须在 sys.path 调整之后导入
from src.utils.config import ConfigError, load_config  # noqa: E402
from src.utils.logger import get_logger, setup_logging, shutdown_logging  # noqa: E402

from src import __version__

_EPILOG = """\
示例:
  python main.py                                 启动实时手势识别
  python main.py run --dry-run                    只记录将执行的动作，不真正操控系统
  python main.py run --source synthetic           没有摄像头时用合成手势演示
  python main.py collect --subject user01         采集手势数据（数字键选类别，空格自动采集）
  python main.py train --no-grid                  关闭网格搜索以加快训练
  python main.py evaluate --report                输出评估报告到 docs/reports

完整说明见 docs/ 目录与 README.md。
"""


# ---------------------------------------------------------------------------
# 参数解析
# ---------------------------------------------------------------------------
def _add_common(parser: argparse.ArgumentParser, *, suppress: bool = False) -> None:
    """添加所有子命令共用的参数。

    Parameters
    ----------
    suppress:
        子命令解析器使用 ``argparse.SUPPRESS`` 作为默认值，这样"未显式提供"
        的选项不会覆盖命令行前部（主解析器）已给出的值，从而让
        ``main.py --config x run`` 与 ``main.py run --config x`` 都成立。
    """
    default = argparse.SUPPRESS if suppress else None
    parser.add_argument("--config", default=default, help="配置文件路径（默认 configs/config.yaml）")
    parser.add_argument(
        "--set",
        dest="set",
        action="append",
        default=default,
        metavar="KEY=VALUE",
        help="覆盖配置项，可重复，例如 --set camera.width=1280",
    )
    parser.add_argument(
        "--log-level",
        default=default,
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="日志级别（默认取配置 logging.level）",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        default=argparse.SUPPRESS if suppress else False,
        help="等价于 --log-level DEBUG",
    )


def build_parser() -> argparse.ArgumentParser:
    """构建命令行解析器。"""
    common = argparse.ArgumentParser(add_help=False)
    _add_common(common, suppress=True)

    parser = argparse.ArgumentParser(
        prog="main.py",
        description="基于计算机视觉的实时手势识别与交互系统",
        epilog=_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    _add_common(parser)
    parser.add_argument("--version", action="version", version=f"HandGestureRecognition {__version__}")

    sub = parser.add_subparsers(dest="command", metavar="<command>")

    # ---------------------------------------------------------------- run
    p_run = sub.add_parser(
        "run", parents=[common], help="实时手势识别（默认命令）", description="启动实时手势识别"
    )
    p_run.add_argument(
        "--source",
        choices=["camera", "video", "synthetic", "replay"],
        default="camera",
        help="帧源：camera=摄像头，video=视频文件，synthetic=合成画面，replay=本地关键点回放",
    )
    p_run.add_argument("--video", default=None, help="--source video 时的视频文件路径")
    p_run.add_argument("--model", default=None, help="指定模型文件（默认取配置 recognition.model_path）")
    p_run.add_argument(
        "--backend",
        choices=["auto", "ml", "heuristic"],
        default=None,
        help="识别后端：auto=有模型用模型，ml=强制模型，heuristic=强制规则",
    )
    p_run.add_argument(
        "--detector",
        choices=["mediapipe", "synthetic", "none"],
        default=None,
        help="手部检测后端（synthetic 用合成关键点，便于无摄像头演示）",
    )
    p_run.add_argument("--no-interaction", action="store_true", help="不执行任何系统动作（只显示）")
    p_run.add_argument("--dry-run", action="store_true", help="交互动作只记录日志，不真正执行")
    p_run.add_argument("--no-window", action="store_true", help="不创建窗口（服务器/自动化）")
    p_run.add_argument("--max-frames", type=int, default=None, help="处理指定帧数后自动退出")
    p_run.add_argument("--stats-json", default=None, help="把运行统计写入指定 JSON 文件")
    p_run.add_argument("--strict", action="store_true", help="摄像头/检测器初始化失败时直接报错退出")
    p_run.set_defaults(handler=commands.cmd_run)

    # ---------------------------------------------------------------- collect
    p_col = sub.add_parser(
        "collect", parents=[common], help="采集手势数据", description="采集带标签的手势关键点数据"
    )
    p_col.add_argument("--subject", default="user01", help="采集者标识（默认 user01）")
    p_col.add_argument(
        "--source", choices=["camera", "synthetic"], default="camera", help="画面来源"
    )
    p_col.add_argument("--no-window", action="store_true", help="不创建窗口")
    p_col.add_argument("--max-frames", type=int, default=None, help="处理指定帧数后退出")
    p_col.add_argument(
        "--label", default=None, help="预选手势 id（如 fist），直接开始只录这一类"
    )
    p_col.add_argument(
        "--auto", action="store_true", help="启动后立即自动采集（检测到手部就开始录）"
    )
    p_col.set_defaults(handler=commands.cmd_collect)

    # ---------------------------------------------------------------- train
    p_train = sub.add_parser(
        "train", parents=[common], help="训练手势分类模型", description="训练模型并比较多算法性能"
    )
    p_train.add_argument(
        "--dataset",
        action="append",
        default=None,
        help="数据集文件，可重复传入多个（默认合并 gestures.jsonl 与 from_photos.jsonl），"
        "例如 --dataset data/landmarks/gestures.jsonl --dataset data/landmarks/synthetic_extra.jsonl",
    )
    p_train.add_argument("--model-name", default="gesture_model", help="输出模型文件名（不含扩展名）")
    p_train.add_argument("--no-grid", action="store_true", help="关闭超参数网格搜索（更快）")
    p_train.add_argument("--no-report", action="store_true", help="不生成 Markdown 评估报告")
    p_train.add_argument(
        "--candidates",
        default=None,
        help="逗号分隔的候选算法，例如 logistic_regression,svm_rbf,random_forest",
    )
    p_train.set_defaults(handler=commands.cmd_train)

    # ---------------------------------------------------------------- evaluate
    p_eval = sub.add_parser(
        "evaluate", parents=[common], help="评估模型性能", description="在数据集上评估模型并生成报告"
    )
    p_eval.add_argument("--dataset", action="append", default=None, help="数据集文件，可重复传入")
    p_eval.add_argument("--model", default=None, help="模型文件")
    p_eval.add_argument(
        "--subset", choices=["test", "val", "all"], default="test", help="评估子集（默认测试集）"
    )
    p_eval.add_argument("--report", action="store_true", help="生成 Markdown 报告")
    p_eval.add_argument("--report-dir", default=None, help="报告输出目录（默认 docs/reports）")
    p_eval.add_argument("--report-name", default="evaluation", help="报告文件名（不含扩展名）")
    p_eval.add_argument(
        "--allow-heuristic-only", action="store_true", help="模型加载失败时仅评估规则识别器"
    )
    p_eval.set_defaults(handler=commands.cmd_evaluate)

    # ---------------------------------------------------------------- synthesize
    p_syn = sub.add_parser(
        "synthesize",
        parents=[common],
        help="生成合成关键点数据（验证流水线）",
        description="用参数化手部模型生成合成数据，仅用于验证训练流水线",
    )
    p_syn.add_argument("--out", default="data/landmarks/synthetic.jsonl", help="输出文件")
    p_syn.add_argument("--samples-per-class", type=int, default=120, help="每类样本数")
    p_syn.add_argument("--subjects", type=int, default=4, help="模拟的采集者数量")
    p_syn.add_argument("--seed", type=int, default=0, help="随机种子")
    p_syn.add_argument("--overwrite", action="store_true", help="覆盖已存在的输出文件")
    p_syn.add_argument(
        "--gestures",
        default=None,
        help="只生成这些手势（逗号分隔），例如 fist,victory,four,three；缺省为全部可合成手势",
    )
    p_syn.set_defaults(handler=commands.cmd_synthesize)

    # ---------------------------------------------------------------- bench
    p_bench = sub.add_parser(
        "bench",
        parents=[common],
        help="性能基准测试（FPS / 各阶段耗时）",
        description="测量手部检测、特征提取、手势分类与整帧耗时",
    )
    p_bench.add_argument(
        "--source", choices=["synthetic", "camera"], default="synthetic", help="画面来源"
    )
    p_bench.add_argument(
        "--detector",
        choices=["mediapipe", "synthetic", "none"],
        default=None,
        help="检测后端（默认取配置；测真实性能请用 mediapipe）",
    )
    p_bench.add_argument("--model", default=None, help="指定模型文件")
    p_bench.add_argument(
        "--backend", choices=["auto", "ml", "heuristic"], default=None, help="识别后端"
    )
    p_bench.add_argument("--frames", type=int, default=120, help="参与统计的帧数")
    p_bench.add_argument("--warmup", type=int, default=10, help="预热帧数（不计入统计）")
    p_bench.add_argument("--out", default=None, help="把结果写入 JSON 文件")
    p_bench.set_defaults(handler=commands.cmd_bench)

    # ---------------------------------------------------------------- import
    p_imp = sub.add_parser(
        "import",
        parents=[common],
        help="导入外部关键点 CSV 数据集",
        description="把 label,x,y,... 形式的关键点 CSV 转成项目标准 JSONL 格式",
    )
    p_imp.add_argument(
        "--csv", default=None, help="源 CSV 路径（默认 data/raw/keypoint.csv）"
    )
    p_imp.add_argument(
        "--out", default=None, help="输出 JSONL（默认取配置 dataset.landmarks_path）"
    )
    p_imp.add_argument(
        "--mapping",
        default=None,
        help='标签映射，例如 "0:open_palm,1:thumb_up,2:pointing,3:ok"；缺省使用内置推断结果',
    )
    p_imp.add_argument("--subject", default="dataset", help="写入样本的采集者标识")
    p_imp.add_argument(
        "--dry-run", action="store_true", help="只分析每类的几何特征（核对标签映射），不写文件"
    )
    p_imp.add_argument(
        "--lenient", action="store_true", help="映射到未知手势时不报错，直接丢弃该样本"
    )
    p_imp.set_defaults(handler=commands.cmd_import)

    # ---------------------------------------------------------------- import-images
    p_impimg = sub.add_parser(
        "import-images",
        parents=[common],
        help="把照片目录转成关键点数据集（离线跑 MediaPipe）",
        description="对每个类别文件夹下的照片批量提取手部关键点，导出为 JSONL",
    )
    p_impimg.add_argument(
        "--root", default=None, help="图片根目录（默认 data/raw），其子目录名作为类别文件夹"
    )
    p_impimg.add_argument(
        "--mapping",
        required=True,
        help='文件夹到手势的映射，例如 "Fist:fist,V-Sign:victory"',
    )
    p_impimg.add_argument(
        "--out", default=None, help="输出 JSONL（默认 data/landmarks/from_photos.jsonl）"
    )
    p_impimg.add_argument("--min-confidence", type=float, default=0.5, help="手部检测最低置信度")
    p_impimg.add_argument("--max-per-class", type=int, default=None, help="每类最多导入多少张")
    p_impimg.add_argument("--no-dedupe", action="store_true", help="关闭关键点去重")
    p_impimg.set_defaults(handler=commands.cmd_import_images)
    # ---------------------------------------------------------------- demo
    p_demo = sub.add_parser(
        "demo",
        parents=[common],
        help="生成 HUD 截图与手势动画（无需摄像头）",
        description="用合成关键点渲染界面截图/动图，用于界面自检与报告展示",
    )
    p_demo.add_argument("--out-dir", default="docs/images", help="输出目录（默认 docs/images）")
    p_demo.add_argument("--all", action="store_true", help="生成全部素材（默认行为）")
    p_demo.add_argument("--single", action="store_true", help="只生成单帧截图")
    p_demo.add_argument("--sheet", action="store_true", help="只生成手势总览图")
    p_demo.add_argument("--animation", action="store_true", help="只生成识别动画 GIF")
    p_demo.set_defaults(handler=commands.cmd_demo)

    # ---------------------------------------------------------------- devices
    p_dev = sub.add_parser(
        "devices", parents=[common], help="列出可用摄像头", description="探测并列出可用摄像头"
    )
    p_dev.add_argument("--max-index", type=int, default=5, help="探测 0 ~ N-1 号设备")
    p_dev.set_defaults(handler=commands.cmd_devices)

    # ---------------------------------------------------------------- status
    p_status = sub.add_parser(
        "status", parents=[common], help="查看环境/数据/模型状态", description="打印系统状态摘要"
    )
    p_status.set_defaults(handler=commands.cmd_status)

    # ---------------------------------------------------------------- clean
    p_clean = sub.add_parser(
        "clean", parents=[common], help="清洗数据集", description="剔除越界/过小样本"
    )
    p_clean.add_argument("--dataset", default=None, help="数据集文件")
    p_clean.add_argument("--min-span", type=float, default=0.10, help="手部最小跨度阈值")
    p_clean.add_argument("--apply", action="store_true", help="真正写回磁盘（默认只统计）")
    p_clean.set_defaults(handler=commands.cmd_clean)

    return parser


# ---------------------------------------------------------------------------
# 入口
# ---------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    """解析参数、初始化日志并分发命令，返回进程退出码。"""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        # 无子命令时默认执行 run，保持 `python main.py` 直接可用
        args = parser.parse_args(list(sys.argv[1:] if argv is None else argv) + ["run"])

    handler = getattr(args, "handler", commands.cmd_run)

    config_path = getattr(args, "config", None)
    overrides = getattr(args, "set", None)
    level = getattr(args, "log_level", None)
    if getattr(args, "debug", False):
        level = "DEBUG"

    # 日志必须先于一切业务初始化，否则早期异常无从记录
    try:
        config = load_config(config_path, overrides)
    except ConfigError as exc:
        print(f"配置错误: {exc}", file=sys.stderr)
        return 2

    setup_logging(config, level=level, force=True)
    log = get_logger("main")
    log.info("HandGestureRecognition v%s | 命令=%s", __version__, getattr(args, "command", "run"))

    exit_code = 0
    try:
        exit_code = int(handler(args) or 0)
    except KeyboardInterrupt:
        log.warning("用户中断（Ctrl+C），正在退出…")
        exit_code = 130
    except ConfigError as exc:
        log.error("配置错误: %s", exc)
        exit_code = 2
    except Exception as exc:  # noqa: BLE001 - 顶层兜底，保证程序优雅退出
        log.exception("未处理的异常: %s", exc)
        exit_code = 1
    finally:
        log.info("退出码: %d", exit_code)
        shutdown_logging()
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
