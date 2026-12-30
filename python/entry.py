"""PyInstaller の入口。処理は sidecar パッケージに書く。"""

import sys

from sidecar.main import main

if __name__ == "__main__":
    sys.exit(main())
