# News and Paperboard Post

Paperboard starts without any subscriptions. News is optional and uses the Pi’s existing HTTPS connectivity. No news account or API key is required.

## Set up the first edition

1. Open **Connections → News** in the Pi editor.
2. Add a suggested source or paste a publisher’s public RSS or Atom feed URL, one per line. Choose up to six feeds. Use the feed address, which may differ from the publisher’s home page.
3. Optionally enter words or categories such as `weather, science`. A headline qualifies if its title or category contains any one of those phrases, ignoring case. The filter accepts up to 64 characters. Leave it blank to see all topics.
4. Choose **Save feeds**. The Pi checks the sources in the background. Give the next collector sample a minute or two to show the results.
5. Add **Paperboard Post** to a profile, choose its position under **Order & timing**, then choose **Apply to Pi**.

Subscriptions apply to every news dashboard on this Pi. **Disconnect news** clears the feed list and topic while leaving layouts, existing accounts and rotation timing in place.

## How the edition updates

The reader checks each feed about every **20 minutes**. It never requests a display refresh or wakes the panel. A dashboard uses the latest available edition when the normal display schedule reaches it. Previews and phones read that same snapshot.

| State | Meaning |
| --- | --- |
| Disconnected | No subscriptions are saved |
| Pending | The reader is waiting for the first results |
| Live | The latest requests succeeded and matching headlines are available |
| Empty | The feeds loaded but no usable stories match. Clear the filter or check the feed format |
| Partial | Some sources are current. Others are pending or unavailable and may show cached headlines |
| Cached | The latest checks failed. Previously fetched headlines are still available |
| Unavailable | No source has usable cached results. Check the Pi’s internet access, clock and feed addresses |

Successful results stay in memory for up to **six hours** during an outage. Restarting the display service clears this cache. The status timestamp is the oldest successful fetch still contributing to the edition. Publication times come from the publishers. Dated stories older than seven days and dates more than five minutes in the future are omitted. Undated stories come last. Duplicate titles and links are collapsed. The reader supplies up to 12 headlines per edition.

## Privacy and compatibility

Use **public feeds only**. Avoid private subscriptions and personalized or signed links, including tokens embedded in URL paths. The reader accepts HTTPS on port 443 and public DNS names. It rejects embedded usernames and passwords, common credential query parameters, local names and literal IP addresses. At each request and redirect it checks resolved addresses, connects directly to a checked address and verifies the certificate against the requested hostname. Feed publishers can see requests made by the Pi.

The reader accepts uncompressed UTF-8 RSS or Atom XML up to 1 MiB, with limits on nesting, node count, response time and redirects. It rejects DTDs and entity declarations. It reads plain titles, categories, dates and HTTPS article links. It never downloads story pages, enclosures or remote media. A scanned link opens the publisher’s site on your phone. Check the destination before opening it.

Subscriptions and filters are saved beside the device settings in `hub.json`, outside the portable layout project. The installer preserves this private file. The reader keeps raw response data out of published profiles, diagnostics and display snapshots.

## For maintainers

The editor saves `feeds` and `topic` through the authenticated, same-origin `POST /api/hub/news` endpoint. Include the current `revision` and `version` from `GET /api/hub`. An empty feed list disconnects. No network requests run in the settings handler.

`GET /api/hub` includes `news` with feeds, topic, state, timestamp and headline count. The regular `GET /api/hub/readings` snapshot includes `series.news` with plain `title`, `source`, `url` and `ts` fields plus `series.newsStatus` with `state` and `ts`. Timestamps are Unix seconds. A zero timestamp denotes an unknown time.

Run the offline checks from the repository root with `python -B -m unittest discover -s tests -p "test_news.py"`.
