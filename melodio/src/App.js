import React, { useState, useEffect, useCallback } from 'react';
import { SignedIn, SignedOut, SignInButton, UserButton, useUser, useAuth } from "@clerk/clerk-react";
import { Search, Heart, Loader } from 'lucide-react';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';

const LANGUAGES = ['All', 'English', 'Hindi', 'Malayalam', 'Tamil'];

export default function App() {
  const { user } = useUser();
  const { getToken } = useAuth();
  
  const [songs, setSongs] = useState([]);
  const [savedSongs, setSavedSongs] = useState([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedLang, setSelectedLang] = useState('All'); // New Language State
  const [loading, setLoading] = useState(true);

  // --- API HELPERS ---
  
  const fetchSongs = async (mood, lang) => {
    setLoading(true);
    // Use the passed mood/lang, or fallback to state/default
    const queryMood = mood || searchTerm || 'aesthetic';
    const queryLang = lang || selectedLang;

    try {
      const res = await fetch(`${API_URL}/songs?mood=${encodeURIComponent(queryMood)}&lang=${encodeURIComponent(queryLang)}`);
      const data = await res.json();
      setSongs(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const fetchSavedSongs = useCallback(async () => {
    if (!user) return;
    try {
      const token = await getToken();
      const res = await fetch(`${API_URL}/saved`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await res.json();
      setSavedSongs(data);
    } catch (err) {
      console.error(err);
    }
  }, [user, getToken]);

  const toggleSave = async (song) => {
    if (!user) return alert("Please sign in!");
    
    const token = await getToken();
    const isSaved = savedSongs.some(s => s.song_title === song.title);
    
    if (isSaved) {
      setSavedSongs(prev => prev.filter(s => s.song_title !== song.title));
      await fetch(`${API_URL}/saved`, {
        method: 'DELETE',
        headers: { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: song.title })
      });
    } else {
      setSavedSongs(prev => [...prev, { song_title: song.title, song_artist: song.artist }]);
      await fetch(`${API_URL}/saved`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: song.title, artist: song.artist })
      });
    }
  };

  // --- EVENTS ---

  const handleSearch = (e) => {
    if (e.key === 'Enter') fetchSongs(searchTerm, selectedLang);
  };

  const handleLangChange = (lang) => {
    setSelectedLang(lang);
    // Immediately fetch new results when language changes
    fetchSongs(searchTerm, lang);
  };

  useEffect(() => {
    fetchSongs('aesthetic', 'All');
  }, []);

  useEffect(() => {
    if (user) fetchSavedSongs();
    else setSavedSongs([]);
  }, [user, fetchSavedSongs]);

  // --- RENDER ---

  return (
    <div className="min-h-screen bg-neutral-950 text-white p-4 font-sans flex justify-center">
      <div className="w-full max-w-md space-y-6">
        
        {/* Header */}
        <div className="flex justify-between items-center py-4 border-b border-neutral-800">
            <h1 className="text-2xl font-black bg-gradient-to-r from-pink-500 to-purple-500 bg-clip-text text-transparent">Melodio</h1>
            
            <div className="flex items-center gap-2">
                <SignedOut>
                    <SignInButton mode="modal">
                        <button className="text-sm font-bold bg-white text-black px-4 py-2 rounded-full hover:bg-gray-200 transition">
                            Sign In
                        </button>
                    </SignInButton>
                </SignedOut>
                <SignedIn>
                    <UserButton />
                </SignedIn>
            </div>
        </div>

        {/* Search */}
        <div className="space-y-4">
            <div className="relative">
                <Search className="absolute left-3 top-3 text-gray-500" size={20} />
                <input 
                    type="text" 
                    placeholder="Type mood (Gym, Sad) & Enter..."
                    className="w-full bg-neutral-900 border border-neutral-800 rounded-xl py-3 pl-10 pr-4 focus:outline-none focus:border-pink-500 transition-colors"
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    onKeyDown={handleSearch}
                />
            </div>

            {/* Language Chips */}
            <div className="flex gap-2 overflow-x-auto pb-2 scrollbar-hide">
                {LANGUAGES.map(lang => (
                    <button
                        key={lang}
                        onClick={() => handleLangChange(lang)}
                        className={`px-3 py-1 rounded-full text-xs font-medium border transition-all whitespace-nowrap ${
                            selectedLang === lang 
                            ? 'bg-pink-600 border-pink-500 text-white' 
                            : 'bg-neutral-900 border-neutral-800 text-gray-400 hover:border-gray-600'
                        }`}
                    >
                        {lang}
                    </button>
                ))}
            </div>
        </div>

        {/* List */}
        <div className="space-y-3 pb-20">
            {loading ? (
                <div className="flex justify-center py-10"><Loader className="animate-spin text-pink-500" /></div>
            ) : (
                songs.map((song, idx) => {
                    const isSaved = savedSongs.some(s => s.song_title === song.title);
                    return (
                        <div key={idx} className="flex items-center justify-between p-4 bg-neutral-900/50 border border-neutral-800 rounded-xl hover:border-pink-500/50 transition-all">
                            <div className="flex items-center gap-3 overflow-hidden">
                                {song.image && <img src={song.image} alt="art" className="w-10 h-10 rounded-lg shrink-0" />}
                                <div className="truncate">
                                    <h3 className="font-bold text-sm truncate">{song.title}</h3>
                                    <p className="text-xs text-gray-400 truncate">{song.artist}</p>
                                </div>
                            </div>
                            <button onClick={() => toggleSave(song)} className={`p-2 shrink-0 rounded-full transition-colors ${isSaved ? 'text-pink-500' : 'text-gray-600 hover:text-gray-400'}`}>
                                <Heart size={20} fill={isSaved ? "currentColor" : "none"} />
                            </button>
                        </div>
                    )
                })
            )}
        </div>
      </div>
    </div>
  );
}