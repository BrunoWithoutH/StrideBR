"""Shared local-browser selection for the regression runners."""
import os
import shutil
from pathlib import Path


def browser_executable():
    configured = os.getenv('BROWSER_EXECUTABLE')
    if configured:
        path = shutil.which(configured) or configured
        if not Path(path).is_file():
            raise RuntimeError('BROWSER_EXECUTABLE does not exist: ' + configured)
        return str(path)
    for command in ['chromium', 'chromium-browser', 'google-chrome', 'google-chrome-stable', 'brave', 'brave-browser']:
        path = shutil.which(command)
        if path:
            print('Browser:', path)
            return path
    # Let Playwright use its managed Chromium when no system browser is installed.
    return None
