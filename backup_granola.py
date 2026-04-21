import json
import os
import re
from datetime import datetime

# --- Configuration ---
SOURCE_FILE = os.path.expanduser("~/Library/Application Support/Granola/cache-v6.json")
BACKUP_BASE_DIR = "/Users/shubham.sundar/Antigravity projects/Granola meeting note dump/backups"
# ---------------------

def clean_filename(filename):
    """Removes or replaces characters that are unsafe for filenames."""
    if not filename:
        return "Untitled_Meeting"
    return re.sub(r'[\\/*?:"<>|]', "_", filename).strip()

def format_transcript(segments):
    """Combines transcript segments into a readable string."""
    if not segments:
        return ""
    
    formatted = []
    for seg in segments:
        source = seg.get("source", "unknown")
        text = seg.get("text", "")
        # You could add timestamps here if needed
        formatted.append(f"[{source}] {text}")
    
    return "\n".join(formatted)

def run_backup():
    if not os.path.exists(SOURCE_FILE):
        print(f"Error: Source file not found at {SOURCE_FILE}")
        return

    print(f"Loading Granola cache from {SOURCE_FILE}...")
    with open(SOURCE_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError as e:
            print(f"Error decoding JSON: {e}")
            return

    state = data.get("cache", {}).get("state", {})
    documents = state.get("documents", {})
    transcripts_map = state.get("transcripts", {})

    print(f"Found {len(documents)} documents.")

    count_new = 0
    count_skipped = 0

    for doc_id, doc in documents.items():
        title = doc.get("title") or "Untitled Meeting"
        created_at_str = doc.get("created_at")
        
        if not created_at_str:
            continue
            
        # Parse timestamp: e.g., 2026-04-16T09:59:35.678Z
        try:
            # Simple slice for YYYY-MM-DD
            dt = datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))
            date_prefix = dt.strftime("%Y-%m-%d")
            year_str = dt.strftime("%Y")
            month_str = dt.strftime("%m")
        except ValueError:
            date_prefix = "unknown-date"
            year_str = "unknown"
            month_str = "unknown"

        safe_title = clean_filename(title)
        folder_name = f"{date_prefix}_{safe_title}"
        target_dir = os.path.join(BACKUP_BASE_DIR, year_str, month_str, folder_name)

        # Check if already backed up
        # If we want to be very thorough, we could check if updated_at changed, 
        # but usually meeting notes don't change much after the first day.
        if os.path.exists(target_dir):
            count_skipped += 1
            continue

        os.makedirs(target_dir, exist_ok=True)

        # 1. Save Summary/Notes
        notes_md = doc.get("notes_markdown", "")
        if notes_md:
            with open(os.path.join(target_dir, "summary.md"), "w", encoding="utf-8") as f:
                f.write(f"# {title}\n\n")
                f.write(f"Date: {created_at_str}\n\n")
                f.write(notes_md)

        # 2. Save Transcript
        segments = transcripts_map.get(doc_id, [])
        if segments:
            transcript_text = format_transcript(segments)
            with open(os.path.join(target_dir, "transcript.txt"), "w", encoding="utf-8") as f:
                f.write(transcript_text)

        # 3. Save Metadata (optional but good for AI context)
        metadata = {
            "id": doc_id,
            "title": title,
            "created_at": created_at_str,
            "updated_at": doc.get("updated_at"),
            "attendees": doc.get("people", {}).get("attendees", []),
            "location": doc.get("google_calendar_event", {}).get("location", "")
        }
        with open(os.path.join(target_dir, "metadata.json"), "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2)

        count_new += 1

    print(f"Backup complete. {count_new} new meetings backed up, {count_skipped} skipped.")

if __name__ == "__main__":
    run_backup()
