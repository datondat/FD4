"""Desktop application entry point."""
from .main_window import StoreDesktop


def main():
    StoreDesktop().mainloop()


if __name__ == "__main__":
    main()
