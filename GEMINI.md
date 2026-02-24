# Ulauncher Firefox Launcher

## Project Overview

This is a Python-based extension for [Ulauncher](https://ulauncher.io) that allows users to open websites in Firefox and provides search suggestions based on the user's Firefox browsing history and bookmarks.

**Key Technologies:**
- **Python:** The primary programming language used for the extension logic.
- **SQLite3:** Used to query the Firefox `places.sqlite` database, which stores history and bookmarks.
- **Ulauncher API:** Uses Ulauncher events (`KeywordQueryEvent`, `PreferencesEvent`, `SystemExitEvent`) and actions to interact with the launcher's UI.

**Architecture:**
- `main.py`: Contains the `FirefoxExtension` class that registers event listeners and handles user input queries, returning results to be rendered in Ulauncher.
- `firefox.py`: Contains the `FirefoxDatabase` class responsible for locating the active Firefox profile, copying its `places.sqlite` database to a temporary file (to avoid SQLite locking issues), and executing search queries against history and bookmarks.
- `manifest.json`: Defines the extension metadata, preferences, and required Ulauncher API version.

## Building and Running

Since this is a Ulauncher extension, it does not require a traditional build process. It runs within the Ulauncher Python environment.

**Installation & Execution:**
To run this extension locally:
1. Clone or symlink this directory into the Ulauncher extensions folder: `~/.local/share/ulauncher/extensions/ulauncher-firefox-launcher`
2. Restart Ulauncher.
3. Configure preferences (like history results order and limit) via the Ulauncher GUI.
4. Trigger the extension using its configured keyword (default: `ff`).

**Dependencies:**
- The project relies on Python standard libraries (`sqlite3`, `re`, `urllib`, `configparser`, `shutil`, `tempfile`, `os`, `logging`).
- The `ulauncher` module is required but is typically provided by the Ulauncher runtime environment.

## Development Conventions

- **Database Handling:** Firefox locks the `places.sqlite` file while running. The extension mitigates this by making a temporary copy of the database (`shutil.copyfile`) before reading from it.
- **Testing:** There are currently no automated tests set up for this repository. Manual testing through Ulauncher is the primary validation method.
- **Configuration:** Users configure the extension's behavior (sorting criteria, result limits) through Ulauncher's preference system, handled dynamically in `main.py`.
