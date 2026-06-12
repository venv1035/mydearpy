import os
import sys
import dearpygui.dearpygui as dpg


class DpgApp:
    _instance = None

    def __init__(self, font_path=None, font_size=16, title="我的应用",
                 width=1200, height=800):
        self.title = title
        self.width = width
        self.height = height
        self.font_path = font_path
        self.font_size = font_size
        self.font = None
        self._startup = None
        DpgApp._instance = self

    def __enter__(self):
        dpg.create_context()
        self._setup_font()
        return self

    def __exit__(self, *args):
        dpg.destroy_context()
        DpgApp._instance = None

    @classmethod
    def instance(cls):
        return cls._instance

    def _find_chinese_font(self):
        if os.name == 'nt':
            font_dir = os.environ.get('SystemRoot', 'C:\\Windows') + '\\Fonts'
            candidates = [
                os.path.join(font_dir, 'msyh.ttc'),
                os.path.join(font_dir, 'msyhbd.ttc'),
                os.path.join(font_dir, 'simhei.ttf'),
                os.path.join(font_dir, 'simsun.ttc'),
            ]
        elif sys.platform == 'darwin':
            candidates = [
                '/System/Library/Fonts/PingFang.ttc',
                '/System/Library/Fonts/STHeiti Medium.ttc',
            ]
        else:
            candidates = [
                '/usr/share/fonts/truetype/wqy/wqy-microhei.ttf',
                '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
            ]
        for path in candidates:
            if os.path.exists(path):
                return path
        return None

    def _setup_font(self):
        if self.font_path is None:
            self.font_path = self._find_chinese_font()
        if self.font_path and os.path.exists(self.font_path):
            with dpg.font_registry():
                self.font = dpg.add_font(self.font_path, self.font_size)
            dpg.bind_font(self.font)

    def set_startup(self, cb):
        self._startup = cb

    def run(self, startup=None):
        if startup:
            self._startup = startup
        if self._startup:
            self._startup()
        dpg.create_viewport(
            title=self.title,
            width=self.width,
            height=self.height,
            x_pos=80, y_pos=60,
        )
        dpg.setup_dearpygui()
        dpg.show_viewport()
        dpg.start_dearpygui()

    @staticmethod
    def add_context_menu(parent, items):
        with dpg.popup(parent=parent):
            for label, cb in items:
                if label == "---":
                    dpg.add_separator()
                elif cb:
                    dpg.add_menu_item(label=label, callback=cb)
                else:
                    dpg.add_menu_item(label=label, enabled=False)

    @staticmethod
    def message_box(title, message, buttons=("确定",), callback=None):
        with dpg.window(label=title, modal=True, no_resize=True, autosize=True) as mid:
            dpg.add_text(message)
            dpg.add_spacer(height=10)
            with dpg.group(horizontal=True):
                for btn in buttons:
                    def make_cb(b=btn, m=mid):
                        def _cb():
                            dpg.configure_item(m, show=False)
                            dpg.delete_item(m)
                            if callback:
                                callback(b)
                        return _cb
                    dpg.add_button(label=btn, callback=make_cb())
            dpg.configure_item(mid, show=True)
