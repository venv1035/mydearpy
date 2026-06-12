import sys; sys.path.insert(0, r'D:\mydearpy')
import dearpygui.dearpygui as dpg
from dpg_app import DpgApp
from widgets.multi_select import MultiSelectDropdown

def cb(v): print(f"selected: {v}")

with DpgApp(title="List Mode") as app:
    def setup():
        with dpg.window(label="列表模式", width=420, height=180):
            dpg.add_text("list items, value returns list of strings:")
            MultiSelectDropdown(
                label="city",
                items=["北京","上海","广州","深圳","杭州","成都"],
                callback=cb, width=380
            )
    app.run(startup=setup)
