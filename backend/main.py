import os
import requests
import base64
import jwt # pip install pyjwt
from flask import Flask, jsonify, request
from flask_cors import CORS
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

# CONFIG
SUPABASE_URL = os.getenv("SUPABASE_URL")
# CRITICAL: Use the SERVICE_ROLE key here, NOT the Anon key
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY") 
SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")

# Initialize with Service Key to bypass RLS (since Clerk handles auth)
supabase: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

# --- HELPERS ---
def get_user_id_from_token():
    """Decodes Clerk JWT to get User ID"""
    token = request.headers.get('Authorization')
    if not token: return None
    try:
        # We strip 'Bearer '
        clean_token = token.split(" ")[1]
        # In production, verify signature with Clerk JWKS. 
        # For prototype, we decode without verifying signature (Clerk handles SSL/frontend security)
        decoded = jwt.decode(clean_token, options={"verify_signature": False})
        return decoded['sub'] # 'sub' is the Clerk User ID
    except Exception as e:
        print(f"Token Error: {e}")
        return None

def get_spotify_token():
    auth_str = f"{SPOTIFY_CLIENT_ID}:{SPOTIFY_CLIENT_SECRET}"
    auth_b64 = base64.b64encode(auth_str.encode()).decode()
    try:
        response = requests.post(
            "https://accounts.spotify.com/api/token",
            headers={"Authorization": f"Basic {auth_b64}"},
            data={"grant_type": "client_credentials"}
        )
        return response.json().get("access_token")
    except:
        return None

def get_recommendations(token, params):
    url = "https://api.spotify.com/v1/recommendations"
    headers = {"Authorization": f"Bearer {token}"}
    final_params = {"limit": 12, "market": "US", "seed_genres": "pop", **params}
    return requests.get(url, headers=headers, params=final_params).json()

# --- ROUTES ---

@app.route('/api/songs', methods=['GET'])
def search_songs():
    mood = request.args.get('mood', 'aesthetic').lower()
    token = get_spotify_token()
    
    if not token: return jsonify({"error": "Spotify Error"}), 500

    target_params = {"target_valence": 0.5, "target_energy": 0.5, "seed_genres": "pop"}
    if "sad" in mood: target_params = {"target_valence": 0.1, "target_energy": 0.2, "seed_genres": "sad,piano"}
    elif "gym" in mood: target_params = {"target_energy": 0.9, "target_tempo": 135, "seed_genres": "work-out"}
    elif "party" in mood: target_params = {"target_danceability": 0.9, "seed_genres": "party"}

    data = get_recommendations(token, target_params)
    
    clean_songs = []
    if 'tracks' in data:
        for track in data['tracks']:
            img = track['album']['images'][0]['url'] if track['album']['images'] else ""
            clean_songs.append({
                "title": track['name'],
                "artist": track['artists'][0]['name'],
                "image": img
            })

    return jsonify(clean_songs)

@app.route('/api/saved', methods=['GET'])
def get_saved():
    user_id = get_user_id_from_token()
    if not user_id: return jsonify({"error": "Unauthorized"}), 401
    
    # Select where user_id matches Clerk ID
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
    # Using Service Key allows us to insert arbitrary user_id
    supabase.table('saved_songs').insert(record).execute()
    return jsonify({"message": "Saved"}), 200

@app.route('/api/saved', methods=['DELETE'])
def delete_song():
    user_id = get_user_id_from_token()
    if not user_id: return jsonify({"error": "Unauthorized"}), 401
    
    body = request.json
    supabase.table('saved_songs').delete().match({
        "user_id": user_id,
        "song_title": body['title']
    }).execute()
    return jsonify({"message": "Deleted"}), 200

if __name__ == '__main__':
    app.run(debug=True, port=5000)