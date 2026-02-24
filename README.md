# Firefox Launcher Plus

![screenshot](images/screenshot.png)

Advanced [Ulauncher](https://ulauncher.io) extension for opening websites in Firefox. The extension provides suggestions based on the browsing history as well as the bookmarks.

## Features
- **Favicon Integration:** Extracts and renders high-quality site icons instantly using Firefox's `url_hash` index.
- **Fast and Lag-Free:** Fully optimized to operate instantly via `O(log N)` queries, avoiding full table scans and background lag.
- **Visual Badges:** Distinguishes between History (`[🕒 History]`) and Bookmarks (`[🔖 Bookmark]`) directly from the search results.

## Settings
In Ulauncher GUI, you can set the extension's preferences:
- **Maximal number** of suggested items.
- **Result Type Order:** Prioritize Bookmarks first, History first, or Mixed.
- **Sorting criteria:** Frequency, Visit count, or Last visit.

## Usage
Open Ulauncher and type in the set up keyword (defaults to `ff`). You can then either provide a valid URL to open a webpage, or a search query to browse your browser's history and bookmarks.

To open the selected URL, press Enter. You can also copy the URL to your input by pressing ALT + ENTER.

## Developers
- Robin Strehlow
- Riccardo Massidda
- Herzon Palma (v1.1 optimizations)

## License
This project is licensed under the terms of the GPLv3 license. See the LICENSE file for details.
