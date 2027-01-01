import argparse

try:
    from .core import greeting
except ImportError:  # zipapp executes __main__ at its root.
    from core import greeting


def main() -> None:
    parser = argparse.ArgumentParser(description="Example release artifact")
    parser.add_argument("name", nargs="?", default="World")
    args = parser.parse_args()
    print(greeting(args.name))


if __name__ == "__main__":
    main()
