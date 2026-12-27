# SPDX-License-Identifier: GPL-3.0-only
"""Entry point used by PyInstaller."""

import sys

from sweetspot.ui.app import main

sys.exit(main())
