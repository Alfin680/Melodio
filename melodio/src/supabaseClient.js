import { createClient } from '@supabase/supabase-js'

const supabaseUrl = process.env.REACT_APP_SUPABASE_URL
const supabaseAnonKey = process.env.REACT_APP_SUPABASE_ANON_KEY

let supabase = null

// Verify keys exist before initializing to prevent crash
if (!supabaseUrl || !supabaseAnonKey) {
    console.error("CRITICAL ERROR: Supabase Env Variables are missing.");
} else {
    try {
        supabase = createClient(supabaseUrl, supabaseAnonKey)
    } catch (error) {
        console.error("Supabase Initialization Failed:", error);
    }
}

export { supabase }