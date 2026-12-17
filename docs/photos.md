# Photos on your dashboard

## Take a photo or open a file

1. Open **Pictures → Import** on the Pi or in the offline editor.
2. On a phone, choose **Take photo** to request the rear camera. Some browsers open their file picker instead. **Choose file** and drag-and-drop work with JPEG, PNG, WebP or AVIF images up to 20 MB. The browser must support the chosen format.
3. Pick a crop shape, zoom in, then drag the picture to frame it. Keyboard users can move the focus to the preview and use the arrow keys. Adjust exposure while looking at the black-and-white result.
4. Choose a name. **Keep positive in dark mode** preserves the photo while the text, borders and paired readings follow the theme. New pictures start with this option on. Existing pictures keep their previous appearance until you edit them.
5. Select **Add to Mine**. Drag the picture onto the dashboard or choose **Pair with readings**. **Fit picture** shows the entire image and **Fill tile** crops to the tile. Use **Apply to Pi** to save the edited project on the device.

## Import a still from Home Assistant

In the signed-in Pi editor, connect Home Assistant first. Open **Pictures → Import → Home Assistant** to request the available cameras. On LAN, confirm your Paperboard password to unlock cameras in that browser for five minutes. Select one and press **Get still**. Check the picture, crop it and select **Add to Mine** if you want to keep it. The camera selector expires after two minutes. Use **Refresh camera list** if prompted. See [camera permissions and limits](camera.md).

Opening Photo studio does not contact a camera. The Pi requests a single image only when you press **Get still**. There is no stream or automatic refresh. Camera labels and selection tokens stay out of saved pictures. Use a generic picture name and check the background before sharing. Adding a still to the Daily album makes that picture eligible for display on any dashboard using the album.

## One picture each day

Select **Include in Daily album** for the pictures you want to rotate. Open **Pictures → Import** and select an existing thumbnail to edit its name, positive setting or album membership. Photos join the album only when you select this option.

Place **Daily album** from **Pictures → Mine** on a dashboard or pair it with a reading. The Pi selects a picture by its local calendar date. The change appears on the next scheduled update without waking a sleeping display. Changes to the album can change today's selection. All profiles share the same library.

## Storage and privacy

The browser crops and converts each picture to black and white at up to 1080 × 640 pixels. Local file imports keep the original image, metadata and filename off the Pi. For Home Assistant, the Pi relays a still to the browser. Paperboard uses a generic initial name. The editor stores the converted image and the name you choose. Reopen the original file to make a different crop.

The whole picture library has space for up to 100 pictures or about 2.1 million encoded characters, whichever comes first. The import window shows how much space remains. If the library fills up, remove unused pictures from Mine. If a browser cannot save its local draft, apply the project on the Pi or save a private backup before closing.

Everyone with editor access can see the pictures. A **private backup** includes them. A shared template leaves personal images out. Review each exported file before sharing it. There is no continuous camera feed.
