import sys; sys.path.insert(0, r'D:\mydearpy')
import dearpygui.dearpygui as dpg
from dpg_app import DpgApp
from widgets.multi_select import MultiSelectDropdown, EN_I18N

def cb(v): print(f"selected keys: {v}")

with DpgApp(title="Dict Mode") as app:
    def setup():
        with dpg.window(label="字典模式", width=420, height=180):
            dpg.add_text("dict items, value returns list of keys:")
            MultiSelectDropdown(
                label="dept",
                items={"tech": "技术部", "market": "市场部", "finance": "财务部"},
                callback=cb, width=380,i18n=EN_I18N
            )
    app.run(startup=setup)
