# NetEase to Spotify Playlist Sync - Setup Guide

## Prerequisites

1. Python 3.7 or higher
2. Spotify account
3. NetEase Cloud Music account

## Installation Steps

### 1. Install Python Dependencies

```bash
# Update system packages
sudo apt update

# Install Python pip if not already installed
sudo apt install python3-pip -y

# Install required Python packages
pip3 install spotipy pyncm
```

### 2. Get Spotify API Credentials

1. Go to [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
2. Log in with your Spotify account
3. Click "Create an App"
4. Fill in app name (e.g., "NetEase Sync") and description
5. Accept terms and click "Create"
6. You'll see your **Client ID** and **Client Secret**
7. Click "Edit Settings"
8. Add `http://127.0.0.1:8888/callback` to "Redirect URIs"
9. Click "Save"

### 3. Get Playlist IDs

**Spotify Playlist ID:**
- Open your Spotify playlist in web browser
- URL looks like: `https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M`
- The ID is the part after `/playlist/`: `37i9dQZF1DXcBWIGoYBM5M`

**NetEase Playlist ID:**
- Open your 网易云音乐 playlist in web browser
- URL looks like: `https://music.163.com/#/playlist?id=123456789`
- The ID is the number after `id=`: `123456789`


### 4. Configure credentials

First run will create a `config.json` file:

```bash
python3 netease_spotify_sync.py
```

Edit the generated `config.json`:

```json
{
  "spotify": {
    "client_id": "your_spotify_client_id_here",
    "client_secret": "your_spotify_client_secret_here",
    "redirect_uri": "http://127.0.0.1:8888/callback",
    "playlist_id": "your_spotify_playlist_id_here"
  },
  "netease": {
    "playlist_id": "your_netease_playlist_id_here"
  }
}
```

### 5. Initial Authentication

Run the script manually the first time:

```bash
python3 netease_spotify_sync.py
```

**Important:** The first run will open a browser for Spotify authentication. Since you're on a server:
1. Copy the authentication URL from terminal
2. Paste it in a browser on your local machine
3. After authorizing, you'll be redirected to localhost (may show error - that's OK)
4. Copy the entire URL from the address bar
5. Paste it back in the terminal

The script will save the authentication token in `.spotify_cache` for future runs.

### 6. Verify Setup

Test the script manually:

```bash
python3 netease_spotify_sync.py
```

Check the logs:

```bash
tail -f playlist_sync.log
```

## Troubleshooting

### "No tracks found on NetEase"
- Verify your NetEase playlist ID is correct
- Make sure the playlist is public or accessible

### "Spotify authentication failed"
- Re-run the script and complete OAuth flow again
- Check your client ID and secret are correct

### "Track not found on Spotify"
- Some tracks may not be available on Spotify due to regional restrictions or licensing
- The script will log which tracks couldn't be found

## Logs

- **playlist_sync.log** - Detailed sync operations
- **.spotify_cache** - Spotify authentication token (don't delete this)

## Manual Sync

To sync manually at any time:

```bash
cd ~/netease-spotify-sync
python3 netease_spotify_sync.py
```

## Manual Track Mapping

The script automatically creates a `track_mapping.json` file for tracks that can't be found on Spotify.

### How It Works

1. When a track isn't found on Spotify, it's automatically added to `track_mapping.json`
2. Edit the file to add the correct Spotify track name and artists
3. Next sync will use your manual mapping

### Example Mapping

```json
{
  "心脏的右边 / Right Side of My Heart (feat. 魏如萱)||鶴 The Crane,魏如萱": {
    "name": "心脏的右边 / Right Side of My Heart (feat. 魏如萱)",
    "artists": [
      "鶴 The Crane",
      "魏如萱"
    ],
    "spotify_name": "心脏的右边 / Right Side of My Heart (feat. 魏如萱)",
    "spotify_artists": [
      "The Crane",
      "魏如萱"
    ],
    "found": true
  }
}
```

### Steps to Map a Track

1. Run the sync script - unmapped tracks are added to `track_mapping.json`
2. Open `track_mapping.json`
3. Find entries with `"spotify_name": "PLEASE_UPDATE"`
4. Search for the track manually on Spotify
5. Update `spotify_name` and `spotify_artists` with the correct Spotify information
6. Save the file
7. Run the sync script again - it will now find the track

### Tips

- The mapping key format is: `"NetEase Track Name||Artist1,Artist2"`
- Keep the original `name` and `artists` fields unchanged
- Only update `spotify_name` and `spotify_artists`
- Mappings are persistent - once set, they'll always be used

## Notes

- The script removes tracks from Spotify that are no longer in the NetEase playlist
- Track matching is done by name and artist (may have false positives/negatives)
- Some Chinese track names may not match perfectly on Spotify - use manual mapping for these
- The sync is one-way: NetEase → Spotify only
- Manual mappings in `track_mapping.json` override automatic search


## Created By Claude Sonnet 4.5 and Updated by me