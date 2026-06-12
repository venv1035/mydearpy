import sys; sys.path.insert(0, r'D:\mydearpy')
import dearpygui.dearpygui as dpg
from dpg_app import DpgApp
from widgets.multi_select import MultiSelectDropdown

def cb(v): print(f"string value: '{v}'")

with DpgApp(title="String Mode") as app:
    def setup():
        with dpg.window(label="字符串模式", width=420, height=180):
            dpg.add_text("string_only=True, value returns single string:")
            MultiSelectDropdown(
                label="tags",
                items=["重要", "紧急", "普通", "低优"],
                callback=cb, width=380, string_only=True, show_submit=False
            )
    app.run(startup=setup)
