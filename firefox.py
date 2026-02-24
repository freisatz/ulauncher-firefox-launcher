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
        self.order = None
        self.limit = None
        self.type_order = "bookmarks_first"

        self.db_location = self.searchPlaces()
        self.favicons_location = self.db_location.replace('places.sqlite', 'favicons.sqlite') if self.db_location else None

        self.temporary_db_location = tempfile.mktemp()
        self.temporary_favicons_location = tempfile.mktemp() if self.favicons_location else None
        
        # Copy databases once when Ulauncher starts (original behavior)
        if self.db_location and os.path.exists(self.db_location):
            shutil.copyfile(self.db_location, self.temporary_db_location)
        if self.favicons_location and os.path.exists(self.favicons_location):
            shutil.copyfile(self.favicons_location, self.temporary_favicons_location)
            
        self.conn = sqlite3.connect(self.temporary_db_location)
        if self.temporary_favicons_location and os.path.exists(self.temporary_favicons_location):
            self.conn.execute(f"ATTACH DATABASE '{self.temporary_favicons_location}' AS favicons")
            
        self.icon_cache_dir = os.path.join(tempfile.gettempdir(), 'ulauncher_ff_favicons')
        os.makedirs(self.icon_cache_dir, exist_ok=True)

    def searchPlaces(self):
        firefox_path = os.path.join(os.environ["HOME"], ".mozilla/firefox/")
        if not os.path.exists(firefox_path):
            firefox_path = os.path.join(os.environ["HOME"], "snap/firefox/common/.mozilla/firefox/")

        conf_path = os.path.join(firefox_path, "profiles.ini")
        if not os.path.exists(conf_path): return None

        profile = configparser.RawConfigParser()
        profile.read(conf_path)
        try:
            prof_path = profile.get("Profile0", "Path")
        except:
            return None

        sql_path = os.path.join(firefox_path, prof_path, "places.sqlite")
        return sql_path if os.path.exists(sql_path) else None

    def search(self, query_str):
        if not self.conn:
            return []

        # Parameterized query construction to prevent SQL Injection
        terms = [t for t in query_str.split(" ") if t]
        term_where = []
        params = []
        
        for term in terms:
            term_where.append('((moz_places.url LIKE ?) OR (moz_bookmarks.title LIKE ?) OR (moz_places.title LIKE ?))')
            like_term = f'%{term}%'
            params.extend([like_term, like_term, like_term])

        where = " AND ".join(term_where) if term_where else "1=1"

        order_by_dict = {
            "frequency": "frecency",
            "frecency": "frecency",
            "visit": "visit_count",
            "recent": "last_visit_date",
        }
        order_by = order_by_dict.get(self.order, "moz_places.url")
        
        type_order_clause = ""
        if self.type_order == "bookmarks_first":
            type_order_clause = "is_bookmark DESC, "
        elif self.type_order == "history_first":
            type_order_clause = "is_bookmark ASC, "

        # LIMIT is passed dynamically
        limit = self.limit if self.limit else 10
        
        # Optimized query structure
        query = f"""SELECT 
            moz_places.url, 
            CASE WHEN moz_bookmarks.title IS NOT NULL AND moz_bookmarks.title <> '' 
                THEN moz_bookmarks.title
                ELSE moz_places.title 
            END AS label,
            CASE WHEN moz_bookmarks.title IS NOT NULL AND moz_bookmarks.title <> '' 
                THEN 1
                ELSE 0 
            END AS is_bookmark,
            moz_places.url_hash
            FROM moz_places
            LEFT OUTER JOIN moz_bookmarks ON(moz_bookmarks.fk = moz_places.id)
            WHERE {where}
            ORDER BY {type_order_clause}{order_by} DESC
            LIMIT {limit};"""

        results = []
        try:
            cursor = self.conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            if not rows:
                return []
                
            urls = [row[0] for row in rows]
            url_hashes = [row[3] for row in rows]
            icon_map = {}
            
            # Bulk fetch favicons via indexed hash lookup instead of full table scan
            if self.temporary_favicons_location and os.path.exists(self.temporary_favicons_location):
                hash_placeholders = ','.join('?' * len(url_hashes))
                url_placeholders = ','.join('?' * len(urls))
                favicon_query = f'''
                    SELECT p.page_url, i.data, i.width
                    FROM favicons.moz_pages_w_icons p
                    JOIN favicons.moz_icons_to_pages r ON p.id = r.page_id
                    JOIN favicons.moz_icons i ON r.icon_id = i.id
                    WHERE p.page_url_hash IN ({hash_placeholders}) 
                      AND p.page_url IN ({url_placeholders}) 
                      AND i.data IS NOT NULL
                    ORDER BY i.width DESC
                '''
                try:
                    c2 = self.conn.cursor()
                    c2.execute(favicon_query, url_hashes + urls)
                    for fav_url, data, width in c2.fetchall():
                        # Pick the first one (largest width due to ORDER BY)
                        if fav_url not in icon_map:
                            icon_hash = hashlib.md5(fav_url.encode('utf-8')).hexdigest()
                            icon_path = os.path.join(self.icon_cache_dir, f"{icon_hash}.png")
                            if not os.path.exists(icon_path):
                                with open(icon_path, 'wb') as f:
                                    f.write(data)
                            icon_map[fav_url] = icon_path
                except Exception as e:
                    logger.error(f"Error fetching favicons: {e}")

            for row in rows:
                url, label, is_bookmark, _ = row
                results.append((url, label, is_bookmark, icon_map.get(url)))
                
        except Exception as e:
            logger.error(f"Error in query execution: {e}")
            
        return results

    def close(self):
        if self.conn:
            self.conn.close()
        
        # Cleanup temporary files on exit
        if self.temporary_db_location and os.path.exists(self.temporary_db_location):
            try: os.remove(self.temporary_db_location)
            except: pass
        if self.temporary_favicons_location and os.path.exists(self.temporary_favicons_location):
            try: os.remove(self.temporary_favicons_location)
            except: pass
