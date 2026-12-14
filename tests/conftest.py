"""Shared test setup: bw_gui on the import path and one real Tk root per test run.

Creating and destroying several ``Tk()`` interpreters in one process intermittently
fails on Windows with "Can't find a usable init.tcl" (a Tcl runtime race, see
``bw_gui.testing.tk_root``). Every Tk test therefore uses ``shared_tk_root``: one
interpreter for the whole run, created by ``create_tk_root`` (retries only that race,
every other ``TclError`` fails the test). Tests clean up their own child widgets.
"""

from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()

import pytest  # noqa: E402

from bw_gui.runtime import ui  # noqa: E402
from bw_gui.testing.tk_root import create_tk_root  # noqa: E402


@pytest.fixture(scope="session")
def shared_tk_root():
    """The one hidden Tk root of the test run."""
    window = create_tk_root(ui.Tk)
    window.withdraw()
    yield window
    window.destroy()
