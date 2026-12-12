"""Оркестратор пайплайна (заглушка)."""

import argparse
import logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="HH Analytics Market Pipeline")
    parser.add_argument(
        "--mode",
        choices=["full", "incremental"],
        default="incremental",
        help="Режим загрузки (full / incremental)",
    )
    parser.add_argument("--date-from", type=str, default=None, help="Дата начала (YYYY-MM-DD)")
    parser.add_argument("--date-to", type=str, default=None, help="Дата окончания (YYYY-MM-DD)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    logger.info("Запуск пайплайна в режиме %s", args.mode)
    logger.info("date_from=%s, date_to=%s", args.date_from, args.date_to)
    logger.info("Реализация перенесена на следующие фазы (TODO).")


if __name__ == "__main__":
    main()
