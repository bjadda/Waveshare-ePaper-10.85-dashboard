# The visual editor

A profile is a saved playlist. A dashboard is a screen in that playlist. A tile is a movable part of a screen. Connections are shared across profiles on the device. The profile sets timing and, optionally, a shared style.

## Try a profile

1. Create a profile called Morning and pick Daylight, Paperboard Post and Living Grove. Choose five minutes per dashboard for a 15-minute loop.
2. Open **Connections**. Choose [News](news.md) to set up headlines. Map room readings through Home Assistant. Without a source, the connected editor shows a missing state. The offline gallery uses fictional values.
3. Select one tile to change its readings or artwork. Drag it to move it. Use its corner handle to resize. Each new scene can also be added to a different layout as its own tile.
4. Open **Styles** and try the Guide. Choose **Linked profile style** to give the entire profile a default. Try Letterpress, Airmail, Checkpoint, Shipyard or Herbarium. New dashboards follow the default. Previously saved profiles have no link until you set one.
5. Apply a style to a single dashboard to give it a separate look. **Use profile style** links it again. Tile overrides stay in place until you choose **Use dashboard style** on that tile.
6. Use **Global settings** for day and night, sleep, typography scale and density across profiles. **Apply to Pi** makes the current profile active. Saving a connection separately can change available readings across profiles.

## Appearance order

The template supplies an initial style. A linked profile supplies a common base. An independent dashboard can use its own base. The tile's individual choices apply on top. Device-wide contrast, density and panel sleep remain global.

**All dashboards once** copies a style to every dashboard in the active profile and turns off the profile default. **In rotation** and **Choose dashboards** apply the selected appearance just once to that selection. In a linked profile the selected dashboards then become independent.

## Build your own

The catalog in [ink_assets/catalog.json](../ink_assets/catalog.json) defines the layouts, widget dimensions, styles and descriptions of the new scenes. Field roles belong in the catalog, credentials and actual entity IDs belong only on the device. [The native renderer](../dashboard/ink_scenes.py) draws the new scenes from an existing sample. A scene must never open a network connection.

Use the fictional inputs in [tools/demo_fields.json](../tools/demo_fields.json). After updating the catalog or artwork, run the following from the repository root with Python, Pillow, requests, qrcode and Node 20 or later available. See the [camera permissions guide](camera.md) before sharing editor access.

```sh
python -B tools/build_demo.py --docs
python -B studio/editor/build.py
python -B -m unittest discover -s tests
python -B -m unittest discover -s onboard
node --check studio/editor/editor.js
node tests/share.cjs
node tests/photos.cjs
```

Inspect all generated previews for personal labels, missing states and clipping before publishing. The offline editor uses example images for the new illustrated scenes. For the exact layout at a particular tile size or style, use the authenticated Pi preview. [Photo controls](photos.md) and [safe sharing](../SECURITY.md) have separate guides.
