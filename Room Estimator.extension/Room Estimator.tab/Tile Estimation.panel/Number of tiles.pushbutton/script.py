import math
from pyrevit import revit, forms, script
from Autodesk.Revit.DB import *

doc = revit.doc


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

    tile_area = (tile_l / 1000.0) * (tile_w / 1000.0)

    lines.append("")
    lines.append("TILES REQUIRED")
    lines.append("Tile size: {:.0f} x {:.0f} mm | Wastage: {:.1f}%".format(
        tile_l, tile_w, waste))
    lines.append("----------")

    total_tiles = 0
    tiled_area = 0
    for label in sorted(selected):
        number, name, area = room_data[label]
        tiles = int(math.ceil(area * (1 + waste / 100.0) / tile_area))
        total_tiles += tiles
        tiled_area += area
        lines.append("{} | {} | {:.2f} m2 | {} tiles".format(
            number, name, area, tiles))

    lines.append("----------")
    lines.append("Tiled area: {:.2f} m2".format(tiled_area))
    lines.append("Total tiles: {}".format(total_tiles))

if skipped > 0:
    lines.append("")
    lines.append("Skipped {} room(s) with no area (not placed or not enclosed).".format(skipped))

forms.alert("\n".join(lines), title="Room Area and Tile Calculator")
