import os
import requests
import base64
import jwt
from flask import Flask, jsonify, request
from flask_cors import CORS
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

# CONFIG
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY")
SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")

# Initialize Supabase
try:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
except Exception as e:
    print(f"Supabase Connection Failed: {e}")

# --- SPOTIFY HELPERS ---

def get_spotify_token():
    auth_str = f"{SPOTIFY_CLIENT_ID}:{SPOTIFY_CLIENT_SECRET}"
    auth_b64 = base64.b64encode(auth_str.encode()).decode()
    url = "https://accounts.spotify.com/api/token"
    headers = {
        "Authorization": f"Basic {auth_b64}",
        "Content-Type": "application/x-www-form-urlencoded"
    }
    data = {"grant_type": "client_credentials"}
    
    try:
        result = requests.post(url, headers=headers, data=data)
        if result.status_code != 200:
            return None
        return result.json().get("access_token")
    except:
        return None

def search_spotify_tracks(token, query):
    url = "https://api.spotify.com/v1/search"
    headers = {"Authorization": f"Bearer {token}"}
    
    params = {
        "q": query,
        "type": "track",
        "limit": 15,
        "market": "IN" # Changed to IN (India) for better regional results
    }
    
    response = requests.get(url, headers=headers, params=params)
    return response.json()

# --- ROUTES ---

@app.route('/', methods=['GET'])
def home():
    return "Melodio Backend Online"

@app.route('/api/songs', methods=['GET'])
def search_songs():
    mood = request.args.get('mood', 'trending')
    lang = request.args.get('lang', 'All') # Get language param
    
    token = get_spotify_token()
    if not token:
        return jsonify({"error": "Failed to connect to Spotify"}), 500

    # Construct the query: e.g., "Sad Malayalam Song"
    search_query = mood
    if lang != 'All':
        search_query = f"{mood} {lang} song"

    # Execute Search
    data = search_spotify_tracks(token, search_query)
    
    clean_songs = []
    if 'tracks' in data and 'items' in data['tracks']:
        for track in data['tracks']['items']:
            artist = track['artists'][0]['name'] if track['artists'] else "Unknown"
            image = track['album']['images'][0]['url'] if track['album']['images'] else ""
            
            clean_songs.append({
                "title": track['name'],
                "artist": artist,
                "vibe": mood.capitalize(),
                "image": image,
                "spotify_url": track['external_urls']['spotify']
            })

    return jsonify(clean_songs)

# --- CLERK + SUPABASE ROUTES ---

def get_user_id_from_token():
    token = request.headers.get('Authorization')
    if not token: return None
    try:
        clean_token = token.split(" ")[1]
        decoded = jwt.decode(clean_token, options={"verify_signature": False})
        return decoded['sub']
    except:
        return None

@app.route('/api/saved', methods=['GET'])
def get_saved():
    user_id = get_user_id_from_token()
    if not user_id: return jsonify({"error": "Unauthorized"}), 401
    
    data = supabase.table('saved_songs').select("*").eq('user_id', user_id).execute()
    return jsonify(data.data)

@app.route('/api/saved', methods=['POST'])
def save_song():
    user_id = get_user_id_from_token()
    if not user_id: return jsonify({"error": "Unauthorized"}), 401
    
    body = request.json
    record = {
        "user_id": user_id,
        "song_title": body['title'],
        "song_artist": body['artist']
    }
    try:
        supabase.table('saved_songs').insert(record).execute()
        return jsonify({"message": "Saved"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/api/saved', methods=['DELETE'])
def delete_song():
    user_id = get_user_id_from_token()
    if not user_id: return jsonify({"error": "Unauthorized"}), 401
    
    body = request.json
    try:
        supabase.table('saved_songs').delete().match({
            "user_id": user_id,
            "song_title": body['title']
        }).execute()
        return jsonify({"message": "Deleted"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

if __name__ == '__main__':
    app.run(debug=True, port=5000)