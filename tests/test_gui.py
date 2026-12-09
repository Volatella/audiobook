import os
import pytest


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="needs a display")
def test_gui_builds():
    from audiobook.gui import App
    app = App()
    app.update()
    app.destroy()
