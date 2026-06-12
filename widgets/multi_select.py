import dearpygui.dearpygui as dpg


DEFAULT_I18N = {
    "search_hint": "搜索...",
    "sort_asc": "升序",
    "sort_desc": "降序",
    "select_all": "全选",
    "invert": "反选",
    "reset": "重置",
    "confirm": "确定",
    "cancel": "取消",
    "submit": "⏎",
    "ellipsis": "..",
    "empty_hint": "",
}


EN_I18N = {
    "search_hint": "Search...",
    "sort_asc": "Asc",
    "sort_desc": "Desc",
    "select_all": "All",
    "invert": "Invert",
    "reset": "Reset",
    "confirm": "OK",
    "cancel": "Cancel",
    "submit": "⏎",
    "ellipsis": "..",
    "empty_hint": "",
}


class MultiSelectDropdown:
    _counter = 0

    def __init__(self, label="", items=None, parent=None, width=200,
                 callback=None, default_value=None,
                 string_only=False, show_submit=True,
                 i18n=None):
        self._label = label
        self._parent = parent
        self._callback = callback
        self._width = width
        self._string_only = string_only
        self._show_submit = show_submit
        # Popup width matches the input_text (excluding the submit button)
        self._popup_width = width - 24 if show_submit else width
        self._i18n = dict(DEFAULT_I18N)
        if i18n:
            self._i18n.update(i18n)

        if isinstance(items, dict):
            self._item_list = list(items.items())
        elif items and isinstance(items[0], tuple):
            self._item_list = list(items)
        else:
            self._item_list = [(str(v), str(v)) for v in (items or [])]

        self._sort_asc = True
        self._watching = False
        self._watch_frame = 0

        if default_value is None:
            self._selected = set()
        elif isinstance(default_value, (list, set, tuple)):
            self._selected = set(str(x) for x in default_value)
        else:
            self._selected = {str(default_value)}

        MultiSelectDropdown._counter += 1
        self._uid = MultiSelectDropdown._counter
        self._p = f"_msd_{self._uid}"
        self._checkbox_tags = {}

        self._build()

    def _make_input_theme(self):
        """Theme for the display input_text: no own border, no inner
        padding, transparent background — the shell provides the only
        visible border."""
        tag = f"{self._p}_input_theme"
        if dpg.does_item_exist(tag):
            return tag
        with dpg.theme(tag=tag):
            with dpg.theme_component(dpg.mvInputText):
                dpg.add_theme_style(dpg.mvStyleVar_FramePadding, 4, 3)
                dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 0)
        return tag

    def _make_popup_theme(self):
        """Theme for the popup: tight padding, visible border (the
        popup is the only thing with a visible outline)."""
        tag = f"{self._p}_popup_theme"
        if dpg.does_item_exist(tag):
            return tag
        with dpg.theme(tag=tag):
            with dpg.theme_component(dpg.mvChildWindow):
                dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 4, 4)
                dpg.add_theme_style(dpg.mvStyleVar_ChildBorderSize, 1)
        return tag

    def t(self, key):
        return self._i18n.get(key, DEFAULT_I18N.get(key, key))

    def _build(self):
        parent = self._parent if self._parent else dpg.last_container()

        shell_w = self._width - 24 if self._show_submit else self._width

        # Row 1: input field + submit button (no border on input, looks
        # like a plain text input when popup is closed).
        with dpg.group(horizontal=True, parent=parent):
            self._display = dpg.add_input_text(
                hint=self._label,
                width=shell_w,
                tag=f"{self._p}_disp",
            )
            dpg.bind_item_theme(self._display, self._make_input_theme())
            click_tag = f"{self._p}_disp_click"
            with dpg.item_handler_registry(tag=click_tag):
                dpg.add_item_clicked_handler(callback=self._toggle_popup)
            dpg.bind_item_handler_registry(self._display, click_tag)
            if self._show_submit:
                dpg.add_button(
                    label=self.t("submit"),
                    width=22,
                    callback=self._submit_display,
                    tag=f"{self._p}_btn",
                )

        # Row 2: the popup, as its own bordered child_window. It is the
        # ONLY thing the shell wraps. Width is fixed (not stretching with
        # the parent window). Resizable so the user can drag it bigger.
        # Hidden by default; toggle_popup shows/hides it.
        with dpg.child_window(
            parent=parent,
            border=True,
            show=False,
            width=shell_w,
            height=320,
            resizable_x=True,
            resizable_y=True,
            tag=f"{self._p}_popup",
            no_scrollbar=True,
        ):
            self._filter = dpg.add_input_text(
                hint=self.t("search_hint"),
                callback=self._on_filter,
                tag=f"{self._p}_filter",
                width=shell_w,
            )

            with dpg.group(horizontal=True):
                dpg.add_button(label=self.t("sort_asc"),
                               callback=self._sort_asc_cb,
                               width=46, tag=f"{self._p}_sort_btn")
                dpg.add_button(label=self.t("select_all"),
                               callback=self._select_all_cb, width=46)
                dpg.add_button(label=self.t("invert"),
                               callback=self._invert_cb, width=46)
                dpg.add_button(label=self.t("reset"),
                               callback=self._reset_cb, width=46)

            self._items_child = dpg.add_child_window(
                height=220,
                width=shell_w,
                tag=f"{self._p}_items",
            )
            self._build_checkboxes()

            with dpg.group(horizontal=True):
                dpg.add_spacer(width=1)
                dpg.add_button(label=self.t("confirm"),
                               callback=self._confirm_cb, width=70)
                dpg.add_button(label=self.t("cancel"),
                               callback=self._cancel_cb, width=70)

        # Theme: tight padding, border = the popup's outline.
        dpg.bind_item_theme(f"{self._p}_popup", self._make_popup_theme())

        # Keep a reference for the outside-click handler etc.
        self._container = f"{self._p}_popup"

        self._update_display()

    def _bind_top_window_close(self):
        try:
            item = self._container
            while True:
                parent = dpg.get_item_parent(item)
                if not parent or parent == 0:
                    break
                if "mvWindowAppItem" in str(dpg.get_item_type(parent)):
                    item = parent
                    break
                item = parent
            dpg.configure_item(item, on_close=self._on_window_close)
        except Exception:
            pass

    def _on_window_close(self, sender=None, app_data=None, user_data=None):
        try:
            dpg.delete_item(f"{self._p}_popup")
        except Exception:
            pass

    def _get_selected_displays(self):
        key_to_display = dict(self._item_list)
        result = []
        for key in sorted(self._selected):
            result.append(key_to_display.get(key, key))
        return result

    def _format_label(self):
        displays = self._get_selected_displays()
        if not displays:
            return ""
        text = ", ".join(displays)
        ell = self.t("ellipsis")
        if len(text) > 50:
            text = text[:48] + ell
        return text

    def _build_checkboxes(self, filter_text=""):
        dpg.delete_item(f"{self._p}_items", children_only=True)
        self._checkbox_tags = {}

        items = self._item_list[:]
        items.sort(key=lambda x: x[1], reverse=not self._sort_asc)

        for key, display in items:
            if filter_text and filter_text.lower() not in display.lower():
                continue
            cb = dpg.add_checkbox(
                label=display,
                default_value=key in self._selected,
                parent=f"{self._p}_items",
                callback=self._on_check,
                user_data=key,
                tag=f"{self._p}_cb_{key}",
            )
            self._checkbox_tags[key] = cb

    def _on_filter(self, sender, value):
        self._build_checkboxes(value)

    def _sort_asc_cb(self):
        self._sort_asc = not self._sort_asc
        dpg.configure_item(f"{self._p}_sort_btn",
                           label=self.t("sort_asc") if self._sort_asc
                           else self.t("sort_desc"))
        self._build_checkboxes(dpg.get_value(f"{self._p}_filter"))

    def _select_all_cb(self):
        for key, _ in self._item_list:
            self._selected.add(key)
        self._build_checkboxes(dpg.get_value(f"{self._p}_filter"))
        self._update_display()

    def _invert_cb(self):
        all_keys = {k for k, _ in self._item_list}
        self._selected = all_keys - self._selected
        self._build_checkboxes(dpg.get_value(f"{self._p}_filter"))
        self._update_display()

    def _reset_cb(self):
        self._selected.clear()
        self._build_checkboxes(dpg.get_value(f"{self._p}_filter"))
        self._update_display()

    def _confirm_cb(self):
        dpg.configure_item(f"{self._p}_popup", show=False)
        self._remove_outside_click_handler()
        if self._callback:
            self._callback(self.value)

    def _cancel_cb(self):
        dpg.configure_item(f"{self._p}_popup", show=False)
        self._remove_outside_click_handler()

    def _toggle_popup(self):
        popup = f"{self._p}_popup"
        if dpg.get_item_configuration(popup)["show"]:
            dpg.configure_item(popup, show=False)
            self._remove_outside_click_handler()
        else:
            self._build_checkboxes(dpg.get_value(f"{self._p}_filter"))
            dpg.configure_item(popup, show=True)
            self._add_outside_click_handler()

    def _position_popup(self):
        """No-op: popup is a child window of the container so it
        follows the parent window automatically."""
        pass

    def _add_outside_click_handler(self):
        """Start a per-frame check that closes the popup when the user
        clicks outside of it."""
        if self._watching:
            return
        self._watching = True
        self._watch_frame = 0
        try:
            dpg.set_frame_callback(1, self._on_frame_check)
        except Exception:
            pass

    def _remove_outside_click_handler(self):
        self._watching = False

    def _on_frame_check(self, sender=None, app_data=None, user_data=None):
        if not self._watching:
            return
        popup = f"{self._p}_popup"
        if not dpg.get_item_configuration(popup)["show"]:
            self._watching = False
            return
        # Wait one frame after opening so the popup is laid out
        self._watch_frame += 1
        if self._watch_frame < 2:
            dpg.set_frame_callback(1, self._on_frame_check)
            return
        # Check if mouse was clicked this frame
        try:
            if not dpg.is_mouse_button_clicked(0):
                dpg.set_frame_callback(1, self._on_frame_check)
                return
        except Exception:
            dpg.set_frame_callback(1, self._on_frame_check)
            return
        # Mouse clicked — check if it's inside the popup or on the display
        try:
            mx, my = dpg.get_mouse_pos()
            # Check display and submit button — ignore
            for tag in (f"{self._p}_disp", f"{self._p}_btn"):
                try:
                    rmin = dpg.get_item_rect_min(tag)
                    rmax = dpg.get_item_rect_max(tag)
                    if rmin[0] == 0 and rmax[0] == 0:
                        continue
                    if rmin[0] <= mx <= rmax[0] and rmin[1] <= my <= rmax[1]:
                        dpg.set_frame_callback(1, self._on_frame_check)
                        return
                except Exception:
                    pass
            # Check popup rect
            rect_min = dpg.get_item_rect_min(popup)
            rect_max = dpg.get_item_rect_max(popup)
            if rect_min[0] != 0 or rect_max[0] != 0:
                if rect_min[0] <= mx <= rect_max[0] and rect_min[1] <= my <= rect_max[1]:
                    dpg.set_frame_callback(1, self._on_frame_check)
                    return
            # Outside — close
            dpg.configure_item(popup, show=False)
            self._watching = False
        except Exception:
            dpg.set_frame_callback(1, self._on_frame_check)

    def _on_outside_click(self, sender, app_data):
        popup = f"{self._p}_popup"
        if not dpg.get_item_configuration(popup)["show"]:
            self._remove_outside_click_handler()
            return
        try:
            mx, my = dpg.get_mouse_pos()
            # Ignore clicks on the display input or submit button
            for tag in (f"{self._p}_disp", f"{self._p}_btn"):
                try:
                    rmin = dpg.get_item_rect_min(tag)
                    rmax = dpg.get_item_rect_max(tag)
                    if rmin[0] == 0 and rmax[0] == 0:
                        continue
                    if rmin[0] <= mx <= rmax[0] and rmin[1] <= my <= rmax[1]:
                        return
                except Exception:
                    pass
            # Check if click is inside the popup rect
            rect_min = dpg.get_item_rect_min(popup)
            rect_max = dpg.get_item_rect_max(popup)
            if rect_min[0] == 0 and rect_max[0] == 0:
                return
            if rect_min[0] <= mx <= rect_max[0] and rect_min[1] <= my <= rect_max[1]:
                return
            # Click is outside — close
            dpg.configure_item(popup, show=False)
            self._remove_outside_click_handler()
        except Exception:
            pass

    def _position_popup(self):
        popup = f"{self._p}_popup"
        disp = f"{self._p}_disp"
        try:
            rect_min = dpg.get_item_rect_min(disp)
            rect_max = dpg.get_item_rect_max(disp)
            if rect_min[0] == 0 and rect_max[0] == 0:
                mx, my = dpg.get_mouse_pos()
                dpg.configure_item(popup, pos=[mx, my + 28])
            else:
                dpg.configure_item(popup, pos=[rect_min[0], rect_max[1] + 2])
        except Exception:
            try:
                mx, my = dpg.get_mouse_pos()
                dpg.configure_item(popup, pos=[mx, my + 28])
            except Exception:
                pass

    def _close_popup(self, sender=None, app_data=None, user_data=None):
        dpg.configure_item(f"{self._p}_popup", show=False)
        self._remove_outside_click_handler()

    def _submit_display(self):
        text = dpg.get_value(self._display)
        if self._string_only:
            if self._callback:
                self._callback(text)
        else:
            entered = [t.strip() for t in text.split(",") if t.strip()]
            key_to_display = dict(self._item_list)
            display_to_key = {v: k for k, v in key_to_display.items()}
            new_selected = set()
            for e in entered:
                if e in display_to_key:
                    new_selected.add(display_to_key[e])
                else:
                    new_selected.add(e)
            self._selected = new_selected
            self._build_checkboxes()
            self._update_display()
            if self._callback:
                self._callback(self.value)

    def _on_check(self, sender, value, user_data):
        key = user_data
        if value:
            self._selected.add(key)
        else:
            self._selected.discard(key)
        self._update_display()

    def _update_display(self):
        dpg.set_value(self._display, self._format_label())

    @property
    def value(self):
        if self._string_only:
            return dpg.get_value(self._display)
        return list(self._selected)

    @value.setter
    def value(self, val):
        if self._string_only:
            dpg.set_value(self._display, str(val) if val is not None else "")
        else:
            self._selected = set(str(x) for x in val)
            self._build_checkboxes()
            self._update_display()

    @property
    def items(self):
        return list(self._item_list)

    def set_items(self, items):
        if isinstance(items, dict):
            self._item_list = list(items.items())
        elif items and isinstance(items[0], tuple):
            self._item_list = list(items)
        else:
            self._item_list = [(str(v), str(v)) for v in items]
        self._selected = {s for s in self._selected
                          if s in {k for k, _ in self._item_list}}
        filter_val = ""
        if dpg.does_item_exist(f"{self._p}_filter"):
            filter_val = dpg.get_value(f"{self._p}_filter")
        self._build_checkboxes(filter_val)
        self._update_display()

    def set_i18n(self, i18n):
        """Update the i18n dict and re-render labels."""
        self._i18n.update(i18n)
        self._refresh_labels()

    def _refresh_labels(self):
        try:
            dpg.configure_item(f"{self._p}_filter",
                               hint=self.t("search_hint"))
            dpg.configure_item(f"{self._p}_sort_btn",
                               label=self.t("sort_asc") if self._sort_asc
                               else self.t("sort_desc"))
        except Exception:
            pass

    def delete(self):
        try:
            dpg.delete_item(f"{self._p}_popup")
        except Exception:
            pass
        dpg.delete_item(self._container)
