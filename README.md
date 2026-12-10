# Revit Room Area and Tile Estimator

pyRevit tools for Autodesk Revit that read the rooms in a model and help estimate floor tiles. Made as a student project.

## What it does

- **SmartRoomEstimator:** reads every placed, enclosed room and shows its number, name and area in square metres.
- **TileEstimation:** you pick the rooms that need tiles and enter the tile size. It calculates the tiles needed per room, the total tiles, the cost, and can export the results to an Excel file.

## Requirements

- Windows
- Autodesk Revit 2021 or later (tested on Revit: ____)
- [pyRevit](https://github.com/pyrevitlabs/pyRevit/releases) installed
- Microsoft Excel, only if you want to use the Excel export

## Installation

1. Install pyRevit and open Revit once, so it creates its folders.
2. Click the green **Code** button on this page, then **Download ZIP**, and unzip it.
3. Copy the folders `SmartRoomEstimator.extension` and `TileEstimation.extension` into:
   `%APPDATA%\pyRevit\Extensions`
   (paste that path into the File Explorer address bar)
4. Open Revit and click **Reload** on the pyRevit tab.
5. New tabs called **SmartRoomEstimator** and **TileEstimation** appear in the Revit ribbon.

## How to use

1. Open a project that has rooms placed in it.
2. Click the button on the new tab.
3. Follow the prompts: tile size, rooms to tile, and the price if asked.
4. Read the result in the message box, or export it to Excel when asked.

## Limitations

- Rooms must be **placed and fully enclosed**. Rooms with zero area are skipped, and the result says how many were skipped.
- Rooms inside **linked models** are not read.
- Tile counts assume simple rectangular rooms. L-shaped or angled rooms give approximate numbers.
- It estimates tile cost only. Labour, adhesive, grout and taxes are not included.

## Author

Your Name, Civil Engineering, Walchand College of Engineering, Sangli
