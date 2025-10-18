#!/usr/bin/env python3
"""
Spotify Playlist Cleaner
Remove all tracks from a Spotify playlist
"""

import os
import json
import logging
import spotipy
from spotipy.oauth2 import SpotifyOAuth

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)


class PlaylistCleaner:
    def __init__(self, config_path='config.json'):
        """Initialize the cleaner with configuration"""
        self.config = self.load_config(config_path)
        self.spotify = self.init_spotify()

    def load_config(self, config_path):
        """Load configuration from JSON file"""
        if not os.path.exists(config_path):
            raise Exception(f"Config file not found at {config_path}. Please create it first.")

        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)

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

    def get_playlist_info(self, playlist_id):
        """Get playlist information"""
        try:
            playlist = self.spotify.playlist(playlist_id)
            return {
                'name': playlist['name'],
                'total_tracks': playlist['tracks']['total'],
                'owner': playlist['owner']['display_name']
            }
        except Exception as e:
            logging.error(f"Error fetching playlist info: {e}")
            return None

    def get_all_tracks(self, playlist_id):
        """Fetch all track URIs from playlist"""
        logging.info(f"Fetching all tracks from playlist {playlist_id}")

        try:
            track_uris = []
            results = self.spotify.playlist_tracks(playlist_id)

            while results:
                for item in results['items']:
                    if item['track']:
                        track_uris.append(item['track']['uri'])

                results = self.spotify.next(results) if results['next'] else None

            logging.info(f"Found {len(track_uris)} tracks")
            return track_uris
        except Exception as e:
            logging.error(f"Error fetching tracks: {e}")
            return []

    def clear_playlist(self, playlist_id):
        """Remove all tracks from the playlist"""
        # Get playlist info first
        info = self.get_playlist_info(playlist_id)
        if not info:
            logging.error("Could not get playlist information")
            return False

        logging.info(f"Playlist: {info['name']}")
        logging.info(f"Owner: {info['owner']}")
        logging.info(f"Total tracks: {info['total_tracks']}")

        # Confirm before deletion
        response = input(f"\nAre you sure you want to delete ALL {info['total_tracks']} tracks from '{info['name']}'? (yes/no): ")
        if response.lower() != 'yes':
            logging.info("Cancelled by user")
            return False

        # Get all track URIs
        track_uris = self.get_all_tracks(playlist_id)
        if not track_uris:
            logging.info("No tracks to remove")
            return True

        # Remove tracks in batches (Spotify allows max 100 per request)
        total_removed = 0
        batch_size = 100

        for i in range(0, len(track_uris), batch_size):
            batch = track_uris[i:i + batch_size]
            try:
                self.spotify.playlist_remove_all_occurrences_of_items(playlist_id, batch)
                total_removed += len(batch)
                logging.info(f"Removed {total_removed}/{len(track_uris)} tracks")
            except Exception as e:
                logging.error(f"Error removing batch: {e}")
                return False

        logging.info(f"✓ Successfully removed all {total_removed} tracks from playlist")
        return True


def main():
    import sys

    if len(sys.argv) < 2:
        print("Usage: python3 clean_playlist.py <playlist_id>")
        print("\nExample:")
        print("  python3 clean_playlist.py 37i9dQZF1DXcBWIGoYBM5M")
        print("\nOr use the playlist ID from your config.json:")
        print("  python3 clean_playlist.py --use-config")
        sys.exit(1)

    try:
        cleaner = PlaylistCleaner()

        if sys.argv[1] == '--use-config':
            playlist_id = cleaner.config['spotify']['playlist_id']
            logging.info(f"Using playlist ID from config: {playlist_id}")
        else:
            playlist_id = sys.argv[1]

        cleaner.clear_playlist(playlist_id)

    except Exception as e:
        logging.error(f"Failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
