# Home Assistant stills

Open **Pictures → Import → Home Assistant** in the signed-in Pi editor. Choose a camera, then select **Get still**. The image opens in [Photo studio](photos.md). Close the dialog to discard it, or choose **Add to Mine** if you want a black-and-white copy in your library.

## Who can use this

On a phone or another LAN device, set a Paperboard password under **Device** before using cameras. Confirm that password inside Photo studio to unlock discovery and still capture for **five minutes in that browser**. A screen code alone cannot unlock cameras. Signing out or changing the password revokes the confirmation. The local SSH launcher remains trusted.

The editor uses the Pi’s existing Home Assistant sign-in and the permissions of that account. Use a dedicated account with only the access you intend to share. Selecting particular sensor readings in the editor does not restrict that account.

Opening Photo studio does not contact a camera. Opening the Home Assistant picker requests a list. Selecting a camera alone does not take a picture. Each press of **Get still** requests one image, and a new capture requires a fresh selection. There is no background camera collector or live video. A camera integration may return its most recent frame.

## Data and limits

- The Pi uses Home Assistant’s [REST camera endpoint](https://contributors.home-assistant.io/core/internals/rest-api/). It requests no new permissions. It ignores camera-provided image URLs, rejects redirects and adds no cloud relay. A remote Home Assistant installation or the camera’s own integration may already rely on an external service.
- The picker accepts the first 128 eligible cameras. It shows filtered friendly names or numbered fallback labels. Each list is valid for two minutes. Refresh the list after a failed attempt or an expired selection.
- JPEG, PNG and WebP stills can be up to 4 MiB, 8,388,608 pixels and 8,192 pixels on either side. The Pi strips metadata and returns one JPEG with a longest side of at most 1,600 pixels. Use a lower-resolution source if a camera exceeds these limits.
- The import endpoint keeps the source image in memory only, with no disk cache. It sends a no-store response. It does not put camera references, access tokens or the original image in a profile. A copy you explicitly add to **Mine** is personal content. Keep project backups private.

## Editor API

Both operations require the existing editor authentication and same-origin checks. Send the current `revision` and `version` in JSON. On LAN, `POST /api/hub/cameras` can return a `cameraAuth` challenge. The editor prompts for the Paperboard password only within its sign-in context and submits it only for that check. No Home Assistant request is made until authorization succeeds.

After authorization, `POST /api/hub/cameras` returns `cameras` containing temporary choice IDs and display labels. `POST /api/hub/camera` also takes the chosen `id`. A successful response is an `image/jpeg` body. Each choice is bound to the session and settings revision. The first selection invalidates the whole list, even if capture fails. Neither endpoint accepts an input URL or a camera entity ID.

To run the local tests with mocked Home Assistant responses, use `python -B -m unittest discover -s tests -p "test_hub_camera.py"`.
