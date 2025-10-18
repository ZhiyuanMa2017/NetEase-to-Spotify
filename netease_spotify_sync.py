#!/usr/bin/env python3
"""
NetEase Cloud Music to Spotify Playlist Sync
Syncs a 网易云音乐 playlist to Spotify daily
"""

import os
import json
import logging
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from pyncm import apis, GetCurrentSession

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('playlist_sync.log'),
        logging.StreamHandler()
    ]
)


class PlaylistSyncer:
    def __init__(self, config_path='config.json', mapping_path='track_mapping.json'):
        """Initialize the syncer with configuration"""
        self.config = self.load_config(config_path)
        self.mapping_path = mapping_path
        self.track_mapping = self.load_track_mapping()
        self.mapping_modified = False  # Track if mapping needs to be saved
        self.spotify = self.init_spotify()
        self.session = GetCurrentSession()

    def load_config(self, config_path):
        """Load configuration from JSON file"""
        if not os.path.exists(config_path):
            self.create_sample_config(config_path)
            raise Exception(f"Config file created at {config_path}. Please fill in your credentials.")

        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def create_sample_config(self, config_path):
        """Create a sample configuration file"""
        sample_config = {
            "spotify": {
                "client_id": "YOUR_SPOTIFY_CLIENT_ID",
                "client_secret": "YOUR_SPOTIFY_CLIENT_SECRET",
                "redirect_uri": "http://localhost:8888/callback",
                "playlist_id": "YOUR_SPOTIFY_PLAYLIST_ID"
            },
            "netease": {
                "playlist_id": "YOUR_NETEASE_PLAYLIST_ID"
            }
        }
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(sample_config, f, indent=2, ensure_ascii=False)

    def load_track_mapping(self) -> Dict:
        """Load manual track mapping from JSON file"""
        if not os.path.exists(self.mapping_path):
            self.create_sample_mapping()
            logging.info(f"Created sample mapping file at {self.mapping_path}")
            return {}

        try:
            with open(self.mapping_path, 'r', encoding='utf-8') as f:
                mapping = json.load(f)
                logging.info(f"Loaded {len(mapping)} manual track mappings")
                return mapping
        except Exception as e:
            logging.error(f"Error loading track mapping: {e}")
            return {}

    def create_sample_mapping(self):
        """Create a sample track mapping file"""
        sample_mapping = {
            "美满一生||单依纯": {
                "name": "美满一生",
                "artists": [
                    "单依纯"
                ],
                "spotify_name": "美满一生",
                "spotify_artists": [
                    "单依纯"
                ]
            }
        }

        with open(self.mapping_path, 'w', encoding='utf-8') as f:
            json.dump(sample_mapping, f, indent=2, ensure_ascii=False)

    def get_mapping_key(self, name: str, artists: List[str]) -> str:
        """Create a key for track mapping lookup"""
        return f"{name}||{','.join(artists)}"

    def apply_mapping(self, track_name: str, artists: List[str]) -> Tuple[str, List[str]]:
        """Apply manual mapping if exists, otherwise return original"""
        key = self.get_mapping_key(track_name, artists)

        # Check if mapping exists for this track
        if key in self.track_mapping:
            mapped = self.track_mapping[key]
            if isinstance(mapped, dict) and 'spotify_name' in mapped and 'spotify_artists' in mapped:
                if mapped['spotify_name'] != "PLEASE_UPDATE":
                    logging.info(
                        f"  → Using manual mapping: {mapped['spotify_name']} - {', '.join(mapped['spotify_artists'])}")
                    return mapped['spotify_name'], mapped['spotify_artists']
        return track_name, artists

    def add_unmapped_track(self, track_name: str, artists: List[str], found: bool = False):
        """Add a track to the mapping file as unmapped for manual editing"""
        key = self.get_mapping_key(track_name, artists)

        # Don't overwrite existing mappings, but update the 'found' status
        if key in self.track_mapping:
            if self.track_mapping[key].get('found') != found:
                self.track_mapping[key]['found'] = found
                self.mapping_modified = True
            return

        # Add as unmapped entry
        self.track_mapping[key] = {
            "name": track_name,
            "artists": artists,
            "spotify_name": "PLEASE_UPDATE",
            "spotify_artists": artists,
            "found": found
        }
        self.mapping_modified = True
        logging.info(f"  → Will add to {self.mapping_path} for manual mapping")

    def save_track_mapping(self):
        """Save track mapping to file, grouped by 'found' status"""
        if not self.mapping_modified:
            logging.info("No changes to track mapping, skipping save")
            return

        try:
            # Separate entries by 'found' status
            found_tracks = {}
            not_found_tracks = {}

            for key, value in self.track_mapping.items():
                if isinstance(value, dict) and 'found' in value:
                    if value['found']:
                        found_tracks[key] = value
                    else:
                        not_found_tracks[key] = value
                else:
                    # Old entries without 'found' field, treat as not found
                    not_found_tracks[key] = value

            # Build ordered dict: found=True first, then found=False
            ordered_mapping = {}
            ordered_mapping.update(found_tracks)
            ordered_mapping.update(not_found_tracks)

            with open(self.mapping_path, 'w', encoding='utf-8') as f:
                json.dump(ordered_mapping, f, indent=2, ensure_ascii=False)

            logging.info(
                f"Saved track mapping to {self.mapping_path} (found: {len(found_tracks)}, not found: {len(not_found_tracks)})")
            self.mapping_modified = False
        except Exception as e:
            logging.error(f"Error saving track mapping: {e}")

    def init_spotify(self):
        """Initialize Spotify client"""
        scope = "playlist-modify-public playlist-modify-private"
        return spotipy.Spotify(auth_manager=SpotifyOAuth(
            client_id=self.config['spotify']['client_id'],
            client_secret=self.config['spotify']['client_secret'],
            redirect_uri=self.config['spotify']['redirect_uri'],
            scope=scope,
            cache_path='.spotify_cache'
        ))

    def get_netease_tracks(self) -> List[Dict]:
        """Fetch tracks from NetEase playlist"""
        logging.info(f"Fetching NetEase playlist {self.config['netease']['playlist_id']}")

        tracks = []
        offset = 0
        limit = 1000  # NetEase API limit per request

        try:
            while True:
                logging.info(f"Fetching tracks with offset={offset}, limit={limit}")
                result = apis.playlist.GetPlaylistAllTracks(
                    self.config['netease']['playlist_id'],
                    offset=offset,
                    limit=limit
                )

                batch = result['songs']
                if not batch:
                    break

                for song in batch:
                    track_info = {
                        'name': song['name'],
                        'artists': [artist['name'] for artist in song['ar']],
                        'album': song['al']['name']
                    }
                    tracks.append(track_info)

                logging.info(f"Retrieved {len(batch)} tracks (total so far: {len(tracks)})")

                # If we got fewer tracks than the limit, we've reached the end
                if len(batch) < limit:
                    break

                offset += limit

            logging.info(f"Found {len(tracks)} tracks on NetEase (paginated)")
            return tracks

        except Exception as e:
            logging.error(f"Error fetching NetEase playlist with pagination: {e}")
            return tracks  # Return what we have so far

    def get_spotify_tracks(self) -> List[Dict]:
        """Fetch current tracks from Spotify playlist"""
        logging.info(f"Fetching Spotify playlist {self.config['spotify']['playlist_id']}")

        try:
            tracks = []
            results = self.spotify.playlist_tracks(self.config['spotify']['playlist_id'])

            while results:
                for item in results['items']:
                    if item['track']:
                        track = item['track']
                        track_info = {
                            'name': track['name'],
                            'artists': [artist['name'] for artist in track['artists']],
                            'uri': track['uri']
                        }
                        tracks.append(track_info)

                results = self.spotify.next(results) if results['next'] else None

            logging.info(f"Found {len(tracks)} tracks on Spotify")
            return tracks
        except Exception as e:
            logging.error(f"Error fetching Spotify playlist: {e}")
            return []

    def search_spotify_track(self, track_name: str, artists: List[str], original_name: str = None,
                             original_artists: List[str] = None) -> Optional[str]:
        """Search for a track on Spotify and return its URI"""
        query = f"track:{track_name} artist:{artists[0]}"

        try:
            results = self.spotify.search(q=query, type='track', limit=5)

            if results['tracks']['items']:
                # Try to find best match
                for track in results['tracks']['items']:
                    spotify_artists = [a['name'].lower() for a in track['artists']]
                    search_artists = [a.lower() for a in artists]

                    # Check if any artist matches
                    if any(na in sa or sa in na for na in search_artists for sa in spotify_artists):
                        # Found - update mapping with found=True
                        if original_name and original_artists:
                            key = self.get_mapping_key(original_name, original_artists)
                            if key in self.track_mapping:
                                if self.track_mapping[key].get('found') != True:
                                    self.track_mapping[key]['found'] = True
                                    self.mapping_modified = True
                        return track['uri']

                # If no exact match, return first result
                if original_name and original_artists:
                    key = self.get_mapping_key(original_name, original_artists)
                    if key in self.track_mapping:
                        if self.track_mapping[key].get('found') != True:
                            self.track_mapping[key]['found'] = True
                            self.mapping_modified = True
                return results['tracks']['items'][0]['uri']
            else:
                # Not found - add to mapping file for manual update with found=False
                if original_name and original_artists:
                    self.add_unmapped_track(original_name, original_artists, found=False)
                return None
        except Exception as e:
            logging.warning(f"Error searching for {track_name}: {e}")
            return None

    def normalize_track_key(self, name: str, artists: List[str]) -> str:
        """Create normalized key for track comparison"""
        return f"{name.lower()}||{'_'.join(sorted([a.lower() for a in artists]))}"

    def sync_playlists(self):
        """Main sync function"""
        logging.info("=" * 50)
        logging.info(f"Starting sync at {datetime.now()}")

        # Get tracks from both platforms
        netease_tracks = self.get_netease_tracks()
        spotify_tracks = self.get_spotify_tracks()

        if not netease_tracks:
            logging.error("No tracks found on NetEase. Aborting sync.")
            return

        # Create sets for comparison (using original NetEase names for comparison)
        netease_keys = {self.normalize_track_key(t['name'], t['artists']) for t in netease_tracks}
        spotify_map = {self.normalize_track_key(t['name'], t['artists']): t['uri'] for t in spotify_tracks}
        spotify_keys = set(spotify_map.keys())

        # Find tracks to add and remove
        to_add = netease_keys - spotify_keys
        to_remove = spotify_keys - netease_keys

        logging.info(f"Tracks to add: {len(to_add)}")
        logging.info(f"Tracks to remove: {len(to_remove)}")

        # Add new tracks
        if to_add:
            uris_to_add = []
            for track in netease_tracks:
                key = self.normalize_track_key(track['name'], track['artists'])
                if key in to_add:
                    original_name = track['name']
                    original_artists = track['artists']

                    logging.info(f"Processing: {original_name} - {', '.join(original_artists)}")

                    # Apply manual mapping if exists
                    search_name, search_artists = self.apply_mapping(original_name, original_artists)

                    # Skip if mapping hasn't been updated yet
                    if search_name == "PLEASE_UPDATE" or search_artists == ["PLEASE_UPDATE"]:
                        logging.warning(f"  ✗ Skipping - manual mapping needed in {self.mapping_path}")
                        continue

                    # Search on Spotify
                    uri = self.search_spotify_track(
                        search_name,
                        search_artists,
                        original_name,
                        original_artists
                    )

                    if uri:
                        uris_to_add.append(uri)
                        logging.info(f"  ✓ Found on Spotify")
                    else:
                        logging.warning(f"  ✗ Not found on Spotify")

            if uris_to_add:
                # Spotify allows max 100 tracks per request
                for i in range(0, len(uris_to_add), 100):
                    batch = uris_to_add[i:i + 100]
                    self.spotify.playlist_add_items(
                        self.config['spotify']['playlist_id'],
                        batch
                    )
                logging.info(f"Added {len(uris_to_add)} tracks to Spotify")

        # Remove tracks not in NetEase playlist
        if to_remove:
            uris_to_remove = [spotify_map[key] for key in to_remove]
            # Spotify allows max 100 tracks per request
            for i in range(0, len(uris_to_remove), 100):
                batch = uris_to_remove[i:i + 100]
                self.spotify.playlist_remove_all_occurrences_of_items(
                    self.config['spotify']['playlist_id'],
                    batch
                )
            logging.info(f"Removed {len(uris_to_remove)} tracks from Spotify")

        if not to_add and not to_remove:
            logging.info("Playlists are already in sync!")

        # Save track mapping at the end if modified
        self.save_track_mapping()

        logging.info(f"Sync completed at {datetime.now()}")
        logging.info("=" * 50)


def main():
    try:
        syncer = PlaylistSyncer()
        syncer.sync_playlists()
    except Exception as e:
        logging.error(f"Sync failed: {e}", exc_info=True)


if __name__ == "__main__":
    main()
