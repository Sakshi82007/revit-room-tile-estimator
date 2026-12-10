import math
import os
import System
from System.Reflection import BindingFlags
from pyrevit import revit, forms, script
from Autodesk.Revit.DB import *

doc = revit.doc

# Change this to "$", "INR ", etc. if you prefer a different currency label
CURRENCY = "Rs. "


def get_text(room, param, fallback):
    p = room.get_Parameter(param)
    if p is None:
        return fallback
    value = p.AsString()
    if value is None or value.strip() == "":
        return fallback
    return value


rooms = (FilteredElementCollector(doc)
         .OfCategory(BuiltInCategory.OST_Rooms)
         .WhereElementIsNotElementType()
         .ToElements())

room_data = {}
skipped = 0

for room in rooms:
    if room.Area > 0:
        area = UnitUtils.ConvertFromInternalUnits(
            room.Area, UnitTypeId.SquareMeters
        )
        name = get_text(room, BuiltInParameter.ROOM_NAME, "Unnamed")
        number = get_text(room, BuiltInParameter.ROOM_NUMBER, "No number")
        label = "{} | {} | {:.2f} m2".format(number, name, area)
        room_data[label] = (number, name, area)
    else:
        skipped += 1

if not room_data:
    forms.alert("No rooms with calculated areas found.")
    script.exit()

labels = sorted(room_data.keys())

selected = forms.SelectFromList.show(
    labels,
    title="Select the rooms that need tiles",
    multiselect=True,
    button_name="Next"
)

if selected is None:
    script.exit()

lines = ["ROOM AREAS", "----------"]
total_area = 0
for label in labels:
    number, name, area = room_data[label]
    total_area += area
    lines.append("{} | {} | {:.2f} m2".format(number, name, area))
lines.append("Total area: {:.2f} m2".format(total_area))

if len(selected) > 0:
    size_text = forms.ask_for_string(
        default="600x600",
        prompt="Enter tile size in mm (length x width), e.g. 600x600:"
    )
    if size_text is None:
        script.exit()

    try:
        parts = size_text.lower().replace("*", "x").split("x")
        tile_l = float(parts[0])
        tile_w = float(parts[1])
        if tile_l <= 0 or tile_w <= 0:
            raise ValueError()
    except:
        forms.alert("Please enter the tile size like 600x600.")
        script.exit()

    waste_text = forms.ask_for_string(
        default="5",
        prompt="Enter wastage percentage (0 for none):"
    )
    if waste_text is None:
        script.exit()

    try:
        waste = float(waste_text)
        if waste < 0:
            raise ValueError()
    except:
        forms.alert("Please enter a valid wastage percentage.")
        script.exit()

    # Ask the cost per tile separately for each selected room
    room_costs = {}
    for label in sorted(selected):
        number, name, area = room_data[label]
        cost_text = forms.ask_for_string(
            default="0",
            prompt="Cost per tile for room {} | {} ({:.2f} m2)\n(0 to skip cost for this room):".format(
                number, name, area)
        )
        if cost_text is None:
            script.exit()
        try:
            cost_value = float(cost_text.replace(",", ""))
            if cost_value < 0:
                raise ValueError()
        except:
            forms.alert("Please enter a valid cost per tile, e.g. 85.50.")
            script.exit()
        room_costs[label] = cost_value

    show_cost = any(c > 0 for c in room_costs.values())
    tile_area = (tile_l / 1000.0) * (tile_w / 1000.0)

    lines.append("")
    lines.append("TILES REQUIRED")
    lines.append("Tile size: {:.0f} x {:.0f} mm | Wastage: {:.1f}%".format(
        tile_l, tile_w, waste))
    lines.append("----------")

    total_tiles = 0
    tiled_area = 0
    total_cost = 0
    for label in sorted(selected):
        number, name, area = room_data[label]
        cost_per_tile = room_costs[label]
        tiles = int(math.ceil(area * (1 + waste / 100.0) / tile_area))
        room_cost = tiles * cost_per_tile
        total_tiles += tiles
        tiled_area += area
        total_cost += room_cost
        if show_cost:
            lines.append("{} | {} | {:.2f} m2 | {} tiles x {}{:,.2f} = {}{:,.2f}".format(
                number, name, area, tiles, CURRENCY, cost_per_tile,
                CURRENCY, room_cost))
        else:
            lines.append("{} | {} | {:.2f} m2 | {} tiles".format(
                number, name, area, tiles))

    lines.append("----------")
    lines.append("Tiled area: {:.2f} m2".format(tiled_area))
    lines.append("Total tiles: {}".format(total_tiles))
    if show_cost:
        lines.append("TOTAL COST: {}{:,.2f}".format(CURRENCY, total_cost))

if skipped > 0:
    lines.append("")
    lines.append("Skipped {} room(s) with no area (not placed or not enclosed).".format(skipped))

forms.alert("\n".join(lines), title="Room Area, Tile and Cost Calculator")

# ===============================================================
# EXCEL EXPORT
# ===============================================================
# These small helpers talk to Excel directly (no interop library needed)
COM_TYPE = System.Type.GetType("System.__ComObject")


def com_get(obj, member, *args):
    return COM_TYPE.InvokeMember(
        member, BindingFlags.GetProperty, None, obj,
        System.Array[System.Object](list(args)))


def com_set(obj, member, *args):
    COM_TYPE.InvokeMember(
        member, BindingFlags.SetProperty, None, obj,
        System.Array[System.Object](list(args)))


def com_call(obj, member, *args):
    return COM_TYPE.InvokeMember(
        member, BindingFlags.InvokeMethod, None, obj,
        System.Array[System.Object](list(args)))


if len(selected) > 0:
    cfg = script.get_config()
    try:
        last_file = cfg.get_option("last_excel_file", "")
    except:
        last_file = ""

    choices = [
        "Create new Excel file",
        "Add to an existing Excel file",
        "Don't export"
    ]
    if last_file and os.path.exists(last_file):
        choices.insert(0, "Add to last used file")

    choice = forms.alert(
        "Do you want to export this data to Excel?",
        title="Export to Excel",
        options=choices
    )

    path = None
    is_new = False
    if choice == "Add to last used file":
        path = last_file
    elif choice == "Add to an existing Excel file":
        path = forms.pick_file(file_ext="xlsx")
    elif choice == "Create new Excel file":
        path = forms.save_file(file_ext="xlsx", default_name="Tile_Estimate")
        is_new = True

    if path:
        xl_type = System.Type.GetTypeFromProgID("Excel.Application")
        if xl_type is None:
            forms.alert(
                "Microsoft Excel is not installed on this computer, "
                "so the export could not be done.",
                title="Export to Excel"
            )
        else:
            xl = None
            wb = None
            try:
                xl = System.Activator.CreateInstance(xl_type)
                com_set(xl, "Visible", False)
                com_set(xl, "DisplayAlerts", False)

                workbooks = com_get(xl, "Workbooks")
                if is_new:
                    wb = com_call(workbooks, "Add")
                else:
                    wb = com_call(workbooks, "Open", path)
                ws = com_get(wb, "ActiveSheet")

                cols = "ABCDEFGHIJ"

                def put(r, values):
                    for i, v in enumerate(values):
                        cell = com_get(ws, "Range", cols[i] + str(r))
                        com_set(cell, "Value2", v)

                # find the first empty row
                used = com_get(ws, "UsedRange")
                first_row = com_get(used, "Row")
                row_count = com_get(com_get(used, "Rows"), "Count")
                last_row = first_row + row_count - 1
                a1 = com_get(com_get(ws, "Range", "A1"), "Value2")
                if last_row == 1 and a1 is None:
                    last_row = 0

                if last_row == 0:
                    put(1, ["Date", "Project", "Room Number", "Room Name",
                            "Area (m2)", "Tile Size (mm)", "Wastage (%)",
                            "Cost per Tile", "Tiles", "Room Cost"])
                    row = 2
                else:
                    row = last_row + 2  # leave one blank row between exports

                now_text = System.DateTime.Now.ToString("dd-MM-yyyy HH:mm")

                for label in sorted(selected):
                    number, name, area = room_data[label]
                    cost_per_tile = room_costs[label]
                    tiles = int(math.ceil(area * (1 + waste / 100.0) / tile_area))
                    room_cost = tiles * cost_per_tile
                    put(row, [now_text, doc.Title, number, name,
                              round(area, 2),
                              "{:.0f} x {:.0f}".format(tile_l, tile_w),
                              waste, cost_per_tile, tiles,
                              round(room_cost, 2)])
                    row += 1

                put(row, ["TOTAL", "", "", "", round(tiled_area, 2), "", "",
                          "", total_tiles, round(total_cost, 2)])

                if is_new:
                    com_call(wb, "SaveAs", path, 51)
                else:
                    com_call(wb, "Save")

                try:
                    cfg.last_excel_file = path
                    script.save_config()
                except:
                    pass

                forms.alert("Exported to:\n" + path, title="Export to Excel")

            except Exception as e:
                forms.alert(
                    "Could not export to Excel.\n"
                    "If the file is open in Excel, close it and try again.\n\n"
                    + str(e),
                    title="Export to Excel"
                )
            finally:
                try:
                    if wb is not None:
                        com_call(wb, "Close", False)
                except:
                    pass
                try:
                    if xl is not None:
                        com_call(xl, "Quit")
                except:
                    pass