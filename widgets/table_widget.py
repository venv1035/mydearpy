import dearpygui.dearpygui as dpg
from widgets.multi_select import MultiSelectDropdown


class Table:
    _counter = 0

    def __init__(self, columns, data=None, parent=None, width=-1, height=-1,
                 editable=True, on_edit=None):
        self._columns = list(columns)
        self._data = list(data) if data else []
        self._parent = parent
        self._editable = editable
        self._on_edit = on_edit
        self._width = width
        self._height = height

        Table._counter += 1
        self._uid = Table._counter
        self._p = f"_tbl_{self._uid}"

        self._sort_col = None
        self._sort_rev = False
        self._filters = {}

        self._build()

    def _build(self):
        parent = self._parent if self._parent else dpg.last_container()
        self._container = dpg.add_group(parent=parent)

        self._build_filter_row()
        self._build_table()

    def _build_filter_row(self):
        fr = dpg.add_group(parent=self._container, tag=f"{self._p}_filter_row")
        fg = dpg.add_group(horizontal=True, parent=fr, tag=f"{self._p}_filters")
        dpg.add_text("筛选:  ", parent=fg, tag=f"{self._p}_flbl")
        for col in self._columns:
            msd = MultiSelectDropdown(
                label=col,
                items=self._get_unique_values(col),
                width=110,
                parent=fg,
                callback=lambda sel, c=col: self._on_filter(c, sel),
            )
            self._filters[col] = msd
        dpg.add_separator(parent=fr)

    def _build_table(self):
        with dpg.table(
            parent=self._container,
            header_row=True,
            resizable=True,
            reorderable=True,
            sortable=True,
            borders_innerH=True,
            borders_outerH=True,
            borders_innerV=True,
            borders_outerV=True,
            row_background=True,
            tag=f"{self._p}_table",
            callback=self._on_sort,
            policy=dpg.mvTable_SizingStretchProp,
        ) as self._table:
            for i, col in enumerate(self._columns):
                dpg.add_table_column(
                    label=col,
                    tag=f"{self._p}_col_{i}",
                )
            self._rebuild_rows()

    def _get_unique_values(self, column):
        vals = set()
        for row in self._data:
            v = str(row.get(column, ""))
            if v:
                vals.add(v)
        return sorted(vals)

    def _on_filter(self, column, selected):
        self._rebuild_rows()

    def _apply_filters(self):
        if not any(f.value for f in self._filters.values()):
            return list(self._data)
        result = []
        for row in self._data:
            ok = True
            for col, fw in self._filters.items():
                sel = fw.value
                if sel and str(row.get(col, "")) not in sel:
                    ok = False
                    break
            if ok:
                result.append(row)
        return result

    def _on_sort(self, sender, sort_specs):
        if not sort_specs:
            return
        spec = sort_specs[0]
        col_idx = spec[0]
        direction = spec[1]
        if direction == 0:
            self._sort_col = None
            self._sort_rev = False
        else:
            if col_idx < 0 or col_idx >= len(self._columns):
                return
            self._sort_col = self._columns[col_idx]
            self._sort_rev = (direction == 2)
        self._rebuild_rows()

    def _rebuild_rows(self):
        self._clear_rows()

        filtered = self._apply_filters()
        if self._sort_col and self._sort_col in self._columns:
            filtered.sort(
                key=lambda r: str(r.get(self._sort_col, "")),
                reverse=self._sort_rev,
            )

        for row_idx, row_data in enumerate(filtered):
            with dpg.table_row(parent=self._table, tag=f"{self._p}_row_{row_idx}"):
                for col_idx, col in enumerate(self._columns):
                    val = str(row_data.get(col, ""))
                    self._add_cell(val, row_data, col, row_idx, col_idx)

    def _clear_rows(self):
        children = dpg.get_item_children(self._table, slot=1)
        if children:
            for child in list(children):
                dpg.delete_item(child)

    def _add_cell(self, value, row_data, col, row_idx, col_idx):
        tag = f"{self._p}_cell_{row_idx}_{col_idx}"
        htag = f"{self._p}_h_{row_idx}_{col_idx}"

        cell = dpg.add_input_text(
            default_value=value,
            readonly=True,
            tag=tag,
            width=-1,
            callback=self._confirm_edit,
            user_data=(row_data, col, tag),
            on_enter=True,

        )

        if self._editable:
            with dpg.item_handler_registry(tag=htag):
                dpg.add_item_double_clicked_handler(
                    callback=self._start_edit,
                    user_data=tag,
                )
                dpg.add_item_focus_handler(
                    callback=self._on_focus_lost,
                    user_data=(row_data, col, tag),
                )
            dpg.bind_item_handler_registry(cell, htag)

        return cell

    def _start_edit(self, sender, app_data, user_data):
        cell_tag = user_data
        dpg.configure_item(cell_tag, readonly=False)
        dpg.focus_item(cell_tag)

    def _on_focus_lost(self, sender, app_data, user_data):
        if not app_data:
            if dpg.get_item_configuration(sender)["readonly"]:
                return
            row_data, col, cell_tag = user_data
            value = dpg.get_value(cell_tag)
            row_data[col] = value
            dpg.configure_item(cell_tag, readonly=True)
            if self._on_edit:
                self._on_edit(row_data, col, value)

    def _confirm_edit(self, sender, app_data, user_data):
        if dpg.get_item_configuration(sender)["readonly"]:
            return
        row_data, col, cell_tag = user_data
        value = app_data
        row_data[col] = value
        dpg.configure_item(cell_tag, readonly=True)
        if self._on_edit:
            self._on_edit(row_data, col, value)

    def set_data(self, data):
        self._data = list(data)
        for col in self._columns:
            if col in self._filters:
                self._filters[col].set_items(self._get_unique_values(col))
        self._rebuild_rows()

    def add_row(self, row_data):
        self._data.append(row_data)
        for col in self._columns:
            if col in self._filters:
                self._filters[col].set_items(self._get_unique_values(col))
        self._rebuild_rows()

    def delete_row(self, row_data):
        if row_data in self._data:
            self._data.remove(row_data)
            self._rebuild_rows()

    @property
    def data(self):
        return list(self._data)

    def delete(self):
        dpg.delete_item(self._container)
