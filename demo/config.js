// Supabase connection for the family app and the bot (README B.13, supabase/README.md).
// Leave supabaseUrl empty and the pages work exactly as before: everything stays in this browser.
//
// The anon key is meant to be public: it ships inside every page. Protection comes from the
// Row Level Security rules in supabase/schema.sql. NEVER put the service_role key here.
window.HYLAS_CONFIG = {
  supabaseUrl: "",        // e.g. "https://abcdefghijkl.supabase.co"  (Project Settings -> API)
  supabaseAnonKey: "",    // the "anon public" key from the same page
  householdId: "demo",    // which family to sync; a page can override it with ?household=...
  readingEverySec: 60     // how often the device sends a reading; the sensor counts as offline after 3 missed ones
};
