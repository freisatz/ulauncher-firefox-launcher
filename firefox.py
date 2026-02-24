import sqlite3
import tempfile
import shutil
import configparser
import os
import logging
import urllib.parse
import hashlib

logger = logging.getLogger(__name__)


class FirefoxDatabase:

    def __init__(self):
        #   Results order
        self.order = None

        #   Results number
        self.limit = None
        
        #   Type order (bookmarks vs history)
        self.type_order = "bookmarks_first"

        #   Set database location
        db_location = self.searchPlaces()
        favicons_location = db_location.replace('places.sqlite', 'favicons.sqlite') if db_location else None

        #   Temporary files
        temporary_db_location = tempfile.mktemp()
        self.temporary_favicons_location = tempfile.mktemp() if favicons_location else None
        
        if db_location:
            shutil.copyfile(db_location, temporary_db_location)
        if favicons_location and os.path.exists(favicons_location):
            shutil.copyfile(favicons_location, self.temporary_favicons_location)

        #   Open Firefox databases
        self.conn = sqlite3.connect(temporary_db_location)
        if self.temporary_favicons_location and os.path.exists(self.temporary_favicons_location):
            self.conn.execute(f"ATTACH DATABASE '{self.temporary_favicons_location}' AS favicons")

        #   External functions
        self.conn.create_function("hostname", 1, self.__getHostname)
        
        #   Cache dir for favicons
        self.icon_cache_dir = os.path.join(tempfile.gettempdir(), 'ulauncher_ff_favicons')
        os.makedirs(self.icon_cache_dir, exist_ok=True)

    def searchPlaces(self):
        #   Firefox folder path
        firefox_path = os.path.join(os.environ["HOME"], ".mozilla/firefox/")
        if not os.path.exists(firefox_path):
            firefox_path = os.path.join(
                os.environ["HOME"], "snap/firefox/common/.mozilla/firefox/"
            )

        #   Firefox profiles configuration file path
        conf_path = os.path.join(firefox_path, "profiles.ini")

        # Debug
        logger.debug("Config path %s" % conf_path)
        if not os.path.exists(conf_path):
            logger.error("Firefox profiles.ini not found")
            return None

        #   Profile config parse
        profile = configparser.RawConfigParser()
        profile.read(conf_path)
        prof_path = profile.get("Profile0", "Path")

        #   Sqlite db directory path
        sql_path = os.path.join(firefox_path, prof_path)
        sql_path = os.path.join(sql_path, "places.sqlite")

        # Debug
        logger.debug("Sql path %s" % sql_path)
        if not os.path.exists(sql_path):
            logger.error("Firefox places.sqlite not found")
            return None

        return sql_path

    #   Get hostname from url
    def __getHostname(self, string):
        return urllib.parse.urlsplit(string).netloc

    def search(self, query_str):

        #   Search subquery
        terms = query_str.split(" ")
        term_where = []
        for term in terms:
            term_where.append(
                f'((url LIKE "%{term}%") OR (moz_bookmarks.title LIKE "%{term}%") OR (moz_places.title LIKE "%{term}%"))'
            )

        where = " AND ".join(term_where) if term_where and terms[0] != "" else "1=1"

        #    Order subquery
        order_by_dict = {
            "frequency": "frecency", # Fix frecency typo if present, but wait, the manifest says 'frecency' for value.
            "frecency": "frecency",
            "visit": "visit_count",
            "recent": "last_visit_date",
        }
        order_by = order_by_dict.get(self.order, "url")
        
        type_order_clause = ""
        if self.type_order == "bookmarks_first":
            type_order_clause = "is_bookmark DESC, "
        elif self.type_order == "history_first":
            type_order_clause = "is_bookmark ASC, "
        else: # "mixed"
            type_order_clause = ""

        query = f"""SELECT 
            url, 
            CASE WHEN moz_bookmarks.title <> '' 
                THEN moz_bookmarks.title
                ELSE moz_places.title 
            END AS label,
            CASE WHEN moz_bookmarks.title <> '' 
                THEN 1
                ELSE 0 
            END AS is_bookmark
            FROM moz_places
                LEFT OUTER JOIN moz_bookmarks ON(moz_bookmarks.fk = moz_places.id)
            WHERE {where}
            ORDER BY {type_order_clause}{order_by} DESC
            LIMIT {self.limit};"""

        #   Query execution
        results = []
        try:
            cursor = self.conn.cursor()
            cursor.execute(query)
            rows = cursor.fetchall()
            
            for row in rows:
                url, label, is_bookmark = row
                icon_path = None
                
                # Fetch favicon
                if self.temporary_favicons_location and os.path.exists(self.temporary_favicons_location):
                    try:
                        c2 = self.conn.cursor()
                        c2.execute('''
                            SELECT i.data
                            FROM favicons.moz_pages_w_icons p
                            JOIN favicons.moz_icons_to_pages r ON p.id = r.page_id
                            JOIN favicons.moz_icons i ON r.icon_id = i.id
                            WHERE p.page_url = ? AND i.data IS NOT NULL
                            ORDER BY i.width DESC
                            LIMIT 1
                        ''', (url,))
                        icon_row = c2.fetchone()
                        if icon_row and icon_row[0]:
                            data = icon_row[0]
                            url_hash = hashlib.md5(url.encode('utf-8')).hexdigest()
                            icon_path = os.path.join(self.icon_cache_dir, f"{url_hash}.png")
                            if not os.path.exists(icon_path):
                                with open(icon_path, 'wb') as f:
                                    f.write(data)
                    except Exception as e:
                        logger.error("Error fetching favicon: %s", e)
                        
                results.append((url, label, is_bookmark, icon_path))
                
        except Exception as e:
            logger.error("Error in query (%s) execution: %s" % (query, e))
        return results

    def close(self):
        self.conn.close()
