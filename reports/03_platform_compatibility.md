# 03 · Platform compatibility

| Platform | Recognized links | Verified behavior | Live automated extraction |
|---|---|---|---|
| YouTube | Watch, Shorts, and `youtu.be` | Normalizes video links and provides YouTube Studio or Takeout guidance. | Blocked by scope until a permitted file endpoint is supplied. |
| Instagram | Reels, video posts and recognized share URLs | Shows the Reel download guidance and links to Accounts Center export. | Blocked by scope until a permitted file endpoint is supplied. |
| Facebook | Videos, Reels, `fb.watch`, and recognized share URLs | Shows official download/export guidance and opens the original URL. | Blocked by scope until a permitted file endpoint is supplied. |
| Approved HTTPS files | An exact approved source URL, or the normalized key for a known social link | Catalog flow verified with a synthetic fixture and simulated HTTPS response. DNS pinning and redirect controls verified in unit tests. | Live network retrieval unverified. An authorized external file URL was not provided. |
| Files already exported or owned | Local file upload | Video/audio conversion verified on original synthetic media. | No social service or login required. |

YouTube documents [downloading your uploads](https://support.google.com/youtube/answer/56100) and restricts uses of the service in its [Terms of Service](https://in.youtube.com/t/terms). Meta documents [media and data export via Accounts Center](https://about.fb.com/news/2023/10/manage-your-information-across-apps/). Use the platform's supported download controls when available. The app never requests login information. A platform's separate official export tool may require account access.

yt-dlp lists extractors for these services, while its documentation explains that sites change and listed extractors can break. The documented full YouTube configuration also requires a supported JavaScript runtime and external components. Extractor availability does not grant permission to retrieve media. Read the [extractor list](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md) and [EJS requirements](https://github.com/yt-dlp/yt-dlp/wiki/EJS).
