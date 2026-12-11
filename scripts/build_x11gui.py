"""Build only x11gui.lib using the shared standard-library version."""
from build_standard import main


if __name__ == '__main__':
    main(default_only=['x11gui'])
