from ulauncher.api.client.Extension import Extension
from ulauncher.api.client.EventListener import EventListener
from ulauncher.api.shared.event import KeywordQueryEvent
from ulauncher.api.shared.event import SystemExitEvent
from ulauncher.api.shared.event import PreferencesUpdateEvent
from ulauncher.api.shared.event import PreferencesEvent
from ulauncher.api.shared.item.ExtensionResultItem import ExtensionResultItem
from ulauncher.api.shared.action.RenderResultListAction import RenderResultListAction
from ulauncher.api.shared.action.SetUserQueryAction import SetUserQueryAction
from ulauncher.api.shared.action.OpenUrlAction import OpenUrlAction
from ulauncher.api.shared.action.DoNothingAction import DoNothingAction
from firefox import FirefoxDatabase

import re
import urllib.parse


class FirefoxExtension(Extension):
    def __init__(self):
        super(FirefoxExtension, self).__init__()

        #   Firefox database object
        self.database = FirefoxDatabase()

        #   Ulauncher Events
        self.subscribe(KeywordQueryEvent, KeywordQueryEventListener())
        self.subscribe(SystemExitEvent, SystemExitEventListener())
        self.subscribe(PreferencesEvent, PreferencesEventListener())
        self.subscribe(PreferencesUpdateEvent, PreferencesUpdateEventListener())


class PreferencesEventListener(EventListener):
    def on_event(self, event: PreferencesEvent, extension: FirefoxExtension):
        #   Results Order
        extension.database.order = event.preferences.get("order", "frecency")
        
        #   Type Order
        extension.database.type_order = event.preferences.get("type_order", "bookmarks_first")
        
        #   Results Number
        try:
            n = int(event.preferences.get("limit", "10"))
        except:
            n = 10
        extension.database.limit = n


class PreferencesUpdateEventListener(EventListener):
    def on_event(self, event: PreferencesUpdateEvent, extension: FirefoxExtension):
        #   Results Order
        if event.id == "order":
            extension.database.order = event.new_value
        elif event.id == "type_order":
            extension.database.type_order = event.new_value
        #   Results Number
        elif event.id == "limit":
            try:
                n = int(event.new_value)
                extension.database.limit = n
            except:
                pass


class SystemExitEventListener(EventListener):
    def on_event(self, _: SystemExitEvent, extension: FirefoxExtension):
        extension.database.close()


class KeywordQueryEventListener(EventListener):

    def _parse_url(self, query, default_protocol="https"):
        m = re.match(
            r"^(?:([a-z-A-Z]+)://)?([a-zA-Z0-9/-_]+\.[a-zA-Z0-9/-_\.]+)(?:\?(.*))?$",
            query,
        )
        url = ""
        if m:
            protocol = default_protocol
            if m.group(1):
                protocol = m.group(1)
            base = m.group(2)
            params = m.group(3)
            encoded = f"?{urllib.parse.quote(params)}" if params else ""
            url = f"{protocol}://{base}{encoded}"
        return url

    def on_event(self, event: KeywordQueryEvent, extension: FirefoxExtension):
        query = event.get_argument() if event.get_argument() else ""
        items = []

        #    Open website
        url = self._parse_url(query)

        if url:
            action = OpenUrlAction(url)
            items.append(
                ExtensionResultItem(
                    icon="images/icon.png",
                    name="Open URL",
                    description=url,
                    on_enter=action,
                )
            )

        #   Search Firefox bookmarks and history
        results = extension.database.search(query)

        for link in results:
            item_url = link[0]
            title = link[1] if link[1] else item_url
            is_bookmark = link[2]
            icon_path = link[3] if len(link) > 3 and link[3] else "images/icon.png"

            if item_url != query:
                prefix = "🔖 Bookmark" if is_bookmark else "🕒 History"
                items.append(
                    ExtensionResultItem(
                        icon=icon_path,
                        name=title,
                        description=f"[{prefix}] {item_url}",
                        on_enter=OpenUrlAction(item_url),
                        on_alt_enter=SetUserQueryAction(
                            f'{extension.preferences["kw"]} {item_url}'
                        ),
                    )
                )

        return RenderResultListAction(items)


if __name__ == "__main__":
    FirefoxExtension().run()
