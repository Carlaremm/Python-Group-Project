"""Start Pizza Rush: uv run main.py"""

from ui import run


def main() -> None:
    run(seed=1)  # same seed = same shift; change it for a different shift


if __name__ == "__main__":
    main()
