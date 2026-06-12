import dearpygui.dearpygui as dpg
from dpg_app import DpgApp
from widgets.multi_select import MultiSelectDropdown


def run_demo():
    def setup():

        def on_change_list(v):
            print(f"列表模式已选: {v}")

        def on_change_str(v):
            print(f"字符串模式: {v}")

        def on_change_dict(v):
            print(f"字典模式已选 keys: {v}")

        with dpg.window(label="下拉多选控件测试", tag="main", width=450, height=650,
                        no_collapse=True, no_resize=True):
            dpg.add_text("1) 列表数据 (string_only=False, 宽280)")
            msd_list = MultiSelectDropdown(
                label="选择城市",
                items=["北京", "上海", "广州", "深圳", "杭州", "成都", "武汉", "南京"],
                callback=on_change_list,
                width=280,
            )
            dpg.add_spacer(height=15)

            dpg.add_text("2) 字典数据 {key: display} (宽280)")
            msd_dict = MultiSelectDropdown(
                label="选择部门",
                items={"tech": "技术部", "market": "市场部",
                       "finance": "财务部"},
                callback=on_change_dict,
                width=280,
            )
            dpg.add_spacer(height=15)

            dpg.add_text("3) 字符串模式 string_only=True (宽350)")
            dpg.add_text("    返回逗号分隔的字符串，输入框可编辑")
            msd_str = MultiSelectDropdown(
                label="标签",
                items=["重要", "紧急", "普通", "低优"],
                callback=on_change_str,
                width=350,
                string_only=True,
            )

    with DpgApp(title="MultiSelect Dropdown Test") as app:
        app.run(startup=setup)


if __name__ == "__main__":
    run_demo()
